import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  ChevronDown,
  ChevronRight,
  Clock,
  Copy,
  Download,
  ExternalLink,
  Eye,
  FileCode2,
  FolderOpen,
  History,
  Plus,
  Save,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { ExplorerCadModal } from './ExplorerCadModal'
import { ListaMaterialModal } from './ListaMaterialModal'
import { ListaMaterialSidebar } from './ListaMaterialSidebar'
import type { GerenciarDocumentoInitialData } from './types'

interface NovoAdendoRow {
  idx: number
  finalidade: string
  descricao: string
  temArquivo: boolean
}

interface Props {
  initialData: GerenciarDocumentoInitialData
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

export function GerenciarDocumentoApp({ initialData }: Props) {
  const { doc, opcoes_form, arquivos_adicionais, lm_salva, historico, urls } = initialData
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  // Estado dos metadados e caminhos CAD
  const [status, setStatus] = useState(doc.status)
  const [responsavel, setResponsavel] = useState(doc.responsavel)
  const [revisao, setRevisao] = useState(doc.revisao)
  const [caminhoModelo3d, setCaminhoModelo3d] = useState(doc.caminho_modelo_3d)
  const [caminhoDetalhamento2d, setCaminhoDetalhamento2d] = useState(doc.caminho_detalhamento_2d)
  const [erroForm, setErroForm] = useState(initialData.erro_validacao)

  // Novos adendos dinâmicos
  const [novosAdendos, setNovosAdendos] = useState<NovoAdendoRow[]>([])
  const [adendoSeq, setAdendoSeq] = useState(1)

  // Lateral de histórico
  const [historicoAberto, setHistoricoAberto] = useState(true)

  // Modais
  const [lmModalAberto, setLmModalAberto] = useState(false)
  const [lmExecutarAoAbrir, setLmExecutarAoAbrir] = useState(false)
  const [explorerState, setExplorerState] = useState<{
    aberto: boolean
    tipo: 'modelo_3d' | 'detalhamento_2d'
    pastaInicial: string
  }>({ aberto: false, tipo: 'modelo_3d', pastaInicial: '' })
  const [carregandoExplorer, setCarregandoExplorer] = useState<'modelo_3d' | 'detalhamento_2d' | null>(null)

  // Toast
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
        setErroForm('Selecione a finalidade obrigatória para cada arquivo adicional (adendo) anexado.')
        return
      }
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 text-white">
        <div className="mx-auto max-w-[1760px] px-4 py-5 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="mb-1 inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-200">
                <span>OS {doc.os_numero}</span>
                <span>•</span>
                <span>{doc.tipo_documento_display}</span>
              </div>
              <h1 className="flex items-center gap-2.5 text-xl font-bold tracking-tight sm:text-2xl">
                <FileCode2 className="h-6 w-6 text-indigo-400" />
                Gerenciar Arquivos e Status: <span className="font-mono">{doc.codigo_completo}</span>
              </h1>
            </div>

            <a
              href={urls.voltar_os}
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <ArrowLeft className="h-4 w-4" />
              Voltar para OS {doc.os_numero}
            </a>
          </div>
        </div>
      </header>

      {/* Grade 3 colunas (Desenhos Técnicos) ou centralizada */}
      <main className="mx-auto max-w-[1760px] px-4 py-6 sm:px-6">
        <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-12">
          {/* Coluna Esquerda: Lista de Materiais (exclusivo Desenhos Técnicos) */}
          {doc.eh_desenho_tecnico ? (
            <aside className="xl:col-span-3">
              <ListaMaterialSidebar
                formato={lm_salva.formato}
                tipoDisplay={lm_salva.tipo_display}
                itens={lm_salva.itens}
                temPdf={Boolean(doc.nome_arquivo_pdf_atual)}
                onAbrirModal={abrirModalLm}
              />
            </aside>
          ) : (
            <div className="hidden xl:col-span-2 xl:block" />
          )}

          {/* Coluna Central: Arquivos, Adendos e Formulário */}
          <section className={doc.eh_desenho_tecnico ? 'xl:col-span-6' : 'xl:col-span-7'}>
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-200 bg-slate-50/70 px-5 py-3.5">
                <h2 className="text-sm font-bold text-slate-800">
                  Arquivos, Metadados e Revisão — {doc.codigo_completo}
                </h2>
              </div>

