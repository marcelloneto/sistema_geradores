import { useCallback, useEffect, useRef, useState } from 'react'
import { useAvisoSaida } from '../../../../utils/useAvisoSaida'
import type { GerenciarDocumentoInitialData } from '../../gerenciar/types'
import type { ConjuntoNode } from '../../types'
import type { AbaModal, ExplorerCadState, NovoAdendoRow, VisaoLm } from './types'

interface UseStatusArquivosParams {
  gerenciarUrl: string | null
  csrfToken: string
  onAtualizarArvore: (conjuntos: ConjuntoNode[], toastMsg?: string) => void
  onNavegarDocumento?: (novaUrl: string) => void
}

export function useStatusArquivos({
  gerenciarUrl,
  csrfToken,
  onAtualizarArvore,
  onNavegarDocumento,
}: UseStatusArquivosParams) {
  const [abaAtiva, setAbaAtiva] = useState<AbaModal>('acoes')
  const [visaoLm, setVisaoLm] = useState<VisaoLm>('consolidado')
  const [catsRecolhidas, setCatsRecolhidas] = useState<Record<string, boolean>>({})
  const [historicoNav, setHistoricoNav] = useState<Array<{ url: string; codigo: string }>>([])
  const [carregando, setCarregando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [desanexandoEditavel, setDesanexandoEditavel] = useState(false)
  const [desanexandoPdf, setDesanexandoPdf] = useState(false)
  const [data, setData] = useState<GerenciarDocumentoInitialData | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [toastLocal, setToastLocal] = useState<string | null>(null)

  const [status, setStatus] = useState('')
  const [responsavel, setResponsavel] = useState('')
  const [revisao, setRevisao] = useState('')
  const [caminhoModelo3d, setCaminhoModelo3d] = useState('')
  const [caminhoDetalhamento2d, setCaminhoDetalhamento2d] = useState('')
  const [pdfFile, setPdfFile] = useState<File | null>(null)
  const [editavelFile, setEditavelFile] = useState<File | null>(null)
  const [novosAdendos, setNovosAdendos] = useState<NovoAdendoRow[]>([])
  const adendoSeqRef = useRef(1)
  useAvisoSaida(Boolean(gerenciarUrl && data && (
    salvando || desanexandoEditavel || desanexandoPdf || pdfFile || editavelFile ||
    novosAdendos.some((adendo) => adendo.arquivo) || status !== data.doc.status ||
    responsavel !== data.doc.responsavel || revisao !== data.doc.revisao ||
    caminhoModelo3d !== data.doc.caminho_modelo_3d || caminhoDetalhamento2d !== data.doc.caminho_detalhamento_2d
  )))

  const [lmModalAberto, setLmModalAberto] = useState(false)
  const [lmExecutarAoAbrir, setLmExecutarAoAbrir] = useState(false)
  const [explorerState, setExplorerState] = useState<ExplorerCadState>({
    aberto: false,
    tipo: 'modelo_3d',
    pastaInicial: '',
  })
  const [carregandoExplorer, setCarregandoExplorer] = useState<'modelo_3d' | 'detalhamento_2d' | null>(null)

  const aplicarDados = useCallback((d: GerenciarDocumentoInitialData) => {
    setData(d)
    setStatus(d.doc.status)
    setResponsavel(d.doc.responsavel)
    setRevisao(d.doc.revisao)
    setCaminhoModelo3d(d.doc.caminho_modelo_3d)
    setCaminhoDetalhamento2d(d.doc.caminho_detalhamento_2d)
    setPdfFile(null)
    setEditavelFile(null)
    setNovosAdendos([])
    const temSubs = (d.lm_salva.submontagens_arvore || []).length > 0
    setVisaoLm(temSubs ? 'consolidado' : 'direto')
    setCatsRecolhidas({})
  }, [])

  const carregarDados = useCallback(
    async (url: string, manterAba = false) => {
      setCarregando(true)
      setErro(null)
      if (!manterAba) setAbaAtiva('acoes')
      try {
        const sep = url.includes('?') ? '&' : '?'
        const resp = await fetch(`${url}${sep}format=json`, {
          headers: { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' },
          credentials: 'same-origin',
        })
        const json = await resp.json()
        if (!resp.ok || !json.success || !json.data) {
          setErro(json.error || 'Não foi possível carregar os dados do documento.')
          return
        }
        aplicarDados(json.data as GerenciarDocumentoInitialData)
      } catch {
        setErro('Erro de comunicação ao carregar o documento.')
      } finally {
        setCarregando(false)
      }
    },
    [aplicarDados],
  )

  const navegandoInternoRef = useRef(false)

  useEffect(() => {
    if (!gerenciarUrl) {
      setData(null)
      setHistoricoNav([])
      navegandoInternoRef.current = false
      return
    }
    const manterAba = navegandoInternoRef.current
    navegandoInternoRef.current = false
    if (!manterAba) {
      setHistoricoNav([])
    }
    carregarDados(gerenciarUrl, manterAba)
  }, [gerenciarUrl, carregarDados])

  useEffect(() => {
    if (!toastLocal) return
    const t = window.setTimeout(() => setToastLocal(null), 4000)
    return () => window.clearTimeout(t)
  }, [toastLocal])

  const token = data?.csrf_token || csrfToken

  const abrirDocumentoReferenciado = (novaUrl: string) => {
    if (!novaUrl || !onNavegarDocumento) return
    if (gerenciarUrl && data?.doc.codigo_completo) {
      setHistoricoNav((prev) => [...prev, { url: gerenciarUrl, codigo: data.doc.codigo_completo }])
    }
    navegandoInternoRef.current = true
    onNavegarDocumento(novaUrl)
  }

  const voltarDocumentoAnterior = () => {
    if (!historicoNav.length || !onNavegarDocumento) return
    const ultimo = historicoNav[historicoNav.length - 1]
    setHistoricoNav((prev) => prev.slice(0, -1))
    navegandoInternoRef.current = true
    onNavegarDocumento(ultimo.url)
  }

  const adicionarNovoAdendo = () => {
    const idx = adendoSeqRef.current++
    setNovosAdendos((prev) => [...prev, { idx, finalidade: '', descricao: '', arquivo: null }])
  }

  const copiarCaminho = async (caminho: string) => {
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
      setToastLocal('Caminho copiado para a área de transferência!')
    } catch {
      window.prompt('Copie o caminho:', caminho)
    }
  }

  const abrirArquivoCad = async (urlAbrir: string, caminhoFallback: string) => {
    try {
      const resp = await fetch(urlAbrir, { credentials: 'same-origin' })
      const json = await resp.json()
      if (!resp.ok || !json.success) {
        window.alert(json.error || 'Não foi possível abrir no SolidWorks.')
        return
      }
      if (json.protocolo_url) {
        window.location.href = json.protocolo_url
        setToastLocal(json.mensagem || 'Abrindo no SolidWorks...')
        return
      }
      if (json.caminho || caminhoFallback) await copiarCaminho(json.caminho || caminhoFallback)
    } catch {
      if (caminhoFallback) {
        window.location.href = 'sgcad://open?path=' + encodeURIComponent(caminhoFallback)
      }
    }
  }

  const abrirExplorerCad = async (tipo: 'modelo_3d' | 'detalhamento_2d') => {
    if (!data) return
    const url =
      tipo === 'modelo_3d' ? data.urls.selecionar_modelo_3d : data.urls.selecionar_detalhamento_2d
    const caminhoAtual = tipo === 'modelo_3d' ? caminhoModelo3d : caminhoDetalhamento2d
    setCarregandoExplorer(tipo)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
        credentials: 'same-origin',
        body: JSON.stringify({ caminho_atual: caminhoAtual }),
      })
      const json = await resp.json()
      if (!resp.ok || !json.success) {
        window.alert(json.error || 'Não foi possível abrir o navegador de pastas.')
        return
      }
      setExplorerState({ aberto: true, tipo, pastaInicial: json.pasta_inicial || '' })
    } catch {
      window.alert('Erro ao listar pastas do servidor.')
    } finally {
      setCarregandoExplorer(null)
    }
  }

  const handleSalvarAcoes = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!data) return
    setErro(null)
    for (const ad of novosAdendos) {
      if (ad.arquivo && !ad.finalidade) {
        setErro('Selecione a finalidade obrigatória para cada adendo anexado.')
        return
      }
    }

    setSalvando(true)
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', token)
      fd.append('status', status)
      fd.append('responsavel', responsavel)
      fd.append('revisao', revisao)
      if (data.doc.eh_desenho_tecnico) {
        fd.append('caminho_modelo_3d', caminhoModelo3d)
        fd.append('caminho_detalhamento_2d', caminhoDetalhamento2d)
      } else if (editavelFile) {
        fd.append('upload_editavel', editavelFile)
      }
      if (pdfFile) fd.append('upload_pdf', pdfFile)

      novosAdendos.forEach((ad) => {
        if (ad.arquivo) {
          fd.append(`adicional_arquivo_${ad.idx}`, ad.arquivo)
          fd.append(`adicional_finalidade_${ad.idx}`, ad.finalidade)
          fd.append(`adicional_descricao_${ad.idx}`, ad.descricao)
        }
      })

      const resp = await fetch(data.urls.self_post, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        credentials: 'same-origin',
        body: fd,
      })
      const json = await resp.json()
      if (!resp.ok || !json.success) {
        setErro(json.error || 'Erro ao salvar alterações do documento.')
        return
      }
      if (json.data) aplicarDados(json.data as GerenciarDocumentoInitialData)
      if (json.conjuntos) onAtualizarArvore(json.conjuntos)
      setToastLocal('Alterações salvas com sucesso!')
    } catch {
      setErro('Erro de comunicação ao salvar alterações.')
    } finally {
      setSalvando(false)
    }
  }

  const handleRemoverAdendo = async (urlRemover: string, nomeArquivo: string) => {
    if (!window.confirm(`Mover o adendo ${nomeArquivo} para OBSOLETO e remover da lista?`)) return
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', token)
      const resp = await fetch(urlRemover, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        credentials: 'same-origin',
        body: fd,
      })
      const json = await resp.json()
      if (resp.ok && json.success) {
        if (json.data) aplicarDados(json.data as GerenciarDocumentoInitialData)
        if (json.conjuntos) onAtualizarArvore(json.conjuntos)
        setToastLocal(`Adendo "${nomeArquivo}" removido.`)
      }
    } catch {
      setErro('Erro ao remover adendo.')
    }
  }

  const handleDesanexarEditavel = async (nomeArquivo: string) => {
    if (!data?.urls.desanexar_editavel) return
    if (
      !window.confirm(
        `Desanexar o arquivo editável "${nomeArquivo}" deste documento?\n\nO arquivo físico será movido para OBSOLETO sem excluir o cadastro do documento.`,
      )
    ) {
      return
    }
    setDesanexandoEditavel(true)
    setErro(null)
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', token)
      const resp = await fetch(data.urls.desanexar_editavel, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        credentials: 'same-origin',
        body: fd,
      })
      const json = await resp.json()
      if (!resp.ok || !json.success) {
        setErro(json.error || 'Não foi possível desanexar o arquivo editável.')
        return
      }
      if (json.data) aplicarDados(json.data as GerenciarDocumentoInitialData)
      if (json.conjuntos) onAtualizarArvore(json.conjuntos)
      setToastLocal(json.mensagem || `Arquivo editável "${nomeArquivo}" desanexado.`)
    } catch {
      setErro('Erro de comunicação ao desanexar o arquivo editável.')
    } finally {
      setDesanexandoEditavel(false)
    }
  }

  const handleDesanexarPdf = async (nomeArquivo: string) => {
    if (!data?.urls.desanexar_pdf) return
    if (
      !window.confirm(
        `Desanexar o arquivo PDF "${nomeArquivo}" deste documento?\n\nO arquivo físico será movido para OBSOLETO sem excluir o cadastro do documento.`,
      )
    ) {
      return
    }
    setDesanexandoPdf(true)
    setErro(null)
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', token)
      const resp = await fetch(data.urls.desanexar_pdf, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': token,
        },
        credentials: 'same-origin',
        body: fd,
      })
      const json = await resp.json()
      if (!resp.ok || !json.success) {
        setErro(json.error || 'Não foi possível desanexar o arquivo PDF.')
        return
      }
      if (json.data) aplicarDados(json.data as GerenciarDocumentoInitialData)
      if (json.conjuntos) onAtualizarArvore(json.conjuntos)
      setToastLocal(json.mensagem || `Arquivo PDF "${nomeArquivo}" desanexado.`)
    } catch {
      setErro('Erro de comunicação ao desanexar o arquivo PDF.')
    } finally {
      setDesanexandoPdf(false)
    }
  }

  return {
    abaAtiva,
    setAbaAtiva,
    visaoLm,
    setVisaoLm,
    catsRecolhidas,
    setCatsRecolhidas,
    historicoNav,
    carregando,
    salvando,
    desanexandoEditavel,
    desanexandoPdf,
    data,
    erro,
    toastLocal,
    setToastLocal,
    token,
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
    pdfFile,
    setPdfFile,
    setEditavelFile,
    novosAdendos,
    setNovosAdendos,
    adicionarNovoAdendo,
    lmModalAberto,
    setLmModalAberto,
    lmExecutarAoAbrir,
    setLmExecutarAoAbrir,
    explorerState,
    setExplorerState,
    carregandoExplorer,
    carregarDados,
    abrirDocumentoReferenciado,
    voltarDocumentoAnterior,
    copiarCaminho,
    abrirArquivoCad,
    abrirExplorerCad,
    handleSalvarAcoes,
    handleRemoverAdendo,
    handleDesanexarEditavel,
    handleDesanexarPdf,
  }
}
