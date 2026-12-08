import { useEffect, useState } from 'react'
import type { GerenciarDocumentoInitialData } from '../types'

export interface NovoAdendoRow {
  idx: number
  finalidade: string
  descricao: string
  temArquivo: boolean
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

export function useGerenciarDocumento(initialData: GerenciarDocumentoInitialData) {
  const { doc, urls } = initialData
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const [status, setStatus] = useState(doc.status)
  const [responsavel, setResponsavel] = useState(doc.responsavel)
  const [revisao, setRevisao] = useState(doc.revisao)
  const [caminhoModelo3d, setCaminhoModelo3d] = useState(doc.caminho_modelo_3d)
  const [caminhoDetalhamento2d, setCaminhoDetalhamento2d] = useState(doc.caminho_detalhamento_2d)
  const [erroForm, setErroForm] = useState(initialData.erro_validacao)

  const [novosAdendos, setNovosAdendos] = useState<NovoAdendoRow[]>([])
  const [adendoSeq, setAdendoSeq] = useState(1)
  const [historicoAberto, setHistoricoAberto] = useState(true)

  const [lmModalAberto, setLmModalAberto] = useState(false)
  const [lmExecutarAoAbrir, setLmExecutarAoAbrir] = useState(false)
  const [explorerState, setExplorerState] = useState<{
    aberto: boolean
    tipo: 'modelo_3d' | 'detalhamento_2d'
    pastaInicial: string
  }>({ aberto: false, tipo: 'modelo_3d', pastaInicial: '' })
  const [carregandoExplorer, setCarregandoExplorer] = useState<'modelo_3d' | 'detalhamento_2d' | null>(null)

  const [toast, setToast] = useState<string | null>(null)

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4500)
    return () => window.clearTimeout(t)
  }, [toast])

  function abrirModalLm(executarAgora: boolean) {
    setLmExecutarAoAbrir(executarAgora)
    setLmModalAberto(true)
  }

  async function copiarCaminho(caminho: string) {
    if (!caminho) return
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(caminho)
      } else {
        const ta = document.createElement('textarea')
        ta.value = caminho
        ta.style.position = 'fixed'
        ta.style.opacity = '0'
        document.body.appendChild(ta)
        ta.select()
        document.execCommand('copy')
        ta.remove()
      }
      setToast('Caminho copiado para a área de transferência!')
    } catch {
      window.prompt('Copie o caminho abaixo:', caminho)
    }
  }

  async function abrirArquivoCad(urlAbrir: string, caminhoFallback: string) {
    try {
      const resp = await fetch(urlAbrir, { credentials: 'same-origin' })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        window.alert(data.error || 'Não foi possível preparar a abertura no SolidWorks.')
        return
      }
      if (data.protocolo_url) {
        window.location.href = data.protocolo_url
        setToast(data.mensagem || 'Abrindo no SolidWorks na sua máquina...')
        return
      }
      if (data.caminho || caminhoFallback) {
        await copiarCaminho(data.caminho || caminhoFallback)
      }
    } catch {
      if (caminhoFallback) {
        window.location.href = 'sgcad://open?path=' + encodeURIComponent(caminhoFallback)
      }
    }
  }

  async function abrirExplorerCad(tipo: 'modelo_3d' | 'detalhamento_2d') {
    const url = tipo === 'modelo_3d' ? urls.selecionar_modelo_3d : urls.selecionar_detalhamento_2d
    const caminhoAtual = tipo === 'modelo_3d' ? caminhoModelo3d : caminhoDetalhamento2d
    setCarregandoExplorer(tipo)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({ caminho_atual: caminhoAtual }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        window.alert(data.error || 'Não foi possível abrir o navegador de pastas.')
        return
      }
      setExplorerState({
        aberto: true,
        tipo,
        pastaInicial: data.pasta_inicial || '',
      })
    } catch {
      window.alert('Erro ao comunicar com o servidor para listar pastas.')
    } finally {
      setCarregandoExplorer(null)
    }
  }

  function adicionarLinhaAdendo() {
    setNovosAdendos((prev) => [
      ...prev,
      { idx: adendoSeq, finalidade: '', descricao: '', temArquivo: false },
    ])
    setAdendoSeq((n) => n + 1)
  }

  function handleSubmitForm(e: React.FormEvent<HTMLFormElement>) {
    for (const ad of novosAdendos) {
      if (ad.temArquivo && !ad.finalidade) {
        e.preventDefault()
        setErroForm(
          'Selecione a finalidade obrigatória para cada arquivo adicional (adendo) anexado.',
        )
        return
      }
    }
  }

  return {
    csrfToken,
    status,
    setStatus,
    responsavel,
    setResponsavel,
    revisao,
    setRevisao,
    caminhoModelo3d,
    setCaminhoModelo3d,
    caminhoDetalhamento2d,
    setCaminhoDetalhamento2d,
    erroForm,
    novosAdendos,
    setNovosAdendos,
    historicoAberto,
    setHistoricoAberto,
    lmModalAberto,
    setLmModalAberto,
    lmExecutarAoAbrir,
    explorerState,
    setExplorerState,
    carregandoExplorer,
    toast,
    setToast,
    abrirModalLm,
    copiarCaminho,
    abrirArquivoCad,
    abrirExplorerCad,
    adicionarLinhaAdendo,
    handleSubmitForm,
  }
}
