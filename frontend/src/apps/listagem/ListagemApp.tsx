import { useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  Building2,
  CheckCircle2,
  ChevronDown,
  Cpu,
  ExternalLink,
  FolderOpen,
  LayoutGrid,
  List,
  Plus,
  Search,
  Trash2,
  Wrench,
  X,
  Zap,
  AlertTriangle,
} from 'lucide-react'
import type { ListagemInitialData, OrdemServicoItem } from './types'

type SortField =
  | 'numero'
  | 'maquina_serie'
  | 'cliente'
  | 'tipo_servico'
  | 'potencia_kva'
  | 'numero_polos'
  | 'rotacao_rpm'

type SortDirection = 'asc' | 'desc'
type ViewMode = 'table' | 'cards'

interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

interface ServicosDropdownState {
  ordemId: number
  servicos: string[]
  top: number
  left: number
  openUp: boolean
}

function obterListaServicos(ordem: OrdemServicoItem): string[] {
  if (ordem.tipos_servico && ordem.tipos_servico.length > 0) {
    return ordem.tipos_servico
  }
  if (ordem.tipo_servico) {
    return ordem.tipo_servico
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
  }
  return []
}

const numberFormatter = new Intl.NumberFormat('pt-BR', {
  maximumFractionDigits: 2,
})

function formatNumber(value: number | null): string {
  if (value === null || Number.isNaN(value)) return '—'
  return numberFormatter.format(value)
}

