import type {
  EtapaFoto,
  FotoOS,
  GaleriaOSData,
  OrdemServicoFotos,
  Pagina,
  PayloadEdicaoImagem,
  PreviaEdicaoImagem,
  RespostaEdicaoImagem,
  ServicoFoto,
} from '../types'

export class ErroApiFotos extends Error {
  status: number
  codigo?: string

  constructor(mensagem: string, status: number, codigo?: string) {
    super(mensagem)
    this.name = 'ErroApiFotos'
    this.status = status
    this.codigo = codigo
  }
}

export interface FiltrosOS {
  q: string
  com_fotos: boolean
  page: number
}

export interface FiltrosFotos {
  etapa?: EtapaFoto
  fotografo?: string
  data_inicio?: string
  data_fim?: string
  apenas_destaque?: boolean
  busca?: string
  ordem?: string
  page?: number
  page_size?: number
}

function csrfCookie(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : ''
}

async function jsonRequest<T>(url: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const csrf = csrfCookie()
  if (csrf && !headers.has('X-CSRFToken')) headers.set('X-CSRFToken', csrf)
  const response = await fetch(url, { credentials: 'same-origin', ...init, headers })
  const data = (await response.json().catch(() => ({}))) as { erro?: string; codigo?: string }
  if (!response.ok) {
    throw new ErroApiFotos(data.erro || 'Não foi possível concluir a solicitação.', response.status, data.codigo)
  }
  return data as T
}

function queryUrl(url: string, params: Record<string, string | number | boolean | undefined>): string {
  const [caminho, existente] = url.split('?', 2)
  const query = new URLSearchParams(existente)
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') query.set(key, String(value))
  })
  const encoded = query.toString()
  return encoded ? caminho + '?' + encoded : caminho
}

export interface RespostaUploadLote {
  adicionadas: number
  duplicadas: number
  erros: { arquivo: string; mensagem: string }[]
  fotos: FotoOS[]
}

export const fotosApi = {
  listarOS(url: string, filtros: FiltrosOS, signal?: AbortSignal): Promise<Pagina<OrdemServicoFotos>> {
    return jsonRequest(queryUrl(url, { q: filtros.q, com_fotos: filtros.com_fotos, page: filtros.page }), { signal })
  },
  galeria(url: string): Promise<GaleriaOSData> {
    return jsonRequest(url)
  },
  criarServico(url: string, nome: string, descricao: string): Promise<{ servico: ServicoFoto }> {
    return jsonRequest(url, { method: 'POST', body: JSON.stringify({ nome, descricao }) })
  },
  editarServico(url: string, dados: { nome?: string; descricao?: string }): Promise<{ servico: ServicoFoto }> {
    return jsonRequest(url, { method: 'PATCH', body: JSON.stringify(dados) })
  },
  excluirServico(url: string): Promise<{ ok: boolean }> {
    return jsonRequest(url, { method: 'DELETE' })
  },
  listarFotos(url: string, filtros: FiltrosFotos, signal?: AbortSignal): Promise<Pagina<FotoOS>> {
    return jsonRequest(queryUrl(url, filtros as Record<string, string | number | boolean | undefined>), { signal })
  },
  sincronizar(url: string): Promise<{ adicionadas: number; duplicadas: number; ignoradas_cadastradas?: number; erros: { arquivo: string; mensagem: string }[] }> {
    return jsonRequest(url, { method: 'POST', body: '{}' })
  },
  editarFoto(url: string, dados: Partial<Pick<FotoOS, 'legenda' | 'etapa' | 'destaque_relatorio'>> & { fotografo_key?: string }): Promise<{ foto: FotoOS }> {
    return jsonRequest(url, { method: 'PATCH', body: JSON.stringify(dados) })
  },
  acaoLote(url: string, dados: Record<string, unknown>): Promise<{ ok: boolean; atualizadas?: number; movidas?: number }> {
    return jsonRequest(url, { method: 'POST', body: JSON.stringify(dados) })
  },
  excluirFoto(fotoId: number, osId: number): Promise<{ ok: boolean; atualizadas?: number; movidas?: number }> {
    return fotosApi.acaoLote('/fotos/api/fotos/acao-lote/', {
      foto_ids: [fotoId],
      os_id: osId,
      acao: 'excluir',
    })
  },
  async obterPreviaEdicaoImagem(fotoId: number, signal?: AbortSignal): Promise<PreviaEdicaoImagem> {
    const response = await fetch('/fotos/api/fotos/' + fotoId + '/edicao-imagem/', {
      method: 'GET',
      credentials: 'same-origin',
      cache: 'no-store',
      signal,
    })
    if (!response.ok) {
      const data = (await response.json().catch(() => ({}))) as { erro?: string; codigo?: string }
      throw new ErroApiFotos(
        data.erro || 'Não foi possível carregar a prévia da imagem para edição.',
        response.status,
        data.codigo,
      )
    }
    const largura = Number.parseInt(response.headers.get('X-Foto-Largura') || '', 10)
    const altura = Number.parseInt(response.headers.get('X-Foto-Altura') || '', 10)
    const versao = (response.headers.get('X-Foto-Versao') || '').trim()
    if (!Number.isInteger(largura) || largura <= 0 || !Number.isInteger(altura) || altura <= 0 || !versao) {
      throw new ErroApiFotos('Resposta incompleta ao carregar a prévia de edição.', 500, 'previa_invalida')
    }
    const blob = await response.blob()
    const blobUrl = URL.createObjectURL(blob)
    return { blobUrl, largura, altura, versao }
  },
  salvarEdicaoImagem(fotoId: number, payload: PayloadEdicaoImagem): Promise<RespostaEdicaoImagem> {
    return jsonRequest('/fotos/api/fotos/' + fotoId + '/edicao-imagem/', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  upload(url: string, form: FormData, onProgress: (percent: number) => void): Promise<RespostaUploadLote> {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest()
      xhr.open('POST', url)
      xhr.withCredentials = true
      const csrf = csrfCookie()
      if (csrf) xhr.setRequestHeader('X-CSRFToken', csrf)
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100))
      }
      xhr.onerror = () => reject(new Error('Falha de conexão durante o envio.'))
      xhr.onload = () => {
        const result = (xhr.response ?? {}) as Partial<RespostaUploadLote> & { erro?: string }
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve({
            adicionadas: result.adicionadas ?? 0,
            duplicadas: result.duplicadas ?? 0,
            erros: result.erros ?? [],
            fotos: result.fotos ?? [],
          })
          return
        }
        if (xhr.status === 400 && Array.isArray(result.erros) && result.erros.length > 0) {
          resolve({
            adicionadas: result.adicionadas ?? 0,
            duplicadas: result.duplicadas ?? 0,
            erros: result.erros,
            fotos: result.fotos ?? [],
          })
          return
        }
        reject(new Error(result?.erro || 'Não foi possível enviar os arquivos (HTTP ' + xhr.status + ').'))
      }
      xhr.responseType = 'json'
      xhr.send(form)
    })
  },
  baixarZipSelecionadas(url: string, fotoIds: number[], osId: number): Promise<void> {
    return fetch(url, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfCookie() },
      body: JSON.stringify({ foto_ids: fotoIds, os_id: osId }),
    }).then(async (response) => {
      if (!response.ok) throw new Error('Não foi possível gerar o ZIP selecionado.')
      const blob = await response.blob()
      const link = document.createElement('a')
      const objectUrl = URL.createObjectURL(blob)
      link.href = objectUrl
      link.download = 'fotos_selecionadas.zip'
      link.click()
      URL.revokeObjectURL(objectUrl)
    })
  },
}