              <div className="space-y-6 p-5">
                {/* Padrão de Armazenamento */}
                <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs leading-relaxed text-amber-950">
                  <div className="font-bold">Padrão de Armazenamento e Nomenclatura:</div>
                  <div className="mt-1">
                    • <strong>PDF (todo item):</strong>{' '}
                    <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-rose-600">
                      {doc.nome_arquivo_padrao}.pdf
                    </code>
                  </div>
                  {doc.eh_desenho_tecnico ? (
                    <div className="mt-1">
                      • <strong>Modelo 3D &amp; Detalhamento 2D (SolidWorks):</strong> armazenados{' '}
                      <strong>apenas como caminho</strong> da pasta original, preservando vínculos no SolidWorks.{' '}
                      <a
                        href={urls.baixar_instalador_solidworks}
                        className="font-semibold text-indigo-700 underline hover:text-indigo-900"
                      >
                        Baixar abridor SolidWorks (.bat)
                      </a>
                    </div>
                  ) : (
                    <div className="mt-1">
                      • <strong>Editável ({doc.tipo_documento_display}):</strong>{' '}
                      <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
                        {doc.codigo_completo}.ext
                      </code>
                      {opcoes_form.extensoes_editaveis.length > 0 && (
                        <span className="ml-1 text-slate-500">
                          (aceitos: {opcoes_form.extensoes_editaveis.join(', ')})
                        </span>
                      )}
                    </div>
                  )}
                  <div className="mt-1">
                    • <strong>Arquivos Adicionais (Adendos):</strong> salvos na subpasta da finalidade dentro de{' '}
                    <code className="break-all rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-slate-800">
                      {doc.caminho_pasta}\&lt;Finalidade&gt;\
                    </code>
                  </div>
                </div>

                {erroForm && (
                  <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{erroForm}</span>
                  </div>
                )}

                {/* Arquivos Principais Atualmente Salvos */}
                <div>
                  <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                    Arquivos Principais Atualmente Salvos
                  </h3>
                  <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
                    {/* PDF */}
                    <div className="flex flex-wrap items-center justify-between gap-2 py-3">
                      <div className="text-xs">
                        <strong className="text-slate-700">PDF:</strong>{' '}
                        {doc.nome_arquivo_pdf_atual ? (
                          <span className="font-semibold text-emerald-700">{doc.nome_arquivo_pdf_atual}</span>
                        ) : (
                          <span className="italic text-slate-400">Não anexado</span>
                        )}
                      </div>
                      {doc.nome_arquivo_pdf_atual && (
                        <div className="flex flex-wrap items-center gap-1.5">
                          <a
                            href={urls.visualizar_pdf}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
                          >
                            <Eye className="h-3.5 w-3.5" />
                            Visualizar
                          </a>
                          <a
                            href={urls.baixar_pdf}
                            className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                          >
                            <Download className="h-3.5 w-3.5" />
                            Baixar
                          </a>
                          {doc.eh_desenho_tecnico && (
                            <button
                              type="button"
                              onClick={() => abrirModalLm(true)}
                              className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-bold text-white hover:bg-indigo-700"
                            >
                              <Sparkles className="h-3.5 w-3.5" />
                              Extrair Lista de Materiais (IA)
                            </button>
                          )}
                        </div>
                      )}
                    </div>