function formatPotenciaTotal(totalKva: number): { valor: string; unidade: string } {
  if (totalKva >= 1000) {
    return {
      valor: numberFormatter.format(totalKva / 1000),
      unidade: 'MVA',
    }
  }
  return {
    valor: numberFormatter.format(totalKva),
    unidade: 'kVA',
  }
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

interface Props {
  initialData: ListagemInitialData
}

export function ListagemApp({ initialData }: Props) {
  const [ordens, setOrdens] = useState<OrdemServicoItem[]>(initialData.ordens)
  const [busca, setBusca] = useState('')
  const [clienteFiltro, setClienteFiltro] = useState('')
  const [tipoFiltro, setTipoFiltro] = useState('')
  const [sortField, setSortField] = useState<SortField>('numero')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')
  const [viewMode, setViewMode] = useState<ViewMode>('table')
  const [ordemParaExcluir, setOrdemParaExcluir] = useState<OrdemServicoItem | null>(null)
  const [excluindo, setExcluindo] = useState(false)
  const [toast, setToast] = useState<ToastMessage | null>(null)
  const [servicosDropdown, setServicosDropdown] = useState<ServicosDropdownState | null>(null)

  const searchInputRef = useRef<HTMLInputElement>(null)
  const servicosDropdownRef = useRef<HTMLDivElement>(null)

  // Atalho "/" para focar busca e "Esc" para fechar modal/dropdown
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (servicosDropdown) {
          setServicosDropdown(null)
          return
        }
        if (ordemParaExcluir && !excluindo) {
          setOrdemParaExcluir(null)
        }
      }
      if (
        e.key === '/' &&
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
  }, [ordemParaExcluir, excluindo, servicosDropdown])

  // Fechar dropdown de serviços ao clicar fora ou rolar a página
  useEffect(() => {
    if (!servicosDropdown) return
    function handleClickOutside(e: MouseEvent) {
      const target = e.target as HTMLElement | null
      if (servicosDropdownRef.current?.contains(target)) return
      if (target?.closest('[data-servicos-trigger]')) return
      setServicosDropdown(null)
    }
    function handleScroll() {
      setServicosDropdown(null)
    }
    document.addEventListener('mousedown', handleClickOutside)
    window.addEventListener('scroll', handleScroll, true)
    window.addEventListener('resize', handleScroll)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      window.removeEventListener('scroll', handleScroll, true)
      window.removeEventListener('resize', handleScroll)
    }
  }, [servicosDropdown])

  function toggleServicosDropdown(
    e: React.MouseEvent<HTMLButtonElement>,
    ordemId: number,
    servicos: string[]
  ) {
    e.stopPropagation()
    if (servicosDropdown && servicosDropdown.ordemId === ordemId) {
      setServicosDropdown(null)
      return
    }
    const rect = e.currentTarget.getBoundingClientRect()
    const dropdownWidth = 260
    const approxHeight = Math.min(280, 44 + servicos.length * 34)
    const spaceBelow = window.innerHeight - rect.bottom
    const openUp = spaceBelow < approxHeight + 16 && rect.top > approxHeight + 16
    const left = Math.max(
      12,
      Math.min(rect.left, window.innerWidth - dropdownWidth - 12)
    )
    setServicosDropdown({
      ordemId,
      servicos,
      top: openUp ? rect.top - 6 : rect.bottom + 6,
      left,
      openUp,
    })
  }

  // Auto-ocultar toast após 4s
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(timer)
  }, [toast])

  // Listas de opções de filtro derivadas dinamicamente das ordens atuais
  const clientesDisponiveis = useMemo(() => {
    const set = new Set<string>()
    ordens.forEach((o) => {
      if (o.cliente) set.add(o.cliente)
    })
    return Array.from(set).sort((a, b) => a.localeCompare(b, 'pt-BR'))
  }, [ordens])

  const tiposDisponiveis = useMemo(() => {
    const set = new Set<string>()
    ordens.forEach((o) => {
      if (o.tipos_servico && o.tipos_servico.length > 0) {
        o.tipos_servico.forEach((t) => set.add(t))
      } else if (o.tipo_servico) {
        set.add(o.tipo_servico)
      }
    })
    return Array.from(set).sort((a, b) => a.localeCompare(b, 'pt-BR'))
  }, [ordens])

  // Filtragem + Ordenação reativas
  const ordensFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtradas = ordens.filter((o) => {
      if (clienteFiltro && o.cliente !== clienteFiltro) return false
      if (tipoFiltro) {
        const listaTipos =
          o.tipos_servico && o.tipos_servico.length > 0
            ? o.tipos_servico
            : o.tipo_servico
              ? [o.tipo_servico]
              : []
        if (!listaTipos.includes(tipoFiltro)) return false
      }
      if (!termo) return true

      const textoCombinado = [
        o.numero,
        o.nome,
        o.cliente,
        o.maquina_serie,
        o.tipo_servico,
        ...(o.tipos_servico || []),
        ...(o.componentes || []),
        ...(o.usinas || []),
        o.localizacao,
        o.usina,
      ]
        .join(' ')
        .toLowerCase()

      return textoCombinado.includes(termo)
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
  }, [ordens, busca, clienteFiltro, tipoFiltro, sortField, sortDir])

  // KPIs dinâmicos conforme o filtro ativo
  const kpis = useMemo(() => {
    const clientesUnicos = new Set(ordensFiltradas.map((o) => o.cliente).filter(Boolean)).size
    const maquinasUnicas = new Set(ordensFiltradas.map((o) => o.maquina_id).filter(Boolean)).size
    const potenciaTotalKva = ordensFiltradas.reduce(
      (acc, o) => acc + (o.potencia_kva ?? 0),
      0
    )
    return {
      totalOS: ordensFiltradas.length,
      clientesUnicos,
      maquinasUnicas,
      potencia: formatPotenciaTotal(potenciaTotalKva),
    }
  }, [ordensFiltradas])

  const temFiltroAtivo = Boolean(busca.trim() || clienteFiltro || tipoFiltro)

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir('asc')
    }
  }

  function limparFiltros() {
    setBusca('')
    setClienteFiltro('')
    setTipoFiltro('')
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-blue-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-blue-600" />
    )
  }

  async function confirmarExclusao() {
    if (!ordemParaExcluir) return
    setExcluindo(true)

    const csrfToken = getCookie('csrftoken') || initialData.csrf_token

    try {
      const response = await fetch(ordemParaExcluir.delete_url, {
        method: 'POST',
        headers: {
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
      })

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`)
      }

      const numeroRemovido = ordemParaExcluir.numero
      const idRemovido = ordemParaExcluir.id
      setOrdens((prev) => prev.filter((item) => item.id !== idRemovido))
      setOrdemParaExcluir(null)
      setToast({
        type: 'success',
        text: `OS ${numeroRemovido} excluída com sucesso.`,
      })
    } catch {
      setToast({
        type: 'error',
        text: 'Não foi possível excluir a OS. Tente novamente.',
      })
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho estilo Hero (alinhado ao Portal) */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-blue-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-blue-400/10" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-300">
                <span className="h-2 w-2 rounded-full bg-sky-400 shadow-[0_0_8px_#38bdf8]" />
                Acervo &amp; Projetos • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <FolderOpen className="h-7 w-7 text-sky-400" />
                Projetos / Ordens de Serviço
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Pesquise, filtre, ordene e acesse rapidamente o histórico de ordens de serviço e geradores.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <a
                href={initialData.urls.nova_os}
                className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-500"
              >
                <Plus className="h-4 w-4" />
                Nova OS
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
        {/* Faixa de KPIs dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Ordens Exibidas</span>
              <FolderOpen className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">{kpis.totalOS}</span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">de {ordens.length}</span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Clientes</span>
              <Building2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.clientesUnicos}</div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Máquinas Vinculadas</span>
              <Cpu className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.maquinasUnicas}</div>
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
        </section>

        {/* Card de Filtros */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
            {/* Pesquisa */}
            <div className="md:col-span-5">
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Pesquisa Geral
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="OS, cliente, nº de série, usina... (atalho /)"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-9 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                />
                {busca && (
                  <button
                    type="button"
                    onClick={() => setBusca('')}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                    title="Limpar pesquisa"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>

            {/* Filtro Cliente */}
            <div className="md:col-span-3">
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Cliente
              </label>
              <select
                value={clienteFiltro}
                onChange={(e) => setClienteFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 transition focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              >
                <option value="">Todos os clientes</option>
                {clientesDisponiveis.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            {/* Filtro Tipo de Serviço */}
            <div className="md:col-span-2">
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Tipo de Serviço
              </label>
              <select
                value={tipoFiltro}
                onChange={(e) => setTipoFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 transition focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              >
                <option value="">Todos os tipos</option>
                {tiposDisponiveis.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            {/* Ações da barra: Visualização + Limpar */}
            <div className="flex items-end justify-between gap-2 md:col-span-2">
              <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
                <button
                  type="button"
                  onClick={() => setViewMode('table')}
                  className={`rounded-lg p-1.5 transition ${
                    viewMode === 'table'
                      ? 'bg-white text-blue-600 shadow-xs'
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
                      ? 'bg-white text-blue-600 shadow-xs'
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

          {/* Chips de filtros ativos */}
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
                  className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-700 hover:bg-sky-100"
                >
                  Tipo: {tipoFiltro} <X className="h-3 w-3" />
                </button>
              )}
            </div>
          )}
        </section>

        {/* Resultados: Tabela ou Cards */}
        {ordensFiltradas.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm">
            <FolderOpen className="mx-auto h-10 w-10 text-slate-300" />
            <h3 className="mt-3 text-base font-semibold text-slate-800">
              Nenhuma Ordem de Serviço encontrada
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              {temFiltroAtivo
                ? 'Tente ajustar ou limpar os filtros aplicados.'
                : 'Cadastre a primeira Ordem de Serviço clicando em "Nova OS".'}
            </p>
            {temFiltroAtivo && (
              <button
                type="button"
                onClick={limparFiltros}
                className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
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
                        onClick={() => handleSort('numero')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        OS {renderSortIcon('numero')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('maquina_serie')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Máquina / Nº Série {renderSortIcon('maquina_serie')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('cliente')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Cliente {renderSortIcon('cliente')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('tipo_servico')}
                        className="inline-flex items-center gap-1.5 hover:text-slate-900"
                      >
                        Tipo de Serviço {renderSortIcon('tipo_servico')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('potencia_kva')}
                        className="inline-flex items-center justify-end gap-1.5 hover:text-slate-900"
                      >
                        Potência [kVA] {renderSortIcon('potencia_kva')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('numero_polos')}
                        className="inline-flex items-center justify-end gap-1.5 hover:text-slate-900"
                      >
                        Polos {renderSortIcon('numero_polos')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleSort('rotacao_rpm')}
                        className="inline-flex items-center justify-end gap-1.5 hover:text-slate-900"
                      >
                        Rotação [rpm] {renderSortIcon('rotacao_rpm')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">Ações</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {ordensFiltradas.map((ordem) => (
                    <tr
                      key={ordem.id}
                      onDoubleClick={() => {
                        window.location.href = ordem.abrir_url
                      }}
                      title="Duplo clique para abrir a OS"
                      className="cursor-pointer transition hover:bg-blue-50/50"
                    >
                      <td className="px-4 py-3.5">
                        <div className="whitespace-nowrap font-mono font-bold text-blue-700">
                          {ordem.numero}
                        </div>
                        {ordem.nome && (
                          <div className="mt-0.5 max-w-xs truncate text-xs font-medium text-slate-600" title={ordem.nome}>
                            {ordem.nome}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        {ordem.maquinas && ordem.maquinas.length > 0 ? (
                          <div className="flex flex-col gap-1">
                            <div className="flex flex-wrap gap-1">
                              {ordem.maquinas.map((m) => (
                                <a
                                  key={m.id}
                                  href={m.url}
                                  onClick={(e) => e.stopPropagation()}
                                  className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs font-semibold text-slate-700 hover:bg-blue-50 hover:text-blue-700"
                                >
                                  {m.numero_serie}
                                </a>
                              ))}
                            </div>
                            {ordem.usinas && ordem.usinas.length > 0 ? (
                              <span className="text-xs text-slate-500">{ordem.usinas.join(' • ')}</span>
                            ) : (
                              ordem.usina && <span className="text-xs text-slate-400">{ordem.usina}</span>
                            )}
                          </div>
                        ) : ordem.usinas && ordem.usinas.length > 0 ? (
                          <span className="text-xs font-medium text-slate-600">{ordem.usinas.join(' • ')}</span>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 font-semibold text-slate-800">
                        {ordem.cliente || '—'}
                      </td>
                      <td className="px-4 py-3.5">
                        {(() => {
                          const servicos = obterListaServicos(ordem)
                          if (servicos.length === 0) {
                            return <span className="text-slate-400">—</span>
                          }
                          const extras = servicos.length - 1
                          const aberto = servicosDropdown?.ordemId === ordem.id
                          return (
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-lg bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-700 ring-1 ring-sky-200/70">
                                <Wrench className="h-3 w-3 shrink-0" />
                                {servicos[0]}
                              </span>
                              {extras > 0 && (
                                <button
                                  type="button"
                                  data-servicos-trigger
                                  onClick={(e) => toggleServicosDropdown(e, ordem.id, servicos)}
                                  onDoubleClick={(e) => e.stopPropagation()}
                                  aria-expanded={aberto}
                                  title={`Ver todos os ${servicos.length} tipos de serviço`}
                                  className={`inline-flex items-center gap-0.5 whitespace-nowrap rounded-lg px-2 py-1 text-xs font-bold transition ring-1 ${
                                    aberto
                                      ? 'bg-sky-600 text-white ring-sky-600'
                                      : 'bg-sky-100/80 text-sky-800 ring-sky-200 hover:bg-sky-200/80'
                                  }`}
                                >
                                  <span>+{extras}</span>
                                  <ChevronDown
                                    className={`h-3 w-3 transition-transform ${aberto ? 'rotate-180' : ''}`}
                                  />
                                </button>
                              )}
                            </div>
                          )
                        })()}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(ordem.potencia_kva)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(ordem.numero_polos)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right font-mono text-slate-700">
                        {formatNumber(ordem.rotacao_rpm)}
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-3.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1.5">
                          <a
                            href={ordem.abrir_url}
                            className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs font-semibold text-blue-700 transition hover:bg-blue-600 hover:text-white"
                            title="Abrir OS"
                          >
                            <ExternalLink className="h-3.5 w-3.5" />
                            Abrir
                          </a>
                          <button
                            type="button"
                            onClick={() => setOrdemParaExcluir(ordem)}
                            className="inline-flex items-center rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 transition hover:bg-rose-600 hover:text-white"
                            title="Excluir OS"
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
                Dica: dê <strong>duplo clique</strong> em qualquer linha para abrir a OS, ou pressione{' '}
                <kbd className="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-700">
                  /
                </kbd>{' '}
                para buscar.
              </span>
              <span className="font-medium text-slate-600">
                {ordensFiltradas.length} registro{ordensFiltradas.length === 1 ? '' : 's'}
              </span>
            </div>
          </section>
        ) : (
          /* Modo Cards (ótimo para tablet/celular na rede local) */
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ordensFiltradas.map((ordem) => (
              <div
                key={ordem.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                        Ordem de Serviço
                      </span>
                      <h3 className="text-lg font-bold text-blue-700">{ordem.numero}</h3>
                      {ordem.nome && (
                        <p className="mt-0.5 text-xs font-semibold text-slate-600">{ordem.nome}</p>
                      )}
                    </div>
                    {(() => {
                      const servicos = obterListaServicos(ordem)
                      if (servicos.length === 0) return null
                      const extras = servicos.length - 1
                      const aberto = servicosDropdown?.ordemId === ordem.id
                      return (
                        <div className="flex flex-wrap items-center justify-end gap-1">
                          <span className="inline-flex items-center gap-1 rounded-lg bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-700 ring-1 ring-sky-200/70">
                            <Wrench className="h-3 w-3 shrink-0" />
                            {servicos[0]}
                          </span>
                          {extras > 0 && (
                            <button
                              type="button"
                              data-servicos-trigger
                              onClick={(e) => toggleServicosDropdown(e, ordem.id, servicos)}
                              aria-expanded={aberto}
                              className={`inline-flex items-center gap-0.5 rounded-lg px-2 py-1 text-xs font-bold transition ring-1 ${
                                aberto
                                  ? 'bg-sky-600 text-white ring-sky-600'
                                  : 'bg-sky-100/80 text-sky-800 ring-sky-200 hover:bg-sky-200/80'
                              }`}
                            >
                              <span>+{extras}</span>
                              <ChevronDown
                                className={`h-3 w-3 transition-transform ${aberto ? 'rotate-180' : ''}`}
                              />
                            </button>
                          )}
                        </div>
                      )
                    })()}
                  </div>

                  <p className="mt-2 font-semibold text-slate-800">{ordem.cliente || 'Sem cliente'}</p>
                  {ordem.maquina_serie && (
                    <p className="mt-0.5 font-mono text-xs text-slate-500">
                      Máquina: {ordem.maquina_serie}
                      {ordem.usina ? ` • ${ordem.usina}` : ''}
                    </p>
                  )}

                  <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center">
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Potência</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {ordem.potencia_kva !== null ? `${formatNumber(ordem.potencia_kva)} kVA` : '—'}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Polos</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {formatNumber(ordem.numero_polos)}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] font-medium text-slate-400">Rotação</div>
                      <div className="font-mono text-xs font-bold text-slate-800">
                        {ordem.rotacao_rpm !== null ? `${formatNumber(ordem.rotacao_rpm)} rpm` : '—'}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <a
                    href={ordem.abrir_url}
                    className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-600 hover:text-blue-700"
                  >
                    Abrir projeto <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <button
                    type="button"
                    onClick={() => setOrdemParaExcluir(ordem)}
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

      {/* Modal Único de Confirmação de Exclusão */}
      {ordemParaExcluir && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!excluindo) setOrdemParaExcluir(null)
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
                onClick={() => setOrdemParaExcluir(null)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="px-5 py-5 text-center">
              <p className="text-sm text-slate-600">Tem certeza que deseja excluir esta OS?</p>
              <div className="mt-2 font-mono text-xl font-extrabold text-rose-600">
                {ordemParaExcluir.numero}
              </div>
              <p className="mt-1 text-xs font-medium text-slate-500">
                {ordemParaExcluir.cliente}
              </p>
              <p className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
                Esta ação removerá o registro comercial da Ordem de Serviço.
              </p>
            </div>

            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={excluindo}
                onClick={() => setOrdemParaExcluir(null)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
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
                {excluindo ? 'Excluindo...' : 'Excluir OS'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Dropdown flutuante de Tipos de Serviço */}
      {servicosDropdown && (
        <div
          ref={servicosDropdownRef}
          style={{
            position: 'fixed',
            top: servicosDropdown.top,
            left: servicosDropdown.left,
            transform: servicosDropdown.openUp ? 'translateY(-100%)' : undefined,
          }}
          className="z-50 w-64 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl ring-1 ring-slate-900/5"
        >
          <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-3 py-2">
            <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
              Tipos de Serviço ({servicosDropdown.servicos.length})
            </span>
            <button
              type="button"
              onClick={() => setServicosDropdown(null)}
              className="rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
              aria-label="Fechar lista de serviços"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="max-h-56 space-y-1.5 overflow-y-auto p-2.5">
            {servicosDropdown.servicos.map((ts, idx) => (
              <div
                key={`${ts}-${idx}`}
                className="flex items-center gap-2 rounded-lg bg-sky-50/80 px-2.5 py-1.5 text-xs font-semibold text-sky-800 ring-1 ring-sky-200/70"
              >
                <Wrench className="h-3.5 w-3.5 shrink-0 text-sky-600" />
                <span>{ts}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Toast de Feedback */}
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
