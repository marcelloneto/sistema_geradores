import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  Building2,
  Check,
  CheckCircle2,
  ClipboardList,
  Cpu,
  Factory,
  FolderOpen,
  LayoutGrid,
  List,
  Loader2,
  Plus,
  Search,
  Trash2,
  X,
  Zap,
} from 'lucide-react'
import { CountFilterDropdown } from '../../components/CountFilterDropdown'
import {
  NovaInstalacaoModal,
  NovoClienteModal,
} from '../../components/QuickAddCadastrosModals'
import type { ClienteOption, MaquinaItem, MaquinasInitialData, UsinaOption } from './types'

type SortField =
  | 'numero_serie'
  | 'cliente_nome'
  | 'local_instalacao'
  | 'potencia_kva'
  | 'numero_polos'
  | 'rotacao_rpm'
  | 'total_os'

type SortDirection = 'asc' | 'desc'
type ViewMode = 'table' | 'cards'

interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

interface NovaMaquinaFormState {
  numero_serie: string
  cliente: string
  tipo_planta: string
  usina: string
  unidade_fabril: string
  tag_equipamento: string
  tipo_acionamento: string
  potencia_kva: string
  numero_polos: string
  rotacao_rpm: string
}

const numFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function formatNumber(val: number | null): string {
  if (val === null || Number.isNaN(val)) return '—'
  return numFmt.format(val)
}

