import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  Calendar,
  Calculator,
  CheckCircle2,
  Clock,
  Eye,
  FileSpreadsheet,
  Layers,
  Loader2,
  Pencil,
  Plus,
  Search,
  X,
} from 'lucide-react'
import { CountFilterDropdown } from '../../components/CountFilterDropdown'
import type { OrcamentoItem, OrcamentosInitialData } from './types'
import { CalculosRapidosModal } from './calculos-rapidos/CalculosRapidosModal'

type AbaOrcamento = 'ativos' | 'vencidos' | 'todos'
type SortField =
  | 'id'
  | 'cliente_nome'
  | 'tipo_bobina_display'
  | 'tipo_bobinado_display'
  | 'quantidade_barras'
  | 'data_criacao_iso'
  | 'data_validade_iso'

type SortDirection = 'asc' | 'desc'

declare global {
  interface Window {
    closeDrawer?: () => void
    switchDrawerTab?: (btn: HTMLElement) => void
    switchResultSubtab?: (btn: HTMLElement) => void
  }
}

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

interface Props {
  initialData: OrcamentosInitialData
}

export function OrcamentosApp({ initialData }: Props) {
  const [aba, setAba] = useState<AbaOrcamento>(initialData.aba_inicial || 'ativos')
  const [busca, setBusca] = useState('')
  const [clienteFiltro, setClienteFiltro] = useState(initialData.filtros_iniciais.cliente || '')
  const [tipoPlantaFiltro, setTipoPlantaFiltro] = useState('')
  const [dataFiltro, setDataFiltro] = useState(initialData.filtros_iniciais.data || '')
  const [tipoBobinaFiltro, setTipoBobinaFiltro] = useState(
    initialData.filtros_iniciais.tipo_bobina || ''
  )
  const [tipoBobinadoFiltro, setTipoBobinadoFiltro] = useState(
    initialData.filtros_iniciais.tipo_bobinado || ''
  )

  const [sortField, setSortField] = useState<SortField>('id')
  const [sortDir, setSortDir] = useState<SortDirection>('desc')

  // Estado do Slide-over Drawer (carrega partial detalhado do Django com cálculos completos)
  const [calculoCondutorAberto, setCalculoCondutorAberto] = useState(false)
  const [drawerAberto, setDrawerAberto] = useState(false)
  const [drawerCarregando, setDrawerCarregando] = useState(false)
  const [drawerErro, setDrawerErro] = useState<string | null>(null)
  const [drawerHtml, setDrawerHtml] = useState<string>('')

  const drawerContentRef = useRef<HTMLDivElement>(null)
  const searchInputRef = useRef<HTMLInputElement>(null)

  const fecharDrawer = useCallback(() => {
    setDrawerAberto(false)
  }, [])

  // Ponte limpa para os botões de abas/sub-abas e fechar dentro do partial de cálculos do orçamento
  useEffect(() => {
    window.closeDrawer = fecharDrawer

    window.switchDrawerTab = (btn: HTMLElement) => {
      const container = drawerContentRef.current
      if (!container) return
      const target = btn.dataset.tab
      container.querySelectorAll('.drawer-tab').forEach((t) => t.classList.remove('active'))
      container.querySelectorAll('.drawer-tab-panel').forEach((p) => p.classList.remove('active'))
      btn.classList.add('active')
      const targetPanel = container.querySelector(`#tab-${target}`)
      if (targetPanel) targetPanel.classList.add('active')
    }

    window.switchResultSubtab = (btn: HTMLElement) => {
      const container = drawerContentRef.current
      if (!container) return
      const target = btn.dataset.subtab
      container.querySelectorAll('.subtab-btn').forEach((b) => {
        b.classList.remove('btn-primary')
        b.classList.add('btn-outline')
      })
      btn.classList.remove('btn-outline')
      btn.classList.add('btn-primary')

      container.querySelectorAll<HTMLElement>('.result-subpanel').forEach((p) => {
        p.style.display = 'none'
      })
      const targetPanel = container.querySelector<HTMLElement>(`#subtab-${target}`)
      if (targetPanel) targetPanel.style.display = 'block'
    }

    return () => {
      delete window.closeDrawer
      delete window.switchDrawerTab
      delete window.switchResultSubtab
    }
  }, [fecharDrawer])

  // Atalho "/" para busca e "Esc" para fechar drawer
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && drawerAberto) {
        fecharDrawer()
      }
      if (
        e.key === '/' &&
        !drawerAberto &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'SELECT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [drawerAberto, fecharDrawer])

  const orcamentos = initialData.orcamentos

  // Contadores das abas
  const contagensAbas = useMemo(() => {
    let ativos = 0
    let vencidos = 0
    orcamentos.forEach((o) => {
      if (o.esta_vencido) vencidos += 1
      else if (o.status === 'ativo') ativos += 1
    })
    return { ativos, vencidos, todos: orcamentos.length }
  }, [orcamentos])

  // Filtra primeiro pela aba
  const orcamentosDaAba = useMemo(() => {
    if (aba === 'todos') return orcamentos
    if (aba === 'vencidos') return orcamentos.filter((o) => o.esta_vencido)
    return orcamentos.filter((o) => o.status === 'ativo' && !o.esta_vencido)
  }, [orcamentos, aba])

  // Contagens dinâmicas por cliente dentro da aba + demais filtros
  const clientesComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    orcamentosDaAba.forEach((o) => {
      if (tipoPlantaFiltro && o.tipo_planta !== tipoPlantaFiltro) return
      if (dataFiltro && o.data_criacao_iso !== dataFiltro) return
      if (tipoBobinaFiltro && o.tipo_bobina !== tipoBobinaFiltro) return
      if (tipoBobinadoFiltro && o.tipo_bobinado !== tipoBobinadoFiltro) return
      if (termo) {
        const texto = [
          o.codigo,
          o.cliente_nome,
          o.local_instalacao,
          o.tag_equipamento,
          o.tipo_planta_display,
          o.tipo_bobina_display,
          o.tipo_bobinado_display,
          o.observacoes,
        ]
          .join(' ')
          .toLowerCase()
        if (!texto.includes(termo)) return
      }

      total += 1
      const idStr = String(o.cliente_id)
      const atual = mapa.get(idStr)
      if (atual) {
        atual.count += 1
      } else {
        mapa.set(idStr, { label: o.cliente_nome, count: 1 })
      }
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [orcamentosDaAba, busca, tipoPlantaFiltro, dataFiltro, tipoBobinaFiltro, tipoBobinadoFiltro])

  // Filtragem completa + Ordenação
  const orcamentosFiltrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtrados = orcamentosDaAba.filter((o) => {
      if (clienteFiltro && String(o.cliente_id) !== clienteFiltro) return false
      if (tipoPlantaFiltro && o.tipo_planta !== tipoPlantaFiltro) return false
      if (dataFiltro && o.data_criacao_iso !== dataFiltro) return false
      if (tipoBobinaFiltro && o.tipo_bobina !== tipoBobinaFiltro) return false
      if (tipoBobinadoFiltro && o.tipo_bobinado !== tipoBobinadoFiltro) return false
      if (!termo) return true

      const texto = [
        o.codigo,
        o.cliente_nome,
        o.local_instalacao,
        o.tag_equipamento,
        o.tipo_planta_display,
        o.tipo_bobina_display,
        o.tipo_bobinado_display,
        o.observacoes,
      ]
        .join(' ')
        .toLowerCase()
      return texto.includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1
    return [...filtrados].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]

      if (valA === null || valA === '') return valB === null || valB === '' ? 0 : 1
      if (valB === null || valB === '') return -1

      if (typeof valA === 'number' && typeof valB === 'number') {
        return (valA - valB) * fator
      }

      return (
        String(valA).localeCompare(String(valB), 'pt-BR', {
          numeric: true,
          sensitivity: 'base',
        }) * fator
      )
    })
  }, [
    orcamentosDaAba,
    busca,
    clienteFiltro,
    tipoPlantaFiltro,
    dataFiltro,
    tipoBobinaFiltro,
    tipoBobinadoFiltro,
    sortField,
    sortDir,
  ])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    const totalBarras = orcamentosFiltrados.reduce((acc, o) => acc + o.quantidade_barras, 0)
    const vencendoBreve = orcamentosFiltrados.filter(
      (o) => !o.esta_vencido && o.dias_restantes !== null && o.dias_restantes <= 7
    ).length
    const clientesUnicos = new Set(orcamentosFiltrados.map((o) => o.cliente_id)).size
    return {
      total: orcamentosFiltrados.length,
      totalBarras,
      vencendoBreve,
      clientesUnicos,
    }
  }, [orcamentosFiltrados])

  const temFiltroAtivo = Boolean(
    busca.trim() ||
      clienteFiltro ||
      tipoPlantaFiltro ||
      dataFiltro ||
      tipoBobinaFiltro ||
      tipoBobinadoFiltro
  )

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir(field === 'id' ? 'desc' : 'asc')
    }
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-indigo-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-indigo-600" />
    )
  }

  function limparFiltros() {
    setBusca('')
    setClienteFiltro('')
    setTipoPlantaFiltro('')
    setDataFiltro('')
    setTipoBobinaFiltro('')
    setTipoBobinadoFiltro('')
  }

  async function abrirDrawerDetalhe(orc: OrcamentoItem) {
    setDrawerAberto(true)
    setDrawerCarregando(true)
    setDrawerErro(null)
    setDrawerHtml('')

    try {
      const resp = await fetch(orc.detalhe_url, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const html = await resp.text()
      setDrawerHtml(html)
    } catch {
      setDrawerErro('Não foi possível carregar os detalhes e cálculos deste orçamento.')
    } finally {
      setDrawerCarregando(false)
    }
  }

  const nomeClienteSelecionado = useMemo(() => {
    if (!clienteFiltro) return ''
    return (
      initialData.clientes.find((c) => String(c.id) === clienteFiltro)?.nome || clienteFiltro
    )
  }, [clienteFiltro, initialData.clientes])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-indigo-400/10" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-indigo-200">
                <span className="h-2 w-2 rounded-full bg-indigo-400 shadow-[0_0_8px_#818cf8]" />
                Propostas &amp; Engenharia • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <FileSpreadsheet className="h-7 w-7 text-indigo-400" />
                Orçamentos de Bobinagem
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Acompanhe propostas de barras Roebel e bobinas multiespiras, validade e resultados de cálculos.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => setCalculoCondutorAberto(true)}
                className="inline-flex items-center gap-2 rounded-xl border border-cyan-300/30 bg-cyan-500/15 px-4 py-2.5 text-sm font-semibold text-cyan-100 transition hover:bg-cyan-500/25"
              >
                <Calculator className="h-4 w-4" />
                Cálculo Rápido de Condutor
              </button>
              <a
                href={initialData.urls.novo_orcamento}
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-500"
              >
                <Plus className="h-4 w-4" />
                Novo Orçamento
              </a>
              <a
                href={initialData.urls.portal_home}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/15"
              >
                <ArrowLeft className="h-4 w-4" />
                Voltar ao Portal
              </a>
            </div>
          </div>
        </div>
      </header>

      {/* Conteúdo Principal */}
      <main className="relative z-10 mx-auto -mt-10 max-w-7xl px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs Dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Orçamentos Exibidos</span>
              <FileSpreadsheet className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(kpis.total)}
              </span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(orcamentosDaAba.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Total de Barras/Bobinas</span>
              <Layers className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.totalBarras)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Vencendo em ≤ 7 dias</span>
              <Clock className="h-4 w-4 text-amber-500" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.vencendoBreve}</div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Clientes</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.clientesUnicos}</div>
          </div>
        </section>

        {/* Abas Instantâneas (Ativos / Vencidos / Todos) */}
        <div className="mb-4 flex flex-wrap items-center gap-2">
          {(
            [
              { id: 'ativos', label: 'Orçamentos Ativos', count: contagensAbas.ativos },
              { id: 'vencidos', label: 'Orçamentos Vencidos', count: contagensAbas.vencidos },
              { id: 'todos', label: 'Todos', count: contagensAbas.todos },
            ] as const
          ).map((item) => {
            const ativo = aba === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setAba(item.id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  ativo
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                <span>{item.label}</span>
                <span
                  className={`rounded-full px-2 py-0.5 font-mono text-[11px] ${
                    ativo ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  {item.count}
                </span>
              </button>
            )
          })}
        </div>

        {/* Filtros */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
            <div className="md:col-span-3">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Pesquisa
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="ORC-0001, cliente... (/)"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
                {busca && (
                  <button
                    type="button"
                    onClick={() => setBusca('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>

            <div className="md:col-span-2">
              <CountFilterDropdown
                label="Cliente"
                allLabel="Todos os clientes"
                allCount={clientesComContagem.total}
                value={clienteFiltro}
                options={clientesComContagem.options}
                accent="indigo"
                onChange={setClienteFiltro}
              />
            </div>

            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Tipo de Planta
              </label>
              <select
                value={tipoPlantaFiltro}
                onChange={(e) => setTipoPlantaFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              >
                <option value="">Todas</option>
                {(initialData.tipos_planta || []).map((tp) => (
                  <option key={tp.value} value={tp.value}>
                    {tp.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Criado em
              </label>
              <div className="relative">
                <input
                  type="date"
                  value={dataFiltro}
                  onChange={(e) => setDataFiltro(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div className="md:col-span-1">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Bobina
              </label>
              <select
                value={tipoBobinaFiltro}
                onChange={(e) => setTipoBobinaFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              >
                <option value="">Todas</option>
                {initialData.tipos_bobina.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Bobinado
              </label>
              <div className="flex gap-1.5">
                <select
                  value={tipoBobinadoFiltro}
                  onChange={(e) => setTipoBobinadoFiltro(e.target.value)}
                  className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                >
                  <option value="">Todos</option>
                  {initialData.tipos_bobinado.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
                {temFiltroAtivo && (
                  <button
                    type="button"
                    onClick={limparFiltros}
                    className="rounded-xl border border-slate-200 bg-white px-2.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                    title="Limpar filtros"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          </div>

          {temFiltroAtivo && (
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <span className="text-xs font-medium text-slate-500">Filtros ativos:</span>
              {busca.trim() && (
                <button
                  type="button"
                  onClick={() => setBusca('')}
                  className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                >
                  Busca: “{busca.trim()}” <X className="h-3 w-3" />
                </button>
              )}
              {clienteFiltro && (
                <button
                  type="button"
                  onClick={() => setClienteFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                >
                  Cliente: {nomeClienteSelecionado} <X className="h-3 w-3" />
                </button>
              )}
              {dataFiltro && (
                <button
                  type="button"
                  onClick={() => setDataFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  <Calendar className="h-3 w-3" />
                  {dataFiltro} <X className="h-3 w-3" />
                </button>
              )}
              {tipoBobinaFiltro && (
                <button
                  type="button"
                  onClick={() => setTipoBobinaFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-700 hover:bg-sky-100"
                >
                  Bobina: {tipoBobinaFiltro} <X className="h-3 w-3" />
                </button>
              )}
              {tipoBobinadoFiltro && (
                <button
                  type="button"
                  onClick={() => setTipoBobinadoFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                >
                  Bobinado: {tipoBobinadoFiltro} <X className="h-3 w-3" />
                </button>
              )}
            </div>
          )}
        </section>

        {/* Tabela de Orçamentos */}
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {orcamentosFiltrados.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <FileSpreadsheet className="mx-auto h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-base font-semibold text-slate-800">
                Nenhum orçamento encontrado
              </h3>
              <p className="mt-1 text-sm text-slate-500">
                {temFiltroAtivo
                  ? 'Nenhum orçamento corresponde aos filtros aplicados nesta aba.'
                  : 'Não há orçamentos nesta categoria no momento.'}
              </p>
              {temFiltroAtivo && (
                <button
                  type="button"
                  onClick={limparFiltros}
                  className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Limpar filtros
                </button>
              )}
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('id')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Código {renderSortIcon('id')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('cliente_nome')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Cliente {renderSortIcon('cliente_nome')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('tipo_bobina_display')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Bobina {renderSortIcon('tipo_bobina_display')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('tipo_bobinado_display')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Bobinado {renderSortIcon('tipo_bobinado_display')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleSort('quantidade_barras')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Qtd. {renderSortIcon('quantidade_barras')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('data_criacao_iso')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Criado em {renderSortIcon('data_criacao_iso')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('data_validade_iso')}
                          className="inline-flex items-center gap-1.5 hover:text-slate-900"
                        >
                          Validade {renderSortIcon('data_validade_iso')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">Status</th>
                      <th className="px-4 py-3.5 text-right">Ações</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {orcamentosFiltrados.map((orc) => (
                      <tr
                        key={orc.id}
                        onClick={() => abrirDrawerDetalhe(orc)}
                        className="cursor-pointer transition hover:bg-indigo-50/40"
                      >
                        <td className="whitespace-nowrap px-4 py-3.5 font-mono font-bold text-indigo-700">
                          {orc.codigo}
                        </td>
                        <td className="px-4 py-3.5">
                          <div className="font-semibold text-slate-800">{orc.cliente_nome}</div>
                          {(orc.tipo_planta !== 'usina' || orc.local_instalacao || orc.tag_equipamento) && (
                            <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                              <span
                                className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                                  orc.tipo_planta === 'planta_fabril'
                                    ? 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
                                    : orc.tipo_planta === 'outros'
                                      ? 'bg-purple-50 text-purple-700 ring-1 ring-purple-200'
                                      : 'bg-teal-50 text-teal-700 ring-1 ring-teal-200'
                                }`}
                              >
                                {orc.tipo_planta === 'planta_fabril'
                                  ? 'Planta Fabril'
                                  : orc.tipo_planta === 'outros'
                                    ? 'Outra Inst.'
                                    : 'Usina'}
                              </span>
                              {orc.local_instalacao && <span>{orc.local_instalacao}</span>}
                              {orc.tag_equipamento && (
                                <span className="font-mono text-[11px] font-semibold text-slate-600">
                                  • {orc.tag_equipamento}
                                </span>
                              )}
                            </div>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-slate-700">{orc.tipo_bobina_display}</td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {orc.tipo_bobinado_display || '—'}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono font-semibold text-slate-700">
                          {intFmt.format(orc.quantidade_barras)}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs text-slate-600">
                          {orc.data_criacao_br}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs text-slate-600">
                          <div>{orc.data_validade_br}</div>
                          {!orc.esta_vencido &&
                            orc.dias_restantes !== null &&
                            orc.dias_restantes <= 7 && (
                              <span className="text-[11px] font-sans font-semibold text-amber-600">
                                {orc.dias_restantes === 0
                                  ? 'Vence hoje'
                                  : `Faltam ${orc.dias_restantes}d`}
                              </span>
                            )}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5">
                          {orc.esta_vencido ? (
                            <span className="inline-flex rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-bold text-rose-700 ring-1 ring-rose-200">
                              Vencido
                            </span>
                          ) : orc.status === 'aprovado' ? (
                            <span className="inline-flex rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700 ring-1 ring-blue-200">
                              {orc.status_display}
                            </span>
                          ) : (
                            <span className="inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
                              {orc.status_display}
                            </span>
                          )}
                        </td>
                        <td
                          className="whitespace-nowrap px-4 py-3.5 text-right"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => abrirDrawerDetalhe(orc)}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                            >
                              <Eye className="h-3.5 w-3.5" />
                              Detalhes
                            </button>
                            <a
                              href={orc.editar_url}
                              className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-600 hover:text-white"
                            >
                              <Pencil className="h-3.5 w-3.5" />
                              Editar
                            </a>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
                <span>
                  Clique em qualquer orçamento para abrir especificações, materiais e cálculos completos no painel lateral.
                </span>
                <span className="font-medium text-slate-600">
                  {orcamentosFiltrados.length} orçamento{orcamentosFiltrados.length === 1 ? '' : 's'}
                </span>
              </div>
            </>
          )}
        </section>
      </main>

      {/* Slide-over Drawer de Detalhes e Cálculos */}
      {drawerAberto && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-slate-900/55 backdrop-blur-[1px]"
          onClick={fecharDrawer}
        >
          <aside
            className="flex h-full w-full sm:w-[94vw] max-w-[1520px] flex-col bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {drawerCarregando ? (
              <div className="flex flex-1 flex-col items-center justify-center p-12 text-slate-500">
                <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
                <span className="mt-3 text-sm font-medium">
                  Carregando especificações e compilando cálculos...
                </span>
              </div>
            ) : drawerErro ? (
              <div className="p-8">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-2 rounded-xl bg-rose-50 p-4 text-sm font-semibold text-rose-700 ring-1 ring-rose-200">
                    <AlertTriangle className="h-5 w-5 shrink-0" />
                    <span>{drawerErro}</span>
                  </div>
                  <button
                    type="button"
                    onClick={fecharDrawer}
                    className="rounded-xl p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
              </div>
            ) : (
              <div
                ref={drawerContentRef}
                className="orc-drawer-legacy"
                dangerouslySetInnerHTML={{ __html: drawerHtml }}
              />
            )}
          </aside>
        </div>
      )}

      <CalculosRapidosModal
        isOpen={calculoCondutorAberto}
        onClose={() => setCalculoCondutorAberto(false)}
        endpointUrl={initialData.urls.calculo_rapido_condutor}
      />
    </div>
  )
}