                    {doc.eh_desenho_tecnico ? (
                      <>
                        {/* Modelo 3D */}
                        <div className="flex flex-wrap items-center justify-between gap-2 py-3">
                          <div className="min-w-0 text-xs">
                            <strong className="text-slate-700">Modelo 3D:</strong>{' '}
                            {doc.caminho_modelo_3d ? (
                              <>
                                <span className="font-semibold text-blue-700">{doc.nome_modelo_3d_atual}</span>
                                <div className="mt-0.5 break-all font-mono text-[11px] text-slate-400">
                                  {doc.caminho_modelo_3d}
                                </div>
                              </>
                            ) : (
                              <span className="italic text-slate-400">Caminho não informado</span>
                            )}
                          </div>
                          {doc.caminho_modelo_3d && (
                            <div className="flex shrink-0 items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => abrirArquivoCad(urls.abrir_modelo_3d, doc.caminho_modelo_3d)}
                                className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                              >
                                <ExternalLink className="h-3.5 w-3.5" />
                                Abrir no SolidWorks
                              </button>
                              <button
                                type="button"
                                onClick={() => copiarCaminho(doc.caminho_modelo_3d)}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                              >
                                <Copy className="h-3.5 w-3.5" />
                                Copiar
                              </button>
                            </div>
                          )}
                        </div>

                        {/* Detalhamento 2D */}
                        <div className="flex flex-wrap items-center justify-between gap-2 py-3">
                          <div className="min-w-0 text-xs">
                            <strong className="text-slate-700">Detalhamento 2D:</strong>{' '}
                            {doc.caminho_detalhamento_2d ? (
                              <>
                                <span className="font-semibold text-blue-700">
                                  {doc.nome_detalhamento_2d_atual}
                                </span>
                                <div className="mt-0.5 break-all font-mono text-[11px] text-slate-400">
                                  {doc.caminho_detalhamento_2d}
                                </div>
                              </>
                            ) : (
                              <span className="italic text-slate-400">Caminho não informado</span>
                            )}
                          </div>
                          {doc.caminho_detalhamento_2d && (
                            <div className="flex shrink-0 items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() =>
                                  abrirArquivoCad(urls.abrir_detalhamento_2d, doc.caminho_detalhamento_2d)
                                }
                                className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                              >
                                <ExternalLink className="h-3.5 w-3.5" />
                                Abrir no SolidWorks
                              </button>
                              <button
                                type="button"
                                onClick={() => copiarCaminho(doc.caminho_detalhamento_2d)}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                              >
                                <Copy className="h-3.5 w-3.5" />
                                Copiar
                              </button>
                            </div>
                          )}
                        </div>
                      </>
                    ) : (
                      <div className="flex flex-wrap items-center justify-between gap-2 py-3">
                        <div className="text-xs">
                          <strong className="text-slate-700">Editável:</strong>{' '}
                          {doc.nome_arquivo_editavel_atual ? (
                            <span className="font-semibold text-blue-700">{doc.nome_arquivo_editavel_atual}</span>
                          ) : (
                            <span className="italic text-slate-400">Não anexado</span>
                          )}
                        </div>
                        {doc.nome_arquivo_editavel_atual && (
                          <a
                            href={urls.baixar_editavel}
                            className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                          >
                            <Download className="h-3.5 w-3.5" />
                            Baixar
                          </a>
                        )}
                      </div>
                    )}

                    {doc.nome_arquivo_adicional_atual && (
                      <div className="flex flex-wrap items-center justify-between gap-2 py-3">
                        <div className="text-xs">
                          <strong className="text-slate-700">Adicional (legado):</strong>{' '}
                          <span className="text-slate-800">{doc.nome_arquivo_adicional_atual}</span>
                        </div>
                        <a
                          href={urls.baixar_adicional}
                          className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                        >
                          <Download className="h-3.5 w-3.5" />
                          Baixar
                        </a>
                      </div>
                    )}
                  </div>
                </div>

                {/* Adendos Salvos */}
                <div>
                  <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                    Arquivos Adicionais / Adendos ({arquivos_adicionais.length})
                  </h3>
                  <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
                    {arquivos_adicionais.length > 0 ? (
                      arquivos_adicionais.map((ad) => (
                        <div key={ad.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                          <div className="min-w-0 text-xs">
                            <span className="mr-1.5 rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-700">
                              {ad.finalidade_display}
                            </span>
                            <strong className="text-slate-800">{ad.nome_arquivo}</strong>
                            {ad.descricao && <span className="ml-1 text-slate-500">— {ad.descricao}</span>}
                            <div className="mt-1 text-[11px] text-slate-400">
                              Pasta:{' '}
                              <code className="font-mono text-slate-600">
                                {doc.nome_pasta_tipo_documento}\{ad.pasta_finalidade_nome}\
                              </code>
                            </div>
                          </div>
                          <div className="flex shrink-0 items-center gap-1.5">
                            {ad.existe_no_disco ? (
                              <a
                                href={ad.url_baixar}
                                className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                              >
                                <Download className="h-3.5 w-3.5" />
                                Baixar
                              </a>
                            ) : (
                              <span className="rounded-md bg-amber-100 px-2 py-1 text-[11px] font-semibold text-amber-800">
                                Ausente no disco
                              </span>
                            )}
                            <form
                              method="POST"
                              action={ad.url_remover}
                              onSubmit={(ev) => {
                                if (
                                  !window.confirm(
                                    `Mover o adendo ${ad.nome_arquivo} para OBSOLETO e remover da lista?`
                                  )
                                ) {
                                  ev.preventDefault()
                                }
                              }}
                            >
                              <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
                              <button
                                type="submit"
                                className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                                Remover
                              </button>
                            </form>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="py-4 text-center text-xs italic text-slate-400">
                        Nenhum arquivo adicional (adendo) anexado a este documento.
                      </div>
                    )}
                  </div>
                </div>

                {/* Formulário Principal (Multipart POST nativo compatível 100% com a view Django) */}
                <form
                  method="POST"
                  action={urls.self_post}
                  encType="multipart/form-data"
                  onSubmit={handleSubmitForm}
                  className="space-y-5"
                >
                  <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />

                  {/* Metadados */}
                  <div>
                    <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                      Metadados do Documento
                    </h3>
                    <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 sm:grid-cols-3">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-600">Status / Etapa</label>
                        <select
                          name="status"
                          value={status}
                          onChange={(e) => setStatus(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                        >
                          {opcoes_form.status.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-600">Responsável</label>
                        <select
                          name="responsavel"
                          value={responsavel}
                          onChange={(e) => setResponsavel(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                        >
                          {opcoes_form.responsavel.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-600">
                          Revisão Atual (R00–R09)
                        </label>
                        <select
                          name="revisao"
                          value={revisao}
                          onChange={(e) => setRevisao(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
                        >
                          {opcoes_form.revisao.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>
                  </div>

                  {/* Upload / Caminhos Principais */}
                  <div>
                    <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                      Enviar / Substituir Arquivos Principais
                    </h3>
                    <div className={`grid grid-cols-1 gap-3 ${doc.eh_desenho_tecnico ? '' : 'sm:grid-cols-2'}`}>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-emerald-700">
                          Arquivo <strong>PDF</strong> (.pdf)
                        </label>
                        <input
                          type="file"
                          name="upload_pdf"
                          accept=".pdf"
                          className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-slate-700 hover:file:bg-slate-200"
                        />
                        <p className="mt-1 text-[11px] text-slate-400">
                          Aceita <code>-RXX</code>, <code>=X</code> ou <code>-X</code> — salvo sempre como{' '}
                          <code className="font-mono">{doc.nome_arquivo_padrao}.pdf</code>
                        </p>
                      </div>

                      {doc.eh_desenho_tecnico ? (
                        <>
                          <div>
                            <label className="mb-1 block text-xs font-semibold text-blue-700">
                              Caminho do <strong>Modelo 3D</strong> (SolidWorks — <code>.SLDPRT</code> /{' '}
                              <code>.SLDASM</code>)
                            </label>
                            <div className="flex gap-1.5">
                              <button
                                type="button"
                                disabled={carregandoExplorer === 'modelo_3d'}
                                onClick={() => abrirExplorerCad('modelo_3d')}
                                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                              >
                                <FolderOpen className="h-3.5 w-3.5" />
                                {carregandoExplorer === 'modelo_3d' ? 'Carregando...' : 'Escolher no Explorer...'}
                              </button>
                              <input
                                type="text"
                                name="caminho_modelo_3d"
                                value={caminhoModelo3d}
                                onChange={(e) => setCaminhoModelo3d(e.target.value)}
                                placeholder="Ex.: K:\Engenharia\...\DT.2788.002.001.SLDPRT"
                                className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs focus:border-blue-600 focus:outline-none"
                              />
                              <button
                                type="button"
                                title="Limpar caminho"
                                onClick={() => setCaminhoModelo3d('')}
                                className="rounded-xl border border-slate-200 px-2.5 text-slate-500 hover:bg-slate-100"
                              >
                                <X className="h-4 w-4" />
                              </button>
                            </div>
                          </div>

                          <div>
                            <label className="mb-1 block text-xs font-semibold text-blue-700">
                              Caminho do <strong>Detalhamento 2D</strong> (SolidWorks — <code>.SLDDRW</code>)
                            </label>
                            <div className="flex gap-1.5">
                              <button
                                type="button"
                                disabled={carregandoExplorer === 'detalhamento_2d'}
                                onClick={() => abrirExplorerCad('detalhamento_2d')}
                                className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                              >
                                <FolderOpen className="h-3.5 w-3.5" />
                                {carregandoExplorer === 'detalhamento_2d'
                                  ? 'Carregando...'
                                  : 'Escolher no Explorer...'}
                              </button>
                              <input
                                type="text"
                                name="caminho_detalhamento_2d"
                                value={caminhoDetalhamento2d}
                                onChange={(e) => setCaminhoDetalhamento2d(e.target.value)}
                                placeholder="Ex.: K:\Engenharia\...\DT.2788.002.001.SLDDRW"
                                className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs focus:border-blue-600 focus:outline-none"
                              />
                              <button
                                type="button"
                                title="Limpar caminho"
                                onClick={() => setCaminhoDetalhamento2d('')}
                                className="rounded-xl border border-slate-200 px-2.5 text-slate-500 hover:bg-slate-100"
                              >
                                <X className="h-4 w-4" />
                              </button>
                            </div>
                          </div>
                        </>
                      ) : (
                        <div>
                          <label className="mb-1 block text-xs font-semibold text-blue-700">
                            Arquivo <strong>Editável</strong> ({doc.tipo_documento_display})
                          </label>
                          <input
                            type="file"
                            name="upload_editavel"
                            accept={opcoes_form.extensoes_editaveis.join(',')}
                            className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-slate-700 hover:file:bg-slate-200"
                          />
                          <p className="mt-1 text-[11px] text-slate-400">
                            Padrão: <code className="font-mono">{doc.codigo_completo}.ext</code>
                          </p>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Novos Adendos */}
                  <div>
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                        Adicionar Arquivos Adicionais (Adendos)
                      </h3>
                      <button
                        type="button"
                        onClick={adicionarLinhaAdendo}
                        className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        Adicionar Adendo
                      </button>
                    </div>
                    <p className="mb-2.5 text-xs text-slate-500">
                      Anexe quantos adendos precisar (DXF de corte, cotação, modelo STEP, etc.). É{' '}
                      <strong>obrigatório</strong> indicar a finalidade — a subpasta será criada automaticamente em{' '}
                      <code className="font-mono text-slate-700">{doc.nome_pasta_tipo_documento}\</code>.
                    </p>

                    <div className="space-y-2">
                      {novosAdendos.map((ad) => {
                        const pastaDest = ad.finalidade
                          ? opcoes_form.pasta_por_finalidade[ad.finalidade] || ad.finalidade
                          : ''
                        return (
                          <div
                            key={ad.idx}
                            className="rounded-xl border border-slate-200 bg-slate-50 p-3"
                          >
                            <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-12">
                              <div className="sm:col-span-4">
                                <label className="mb-1 block text-xs font-semibold text-slate-600">
                                  Finalidade *
                                </label>
                                <select
                                  name={`adicional_finalidade_${ad.idx}`}
                                  value={ad.finalidade}
                                  onChange={(e) =>
                                    setNovosAdendos((prev) =>
                                      prev.map((r) =>
                                        r.idx === ad.idx ? { ...r, finalidade: e.target.value } : r
                                      )
                                    )
                                  }
                                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                                >
                                  <option value="">Selecione a finalidade *</option>
                                  {opcoes_form.finalidades.map((f) => (
                                    <option key={f.value} value={f.value}>
                                      {f.label}
                                    </option>
                                  ))}
                                </select>
                              </div>
                              <div className="sm:col-span-5">
                                <label className="mb-1 block text-xs font-semibold text-slate-600">Arquivo</label>
                                <input
                                  type="file"
                                  name={`adicional_arquivo_${ad.idx}`}
                                  onChange={(e) =>
                                    setNovosAdendos((prev) =>
                                      prev.map((r) =>
                                        r.idx === ad.idx
                                          ? { ...r, temArquivo: Boolean(e.target.files?.length) }
                                          : r
                                      )
                                    )
                                  }
                                  className="block w-full rounded-lg border border-slate-300 bg-white text-xs text-slate-600 file:mr-2 file:border-0 file:bg-slate-100 file:px-2.5 file:py-1.5 file:text-xs file:font-semibold"
                                />
                              </div>
                              <div className="sm:col-span-2">
                                <label className="mb-1 block text-xs font-semibold text-slate-600">
                                  Observação
                                </label>
                                <input
                                  type="text"
                                  name={`adicional_descricao_${ad.idx}`}
                                  value={ad.descricao}
                                  placeholder="Opcional"
                                  onChange={(e) =>
                                    setNovosAdendos((prev) =>
                                      prev.map((r) =>
                                        r.idx === ad.idx ? { ...r, descricao: e.target.value } : r
                                      )
                                    )
                                  }
                                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                                />
                              </div>
                              <div className="flex justify-end sm:col-span-1">
                                <button
                                  type="button"
                                  onClick={() =>
                                    setNovosAdendos((prev) => prev.filter((r) => r.idx !== ad.idx))
                                  }
                                  className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                                  title="Remover linha"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </div>
                            </div>
                            <div className="mt-1.5 text-[11px] text-slate-400">
                              Destino:{' '}
                              <code className="font-mono text-slate-600">
                                {doc.nome_pasta_tipo_documento}\{pastaDest || '<selecione a finalidade>'}\
                              </code>
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>

                  {/* Ações de rodapé */}
                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
                    <a
                      href={urls.voltar_os}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-bold text-slate-700 hover:bg-slate-50"
                    >
                      <ArrowLeft className="h-4 w-4" />
                      Voltar
                    </a>
                    <button
                      type="submit"
                      className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-blue-700"
                    >
                      <Save className="h-4 w-4" />
                      Salvar Alterações
                    </button>
                  </div>
                </form>
              </div>
            </div>
          </section>

          {/* Coluna Direita: Histórico Recente */}
          <aside className="xl:col-span-3">
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm xl:sticky xl:top-4">
              <button
                type="button"
                onClick={() => setHistoricoAberto((v) => !v)}
                className="flex w-full items-center justify-between bg-slate-900 px-4 py-3 text-left text-white transition hover:bg-slate-800"
              >
                <span className="flex items-center gap-2 text-sm font-bold">
                  <History className="h-4 w-4 text-slate-300" />
                  Histórico Recente
                </span>
                {historicoAberto ? (
                  <ChevronDown className="h-4 w-4" />
                ) : (
                  <ChevronRight className="h-4 w-4" />
                )}
              </button>
              {historicoAberto && (
                <div className="max-h-[550px] space-y-3 overflow-y-auto p-4">
                  {historico.length > 0 ? (
                    historico.map((log) => (
                      <div key={log.id} className="relative border-l-2 border-blue-500 pl-3">
                        <span className="absolute -left-[5px] top-1 h-2 w-2 rounded-full bg-blue-600 ring-2 ring-white" />
                        <div className="mb-1 flex items-center justify-between gap-2">
                          <span className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                            {log.usuario}
                          </span>
                          <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-slate-400">
                            <Clock className="h-3 w-3" />
                            {log.criado_em}
                          </span>
                        </div>
                        <p className="text-xs leading-snug text-slate-700">{log.acao}</p>
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 py-4 text-center text-xs text-slate-400">
                      Nenhuma ação registrada.
                    </div>
                  )}
                </div>
              )}
            </div>
          </aside>
        </div>
      </main>

      {/* Modais React */}
      <ExplorerCadModal
        aberto={explorerState.aberto}
        tipo={explorerState.tipo}
        pastaInicial={explorerState.pastaInicial}
        urlExplorar={urls.explorar_pasta_cad}
        onSelecionar={(caminho) => {
          if (explorerState.tipo === 'modelo_3d') setCaminhoModelo3d(caminho)
          else setCaminhoDetalhamento2d(caminho)
          setExplorerState((prev) => ({ ...prev, aberto: false }))
          setToast("Caminho coletado! Clique em 'Salvar Alterações' para gravar.")
        }}
        onFechar={() => setExplorerState((prev) => ({ ...prev, aberto: false }))}
      />

      {doc.eh_desenho_tecnico && (
        <ListaMaterialModal
          aberto={lmModalAberto}
          executarAoAbrir={lmExecutarAoAbrir}
          codigoDocumento={doc.codigo_completo}
          lmSalva={{
            formato: lm_salva.formato,
            tipo_desenho: lm_salva.tipo_desenho,
            itens: lm_salva.itens,
          }}
          ligasChoices={opcoes_form.ligas_metalicas}
          tiposFixadorChoices={opcoes_form.tipos_fixador}
          subtiposTransmissaoChoices={opcoes_form.subtipos_transmissao}
          urls={{
            extrair_lm_pdf: urls.extrair_lm_pdf,
            salvar_lm_pdf: urls.salvar_lm_pdf,
            buscar_materiais_catalogo: urls.buscar_materiais_catalogo,
            criar_material_rapido: urls.criar_material_rapido,
          }}
          csrfToken={csrfToken}
          onToast={(msg) => setToast(msg)}
          onFechar={() => setLmModalAberto(false)}
        />
      )}

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-[80]">
          <div className="rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-lg">
            {toast}
          </div>
        </div>
      )}
    </div>
  )
}