function formatPotenciaTotal(totalKva: number): { valor: string; unidade: string } {
  if (totalKva >= 1000) {
    return { valor: numFmt.format(totalKva / 1000), unidade: 'MVA' }
  }
  return { valor: numFmt.format(totalKva), unidade: 'kVA' }
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

const FORM_VAZIO: NovaMaquinaFormState = {
  numero_serie: '',
  cliente: '',
  tipo_planta: 'usina',
  usina: '',
  unidade_fabril: '',
  tag_equipamento: '',
  tipo_acionamento: '',
  potencia_kva: '',
  numero_polos: '',
  rotacao_rpm: '',
}

interface Props {
  initialData: MaquinasInitialData
}

export function MaquinasApp({ initialData }: Props) {
  const [maquinas, setMaquinas] = useState<MaquinaItem[]>(initialData.maquinas)
  const [clientes, setClientes] = useState<ClienteOption[]>(initialData.clientes)
  const [usinas, setUsinas] = useState<UsinaOption[]>(initialData.usinas)
  const [busca, setBusca] = useState('')
  const [clienteFiltro, setClienteFiltro] = useState('')
  const [tipoPlantaFiltro, setTipoPlantaFiltro] = useState('')
  const [tipoFiltro, setTipoFiltro] = useState('')
  const [sortField, setSortField] = useState<SortField>('numero_serie')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')
  const [viewMode, setViewMode] = useState<ViewMode>('table')

  // Modal Nova Máquina
  const [modalNovoAberto, setModalNovoAberto] = useState(false)
  const [formNovo, setFormNovo] = useState<NovaMaquinaFormState>(FORM_VAZIO)
  const [errosNovo, setErrosNovo] = useState<Record<string, string[]>>({})
  const [salvandoNovo, setSalvandoNovo] = useState(false)

  // Modais de adição rápida (Cliente e Instalação)
  const [modalClienteAberto, setModalClienteAberto] = useState(false)
  const [modalInstalacaoAberto, setModalInstalacaoAberto] = useState(false)

  // Modal Excluir Máquina
  const [maquinaParaExcluir, setMaquinaParaExcluir] = useState<MaquinaItem | null>(null)
  const [excluindo, setExcluindo] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(null)
  const searchInputRef = useRef<HTMLInputElement>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (modalClienteAberto || modalInstalacaoAberto) return
        if (modalNovoAberto && !salvandoNovo) setModalNovoAberto(false)
        if (maquinaParaExcluir && !excluindo) setMaquinaParaExcluir(null)
      }
      if (
        e.key === '/' &&
        !modalNovoAberto &&
        !modalClienteAberto &&
        !modalInstalacaoAberto &&
        !maquinaParaExcluir &&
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
  }, [modalNovoAberto, modalClienteAberto, modalInstalacaoAberto, salvandoNovo, maquinaParaExcluir, excluindo])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  // Contagens dinâmicas de Cliente (respeitando busca e tipo)
  const clientesComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, number>()
    let total = 0

    maquinas.forEach((m) => {
      if (tipoPlantaFiltro && m.tipo_planta !== tipoPlantaFiltro) return
      if (tipoFiltro && m.tipo !== tipoFiltro) return
      if (termo) {
        const texto = [
          m.numero_serie,
          m.cliente_nome,
          m.local_instalacao,
          m.usina_nome,
          m.unidade_fabril,
          m.tag_equipamento,
          m.unidade_geradora,
          m.tipo_acionamento_display,
        ]
          .join(' ')
          .toLowerCase()
        if (!texto.includes(termo)) return
      }
      total += 1
      if (m.cliente_nome) {
        mapa.set(m.cliente_nome, (mapa.get(m.cliente_nome) || 0) + 1)
      }
    })

    const options = Array.from(mapa.entries())
      .map(([nome, count]) => ({ value: nome, label: nome, count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [maquinas, busca, tipoPlantaFiltro, tipoFiltro])

  // Filtragem + Ordenação
  const maquinasFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtradas = maquinas.filter((m) => {
      if (clienteFiltro && m.cliente_nome !== clienteFiltro) return false
      if (tipoPlantaFiltro && m.tipo_planta !== tipoPlantaFiltro) return false
      if (tipoFiltro && m.tipo !== tipoFiltro) return false
      if (!termo) return true

      const texto = [
        m.numero_serie,
        m.cliente_nome,
        m.local_instalacao,
        m.usina_nome,
        m.unidade_fabril,
        m.tag_equipamento,
        m.unidade_geradora,
        m.tipo_acionamento_display,
        m.tipo_display,
      ]
        .join(' ')
        .toLowerCase()

      return texto.includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1

    return [...filtradas].sort((a, b) => {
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
  }, [maquinas, busca, clienteFiltro, tipoPlantaFiltro, tipoFiltro, sortField, sortDir])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    const clientesUnicos = new Set(maquinasFiltradas.map((m) => m.cliente_nome).filter(Boolean)).size
    const potenciaTotalKva = maquinasFiltradas.reduce((acc, m) => acc + (m.potencia_kva ?? 0), 0)
    const totalOs = maquinasFiltradas.reduce((acc, m) => acc + m.total_os, 0)
    return {
      total: maquinasFiltradas.length,
      clientesUnicos,
      potencia: formatPotenciaTotal(potenciaTotalKva),
      totalOs,
    }
  }, [maquinasFiltradas])

  const temFiltroAtivo = Boolean(
    busca.trim() || clienteFiltro || tipoPlantaFiltro || tipoFiltro
  )

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir('asc')
    }
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-emerald-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-emerald-600" />
    )
  }

  function limparFiltros() {
    setBusca('')
    setClienteFiltro('')
    setTipoPlantaFiltro('')
    setTipoFiltro('')
  }

  async function salvarNovaMaquina(e: React.FormEvent) {
    e.preventDefault()
    setSalvandoNovo(true)
    setErrosNovo({})

    try {
      const resp = await fetch(initialData.urls.api_criar, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(formNovo),
      })

      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) {
          setErrosNovo(data.errors)
        } else {
          setToast({ type: 'error', text: 'Não foi possível cadastrar a máquina.' })
        }
        return
      }

      // Redireciona diretamente para o prontuário da máquina recém-criada (mesmo comportamento anterior)
      if (data.redirect_url) {
        window.location.href = data.redirect_url
        return
      }

      setMaquinas((prev) =>
        [...prev, data.maquina].sort((a, b) => a.numero_serie.localeCompare(b.numero_serie, 'pt-BR'))
      )
      setModalNovoAberto(false)
      setFormNovo(FORM_VAZIO)
      setToast({ type: 'success', text: data.mensagem })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao cadastrar a máquina.' })
    } finally {
      setSalvandoNovo(false)
    }
  }

  async function confirmarExclusao() {
    if (!maquinaParaExcluir) return
    setExcluindo(true)

    try {
      const resp = await fetch(maquinaParaExcluir.delete_url, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'same-origin',
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)

      const serie = maquinaParaExcluir.numero_serie
      const idRemovido = maquinaParaExcluir.id
      setMaquinas((prev) => prev.filter((m) => m.id !== idRemovido))
      setMaquinaParaExcluir(null)
      setToast({ type: 'success', text: `Máquina ${serie} excluída com sucesso.` })
    } catch {
      setToast({
        type: 'error',
        text: 'Não foi possível excluir a máquina (verifique se há OS vinculadas).',
      })
    } finally {
      setExcluindo(false)
    }
  }

  const inputBase =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/20'

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-emerald-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-emerald-400/10" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
                Catálogo de Ativos • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Cpu className="h-7 w-7 text-emerald-400" />
                Cadastro de Máquinas
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Acesse o prontuário técnico completo de geradores, estatores, geometria, periféricos e usinas vinculadas.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => {
                  setFormNovo(FORM_VAZIO)
                  setErrosNovo({})
                  setModalNovoAberto(true)
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-500"
              >
                <Plus className="h-4 w-4" />
                Nova Máquina
              </button>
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
              <span>Máquinas Exibidas</span>
              <Cpu className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">{intFmt.format(kpis.total)}</span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(maquinas.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Clientes</span>
              <Building2 className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.clientesUnicos}</div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Potência Somada</span>
              <Zap className="h-4 w-4 text-amber-500" />
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="text-2xl font-extrabold text-slate-900">{kpis.potencia.valor}</span>
              <span className="text-xs font-bold text-slate-500">{kpis.potencia.unidade}</span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>OS Vinculadas</span>
              <FolderOpen className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.totalOs}</div>
          </div>
        </section>

        {/* Barra de Filtros */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
            <div className="md:col-span-4">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Pesquisa Geral
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="Nº de série, cliente, usina/planta, TAG... (atalho /)"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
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

            <div className="md:col-span-3">
              <CountFilterDropdown
                label="Cliente Proprietário"
                allLabel="Todos os clientes"
                allCount={clientesComContagem.total}
                value={clienteFiltro}
                options={clientesComContagem.options}
                accent="emerald"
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
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
              >
                <option value="">Todas</option>
                {initialData.tipos_planta.map((tp) => (
                  <option key={tp.value} value={tp.value}>
                    {tp.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-1">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Eixo
              </label>
              <select
                value={tipoFiltro}
                onChange={(e) => setTipoFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
              >
                <option value="">Todos</option>
                {initialData.tipos_maquina.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-end justify-between gap-2 md:col-span-2">
              <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
                <button
                  type="button"
                  onClick={() => setViewMode('table')}
                  className={`rounded-lg p-1.5 transition ${
                    viewMode === 'table'
                      ? 'bg-white text-emerald-600 shadow-xs'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                  title="Visualização em Tabela"
                >
                  <List className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => setViewMode('cards')}
                  className={`rounded-lg p-1.5 transition ${
                    viewMode === 'cards'
                      ? 'bg-white text-emerald-600 shadow-xs'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                  title="Visualização em Cards"
                >
                  <LayoutGrid className="h-4 w-4" />
                </button>
              </div>

              <button
                type="button"
                onClick={limparFiltros}
                disabled={!temFiltroAtivo}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <X className="h-3.5 w-3.5" />
                Limpar
              </button>
            </div>
          </div>

          {temFiltroAtivo && (
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <span className="text-xs font-medium text-slate-500">Filtros ativos:</span>
              {busca.trim() && (
                <button
                  type="button"
                  onClick={() => setBusca('')}
                  className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                >
                  Busca: “{busca.trim()}” <X className="h-3 w-3" />
                </button>
              )}
              {clienteFiltro && (
                <button
                  type="button"
                  onClick={() => setClienteFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                >
                  Cliente: {clienteFiltro} <X className="h-3 w-3" />
                </button>
              )}
              {tipoFiltro && (
                <button
                  type="button"
                  onClick={() => setTipoFiltro('')}
                  className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Tipo: {tipoFiltro} <X className="h-3 w-3" />
                </button>
              )}
            </div>
          )}
        </section>

        {/* Resultados: Tabela ou Cards */}
        {maquinasFiltradas.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm">
            <Cpu className="mx-auto h-10 w-10 text-slate-300" />
            <h3 className="mt-3 text-base font-semibold text-slate-800">
              Nenhuma máquina encontrada
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              {temFiltroAtivo
                ? 'Tente ajustar ou limpar os filtros aplicados.'
                : 'Cadastre a primeira máquina clicando em "Nova Máquina".'}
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
        ) : viewMode === 'table' ? (
          <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('numero_serie')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Máquina / Nº Série {renderSortIcon('numero_serie')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('cliente_nome')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Cliente Proprietário {renderSortIcon('cliente_nome')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('local_instalacao')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Instalação / TAG {renderSortIcon('local_instalacao')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('potencia_kva')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Potência [kVA] {renderSortIcon('potencia_kva')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('numero_polos')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Polos {renderSortIcon('numero_polos')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('rotacao_rpm')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Rotação [rpm] {renderSortIcon('rotacao_rpm')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-center">
                      <button
                        type="button"
                        onClick={() => handleSort('total_os')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        OS {renderSortIcon('total_os')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">Ações</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {maquinasFiltradas.map((m) => (
                    <tr
                      key={m.id}
                      onDoubleClick={() => {
                        window.location.href = m.prontuario_url
                      }}
                      title="Duplo clique para abrir o prontuário"
                      className="cursor-pointer transition hover:bg-emerald-50/40"
                    >
                      <td className="whitespace-nowrap px-4 py-3.5">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-emerald-700">
                            {m.numero_serie}
                          </span>
                          {m.tipo_display && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-500">
                              {m.tipo_display}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 font-semibold text-slate-800">
                        {m.cliente_nome || '—'}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-600">
                        {m.tipo_planta === 'usina' ? (
                          m.usina_nome || m.tag_equipamento ? (
                            <div className="flex flex-wrap items-center gap-1.5">
                              <Factory className="h-3.5 w-3.5 text-teal-600" />
                              <span>{m.usina_nome || 'Usina'}</span>
                              {m.tag_equipamento && (
                                <span className="rounded bg-teal-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-teal-700">
                                  {m.tag_equipamento}
                                </span>
                              )}
                            </div>
                          ) : (
                            <span className="text-slate-400">Usina não informada</span>
                          )
                        ) : (
                          <div className="flex flex-col gap-0.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span
                                className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                                  m.tipo_planta === 'planta_fabril'
                                    ? 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
                                    : 'bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200'
                                }`}
                              >
                                {m.tipo_planta === 'planta_fabril' ? 'Planta Fabril' : 'Outra Inst.'}
                              </span>
                              <span className="font-medium text-slate-700">
                                {m.unidade_fabril || '—'}
                              </span>
                              {m.tag_equipamento && (
                                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                                  {m.tag_equipamento}
                                </span>
                              )}
                            </div>
                            {m.tipo_acionamento_display && (
                              <span className="text-[11px] text-slate-500">
                                {m.tipo_acionamento_display}
                              </span>
                            )}
                          </div>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(m.potencia_kva)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(m.numero_polos)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(m.rotacao_rpm)}
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-3.5 text-center"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <a
                          href={m.os_url}
                          className={`inline-flex items-center rounded-full px-2.5 py-0.5 font-mono text-xs font-bold transition ${
                            m.total_os > 0
                              ? 'bg-blue-50 text-blue-700 ring-1 ring-blue-200 hover:bg-blue-600 hover:text-white'
                              : 'bg-slate-100 text-slate-400 hover:bg-slate-200 hover:text-slate-600'
                          }`}
                          title="Ver OS vinculadas"
                        >
                          {m.total_os}
                        </a>
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-3.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1.5">
                          <a
                            href={m.prontuario_url}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 transition hover:bg-emerald-600 hover:text-white"
                          >
                            <ClipboardList className="h-3.5 w-3.5" />
                            Prontuário
                          </a>
                          <button
                            type="button"
                            onClick={() => setMaquinaParaExcluir(m)}
                            className="inline-flex items-center rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 transition hover:bg-rose-600 hover:text-white"
                            title="Excluir Máquina"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
              <span>
                Dica: dê <strong>duplo clique</strong> na linha para abrir o prontuário da máquina, ou pressione{' '}
                <kbd className="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-700">
                  /
                </kbd>{' '}
                para pesquisar.
              </span>
              <span className="font-medium text-slate-600">
                {maquinasFiltradas.length} máquina{maquinasFiltradas.length === 1 ? '' : 's'}
              </span>
            </div>
          </section>
        ) : (
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {maquinasFiltradas.map((m) => (
              <div
                key={m.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-emerald-300 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                        Nº de Série
                      </span>
                      <h3 className="font-mono text-lg font-bold text-emerald-700">
                        {m.numero_serie}
                      </h3>
                    </div>
                    {m.tipo_display && (
                      <span className="rounded-lg bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
                        {m.tipo_display}
                      </span>
                    )}
                  </div>

                  <p className="mt-2 font-semibold text-slate-800">{m.cliente_nome || 'Sem cliente'}</p>
                  {m.tipo_planta === 'usina' ? (
                    (m.usina_nome || m.tag_equipamento) && (
                      <p className="mt-0.5 text-xs text-teal-700">
                        {m.usina_nome || 'Usina'}
                        {m.tag_equipamento ? ` • ${m.tag_equipamento}` : ''}
                      </p>
                    )
                  ) : (
                    <p className="mt-0.5 text-xs text-amber-700">
                      {m.tipo_planta === 'planta_fabril' ? 'Planta Fabril' : 'Outra Inst.'}
                      {m.unidade_fabril ? `: ${m.unidade_fabril}` : ''}
                      {m.tag_equipamento ? ` • ${m.tag_equipamento}` : ''}
                    </p>
                  )}

                  <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center">
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Potência</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {m.potencia_kva !== null ? `${formatNumber(m.potencia_kva)} kVA` : '—'}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Polos</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {formatNumber(m.numero_polos)}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Rotação</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {m.rotacao_rpm !== null ? `${formatNumber(m.rotacao_rpm)} rpm` : '—'}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <a
                    href={m.prontuario_url}
                    className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-700 hover:text-emerald-800"
                  >
                    <ClipboardList className="h-4 w-4" />
                    Abrir prontuário
                  </a>
                  <button
                    type="button"
                    onClick={() => setMaquinaParaExcluir(m)}
                    className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Excluir
                  </button>
                </div>
              </div>
            ))}
          </section>
        )}
      </main>

      {/* Modal Cadastrar Nova Máquina */}
      {modalNovoAberto && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!salvandoNovo) setModalNovoAberto(false)
          }}
        >
          <div
            className="w-full max-w-xl overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-emerald-700 px-5 py-4 text-white">
              <h2 className="flex items-center gap-2 text-base font-bold">
                <Cpu className="h-5 w-5" />
                Cadastrar Nova Máquina
              </h2>
              <button
                type="button"
                disabled={salvandoNovo}
                onClick={() => setModalNovoAberto(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={salvarNovaMaquina} className="space-y-4 p-5">
              {errosNovo.__all__ && (
                <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                  {errosNovo.__all__.join(' ')}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Número de Série *
                  </label>
                  <input
                    type="text"
                    required
                    value={formNovo.numero_serie}
                    onChange={(e) => setFormNovo({ ...formNovo, numero_serie: e.target.value })}
                    placeholder="Ex.: GER-2026-001"
                    className={`${inputBase} font-mono`}
                  />
                  {errosNovo.numero_serie && (
                    <p className="mt-1 text-xs text-rose-600">{errosNovo.numero_serie.join(' ')}</p>
                  )}
                </div>

                <div>
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <label className="block text-xs font-semibold text-slate-700">
                      Cliente Proprietário
                    </label>
                    <button
                      type="button"
                      onClick={() => setModalClienteAberto(true)}
                      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 transition hover:bg-emerald-50"
                    >
                      <Plus className="h-3 w-3" />
                      Novo Cliente
                    </button>
                  </div>
                  <select
                    value={formNovo.cliente}
                    onChange={(e) => setFormNovo({ ...formNovo, cliente: e.target.value })}
                    className={inputBase}
                  >
                    <option value="">Selecione um cliente</option>
                    {clientes.map((c) => (
                      <option key={c.id} value={String(c.id)}>
                        {c.nome}
                      </option>
                    ))}
                  </select>
                  {errosNovo.cliente && (
                    <p className="mt-1 text-xs text-rose-600">{errosNovo.cliente.join(' ')}</p>
                  )}
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Tipo de Planta *
                </label>
                <select
                  value={formNovo.tipo_planta}
                  onChange={(e) =>
                    setFormNovo({
                      ...formNovo,
                      tipo_planta: e.target.value,
                      usina: e.target.value === 'usina' ? formNovo.usina : '',
                      unidade_fabril: e.target.value === 'usina' ? '' : formNovo.unidade_fabril,
                    })
                  }
                  className={inputBase}
                >
                  {initialData.tipos_planta.map((tp) => (
                    <option key={tp.value} value={tp.value}>
                      {tp.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {formNovo.tipo_planta === 'usina' ? (
                  <div>
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <label className="block text-xs font-semibold text-slate-700">
                        Usina Vinculada
                      </label>
                      <button
                        type="button"
                        onClick={() => setModalInstalacaoAberto(true)}
                        className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 transition hover:bg-emerald-50"
                      >
                        <Plus className="h-3 w-3" />
                        Nova Instalação
                      </button>
                    </div>
                    <select
                      value={formNovo.usina}
                      onChange={(e) => setFormNovo({ ...formNovo, usina: e.target.value })}
                      className={inputBase}
                    >
                      <option value="">Selecione uma usina</option>
                      {usinas.map((u) => (
                        <option key={u.id} value={String(u.id)}>
                          {u.nome}
                        </option>
                      ))}
                    </select>
                  </div>
                ) : (
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">
                      {formNovo.tipo_planta === 'planta_fabril'
                        ? 'Unidade / Planta Fabril'
                        : 'Local / Instalação'}
                    </label>
                    <input
                      type="text"
                      value={formNovo.unidade_fabril}
                      onChange={(e) =>
                        setFormNovo({ ...formNovo, unidade_fabril: e.target.value })
                      }
                      placeholder={
                        formNovo.tipo_planta === 'planta_fabril'
                          ? 'Ex.: Unidade Mucuri - BA'
                          : 'Ex.: Plataforma / Subestação'
                      }
                      className={inputBase}
                    />
                  </div>
                )}

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    TAG / Equipamento
                  </label>
                  <input
                    type="text"
                    value={formNovo.tag_equipamento}
                    onChange={(e) => setFormNovo({ ...formNovo, tag_equipamento: e.target.value })}
                    placeholder={
                      formNovo.tipo_planta === 'usina'
                        ? 'Ex.: UG-01'
                        : 'Ex.: GMG-01, TG-02'
                    }
                    className={inputBase}
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Tipo de Acionamento
                </label>
                <select
                  value={formNovo.tipo_acionamento}
                  onChange={(e) => setFormNovo({ ...formNovo, tipo_acionamento: e.target.value })}
                  className={inputBase}
                >
                  <option value="">Selecione o acionamento...</option>
                  {initialData.tipos_acionamento.map((ta) => (
                    <option key={ta.value} value={ta.value}>
                      {ta.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Potência (kVA)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={formNovo.potencia_kva}
                    onChange={(e) => setFormNovo({ ...formNovo, potencia_kva: e.target.value })}
                    className={inputBase}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Polos</label>
                  <input
                    type="number"
                    min={0}
                    value={formNovo.numero_polos}
                    onChange={(e) => setFormNovo({ ...formNovo, numero_polos: e.target.value })}
                    className={inputBase}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Rotação (rpm)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={formNovo.rotacao_rpm}
                    onChange={(e) => setFormNovo({ ...formNovo, rotacao_rpm: e.target.value })}
                    className={inputBase}
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  disabled={salvandoNovo}
                  onClick={() => setModalNovoAberto(false)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={salvandoNovo}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                >
                  {salvandoNovo ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Check className="h-3.5 w-3.5" />
                  )}
                  Cadastrar e Abrir Prontuário
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modais de Adição Rápida (Cliente e Instalação) */}
      <NovoClienteModal
        aberto={modalClienteAberto}
        apiUrl={initialData.urls.api_cliente_criar}
        csrfToken={csrfToken}
        accent="emerald"
        onFechar={() => setModalClienteAberto(false)}
        onCriado={(novoCliente, mensagem) => {
          setClientes((prev) =>
            [...prev.filter((c) => c.id !== novoCliente.id), novoCliente].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setFormNovo((prev) => ({ ...prev, cliente: String(novoCliente.id) }))
          setToast({ type: 'success', text: mensagem })
        }}
      />

      <NovaInstalacaoModal
        aberto={modalInstalacaoAberto}
        apiUrl={initialData.urls.api_usina_criar}
        apiClienteUrl={initialData.urls.api_cliente_criar}
        csrfToken={csrfToken}
        clientes={clientes}
        tiposUsina={initialData.tipos_usina}
        clienteInicial={formNovo.cliente}
        onFechar={() => setModalInstalacaoAberto(false)}
        onClienteCriado={(novoCliente, mensagem) => {
          setClientes((prev) =>
            [...prev.filter((c) => c.id !== novoCliente.id), novoCliente].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setToast({ type: 'success', text: mensagem })
        }}
        onCriada={(novaUsina, mensagem) => {
          setUsinas((prev) =>
            [...prev.filter((u) => u.id !== novaUsina.id), novaUsina].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setFormNovo((prev) => ({ ...prev, usina: String(novaUsina.id) }))
          setToast({ type: 'success', text: mensagem })
        }}
      />

      {/* Modal Único de Confirmação de Exclusão */}
      {maquinaParaExcluir && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!excluindo) setMaquinaParaExcluir(null)
          }}
        >
          <div
            className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-rose-600 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <AlertTriangle className="h-4 w-4" />
                Confirmar Exclusão
              </h2>
              <button
                type="button"
                disabled={excluindo}
                onClick={() => setMaquinaParaExcluir(null)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="px-5 py-5 text-center">
              <p className="text-sm text-slate-600">Tem certeza que deseja excluir a máquina?</p>
              <div className="mt-2 font-mono text-xl font-extrabold text-rose-600">
                {maquinaParaExcluir.numero_serie}
              </div>
              <p className="mt-1 text-xs font-medium text-slate-500">
                {maquinaParaExcluir.cliente_nome}
              </p>
              <p className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
                Esta ação apagará todo o prontuário técnico e histórico associado a este ativo.
              </p>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={excluindo}
                onClick={() => setMaquinaParaExcluir(null)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={excluindo}
                onClick={confirmarExclusao}
                className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                {excluindo ? 'Excluindo...' : 'Excluir'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success' ? 'bg-emerald-600' : 'bg-rose-600'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <AlertTriangle className="h-4 w-4" />
            )}
            <span>{toast.text}</span>
          </div>
        </div>
      )}
    </div>
  )
}
