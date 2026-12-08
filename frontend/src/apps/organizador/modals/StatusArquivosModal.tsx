import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Eye,
  FileCode2,
  Files,
  FolderOpen,
  GitBranch,
  History,
  Layers,
  Loader2,
  Package,
  Plus,
  Save,
  Settings,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { ExplorerCadModal } from '../gerenciar/ExplorerCadModal'
import { ListaMaterialModal } from '../gerenciar/ListaMaterialModal'
import {
  CATEGORIAS_LM_CONFIG,
  type GerenciarDocumentoInitialData,
} from '../gerenciar/types'
import type { ConjuntoNode } from '../types'

type AbaModal = 'acoes' | 'historico' | 'arquivos' | 'lm'
type VisaoLm = 'consolidado' | 'direto' | 'submontagens'

interface NovoAdendoRow {
  idx: number
  finalidade: string
  descricao: string
  arquivo: File | null
}

interface Props {
  gerenciarUrl: string | null
  csrfToken: string
  onFechar: () => void
  onAtualizarArvore: (conjuntos: ConjuntoNode[], toastMsg?: string) => void
  onNavegarDocumento?: (novaUrl: string) => void
}

export const StatusArquivosModal: React.FC<Props> = ({
  gerenciarUrl,
  csrfToken,
  onFechar,
  onAtualizarArvore,
  onNavegarDocumento,
}) => {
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

  // Estado preservado ao alternar entre abas
  const [status, setStatus] = useState('')
  const [responsavel, setResponsavel] = useState('')
  const [revisao, setRevisao] = useState('')
  const [caminhoModelo3d, setCaminhoModelo3d] = useState('')
  const [caminhoDetalhamento2d, setCaminhoDetalhamento2d] = useState('')
  const [pdfFile, setPdfFile] = useState<File | null>(null)
  const [editavelFile, setEditavelFile] = useState<File | null>(null)
  const [novosAdendos, setNovosAdendos] = useState<NovoAdendoRow[]>([])
  const adendoSeqRef = useRef(1)

  // Modais internos
  const [lmModalAberto, setLmModalAberto] = useState(false)
  const [lmExecutarAoAbrir, setLmExecutarAoAbrir] = useState(false)
  const [explorerState, setExplorerState] = useState<{
    aberto: boolean
    tipo: 'modelo_3d' | 'detalhamento_2d'
    pastaInicial: string
  }>({ aberto: false, tipo: 'modelo_3d', pastaInicial: '' })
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

  useEffect(() => {
    if (!toastLocal) return
    const t = window.setTimeout(() => setToastLocal(null), 4000)
    return () => window.clearTimeout(t)
  }, [toastLocal])

  if (!gerenciarUrl) return null

  const token = data?.csrf_token || csrfToken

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
      setToastLocal('Caminho copiado para a área de transferência!')
    } catch {
      window.prompt('Copie o caminho:', caminho)
    }
  }

  async function abrirArquivoCad(urlAbrir: string, caminhoFallback: string) {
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

  async function abrirExplorerCad(tipo: 'modelo_3d' | 'detalhamento_2d') {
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

  async function handleSalvarAcoes(e: React.FormEvent) {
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

  async function handleRemoverAdendo(urlRemover: string, nomeArquivo: string) {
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

  async function handleDesanexarEditavel(nomeArquivo: string) {
    if (!data?.urls.desanexar_editavel) return
    if (
      !window.confirm(
        `Desanexar o arquivo editável "${nomeArquivo}" deste documento?\n\nO arquivo físico será movido para OBSOLETO sem excluir o cadastro do documento.`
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

  async function handleDesanexarPdf(nomeArquivo: string) {
    if (!data?.urls.desanexar_pdf) return
    if (
      !window.confirm(
        `Desanexar o arquivo PDF "${nomeArquivo}" deste documento?\n\nO arquivo físico será movido para OBSOLETO sem excluir o cadastro do documento.`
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

  const abas: Array<{ id: AbaModal; label: string; icon: React.ReactNode; badge?: number }> = [
    { id: 'acoes', label: 'Ações', icon: <Settings className="h-3.5 w-3.5" /> },
    {
      id: 'historico',
      label: 'Histórico',
      icon: <History className="h-3.5 w-3.5" />,
      badge: data?.historico.length,
    },
    {
      id: 'arquivos',
      label: 'Documentos cadastrados',
      icon: <Files className="h-3.5 w-3.5" />,
      badge: data
        ? (data.doc.nome_arquivo_pdf_atual ? 1 : 0) +
          (data.doc.eh_desenho_tecnico
            ? (data.doc.caminho_modelo_3d ? 1 : 0) + (data.doc.caminho_detalhamento_2d ? 1 : 0)
            : data.doc.nome_arquivo_editavel_atual
              ? 1
              : 0) +
          data.arquivos_adicionais.length
        : undefined,
    },
    ...(data?.doc.eh_desenho_tecnico
      ? [
          {
            id: 'lm' as AbaModal,
            label: 'Lista de materiais',
            icon: <Layers className="h-3.5 w-3.5" />,
            badge: data.lm_salva.itens.length,
          },
        ]
      : []),
  ]

  return (
    <>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/65 p-3 backdrop-blur-xs sm:p-5"
        onClick={() => !salvando && onFechar()}
      >
        <div
          className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-2xl"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Barra superior estilo navegador */}
          <div className="bg-slate-900 px-5 pt-4 text-white">
            <div className="flex items-start justify-between gap-3 pb-3">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                  <span>Status &amp; Arquivos</span>
                  {data && (
                    <>
                      <span>•</span>
                      <span>{data.doc.tipo_documento_display}</span>
                      <span>•</span>
                      <span className="rounded bg-indigo-500/30 px-1.5 py-0.5 font-mono text-white">
                        {data.doc.revisao}
                      </span>
                    </>
                  )}
                </div>
                <h2 className="mt-1 flex items-center gap-2 truncate text-lg font-bold">
                  {historicoNav.length > 0 && (
                    <button
                      type="button"
                      onClick={voltarDocumentoAnterior}
                      title={`Voltar para ${historicoNav[historicoNav.length - 1].codigo}`}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-white/20 bg-white/10 px-2 py-1 text-xs font-semibold text-white hover:bg-white/20 cursor-pointer"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      {historicoNav[historicoNav.length - 1].codigo}
                    </button>
                  )}
                  <FileCode2 className="h-5 w-5 shrink-0 text-indigo-400" />
                  <span className="font-mono">{data?.doc.codigo_completo || 'Carregando...'}</span>
                </h2>
              </div>
              <button
                type="button"
                onClick={onFechar}
                className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Abas estilo navegador */}
            <div className="flex items-end gap-1 overflow-x-auto">
              {abas.map((aba) => {
                const ativa = abaAtiva === aba.id
                return (
                  <button
                    key={aba.id}
                    type="button"
                    onClick={() => setAbaAtiva(aba.id)}
                    className={`inline-flex shrink-0 items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-bold transition cursor-pointer ${
                      ativa
                        ? 'bg-white text-slate-900 shadow-sm'
                        : 'bg-slate-800/80 text-slate-300 hover:bg-slate-700 hover:text-white'
                    }`}
                  >
                    {aba.icon}
                    <span>{aba.label}</span>
                    {aba.badge !== undefined && (
                      <span
                        className={`rounded-full px-1.5 py-0.2 text-[10px] font-extrabold ${
                          ativa ? 'bg-blue-100 text-blue-700' : 'bg-white/10 text-slate-200'
                        }`}
                      >
                        {aba.badge}
                      </span>
                    )}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Conteúdo das Abas */}
          <div className="flex-1 overflow-y-auto bg-white p-5">
            {toastLocal && (
              <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
                {toastLocal}
              </div>
            )}
            {erro && (
              <div className="mb-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{erro}</span>
              </div>
            )}

            {carregando || !data ? (
              <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
                <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
                Carregando documento...
              </div>
            ) : (
              <>
                {/* ABA 1: AÇÕES (mantida montada com hidden para preservar inputs ao alternar abas) */}
                <form
                  onSubmit={handleSalvarAcoes}
                  className={abaAtiva === 'acoes' ? 'space-y-5' : 'hidden'}
                >
                  <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-950">
                    <div>
                      <strong>PDF padrão:</strong>{' '}
                      <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-rose-600">
                        {data.doc.nome_arquivo_padrao}.pdf
                      </code>
                    </div>
                    {data.doc.eh_desenho_tecnico ? (
                      <div className="mt-1">
                        <strong>SolidWorks 3D/2D:</strong> armazenados apenas como caminho de rede.{' '}
                        <a
                          href={data.urls.baixar_instalador_solidworks}
                          className="font-semibold text-indigo-700 underline"
                        >
                          Baixar abridor SolidWorks (.bat)
                        </a>
                      </div>
                    ) : (
                      <div className="mt-1">
                        <strong>Editável:</strong>{' '}
                        <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
                          {data.doc.codigo_completo}.ext
                        </code>
                      </div>
                    )}
                  </div>

                  {/* Status / Responsável / Revisão */}
                  <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3">
                    <div>
                      <label className="mb-1 block text-xs font-bold text-slate-600">
                        Status / Etapa
                      </label>
                      <select
                        value={status}
                        onChange={(e) => setStatus(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                      >
                        {data.opcoes_form.status.map((op) => (
                          <option key={op.value} value={op.value}>
                            {op.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-bold text-slate-600">
                        Responsável
                      </label>
                      <select
                        value={responsavel}
                        onChange={(e) => setResponsavel(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                      >
                        {data.opcoes_form.responsavel.map((op) => (
                          <option key={op.value} value={op.value}>
                            {op.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-bold text-slate-600">
                        Revisão (R00–R09)
                      </label>
                      <select
                        value={revisao}
                        onChange={(e) => setRevisao(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                      >
                        {data.opcoes_form.revisao.map((op) => (
                          <option key={op.value} value={op.value}>
                            {op.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Uploads / CAD */}
                  <div className="space-y-3 rounded-xl border border-slate-200 p-4">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Enviar / Substituir Arquivos Principais
                    </h3>
                    <div
                      className={`grid grid-cols-1 gap-3 ${data.doc.eh_desenho_tecnico ? '' : 'sm:grid-cols-2'}`}
                    >
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-emerald-700">
                          Arquivo PDF (.pdf)
                        </label>
                        <input
                          type="file"
                          accept=".pdf"
                          onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                          className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold"
                        />
                        {pdfFile && (
                          <div className="mt-1 text-[11px] font-semibold text-emerald-700">
                            Selecionado: {pdfFile.name}
                          </div>
                        )}
                      </div>

                      {data.doc.eh_desenho_tecnico ? (
                        <>
                          <div>
                            <label className="mb-1 block text-xs font-semibold text-blue-700">
                              Caminho Modelo 3D (.SLDPRT / .SLDASM)
                            </label>
                            <div className="flex gap-1.5">
                              <button
                                type="button"
                                disabled={carregandoExplorer === 'modelo_3d'}
                                onClick={() => abrirExplorerCad('modelo_3d')}
                                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                              >
                                <FolderOpen className="h-3.5 w-3.5" />
                                {carregandoExplorer === 'modelo_3d' ? '...' : 'Explorer'}
                              </button>
                              <input
                                type="text"
                                value={caminhoModelo3d}
                                onChange={(e) => setCaminhoModelo3d(e.target.value)}
                                placeholder="K:\...\DT.2788.002.001.SLDPRT"
                                className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
                              />
                              {caminhoModelo3d && (
                                <button
                                  type="button"
                                  title="Abrir no SolidWorks"
                                  onClick={() =>
                                    abrirArquivoCad(data.urls.abrir_modelo_3d, caminhoModelo3d)
                                  }
                                  className="rounded-xl bg-blue-600 px-2.5 text-white hover:bg-blue-700"
                                >
                                  <ExternalLink className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                          </div>
                          <div>
                            <label className="mb-1 block text-xs font-semibold text-blue-700">
                              Caminho Detalhamento 2D (.SLDDRW)
                            </label>
                            <div className="flex gap-1.5">
                              <button
                                type="button"
                                disabled={carregandoExplorer === 'detalhamento_2d'}
                                onClick={() => abrirExplorerCad('detalhamento_2d')}
                                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                              >
                                <FolderOpen className="h-3.5 w-3.5" />
                                {carregandoExplorer === 'detalhamento_2d' ? '...' : 'Explorer'}
                              </button>
                              <input
                                type="text"
                                value={caminhoDetalhamento2d}
                                onChange={(e) => setCaminhoDetalhamento2d(e.target.value)}
                                placeholder="K:\...\DT.2788.002.001.SLDDRW"
                                className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
                              />
                              {caminhoDetalhamento2d && (
                                <button
                                  type="button"
                                  title="Abrir no SolidWorks"
                                  onClick={() =>
                                    abrirArquivoCad(
                                      data.urls.abrir_detalhamento_2d,
                                      caminhoDetalhamento2d,
                                    )
                                  }
                                  className="rounded-xl bg-blue-600 px-2.5 text-white hover:bg-blue-700"
                                >
                                  <ExternalLink className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                          </div>
                        </>
                      ) : (
                        <div>
                          <label className="mb-1 block text-xs font-semibold text-blue-700">
                            Arquivo Editável ({data.doc.tipo_documento_display})
                          </label>
                          <input
                            type="file"
                            accept={data.opcoes_form.extensoes_editaveis.join(',')}
                            onChange={(e) => setEditavelFile(e.target.files?.[0] || null)}
                            className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold"
                          />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Novos Adendos */}
                  <div className="space-y-2 rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Adicionar Adendos (Finalidade Obrigatória)
                      </h3>
                      <button
                        type="button"
                        onClick={() => {
                          const idx = adendoSeqRef.current++
                          setNovosAdendos((prev) => [
                            ...prev,
                            { idx, finalidade: '', descricao: '', arquivo: null },
                          ])
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
                      >
                        <Plus className="h-3.5 w-3.5" /> Adicionar Adendo
                      </button>
                    </div>
                    {novosAdendos.map((ad) => (
                      <div
                        key={ad.idx}
                        className="grid grid-cols-1 items-end gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-12"
                      >
                        <div className="sm:col-span-4">
                          <label className="mb-1 block text-[11px] font-bold text-slate-600">
                            Finalidade *
                          </label>
                          <select
                            value={ad.finalidade}
                            onChange={(e) =>
                              setNovosAdendos((prev) =>
                                prev.map((r) =>
                                  r.idx === ad.idx ? { ...r, finalidade: e.target.value } : r,
                                ),
                              )
                            }
                            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          >
                            <option value="">Selecione...</option>
                            {data.opcoes_form.finalidades.map((f) => (
                              <option key={f.value} value={f.value}>
                                {f.label}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="sm:col-span-5">
                          <label className="mb-1 block text-[11px] font-bold text-slate-600">
                            Arquivo
                          </label>
                          <input
                            type="file"
                            onChange={(e) =>
                              setNovosAdendos((prev) =>
                                prev.map((r) =>
                                  r.idx === ad.idx
                                    ? { ...r, arquivo: e.target.files?.[0] || null }
                                    : r,
                                ),
                              )
                            }
                            className="block w-full rounded-lg border border-slate-300 bg-white text-xs file:mr-2 file:border-0 file:bg-slate-100 file:px-2 file:py-1"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="mb-1 block text-[11px] font-bold text-slate-600">
                            Obs.
                          </label>
                          <input
                            type="text"
                            value={ad.descricao}
                            onChange={(e) =>
                              setNovosAdendos((prev) =>
                                prev.map((r) =>
                                  r.idx === ad.idx ? { ...r, descricao: e.target.value } : r,
                                ),
                              )
                            }
                            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                          />
                        </div>
                        <div className="flex justify-end sm:col-span-1">
                          <button
                            type="button"
                            onClick={() =>
                              setNovosAdendos((prev) => prev.filter((r) => r.idx !== ad.idx))
                            }
                            className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={salvando}
                      className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
                    >
                      {salvando ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Save className="h-4 w-4" />
                      )}
                      {salvando ? 'Salvando alterações...' : 'Salvar Alterações'}
                    </button>
                  </div>
                </form>

                {/* ABA 2: HISTÓRICO */}
                {abaAtiva === 'historico' && (
                  <div className="space-y-2.5">
                    {data.historico.length === 0 ? (
                      <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
                        Nenhuma movimentação registrada ainda para este documento.
                      </div>
                    ) : (
                      data.historico.map((h) => (
                        <div
                          key={h.id}
                          className="rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 text-xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                            <span className="font-bold text-slate-800">{h.usuario}</span>
                            <span className="inline-flex items-center gap-1 font-mono">
                              <Clock className="h-3 w-3" /> {h.criado_em}
                            </span>
                          </div>
                          <div className="mt-1 text-slate-700">{h.acao}</div>
                        </div>
                      ))
                    )}
                  </div>
                )}

                {/* ABA 3: DOCUMENTOS CADASTRADOS */}
                {abaAtiva === 'arquivos' && (
                  <div className="space-y-5">
                    <div>
                      <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                        Arquivos Principais
                      </h3>
                      <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
                        <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                          <div>
                            <strong>PDF:</strong>{' '}
                            {data.doc.nome_arquivo_pdf_atual ? (
                              <span className="font-semibold text-emerald-700">
                                {data.doc.nome_arquivo_pdf_atual}
                              </span>
                            ) : (
                              <span className="italic text-slate-400">Não anexado</span>
                            )}
                          </div>
                          {data.doc.nome_arquivo_pdf_atual && (
                            <div className="flex items-center gap-1.5">
                              <a
                                href={data.urls.visualizar_pdf}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
                              >
                                <Eye className="h-3.5 w-3.5" /> Visualizar
                              </a>
                              <a
                                href={data.urls.baixar_pdf}
                                className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                              >
                                <Download className="h-3.5 w-3.5" /> Baixar
                              </a>
                              {data.urls.desanexar_pdf && (
                                <button
                                  type="button"
                                  disabled={desanexandoPdf}
                                  onClick={() =>
                                    handleDesanexarPdf(data.doc.nome_arquivo_pdf_atual)
                                  }
                                  className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                  {desanexandoPdf ? 'Desanexando...' : 'Desanexar'}
                                </button>
                              )}
                            </div>
                          )}
                        </div>

                        {data.doc.eh_desenho_tecnico ? (
                          <>
                            <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                              <div className="min-w-0">
                                <strong>Modelo 3D:</strong>{' '}
                                {data.doc.caminho_modelo_3d ? (
                                  <>
                                    <span className="font-semibold text-blue-700">
                                      {data.doc.nome_modelo_3d_atual}
                                    </span>
                                    <div className="break-all font-mono text-[11px] text-slate-400">
                                      {data.doc.caminho_modelo_3d}
                                    </div>
                                  </>
                                ) : (
                                  <span className="italic text-slate-400">Não informado</span>
                                )}
                              </div>
                              {data.doc.caminho_modelo_3d && (
                                <div className="flex items-center gap-1.5">
                                  <button
                                    type="button"
                                    onClick={() =>
                                      abrirArquivoCad(
                                        data.urls.abrir_modelo_3d,
                                        data.doc.caminho_modelo_3d,
                                      )
                                    }
                                    className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                                  >
                                    <ExternalLink className="h-3.5 w-3.5" /> SolidWorks
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => copiarCaminho(data.doc.caminho_modelo_3d)}
                                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                                  >
                                    <Copy className="h-3.5 w-3.5" /> Copiar
                                  </button>
                                </div>
                              )}
                            </div>
                            <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                              <div className="min-w-0">
                                <strong>Detalhamento 2D:</strong>{' '}
                                {data.doc.caminho_detalhamento_2d ? (
                                  <>
                                    <span className="font-semibold text-blue-700">
                                      {data.doc.nome_detalhamento_2d_atual}
                                    </span>
                                    <div className="break-all font-mono text-[11px] text-slate-400">
                                      {data.doc.caminho_detalhamento_2d}
                                    </div>
                                  </>
                                ) : (
                                  <span className="italic text-slate-400">Não informado</span>
                                )}
                              </div>
                              {data.doc.caminho_detalhamento_2d && (
                                <div className="flex items-center gap-1.5">
                                  <button
                                    type="button"
                                    onClick={() =>
                                      abrirArquivoCad(
                                        data.urls.abrir_detalhamento_2d,
                                        data.doc.caminho_detalhamento_2d,
                                      )
                                    }
                                    className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                                  >
                                    <ExternalLink className="h-3.5 w-3.5" /> SolidWorks
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => copiarCaminho(data.doc.caminho_detalhamento_2d)}
                                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                                  >
                                    <Copy className="h-3.5 w-3.5" /> Copiar
                                  </button>
                                </div>
                              )}
                            </div>
                          </>
                        ) : (
                          <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                            <div>
                              <strong>Editável:</strong>{' '}
                              {data.doc.nome_arquivo_editavel_atual ? (
                                <span className="font-semibold text-blue-700">
                                  {data.doc.nome_arquivo_editavel_atual}
                                </span>
                              ) : (
                                <span className="italic text-slate-400">Não anexado</span>
                              )}
                            </div>
                            {data.doc.nome_arquivo_editavel_atual && (
                              <div className="flex items-center gap-1.5">
                                <a
                                  href={data.urls.baixar_editavel}
                                  className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                                >
                                  <Download className="h-3.5 w-3.5" /> Baixar
                                </a>
                                {data.urls.desanexar_editavel && (
                                  <button
                                    type="button"
                                    disabled={desanexandoEditavel}
                                    onClick={() =>
                                      handleDesanexarEditavel(data.doc.nome_arquivo_editavel_atual)
                                    }
                                    className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" />
                                    {desanexandoEditavel ? 'Desanexando...' : 'Desanexar'}
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    </div>

                    <div>
                      <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                        Adendos Salvos ({data.arquivos_adicionais.length})
                      </h3>
                      <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
                        {data.arquivos_adicionais.length === 0 ? (
                          <div className="py-5 text-center text-xs italic text-slate-400">
                            Nenhum adendo salvo para este documento.
                          </div>
                        ) : (
                          data.arquivos_adicionais.map((ad) => (
                            <div
                              key={ad.id}
                              className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs"
                            >
                              <div className="min-w-0">
                                <span className="mr-1.5 rounded border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-700">
                                  {ad.finalidade_display}
                                </span>
                                <strong className="text-slate-800">{ad.nome_arquivo}</strong>
                                {ad.descricao && (
                                  <span className="ml-1 text-slate-500">— {ad.descricao}</span>
                                )}
                              </div>
                              <div className="flex items-center gap-1.5">
                                {ad.existe_no_disco && (
                                  <a
                                    href={ad.url_baixar}
                                    className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                                  >
                                    <Download className="h-3.5 w-3.5" /> Baixar
                                  </a>
                                )}
                                <button
                                  type="button"
                                  onClick={() => handleRemoverAdendo(ad.url_remover, ad.nome_arquivo)}
                                  className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                                >
                                  <Trash2 className="h-3.5 w-3.5" /> Remover
                                </button>
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                )}

                {/* ABA 4: LISTA DE MATERIAIS */}
                {abaAtiva === 'lm' && data.doc.eh_desenho_tecnico && (() => {
                  const itensDiretos = data.lm_salva.itens_diretos ?? data.lm_salva.itens
                  const itensConsolidados = data.lm_salva.itens_consolidados ?? []
                  const submontagensArvore = data.lm_salva.submontagens_arvore ?? []
                  const resumo = data.lm_salva.resumo_explosao
                  const pendentesSub = resumo?.submontagens_pendentes ?? submontagensArvore.filter((s) => !s.tem_lm).length

                  const toggleCardCat = (chave: string) => {
                    setCatsRecolhidas((prev) => ({ ...prev, [chave]: !prev[chave] }))
                  }

                  const chavesVisiveis =
                    visaoLm === 'consolidado'
                      ? CATEGORIAS_LM_CONFIG.filter((c) =>
                          itensConsolidados.some((it) => it.categoria_item === c.codigo),
                        ).map((c) => `consolidado:${c.codigo}`)
                      : visaoLm === 'direto'
                        ? CATEGORIAS_LM_CONFIG.filter((c) =>
                            itensDiretos.some((it) => it.categoria_item === c.codigo),
                          ).map((c) => `direto:${c.codigo}`)
                        : submontagensArvore.length > 0
                          ? ['submontagens:arvore']
                          : []

                  const todosRecolhidos =
                    chavesVisiveis.length > 0 && chavesVisiveis.every((k) => Boolean(catsRecolhidas[k]))

                  const toggleTodosCards = () => {
                    const proximoEstado = !todosRecolhidos
                    setCatsRecolhidas((prev) => {
                      const next = { ...prev }
                      chavesVisiveis.forEach((k) => {
                        next[k] = proximoEstado
                      })
                      return next
                    })
                  }

                  return (
                    <div className="space-y-4">
                      {/* Barra superior de ações da LM */}
                      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3.5">
                        <div className="text-xs text-indigo-950">
                          <div className="font-bold">
                            Lista de Materiais ({itensDiretos.length} direto(s)
                            {submontagensArvore.length > 0
                              ? ` • ${itensConsolidados.length} consolidado(s)`
                              : ''}
                            )
                          </div>
                          {data.lm_salva.formato && (
                            <div className="mt-0.5 text-[11px] text-indigo-700">
                              Formato: {data.lm_salva.formato} • {data.lm_salva.tipo_display}
                            </div>
                          )}
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          {data.doc.nome_arquivo_pdf_atual && (
                            <button
                              type="button"
                              onClick={() => {
                                setLmExecutarAoAbrir(true)
                                setLmModalAberto(true)
                              }}
                              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-700"
                            >
                              <Sparkles className="h-3.5 w-3.5" /> Extrair do PDF (IA)
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => {
                              setLmExecutarAoAbrir(false)
                              setLmModalAberto(true)
                            }}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-600 bg-white px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-50"
                          >
                            Editar / Salvar LM
                          </button>
                        </div>
                      </div>

                      {itensDiretos.length === 0 ? (
                        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
                          Nenhum item de Lista de Materiais salvo ainda. Use os botões acima para extrair do PDF ou cadastrar manualmente.
                        </div>
                      ) : (
                        <>
                          {/* 3 Cards Selecionáveis de Visualização */}
                          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
                            <button
                              type="button"
                              onClick={() => setVisaoLm('consolidado')}
                              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                                visaoLm === 'consolidado'
                                  ? 'border-indigo-600 bg-indigo-50/80 ring-2 ring-indigo-500/20'
                                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                              }`}
                            >
                              <div className="flex w-full items-center justify-between gap-2">
                                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                                  <Package className="h-3.5 w-3.5 text-indigo-600" />
                                  Todos os Materiais
                                </span>
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                                    visaoLm === 'consolidado'
                                      ? 'bg-indigo-600 text-white'
                                      : 'bg-slate-100 text-slate-700'
                                  }`}
                                >
                                  {itensConsolidados.length}
                                </span>
                              </div>
                              <div className="mt-1 text-[11px] text-slate-500">
                                Montagem + Submontagens (explodido)
                                {resumo?.peso_total_consolidado_kg
                                  ? ` • ${resumo.peso_total_consolidado_kg} kg`
                                  : ''}
                              </div>
                            </button>

                            <button
                              type="button"
                              onClick={() => setVisaoLm('direto')}
                              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                                visaoLm === 'direto'
                                  ? 'border-blue-600 bg-blue-50/80 ring-2 ring-blue-500/20'
                                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                              }`}
                            >
                              <div className="flex w-full items-center justify-between gap-2">
                                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                                  <Layers className="h-3.5 w-3.5 text-blue-600" />
                                  Somente esta Montagem
                                </span>
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                                    visaoLm === 'direto'
                                      ? 'bg-blue-600 text-white'
                                      : 'bg-slate-100 text-slate-700'
                                  }`}
                                >
                                  {itensDiretos.length}
                                </span>
                              </div>
                              <div className="mt-1 text-[11px] text-slate-500">
                                Itens cadastrados diretamente neste desenho
                              </div>
                            </button>

                            <button
                              type="button"
                              onClick={() => setVisaoLm('submontagens')}
                              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                                visaoLm === 'submontagens'
                                  ? 'border-emerald-600 bg-emerald-50/80 ring-2 ring-emerald-500/20'
                                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                              }`}
                            >
                              <div className="flex w-full items-center justify-between gap-2">
                                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                                  <GitBranch className="h-3.5 w-3.5 text-emerald-600" />
                                  Submontagens (Árvore)
                                </span>
                                <div className="flex items-center gap-1">
                                  {pendentesSub > 0 && (
                                    <span className="rounded-full bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                                      {pendentesSub} pend.
                                    </span>
                                  )}
                                  <span
                                    className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                                      visaoLm === 'submontagens'
                                        ? 'bg-emerald-600 text-white'
                                        : 'bg-slate-100 text-slate-700'
                                    }`}
                                  >
                                    {submontagensArvore.length}
                                  </span>
                                </div>
                              </div>
                              <div className="mt-1 text-[11px] text-slate-500">
                                Dependências em cascata e multiplicadores
                              </div>
                            </button>
                          </div>

                          {/* VISÃO 1: TODOS OS MATERIAIS (CONSOLIDADO / EXPLODIDO) */}
                          {visaoLm === 'consolidado' && (
                            <div className="space-y-3">
                              {chavesVisiveis.length > 1 && (
                                <div className="flex justify-end">
                                  <button
                                    type="button"
                                    onClick={toggleTodosCards}
                                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
                                  >
                                    {todosRecolhidos ? (
                                      <>
                                        <ChevronDown className="h-3.5 w-3.5" /> Expandir todos
                                      </>
                                    ) : (
                                      <>
                                        <ChevronRight className="h-3.5 w-3.5" /> Recolher todos
                                      </>
                                    )}
                                  </button>
                                </div>
                              )}
                              {pendentesSub > 0 && (
                                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
                                  <div className="flex items-center gap-2">
                                    <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
                                    <span>
                                      <strong>{pendentesSub}</strong> submontagem(ns) vinculada(s) ainda não possui(em) Lista de Materiais salva.
                                    </span>
                                  </div>
                                  <button
                                    type="button"
                                    onClick={() => setVisaoLm('submontagens')}
                                    className="rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-[11px] font-bold text-amber-800 hover:bg-amber-100"
                                  >
                                    Ver pendentes
                                  </button>
                                </div>
                              )}

                              {itensConsolidados.length === 0 ? (
                                <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-8 text-center text-xs text-slate-500">
                                  Nenhum material consolidado encontrado (cadastre a LM das submontagens pendentes).
                                </div>
                              ) : (
                                CATEGORIAS_LM_CONFIG.map((cat) => {
                                  const itensCat = itensConsolidados.filter(
                                    (it) => it.categoria_item === cat.codigo,
                                  )
                                  if (itensCat.length === 0) return null
                                  const cardKey = `consolidado:${cat.codigo}`
                                  const recolhido = Boolean(catsRecolhidas[cardKey])
                                  return (
                                    <div
                                      key={cat.codigo}
                                      className="overflow-hidden rounded-xl border border-slate-200"
                                    >
                                      <button
                                        type="button"
                                        onClick={() => toggleCardCat(cardKey)}
                                        className={`flex w-full items-center justify-between bg-slate-50 px-3.5 py-2 text-left text-xs font-bold text-slate-700 transition hover:bg-slate-100 cursor-pointer ${
                                          recolhido ? '' : 'border-b border-slate-200'
                                        }`}
                                      >
                                        <span className="inline-flex items-center gap-1.5">
                                          {recolhido ? (
                                            <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                                          ) : (
                                            <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                                          )}
                                          {cat.titulo} ({itensCat.length})
                                        </span>
                                        <span className="text-[10px] font-semibold text-slate-400">
                                          {recolhido ? 'Expandir' : 'Recolher'}
                                        </span>
                                      </button>
                                      {!recolhido && (
                                        <div className="divide-y divide-slate-100">
                                          {itensCat.map((it) => (
                                            <div
                                              key={it.chave}
                                              className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
                                            >
                                              <div className="min-w-0 space-y-1">
                                                <div className="flex flex-wrap items-center gap-1.5">
                                                  <strong className="text-slate-800">
                                                    {it.descricao_exibicao || it.descricao}
                                                  </strong>
                                                  {it.codigo_interno && it.url_catalogo ? (
                                                    <a
                                                      href={it.url_catalogo}
                                                      target="_blank"
                                                      rel="noreferrer"
                                                      className="rounded-md bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-emerald-700"
                                                      title="Abrir material no Catálogo"
                                                    >
                                                      {it.codigo_interno}
                                                    </a>
                                                  ) : null}
                                                  {it.documento_referencia_codigo && it.documento_referencia_url ? (
                                                    <a
                                                      href={it.documento_referencia_url}
                                                      onClick={(e) => {
                                                        if (
                                                          onNavegarDocumento &&
                                                          !e.ctrlKey &&
                                                          !e.metaKey &&
                                                          !e.shiftKey &&
                                                          e.button === 0
                                                        ) {
                                                          e.preventDefault()
                                                          abrirDocumentoReferenciado(it.documento_referencia_url!)
                                                        }
                                                      }}
                                                      className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-blue-700"
                                                    >
                                                      <ExternalLink className="h-2.5 w-2.5" />
                                                      {it.documento_referencia_codigo}
                                                    </a>
                                                  ) : null}
                                                  {it.material_catalogo_tipo_display && (
                                                    <span
                                                      className="rounded-md border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                                                      title="Família do material no Catálogo"
                                                    >
                                                      {it.material_catalogo_tipo_display}
                                                    </span>
                                                  )}
                                                  {it.dimensoes_mm && (
                                                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                                                      {it.dimensoes_mm} mm
                                                    </span>
                                                  )}
                                                  {it.material && (
                                                    <span className="text-slate-500">• {it.material}</span>
                                                  )}
                                                </div>
                                                {/* Badges de rastreabilidade de origem */}
                                                <div className="flex flex-wrap items-center gap-1">
                                                  {it.origens.map((orig) =>
                                                    orig.eh_direto ? (
                                                      <span
                                                        key={`dir-${orig.documento_id}`}
                                                        className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600"
                                                      >
                                                        Direto (qtd {orig.qtd_contribuida})
                                                      </span>
                                                    ) : (
                                                      <a
                                                        key={`sub-${orig.documento_id}`}
                                                        href={orig.url_gerenciar}
                                                        onClick={(e) => {
                                                          if (
                                                            onNavegarDocumento &&
                                                            !e.ctrlKey &&
                                                            !e.metaKey &&
                                                            !e.shiftKey &&
                                                            e.button === 0
                                                          ) {
                                                            e.preventDefault()
                                                            abrirDocumentoReferenciado(orig.url_gerenciar)
                                                          }
                                                        }}
                                                        title={`Vindo da submontagem ${orig.codigo_completo} (multiplicador ×${orig.multiplicador}, contribuição ${orig.qtd_contribuida})`}
                                                        className="inline-flex items-center gap-1 rounded border border-indigo-200 bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-indigo-700 hover:bg-indigo-100"
                                                      >
                                                        {orig.codigo_completo} × {orig.multiplicador}
                                                        <span className="font-sans text-indigo-500">
                                                          (qtd {orig.qtd_contribuida})
                                                        </span>
                                                      </a>
                                                    ),
                                                  )}
                                                </div>
                                              </div>
                                              <div className="flex shrink-0 flex-wrap items-center gap-2 text-[11px] text-slate-600">
                                                <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono font-bold text-white">
                                                  Qtd: {it.qtd || '-'}
                                                </span>
                                                {it.area_total_m2 && (
                                                  <span className="font-mono text-emerald-700">
                                                    {it.area_total_m2} m²
                                                  </span>
                                                )}
                                                {it.comprimento_total_m && (
                                                  <span className="font-mono text-blue-700">
                                                    {it.comprimento_total_m} m
                                                  </span>
                                                )}
                                                {it.peso_kg && (
                                                  <span className="font-mono">Peso: {it.peso_kg} kg</span>
                                                )}
                                              </div>
                                            </div>
                                          ))}
                                        </div>
                                      )}
                                    </div>
                                  )
                                })
                              )}
                            </div>
                          )}

                          {/* VISÃO 2: SOMENTE ESTA MONTAGEM (ITENS DIRETOS) */}
                          {visaoLm === 'direto' && (
                            <div className="space-y-3">
                              {chavesVisiveis.length > 1 && (
                                <div className="flex justify-end">
                                  <button
                                    type="button"
                                    onClick={toggleTodosCards}
                                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
                                  >
                                    {todosRecolhidos ? (
                                      <>
                                        <ChevronDown className="h-3.5 w-3.5" /> Expandir todos
                                      </>
                                    ) : (
                                      <>
                                        <ChevronRight className="h-3.5 w-3.5" /> Recolher todos
                                      </>
                                    )}
                                  </button>
                                </div>
                              )}
                              {CATEGORIAS_LM_CONFIG.map((cat) => {
                                const itensCat = itensDiretos.filter(
                                  (it) => it.categoria_item === cat.codigo,
                                )
                                if (itensCat.length === 0) return null
                                const cardKey = `direto:${cat.codigo}`
                                const recolhido = Boolean(catsRecolhidas[cardKey])
                                return (
                                  <div
                                    key={cat.codigo}
                                    className="overflow-hidden rounded-xl border border-slate-200"
                                  >
                                    <button
                                      type="button"
                                      onClick={() => toggleCardCat(cardKey)}
                                      className={`flex w-full items-center justify-between bg-slate-50 px-3.5 py-2 text-left text-xs font-bold text-slate-700 transition hover:bg-slate-100 cursor-pointer ${
                                        recolhido ? '' : 'border-b border-slate-200'
                                      }`}
                                    >
                                      <span className="inline-flex items-center gap-1.5">
                                        {recolhido ? (
                                          <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                                        ) : (
                                          <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                                        )}
                                        {cat.titulo} ({itensCat.length})
                                      </span>
                                      <span className="text-[10px] font-semibold text-slate-400">
                                        {recolhido ? 'Expandir' : 'Recolher'}
                                      </span>
                                    </button>
                                    {!recolhido && (
                                      <div className="divide-y divide-slate-100">
                                        {itensCat.map((it, idx) => (
                                          <div
                                            key={it.id || idx}
                                            className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
                                          >
                                            <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                                              <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                                                {it.pos || '-'}
                                              </span>
                                              <strong className="text-slate-800">
                                                {it.descricao_exibicao || it.descricao}
                                              </strong>

                                              {it.documento_referencia_codigo && it.documento_referencia_url ? (
                                                <>
                                                  <a
                                                    href={it.documento_referencia_url}
                                                    onClick={(e) => {
                                                      if (
                                                        onNavegarDocumento &&
                                                        !e.ctrlKey &&
                                                        !e.metaKey &&
                                                        !e.shiftKey &&
                                                        e.button === 0
                                                      ) {
                                                        e.preventDefault()
                                                        abrirDocumentoReferenciado(it.documento_referencia_url!)
                                                      }
                                                    }}
                                                    title={`Abrir ${it.documento_referencia_codigo} (Ctrl+clique para nova aba)`}
                                                    className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white transition hover:bg-blue-700"
                                                  >
                                                    <ExternalLink className="h-3 w-3" />
                                                    {it.documento_referencia_codigo}
                                                  </a>
                                                  {it.documento_referencia_pdf_url && (
                                                    <a
                                                      href={it.documento_referencia_pdf_url}
                                                      target="_blank"
                                                      rel="noreferrer"
                                                      className="inline-flex items-center gap-0.5 rounded-md bg-cyan-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-cyan-700"
                                                    >
                                                      <Eye className="h-2.5 w-2.5" /> PDF
                                                    </a>
                                                  )}
                                                  {Boolean(it.ref_lm_count) && (
                                                    <span className="rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                                                      LM ({it.ref_lm_count})
                                                    </span>
                                                  )}
                                                </>
                                              ) : it.numero_peca && cat.codigo !== 'estrutural' ? (
                                                <span className="rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-blue-700">
                                                  {it.numero_peca}
                                                </span>
                                              ) : null}

                                              {it.codigo_interno && it.url_catalogo ? (
                                                <a
                                                  href={it.url_catalogo}
                                                  target="_blank"
                                                  rel="noreferrer"
                                                  className="rounded-md bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-emerald-700"
                                                  title="Abrir material no Catálogo"
                                                >
                                                  {it.codigo_interno}
                                                </a>
                                              ) : null}

                                              {it.material_catalogo_tipo_display && (
                                                <span
                                                  className="rounded-md border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                                                  title="Família do material no Catálogo"
                                                >
                                                  {it.material_catalogo_tipo_display}
                                                </span>
                                              )}

                                              {it.material && cat.codigo !== 'submontagem' && (
                                                <span className="text-slate-500">• {it.material}</span>
                                              )}
                                            </div>
                                            <div className="flex shrink-0 items-center gap-2 text-[11px] text-slate-600">
                                              <span>Qtd: {it.qtd || '-'}</span>
                                              {it.peso_kg && <span>Peso: {it.peso_kg} kg</span>}
                                            </div>
                                          </div>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                )
                              })}
                            </div>
                          )}

                          {/* VISÃO 3: SUBMONTAGENS (ÁRVORE / DEPENDÊNCIAS) */}
                          {visaoLm === 'submontagens' && (() => {
                            const recolhidoArv = Boolean(catsRecolhidas['submontagens:arvore'])
                            return (
                              <div className="space-y-2.5">
                                {submontagensArvore.length === 0 ? (
                                  <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
                                    Este desenho não possui submontagens filhas vinculadas.
                                  </div>
                                ) : (
                                  <div className="overflow-hidden rounded-xl border border-slate-200">
                                    <button
                                      type="button"
                                      onClick={() => toggleCardCat('submontagens:arvore')}
                                      className={`flex w-full items-center justify-between bg-slate-50 px-3.5 py-2 text-left text-xs font-bold text-slate-700 transition hover:bg-slate-100 cursor-pointer ${
                                        recolhidoArv ? '' : 'border-b border-slate-200'
                                      }`}
                                    >
                                      <span className="inline-flex items-center gap-1.5">
                                        {recolhidoArv ? (
                                          <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                                        ) : (
                                          <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                                        )}
                                        Árvore de Submontagens ({submontagensArvore.length})
                                      </span>
                                      <span className="text-[10px] font-semibold text-slate-400">
                                        {recolhidoArv ? 'Expandir' : 'Recolher'}
                                      </span>
                                    </button>
                                    {!recolhidoArv && (
                                      <div className="divide-y divide-slate-100">
                                        {submontagensArvore.map((sub, idx) => (
                                          <div
                                            key={`${sub.documento_id}-${sub.nivel}-${idx}`}
                                            style={{ paddingLeft: `${14 + Math.max(0, sub.nivel - 1) * 22}px` }}
                                            className="flex flex-wrap items-center justify-between gap-2 py-2.5 pr-3.5 text-xs hover:bg-slate-50/80"
                                          >
                                            <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                                              {sub.nivel > 1 && (
                                                <span className="font-mono text-slate-400">↳</span>
                                              )}
                                              <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                                                N{sub.nivel}
                                              </span>
                                              <a
                                                href={sub.url_gerenciar}
                                                onClick={(e) => {
                                                  if (
                                                    onNavegarDocumento &&
                                                    !e.ctrlKey &&
                                                    !e.metaKey &&
                                                    !e.shiftKey &&
                                                    e.button === 0
                                                  ) {
                                                    e.preventDefault()
                                                    abrirDocumentoReferenciado(sub.url_gerenciar)
                                                  }
                                                }}
                                                title={`Abrir ${sub.codigo_completo} (Ctrl+clique para nova aba)`}
                                                className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white hover:bg-blue-700"
                                              >
                                                <ExternalLink className="h-3 w-3" />
                                                {sub.codigo_completo}
                                              </a>
                                              {sub.url_pdf && (
                                                <a
                                                  href={sub.url_pdf}
                                                  target="_blank"
                                                  rel="noreferrer"
                                                  className="inline-flex items-center gap-0.5 rounded-md bg-cyan-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-cyan-700"
                                                >
                                                  <Eye className="h-2.5 w-2.5" /> PDF
                                                </a>
                                              )}
                                              <strong className="text-slate-800">{sub.descricao}</strong>
                                              <span className="text-[11px] text-slate-400">
                                                em {sub.pai_codigo}
                                              </span>
                                            </div>

                                            <div className="flex shrink-0 flex-wrap items-center gap-2 text-[11px]">
                                              <span
                                                className="rounded-md border border-indigo-200 bg-indigo-50 px-2 py-0.5 font-mono font-bold text-indigo-700"
                                                title={`Qtd no pai: ${sub.qtd_no_pai} • Multiplicador acumulado: ×${sub.multiplicador_acumulado}`}
                                              >
                                                × {sub.multiplicador_acumulado}
                                              </span>
                                              {sub.ciclo_detectado ? (
                                                <span className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2 py-0.5 font-semibold text-rose-700">
                                                  <AlertTriangle className="h-3 w-3" /> Ciclo bloqueado
                                                </span>
                                              ) : sub.tem_lm ? (
                                                <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                                                  <CheckCircle2 className="h-3 w-3" /> LM ({sub.qtd_itens_lm} itens)
                                                </span>
                                              ) : (
                                                <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 font-semibold text-amber-800">
                                                  <AlertTriangle className="h-3 w-3" /> LM pendente
                                                </span>
                                              )}
                                            </div>
                                          </div>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                )}
                              </div>
                            )
                          })()}
                        </>
                      )}
                    </div>
                  )
                })()}
              </>
            )}
          </div>
        </div>
      </div>

      {/* Explorer CAD */}
      {data && (
        <ExplorerCadModal
          aberto={explorerState.aberto}
          tipo={explorerState.tipo}
          pastaInicial={explorerState.pastaInicial}
          urlExplorar={data.urls.explorar_pasta_cad}
          onSelecionar={(caminho) => {
            if (explorerState.tipo === 'modelo_3d') setCaminhoModelo3d(caminho)
            else setCaminhoDetalhamento2d(caminho)
          }}
          onFechar={() => setExplorerState((prev) => ({ ...prev, aberto: false }))}
        />
      )}

      {/* Modal de Lista de Materiais (com CadastroRapidoMaterialModal interno) */}
      {data && data.doc.eh_desenho_tecnico && (
        <ListaMaterialModal
          aberto={lmModalAberto}
          executarAoAbrir={lmExecutarAoAbrir}
          codigoDocumento={data.doc.codigo_completo}
          lmSalva={{
            formato: data.lm_salva.formato,
            tipo_desenho: data.lm_salva.tipo_desenho,
            itens: data.lm_salva.itens,
          }}
          ligasChoices={data.opcoes_form.ligas_metalicas}
          tiposFixadorChoices={data.opcoes_form.tipos_fixador}
          subtiposTransmissaoChoices={data.opcoes_form.subtipos_transmissao}
          urls={{
            extrair_lm_pdf: data.urls.extrair_lm_pdf,
            salvar_lm_pdf: data.urls.salvar_lm_pdf,
            buscar_materiais_catalogo: data.urls.buscar_materiais_catalogo,
            criar_material_rapido: data.urls.criar_material_rapido,
          }}
          csrfToken={token}
          onToast={(msg) => setToastLocal(msg)}
          onFechar={() => setLmModalAberto(false)}
          onSalvo={async () => {
            if (gerenciarUrl) await carregarDados(gerenciarUrl, true)
            setToastLocal('Lista de materiais salva com sucesso!')
          }}
        />
      )}
    </>
  )
}
