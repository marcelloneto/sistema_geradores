import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  Archive,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  CheckSquare,
  ChevronDown,
  ChevronRight,
  Download,
  Eye,
  FileCode2,
  FileSpreadsheet,
  FileText,
  Folder,
  FolderOpen,
  Layers,
  Loader2,
  Paperclip,
  Pencil,
  Plus,
  Search,
  Settings,
  SlidersHorizontal,
  Trash2,
  UploadCloud,
  UserCheck,
  X,
} from 'lucide-react'
import type {
  ConjuntoNode,
  DocumentoItemNode,
  OrganizadorDetalheInitialData,
} from './types'

type AlertaFiltro = '' | 'green' | 'yellow' | 'red'

interface Props {
  initialData: OrganizadorDetalheInitialData
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

function toggleSetValue<T>(prev: Set<T>, val: T): Set<T> {
  const next = new Set(prev)
  if (next.has(val)) next.delete(val)
  else next.add(val)
  return next
}

function getPrazoStyles(alerta: DocumentoItemNode['alerta_prazo']) {
  if (alerta === 'green') {
    return {
      border: 'border-l-emerald-500',
      badge: 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200',
    }
  }
  if (alerta === 'yellow') {
    return {
      border: 'border-l-amber-500',
      badge: 'bg-amber-50 text-amber-800 ring-1 ring-amber-200',
    }
  }
  if (alerta === 'red') {
    return {
      border: 'border-l-rose-500',
      badge: 'bg-rose-50 text-rose-700 ring-1 ring-rose-200',
    }
  }
  return {
    border: 'border-l-slate-300',
    badge: 'bg-slate-100 text-slate-600',
  }
}

export function OrganizadorDetalheApp({ initialData }: Props) {
  const { os, opcoes, urls, usuario_atual_nome } = initialData
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  // Estado mutável da árvore (permite refletir atualizações em lote instantaneamente)
  const [conjuntosState, setConjuntosState] = useState<ConjuntoNode[]>(initialData.conjuntos)

  // Filtros
  const storageKeyArvore = `organizador_arvore_os_${os.id}`
  const [busca, setBusca] = useState(initialData.filtros_iniciais.q || '')
  const [dataEntrega, setDataEntrega] = useState(initialData.filtros_iniciais.data_entrega || '')
  const [conjuntosSel, setConjuntosSel] = useState<Set<string>>(
    () => new Set(initialData.filtros_iniciais.conjuntos)
  )
  const [tiposSel, setTiposSel] = useState<Set<string>>(
    () => new Set(initialData.filtros_iniciais.tipos)
  )
  const [respSel, setRespSel] = useState<Set<string>>(
    () => new Set(initialData.filtros_iniciais.responsaveis)
  )
  const [etapasSel, setEtapasSel] = useState<Set<string>>(
    () => new Set(initialData.filtros_iniciais.etapas)
  )
  const [prazoFiltro, setPrazoFiltro] = useState<AlertaFiltro>('')

  // Controle de nós abertos/recolhidos na árvore (persistido na sessão)
  const [nosAbertos, setNosAbertos] = useState<Set<string>>(() => {
    try {
      const salvo = window.sessionStorage.getItem(storageKeyArvore)
      if (salvo) {
        const parsed = JSON.parse(salvo)
        if (Array.isArray(parsed)) return new Set(parsed.map(String))
      }
    } catch {
      // ignora erro de storage
    }
    const iniciais = new Set<string>()
    initialData.conjuntos.forEach((c) => iniciais.add(`c-${c.id}`))
    return iniciais
  })

  // Seleção em lote de documentos
  const [docsSelecionados, setDocsSelecionados] = useState<Set<number>>(() => new Set())
  const [modalLoteAberto, setModalLoteAberto] = useState(false)
  const [loteStatus, setLoteStatus] = useState('')
  const [loteResp, setLoteResp] = useState('')
  const [salvandoLote, setSalvandoLote] = useState(false)

  // Modal de Download ZIP em Lote
  const [modalZipAberto, setModalZipAberto] = useState(false)
  const [zipConjuntos, setZipConjuntos] = useState<Set<number>>(() => new Set())
  const [zipSubconjuntos, setZipSubconjuntos] = useState<Set<number>>(() => new Set())
  const [zipExtensoes, setZipExtensoes] = useState<Set<string>>(
    () => new Set(['pdf', 'editavel', 'adicional'])
  )
  const [zipTipos, setZipTipos] = useState<Set<string>>(
    () => new Set(opcoes.tipos_documento.map((t) => t.codigo))
  )
  const [zipResponsaveis, setZipResponsaveis] = useState<Set<string>>(
    () => new Set(opcoes.responsaveis)
  )

  const [toast, setToast] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)
  const searchRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  useEffect(() => {
    try {
      window.sessionStorage.setItem(storageKeyArvore, JSON.stringify(Array.from(nosAbertos)))
    } catch {
      // ignora erro de storage
    }
  }, [nosAbertos, storageKeyArvore])

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchRef.current?.focus()
      }
      if (e.key === 'Escape') {
        setModalLoteAberto(false)
        setModalZipAberto(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  // Opções dinâmicas de filtro com contadores
  const opcoesFiltros = useMemo(() => {
    const tipos = new Map<string, number>()
    const responsaveis = new Map<string, number>()
    const etapas = new Map<string, number>()

    conjuntosState.forEach((c) => {
      c.subconjuntos.forEach((s) => {
        s.itens.forEach((i) => {
          i.documentos.forEach((d) => {
            if (d.tipo_documento) {
              tipos.set(d.tipo_documento, (tipos.get(d.tipo_documento) || 0) + 1)
            }
            if (d.responsavel) {
              responsaveis.set(d.responsavel, (responsaveis.get(d.responsavel) || 0) + 1)
            }
            if (d.status) {
              etapas.set(d.status, (etapas.get(d.status) || 0) + 1)
            }
          })
        })
      })
    })

    return {
      tipos: Array.from(tipos.entries()).sort((a, b) => a[0].localeCompare(b[0])),
      responsaveis: Array.from(responsaveis.entries()).sort((a, b) =>
        a[0].localeCompare(b[0], 'pt-BR')
      ),
      etapas: Array.from(etapas.entries()).sort((a, b) => a[0].localeCompare(b[0], 'pt-BR')),
    }
  }, [conjuntosState])

  const temFiltroDoc = Boolean(
    busca.trim() ||
      dataEntrega ||
      tiposSel.size > 0 ||
      respSel.size > 0 ||
      etapasSel.size > 0 ||
      prazoFiltro
  )
  const temAlgumFiltro = temFiltroDoc || conjuntosSel.size > 0

  // Árvore filtrada instantaneamente no cliente
  const arvoreFiltrada: ConjuntoNode[] = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    return conjuntosState
      .filter((c) => conjuntosSel.size === 0 || conjuntosSel.has(c.acronimo_vv))
      .map((c) => {
        const subconjuntosFiltrados = c.subconjuntos
          .map((s) => {
            const itensFiltrados = s.itens
              .map((it) => {
                const docsFiltrados = it.documentos.filter((d) => {
                  if (tiposSel.size > 0 && !tiposSel.has(d.tipo_documento)) return false
                  if (respSel.size > 0 && !respSel.has(d.responsavel)) return false
                  if (etapasSel.size > 0 && !etapasSel.has(d.status)) return false
                  if (prazoFiltro && d.alerta_prazo !== prazoFiltro) return false
                  if (dataEntrega) {
                    if (!d.data_emissao_final_iso || d.data_emissao_final_iso > dataEntrega) {
                      return false
                    }
                  }
                  if (!termo) return true
                  return [
                    d.codigo_completo,
                    d.nome_completo_formatado,
                    d.tipo_documento,
                    d.revisao,
                    d.status,
                    d.responsavel,
                    it.titulo_3,
                    s.titulo_2,
                    c.titulo_1,
                  ]
                    .join(' ')
                    .toLowerCase()
                    .includes(termo)
                })
                return { ...it, documentos: docsFiltrados }
              })
              .filter((it) => !temFiltroDoc || it.documentos.length > 0)

            return { ...s, itens: itensFiltrados }
          })
          .filter((s) => !temFiltroDoc || s.itens.length > 0)

        return { ...c, subconjuntos: subconjuntosFiltrados }
      })
      .filter((c) => !temFiltroDoc || c.subconjuntos.length > 0)
  }, [
    conjuntosState,
    conjuntosSel,
    tiposSel,
    respSel,
    etapasSel,
    prazoFiltro,
    dataEntrega,
    busca,
    temFiltroDoc,
  ])

  const idsVisiveis = useMemo(() => {
    const ids: number[] = []
    arvoreFiltrada.forEach((c) =>
      c.subconjuntos.forEach((s) =>
        s.itens.forEach((i) => i.documentos.forEach((d) => ids.push(d.id)))
      )
    )
    return ids
  }, [arvoreFiltrada])

  const kpis = useMemo(() => {
    let totalDocs = 0
    let comPdf = 0
    let comEditavel = 0
    let criticos = 0
    arvoreFiltrada.forEach((c) => {
      c.subconjuntos.forEach((s) => {
        s.itens.forEach((i) => {
          i.documentos.forEach((d) => {
            totalDocs += 1
            if (d.tem_pdf) comPdf += 1
            if (d.tem_editavel) comEditavel += 1
            if (d.alerta_prazo === 'red') criticos += 1
          })
        })
      })
    })
    return { totalDocs, comPdf, comEditavel, criticos }
  }, [arvoreFiltrada])

  function toggleNo(chave: string) {
    setNosAbertos((prev) => toggleSetValue(prev, chave))
  }

  function expandirTodos(abrir: boolean) {
    if (!abrir) {
      setNosAbertos(new Set())
      return
    }
    const todos = new Set<string>()
    conjuntosState.forEach((c) => {
      todos.add(`c-${c.id}`)
      c.subconjuntos.forEach((s) => {
        todos.add(`s-${s.id}`)
        s.itens.forEach((i) => todos.add(`i-${i.id}`))
      })
    })
    setNosAbertos(todos)
  }

  function limparFiltros() {
    setBusca('')
    setDataEntrega('')
    setConjuntosSel(new Set())
    setTiposSel(new Set())
    setRespSel(new Set())
    setEtapasSel(new Set())
    setPrazoFiltro('')
  }

  function filtrarMeusItens() {
    if (!usuario_atual_nome) return
    setRespSel((prev) => toggleSetValue(prev, usuario_atual_nome))
  }

  function toggleSelecionarTodosVisiveis() {
    const todosMarcados =
      idsVisiveis.length > 0 && idsVisiveis.every((id) => docsSelecionados.has(id))
    if (todosMarcados) {
      setDocsSelecionados((prev) => {
        const next = new Set(prev)
        idsVisiveis.forEach((id) => next.delete(id))
        return next
      })
    } else {
      setDocsSelecionados((prev) => {
        const next = new Set(prev)
        idsVisiveis.forEach((id) => next.add(id))
        return next
      })
    }
  }

  async function confirmarAtualizacaoLote(e: React.FormEvent) {
    e.preventDefault()
    if (docsSelecionados.size === 0) return
    if (!loteStatus && !loteResp) {
      setToast({ tipo: 'erro', texto: 'Selecione um Novo Status e/ou Novo Responsável.' })
      return
    }

    setSalvandoLote(true)
    try {
      const ids = Array.from(docsSelecionados)
      const resp = await fetch(urls.atualizar_lote, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          documentos_ids: ids,
          status: loteStatus,
          responsavel: loteResp,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        throw new Error(data.error || 'Erro ao atualizar documentos em lote.')
      }

      const idSet = new Set(ids)
      setConjuntosState((prev) =>
        prev.map((c) => ({
          ...c,
          subconjuntos: c.subconjuntos.map((s) => ({
            ...s,
            itens: s.itens.map((it) => ({
              ...it,
              documentos: it.documentos.map((d) =>
                idSet.has(d.id)
                  ? {
                      ...d,
                      status: loteStatus || d.status,
                      responsavel: loteResp || d.responsavel,
                    }
                  : d
              ),
            })),
          })),
        }))
      )

      setModalLoteAberto(false)
      setLoteStatus('')
      setLoteResp('')
      setDocsSelecionados(new Set())
      setToast({
        tipo: 'ok',
        texto: `${data.atualizados ?? ids.length} documento(s) atualizado(s) com sucesso.`,
      })
    } catch (err) {
      setToast({
        tipo: 'erro',
        texto: err instanceof Error ? err.message : 'Erro ao atualizar documentos.',
      })
    } finally {
      setSalvandoLote(false)
    }
  }

  function toggleZipConjunto(conj: ConjuntoNode) {
    const marcando = !zipConjuntos.has(conj.id)
    setZipConjuntos((prev) => toggleSetValue(prev, conj.id))
    setZipSubconjuntos((prev) => {
      const next = new Set(prev)
      conj.subconjuntos.forEach((s) => {
        if (marcando) next.add(s.id)
        else next.delete(s.id)
      })
      return next
    })
  }

  const noEstaAberto = (chave: string) => temFiltroDoc || nosAbertos.has(chave)

  function renderItemCard(item: ConjuntoNode['subconjuntos'][number]['itens'][number], isModelo2: boolean) {
    const itemOpen = noEstaAberto(`i-${item.id}`)
    return (
      <div key={item.id} className="rounded-xl border border-slate-200/80">
        <div
          onClick={() => toggleNo(`i-${item.id}`)}
          className="flex cursor-pointer flex-wrap items-center justify-between gap-2 bg-slate-50/70 px-3 py-2 hover:bg-slate-100/70"
        >
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
            {itemOpen ? (
              <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
            )}
            <span
              className={`rounded px-1.5 py-0.5 font-mono text-[11px] ${
                isModelo2 ? 'bg-indigo-100 text-indigo-800' : 'bg-slate-200 text-slate-700'
              }`}
            >
              {item.acronimo_tt}
            </span>
            <span className="uppercase">{item.titulo_3 || (item.acronimo_tt === '001' || item.acronimo_tt === '01' ? 'GERAL' : 'Item')}</span>
            <span className="text-[11px] text-slate-400">
              ({item.documentos.length} doc{item.documentos.length === 1 ? '' : 's'})
            </span>
          </div>
          <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
            <a
              href={item.novo_documento_url}
              className="rounded-lg bg-emerald-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-emerald-500"
            >
              + Documento
            </a>
            <a
              href={item.editar_url}
              className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800"
            >
              Editar
            </a>
            <a
              href={item.excluir_url}
              className="rounded-lg border border-rose-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
            >
              Excluir
            </a>
          </div>
        </div>

        {itemOpen && (
          <div className="space-y-2 border-t border-slate-100 p-2.5">
            {item.documentos.length === 0 ? (
              <p className="px-1 text-xs text-slate-400">Nenhum documento cadastrado neste item.</p>
            ) : (
              item.documentos.map((doc) => {
                const prazoSt = getPrazoStyles(doc.alerta_prazo)
                const marcado = docsSelecionados.has(doc.id)
                return (
                  <div
                    key={doc.id}
                    className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border border-l-4 p-3 shadow-2xs transition ${
                      marcado ? 'border-amber-300 bg-amber-50/40' : 'border-slate-200 bg-white'
                    } ${prazoSt.border}`}
                  >
                    <div className="flex min-w-0 flex-1 items-start gap-2.5">
                      <input
                        type="checkbox"
                        checked={marcado}
                        onChange={() => setDocsSelecionados((prev) => toggleSetValue(prev, doc.id))}
                        aria-label={`Selecionar ${doc.codigo_completo}`}
                        className="mt-1 h-4 w-4 cursor-pointer rounded border-slate-300 text-amber-600 focus:ring-amber-500"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-bold text-slate-900">
                            {doc.codigo_completo}
                          </span>
                          <span className="rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[11px] font-bold text-blue-700">
                            {doc.revisao}
                          </span>
                          <span className="text-xs font-semibold text-slate-700">
                            {doc.nome_completo_formatado}
                          </span>
                        </div>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                          <span>
                            Status: <strong className="text-slate-700">{doc.status}</strong>
                          </span>
                          <span>•</span>
                          <span>
                            Resp:{' '}
                            <strong className="text-slate-700">
                              {doc.responsavel || 'Não definido'}
                            </strong>
                          </span>
                          {doc.data_emissao_final_br && (
                            <span
                              className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${prazoSt.badge}`}
                            >
                              Prazo: {doc.data_emissao_final_br}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      {doc.tem_pdf && (
                        <>
                          <a
                            href={doc.visualizar_pdf_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 rounded-lg bg-cyan-50 px-2 py-1 text-[11px] font-semibold text-cyan-700 ring-1 ring-cyan-200 hover:bg-cyan-600 hover:text-white"
                          >
                            <Eye className="h-3 w-3" /> PDF
                          </a>
                          <a
                            href={doc.baixar_pdf_url}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-200"
                          >
                            <Download className="h-3 w-3" /> PDF
                          </a>
                        </>
                      )}
                      {doc.tem_editavel && (
                        <a
                          href={doc.baixar_editavel_url}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200 hover:bg-emerald-600 hover:text-white"
                        >
                          <Download className="h-3 w-3" /> Editável
                        </a>
                      )}
                      {doc.tem_adicional && (
                        <a
                          href={doc.baixar_adicional_url}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-200"
                        >
                          <Paperclip className="h-3 w-3" /> Adicional
                        </a>
                      )}
                      <a
                        href={doc.gerenciar_url}
                        className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-blue-500"
                      >
                        <Settings className="h-3 w-3" /> Status & Arquivos
                      </a>
                      <a
                        href={doc.editar_url}
                        className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100"
                      >
                        <Pencil className="h-3 w-3" /> Info
                      </a>
                      <a
                        href={doc.excluir_url}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
                      >
                        <Trash2 className="h-3 w-3" />
                      </a>
                    </div>
                  </div>
                )
              })
            )}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white">
        <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-200">
                <span className="h-2 w-2 rounded-full bg-sky-400" />
                Árvore Documental • React
              </div>
              <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
                {os.numero_os} {(os.nome_os || os.descricao) ? `— ${os.nome_os || os.descricao}` : ''}
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                {os.cliente ? `${os.cliente} • ` : ''}
                {os.usina_pasta ? `Pasta Usina: ${os.usina_pasta} • ` : ''}
                Criado por: <strong className="text-white">{os.criado_por || '—'}</strong>
              </p>
              {((os.usinas && os.usinas.length > 0) ||
                (os.maquinas && os.maquinas.length > 0) ||
                (os.tipos_servico && os.tipos_servico.length > 0)) && (
                <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]">
                  {(os.usinas || []).map((u) => (
                    <span
                      key={u}
                      className="rounded-md border border-sky-400/30 bg-sky-500/20 px-2 py-0.5 font-semibold text-sky-100"
                    >
                      Usina: {u}
                    </span>
                  ))}
                  {(os.maquinas || []).map((m) => (
                    <span
                      key={m}
                      className="rounded-md border border-white/20 bg-white/10 px-2 py-0.5 font-mono font-semibold text-slate-100"
                    >
                      Máq: {m}
                    </span>
                  ))}
                  {(os.tipos_servico || []).map((t) => (
                    <span
                      key={t}
                      className="rounded-md border border-emerald-400/30 bg-emerald-500/20 px-2 py-0.5 font-semibold text-emerald-100"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <a
                href={urls.novo_conjunto}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500"
              >
                <Plus className="h-4 w-4" />
                Conjunto (VV)
              </a>
              <a
                href={urls.exportar_excel}
                className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-300/30 bg-emerald-500/20 px-3 py-2 text-xs font-semibold text-emerald-100 hover:bg-emerald-500/30"
              >
                <FileSpreadsheet className="h-3.5 w-3.5" />
                Excel
              </a>
              {urls.importar_excel && (
                <a
                  href={urls.importar_excel}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-teal-300/30 bg-teal-500/25 px-3 py-2 text-xs font-semibold text-teal-100 hover:bg-teal-500/35"
                >
                  <FileSpreadsheet className="h-3.5 w-3.5" />
                  Importar Excel
                </a>
              )}
              <a
                href={urls.exportar_pdf}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300/30 bg-rose-500/20 px-3 py-2 text-xs font-semibold text-rose-100 hover:bg-rose-500/30"
              >
                <FileText className="h-3.5 w-3.5" />
                Relatório PDF
              </a>
              <button
                type="button"
                onClick={() => setModalZipAberto(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-sky-300/30 bg-sky-500/20 px-3 py-2 text-xs font-semibold text-sky-100 hover:bg-sky-500/30"
              >
                <Archive className="h-3.5 w-3.5" />
                Baixar ZIP
              </button>
              <a
                href={urls.upload_lote}
                className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500"
              >
                <UploadCloud className="h-3.5 w-3.5" />
                Upload em Lote
              </a>
              <a
                href={urls.editar_os}
                className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300/30 bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/30"
              >
                <Pencil className="h-3.5 w-3.5" />
                Editar OS
              </a>
              <a
                href={urls.lista_os}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-xs font-semibold text-white hover:bg-white/15"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Lista de OS
              </a>
            </div>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Documentos Exibidos</span>
              <FileText className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.totalDocs}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Com PDF Anexado</span>
              <Eye className="h-4 w-4 text-cyan-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.comPdf}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Com Editável (CAD/Office)</span>
              <FileCode2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.comEditavel}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>Prazo Crítico</span>
              <AlertTriangle className="h-4 w-4 text-rose-500" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.criticos}</div>
          </div>
        </section>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Sidebar de Filtros Cruzados Instantâneos */}
          <aside className="lg:col-span-3">
            <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm lg:sticky lg:top-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">Filtros Instantâneos</h2>
                {temAlgumFiltro && (
                  <button
                    type="button"
                    onClick={limparFiltros}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-200"
                  >
                    <X className="h-3 w-3" />
                    Limpar
                  </button>
                )}
              </div>

              {/* Busca */}
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  ref={searchRef}
                  type="text"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="Código, título, R00... (/)"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-xs text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                />
                {busca && (
                  <button
                    type="button"
                    onClick={() => setBusca('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>

              {/* Entrega Final (Até) */}
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label className="flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    <Calendar className="h-3 w-3" />
                    Entrega Final (Até)
                  </label>
                  {dataEntrega && (
                    <button
                      type="button"
                      onClick={() => setDataEntrega('')}
                      className="text-[11px] font-semibold text-rose-600 hover:underline"
                    >
                      Limpar
                    </button>
                  )}
                </div>
                <input
                  type="date"
                  value={dataEntrega}
                  onChange={(e) => setDataEntrega(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                />
              </div>

              {/* Filtro de Prazo */}
              <div>
                <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  Alerta de Prazo
                </div>
                <div className="grid grid-cols-2 gap-1.5">
                  {(
                    [
                      { id: '', label: 'Todos' },
                      { id: 'green', label: 'No prazo' },
                      { id: 'yellow', label: 'Atenção' },
                      { id: 'red', label: 'Crítico' },
                    ] as const
                  ).map((p) => (
                    <button
                      key={p.id || 'all'}
                      type="button"
                      onClick={() => setPrazoFiltro(p.id)}
                      className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                        prazoFiltro === p.id
                          ? 'bg-slate-900 text-white'
                          : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Conjuntos */}
              {conjuntosState.length > 0 && (
                <div>
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Conjuntos ({conjuntosState.length})
                  </div>
                  <div className="flex max-h-44 flex-col gap-1 overflow-y-auto pr-1">
                    {conjuntosState.map((c) => {
                      const ativo = conjuntosSel.has(c.acronimo_vv)
                      return (
                        <button
                          key={c.id}
                          type="button"
                          onClick={() => setConjuntosSel((prev) => toggleSetValue(prev, c.acronimo_vv))}
                          className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                            ativo
                              ? 'bg-blue-600 text-white'
                              : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span className="truncate">
                            <strong>{c.acronimo_vv}</strong> — {c.titulo_1 || 'Sem título'}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* Tipo de Documento */}
              {opcoesFiltros.tipos.length > 0 && (
                <div>
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Tipo de Documento
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {opcoesFiltros.tipos.map(([tipo, count]) => {
                      const ativo = tiposSel.has(tipo)
                      return (
                        <button
                          key={tipo}
                          type="button"
                          onClick={() => setTiposSel((prev) => toggleSetValue(prev, tipo))}
                          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold transition ${
                            ativo
                              ? 'bg-blue-600 text-white'
                              : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span>{tipo}</span>
                          <span
                            className={`rounded-full px-1.5 text-[10px] font-bold ${
                              ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                            }`}
                          >
                            {count}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* Responsável */}
              {opcoesFiltros.responsaveis.length > 0 && (
                <div>
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Responsável
                  </div>
                  <div className="flex flex-col gap-1">
                    {opcoesFiltros.responsaveis.map(([resp, count]) => {
                      const ativo = respSel.has(resp)
                      return (
                        <button
                          key={resp}
                          type="button"
                          onClick={() => setRespSel((prev) => toggleSetValue(prev, resp))}
                          className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                            ativo
                              ? 'bg-blue-600 text-white'
                              : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span className="truncate">{resp}</span>
                          <span
                            className={`rounded-full px-1.5 text-[10px] font-bold ${
                              ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                            }`}
                          >
                            {count}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* Etapa / Status */}
              {opcoesFiltros.etapas.length > 0 && (
                <div>
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Etapa / Status
                  </div>
                  <div className="flex flex-col gap-1">
                    {opcoesFiltros.etapas.map(([etapa, count]) => {
                      const ativo = etapasSel.has(etapa)
                      return (
                        <button
                          key={etapa}
                          type="button"
                          onClick={() => setEtapasSel((prev) => toggleSetValue(prev, etapa))}
                          className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                            ativo
                              ? 'bg-blue-600 text-white'
                              : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span className="truncate">{etapa}</span>
                          <span
                            className={`rounded-full px-1.5 text-[10px] font-bold ${
                              ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                            }`}
                          >
                            {count}
                          </span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              )}
            </div>
          </aside>

          {/* Árvore Hierárquica */}
          <section className="space-y-4 lg:col-span-9">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Layers className="h-4 w-4 text-blue-600" />
                Estrutura Hierárquica do Projeto
              </h2>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => expandirTodos(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                >
                  <FolderOpen className="h-3.5 w-3.5" />
                  Expandir Todos
                </button>
                <button
                  type="button"
                  onClick={() => expandirTodos(false)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                >
                  <Folder className="h-3.5 w-3.5" />
                  Recolher Todos
                </button>
                {usuario_atual_nome && (
                  <button
                    type="button"
                    onClick={filtrarMeusItens}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                      respSel.has(usuario_atual_nome)
                        ? 'bg-blue-600 text-white'
                        : 'border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100'
                    }`}
                  >
                    <UserCheck className="h-3.5 w-3.5" />
                    Meus Itens
                  </button>
                )}
                {idsVisiveis.length > 0 && (
                  <button
                    type="button"
                    onClick={toggleSelecionarTodosVisiveis}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    <CheckSquare className="h-3.5 w-3.5" />
                    {idsVisiveis.every((id) => docsSelecionados.has(id))
                      ? 'Desmarcar Visíveis'
                      : 'Selecionar Visíveis'}
                  </button>
                )}
                <button
                  type="button"
                  disabled={docsSelecionados.size === 0}
                  onClick={() => setModalLoteAberto(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-bold text-slate-950 shadow-2xs transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
                >
                  <SlidersHorizontal className="h-3.5 w-3.5" />
                  Atualizar em Lote{docsSelecionados.size > 0 ? ` (${docsSelecionados.size})` : ''}
                </button>
              </div>
            </div>

            {arvoreFiltrada.length === 0 ? (
              <div className="rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center shadow-sm">
                <Folder className="mx-auto h-10 w-10 text-slate-300" />
                <p className="mt-3 text-sm font-semibold text-slate-700">
                  Nenhum registro encontrado para os filtros aplicados.
                </p>
                {temAlgumFiltro && (
                  <button
                    type="button"
                    onClick={limparFiltros}
                    className="mt-3 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    Limpar filtros
                  </button>
                )}
              </div>
            ) : (
              <div className="space-y-3">
                {arvoreFiltrada.map((conj) => {
                  const conjOpen = noEstaAberto(`c-${conj.id}`)
                  const ehModelo2 = conj.modelo_codigo === 'modelo_2'
                  return (
                    <div
                      key={conj.id}
                      className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
                    >
                      {/* Cabeçalho Conjunto / Componente */}
                      <div
                        onClick={() => toggleNo(`c-${conj.id}`)}
                        className="flex cursor-pointer flex-wrap items-center justify-between gap-2 bg-slate-50 px-4 py-3 transition hover:bg-slate-100/80"
                      >
                        <div className="flex flex-wrap items-center gap-2 font-bold text-slate-900">
                          {conjOpen ? (
                            <ChevronDown className="h-4 w-4 text-slate-500" />
                          ) : (
                            <ChevronRight className="h-4 w-4 text-slate-500" />
                          )}
                          <span
                            className={`rounded px-1.5 py-0.5 font-mono text-xs text-white ${
                              ehModelo2 ? 'bg-indigo-700' : 'bg-slate-900'
                            }`}
                          >
                            {conj.acronimo_vv}
                          </span>
                          <span className="text-sm uppercase">
                            {conj.titulo_1 || (conj.acronimo_vv === '001' || conj.acronimo_vv === '01' ? 'GERAL DO PROJETO' : ehModelo2 ? 'Componente sem título' : 'Conjunto sem título')}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
                              ehModelo2
                                ? 'bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200'
                                : 'bg-slate-200/70 text-slate-600'
                            }`}
                          >
                            {ehModelo2 ? 'Modelo 2 • VVV.TTT' : 'Modelo 1 • VV.TT.UU'}
                          </span>
                        </div>

                        <div
                          className="flex flex-wrap items-center gap-1.5"
                          onClick={(e) => e.stopPropagation()}
                        >
                          {ehModelo2 && conj.novo_item_url ? (
                            <a
                              href={conj.novo_item_url}
                              className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-indigo-500"
                            >
                              <Plus className="h-3 w-3" /> Item (TTT)
                            </a>
                          ) : (
                            <a
                              href={conj.novo_subconjunto_url}
                              className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
                            >
                              <Plus className="h-3 w-3" /> Subconjunto
                            </a>
                          )}
                          <a
                            href={conj.editar_url}
                            className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100"
                          >
                            Editar
                          </a>
                          <a
                            href={conj.excluir_url}
                            className="rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
                          >
                            Excluir
                          </a>
                        </div>
                      </div>

                      {/* Conteúdo: Modelo 2 exibe Itens diretamente sob o Componente; Modelo 1 exibe Subconjuntos -> Itens */}
                      {conjOpen && ehModelo2 && (
                        <div className="space-y-2 border-t border-slate-100 p-4">
                          {conj.subconjuntos.flatMap((s) => s.itens).length === 0 ? (
                            <p className="text-xs text-slate-400">
                              Nenhum item (TTT) cadastrado neste componente. Clique em "+ Item (TTT)" acima para adicionar.
                            </p>
                          ) : (
                            conj.subconjuntos
                              .flatMap((s) => s.itens)
                              .map((item) => renderItemCard(item, true))
                          )}
                        </div>
                      )}

                      {/* Subconjuntos (Modelo 1) */}
                      {conjOpen && !ehModelo2 && (
                        <div className="space-y-2.5 border-t border-slate-100 p-4">
                          {conj.subconjuntos.length === 0 ? (
                            <p className="text-xs text-slate-400">
                              Nenhum subconjunto cadastrado neste conjunto.
                            </p>
                          ) : (
                            conj.subconjuntos.map((sub) => {
                              const subOpen = noEstaAberto(`s-${sub.id}`)
                              return (
                                <div
                                  key={sub.id}
                                  className="rounded-xl border border-slate-200 bg-slate-50/50"
                                >
                                  <div
                                    onClick={() => toggleNo(`s-${sub.id}`)}
                                    className="flex cursor-pointer flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 hover:bg-slate-100/70"
                                  >
                                    <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
                                      {subOpen ? (
                                        <ChevronDown className="h-4 w-4 text-slate-400" />
                                      ) : (
                                        <ChevronRight className="h-4 w-4 text-slate-400" />
                                      )}
                                      <span className="rounded bg-blue-100 px-1.5 py-0.5 font-mono text-[11px] text-blue-800">
                                        {sub.acronimo_uu}
                                      </span>
                                      <span className="uppercase">
                                        {sub.titulo_2 || 'Subconjunto'}
                                      </span>
                                    </div>
                                    <div
                                      className="flex items-center gap-1"
                                      onClick={(e) => e.stopPropagation()}
                                    >
                                      <a
                                        href={sub.novo_item_url}
                                        className="rounded-lg bg-emerald-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-emerald-500"
                                      >
                                        + Item
                                      </a>
                                      <a
                                        href={sub.editar_url}
                                        className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800"
                                      >
                                        Editar
                                      </a>
                                      <a
                                        href={sub.excluir_url}
                                        className="rounded-lg border border-rose-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
                                      >
                                        Excluir
                                      </a>
                                    </div>
                                  </div>

                                  {subOpen && (
                                    <div className="space-y-2 border-t border-slate-200/70 bg-white p-3">
                                      {sub.itens.length === 0 ? (
                                        <p className="text-xs text-slate-400">
                                          Nenhum item cadastrado neste subconjunto.
                                        </p>
                                      ) : (
                                        sub.itens.map((item) => renderItemCard(item, false))
                                      )}
                                    </div>
                                  )}
                                </div>
                              )
                            })
                          )}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </section>
        </div>
      </main>

      {/* Modal: Atualizar Documentos em Lote */}
      {modalLoteAberto && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-[1px]"
          onClick={() => setModalLoteAberto(false)}
        >
          <div
            className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-3.5">
              <h3 className="text-sm font-bold text-slate-900">
                Atualizar Documentos em Lote ({docsSelecionados.size})
              </h3>
              <button
                type="button"
                onClick={() => setModalLoteAberto(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={confirmarAtualizacaoLote} className="space-y-4 p-5">
              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">Novo Status</label>
                <select
                  value={loteStatus}
                  onChange={(e) => setLoteStatus(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                >
                  <option value="">-- Manter / Não alterar --</option>
                  {opcoes.status.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-xs font-bold text-slate-700">
                  Novo Responsável
                </label>
                <select
                  value={loteResp}
                  onChange={(e) => setLoteResp(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
                >
                  <option value="">-- Manter / Não alterar --</option>
                  {opcoes.responsaveis.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => setModalLoteAberto(false)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={salvandoLote}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-bold text-white hover:bg-blue-500 disabled:opacity-60"
                >
                  {salvandoLote && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                  Confirmar Atualização
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal: Download Avançado (.ZIP) */}
      {modalZipAberto && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-[1px]"
          onClick={() => setModalZipAberto(false)}
        >
          <div
            className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
              <h3 className="flex items-center gap-2 text-sm font-bold">
                <Archive className="h-4 w-4 text-sky-400" />
                Download Avançado de Documentos (.ZIP) — OS {os.numero_os}
              </h3>
              <button
                type="button"
                onClick={() => setModalZipAberto(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-white/10 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form
              method="POST"
              action={urls.baixar_lote_zip}
              className="flex min-h-0 flex-1 flex-col"
            >
              <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />

              <div className="grid min-h-0 flex-1 grid-cols-1 divide-y divide-slate-200 overflow-y-auto md:grid-cols-12 md:divide-x md:divide-y-0">
                {/* Coluna Esquerda: Conjuntos e Subconjuntos */}
                <div className="space-y-3 p-5 md:col-span-7">
                  <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-blue-700">
                      1. Estrutura (Conjuntos / Subconjuntos)
                    </h4>
                    <button
                      type="button"
                      onClick={() => {
                        if (zipConjuntos.size === conjuntosState.length) {
                          setZipConjuntos(new Set())
                          setZipSubconjuntos(new Set())
                        } else {
                          setZipConjuntos(new Set(conjuntosState.map((c) => c.id)))
                          const todosSubs = new Set<number>()
                          conjuntosState.forEach((c) =>
                            c.subconjuntos.forEach((s) => todosSubs.add(s.id))
                          )
                          setZipSubconjuntos(todosSubs)
                        }
                      }}
                      className="text-[11px] font-semibold text-blue-600 hover:underline"
                    >
                      Alternar Todos
                    </button>
                  </div>

                  {conjuntosState.length === 0 ? (
                    <p className="text-xs text-slate-400">Nenhum conjunto na OS.</p>
                  ) : (
                    <div className="space-y-2.5">
                      {conjuntosState.map((conj) => (
                        <div
                          key={conj.id}
                          className="rounded-xl border border-slate-200 bg-slate-50/70 p-3"
                        >
                          <label className="flex cursor-pointer items-center gap-2 text-xs font-bold text-slate-900">
                            <input
                              type="checkbox"
                              name="conjuntos"
                              value={conj.id}
                              checked={zipConjuntos.has(conj.id)}
                              onChange={() => toggleZipConjunto(conj)}
                              className="h-4 w-4 rounded border-slate-300 text-blue-600"
                            />
                            <span>
                              {conj.acronimo_vv} — {conj.titulo_1 || 'Sem título'}
                            </span>
                          </label>
                          {conj.modelo_codigo !== 'modelo_2' && conj.subconjuntos.length > 0 && (
                            <div className="mt-2 space-y-1 border-t border-slate-200/70 pl-6 pt-2">
                              {conj.subconjuntos.map((sub) => (
                                <label
                                  key={sub.id}
                                  className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                                >
                                  <input
                                    type="checkbox"
                                    name="subconjuntos"
                                    value={sub.id}
                                    checked={zipSubconjuntos.has(sub.id)}
                                    onChange={() =>
                                      setZipSubconjuntos((prev) => toggleSetValue(prev, sub.id))
                                    }
                                    className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600"
                                  />
                                  <span>
                                    {sub.acronimo_uu} — {sub.titulo_2 || 'Sem título'}
                                  </span>
                                </label>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Coluna Direita: Extensões, Tipos e Responsáveis */}
                <div className="space-y-4 bg-slate-50/50 p-5 md:col-span-5">
                  <div>
                    <h4 className="mb-2 border-b border-slate-200 pb-1 text-xs font-bold uppercase tracking-wider text-emerald-700">
                      2. Arquivos para Baixar
                    </h4>
                    <div className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-3">
                      {[
                        { id: 'pdf', label: 'PDF' },
                        { id: 'editavel', label: 'Editáveis' },
                        { id: 'adicional', label: 'Adicionais' },
                      ].map((ext) => (
                        <label
                          key={ext.id}
                          className="flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-800"
                        >
                          <input
                            type="checkbox"
                            name="extensoes"
                            value={ext.id}
                            checked={zipExtensoes.has(ext.id)}
                            onChange={() =>
                              setZipExtensoes((prev) => toggleSetValue(prev, ext.id))
                            }
                            className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                          />
                          {ext.label}
                        </label>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="mb-2 flex items-center justify-between border-b border-slate-200 pb-1">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-sky-700">
                        3. Tipo de Documento
                      </h4>
                      <button
                        type="button"
                        onClick={() =>
                          setZipTipos((prev) =>
                            prev.size === opcoes.tipos_documento.length
                              ? new Set()
                              : new Set(opcoes.tipos_documento.map((t) => t.codigo))
                          )
                        }
                        className="text-[11px] font-semibold text-sky-600 hover:underline"
                      >
                        Alternar Todos
                      </button>
                    </div>
                    <div className="max-h-40 space-y-1 overflow-y-auto rounded-xl border border-slate-200 bg-white p-3">
                      {opcoes.tipos_documento.map((t) => (
                        <label
                          key={t.codigo}
                          className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                        >
                          <input
                            type="checkbox"
                            name="tipos_docs"
                            value={t.codigo}
                            checked={zipTipos.has(t.codigo)}
                            onChange={() => setZipTipos((prev) => toggleSetValue(prev, t.codigo))}
                            className="h-3.5 w-3.5 rounded border-slate-300 text-sky-600"
                          />
                          <span>
                            <strong>{t.codigo}</strong> — {t.nome}
                          </span>
                        </label>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="mb-2 flex items-center justify-between border-b border-slate-200 pb-1">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-amber-700">
                        4. Responsável
                      </h4>
                      <button
                        type="button"
                        onClick={() =>
                          setZipResponsaveis((prev) =>
                            prev.size === opcoes.responsaveis.length
                              ? new Set()
                              : new Set(opcoes.responsaveis)
                          )
                        }
                        className="text-[11px] font-semibold text-amber-700 hover:underline"
                      >
                        Alternar Todos
                      </button>
                    </div>
                    <div className="max-h-36 space-y-1 overflow-y-auto rounded-xl border border-slate-200 bg-white p-3">
                      {opcoes.responsaveis.map((r) => (
                        <label
                          key={r}
                          className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                        >
                          <input
                            type="checkbox"
                            name="responsaveis"
                            value={r}
                            checked={zipResponsaveis.has(r)}
                            onChange={() => setZipResponsaveis((prev) => toggleSetValue(prev, r))}
                            className="h-3.5 w-3.5 rounded border-slate-300 text-amber-600"
                          />
                          <span>{r}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-5 py-3">
                <span className="text-xs text-slate-500">
                  {zipConjuntos.size} conjunto(s) • {zipSubconjuntos.size} subconjunto(s)
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setModalZipAberto(false)}
                    className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    disabled={zipConjuntos.size === 0 && zipSubconjuntos.size === 0}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Gerar Arquivo .ZIP
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div
            className={`flex items-center gap-2 rounded-xl px-4 py-3 text-xs font-semibold text-white shadow-lg ${
              toast.tipo === 'ok' ? 'bg-slate-900' : 'bg-rose-600'
            }`}
          >
            {toast.tipo === 'ok' ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-white" />
            )}
            <span>{toast.texto}</span>
          </div>
        </div>
      )}
    </div>
  )
}
