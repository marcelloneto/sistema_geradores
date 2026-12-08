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
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Eye,
  Factory,
  MapPin,
  Pencil,
  Plus,
  Search,
  X,
  Zap,
} from 'lucide-react'
import type { ClienteOption, UsinaDetalhe, UsinaResumo, UsinasInitialData } from './types'
import { UsinaDrawer, type DrawerMode } from './UsinaDrawer'

type SortField =
  | 'codigo_ceg'
  | 'nome'
  | 'tipo'
  | 'estado'
  | 'operadora_nome'
  | 'unidades'
  | 'potencia_total'
  | 'capacidade_ponte_rolante_t'

type SortDirection = 'asc' | 'desc'

interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

const numFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const numFmt1 = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function formatPotenciaResumo(totalKva: number): { valor: string; unidade: string } {
  if (totalKva >= 1_000_000) {
    return { valor: numFmt.format(totalKva / 1_000_000), unidade: 'GVA' }
  }
  if (totalKva >= 1_000) {
    return { valor: numFmt.format(totalKva / 1_000), unidade: 'MVA' }
  }
  return { valor: intFmt.format(totalKva), unidade: 'kVA' }
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

function getTipoBadgeClass(tipo: string): string {
  switch (tipo) {
    case 'UHE':
      return 'bg-sky-50 text-sky-700 ring-1 ring-sky-200/80'
    case 'PCH':
      return 'bg-teal-50 text-teal-700 ring-1 ring-teal-200/80'
    case 'CGH':
      return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/80'
    case 'UTE':
      return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200/80'
    case 'IND':
      return 'bg-purple-50 text-purple-700 ring-1 ring-purple-200/80'
    default:
      return 'bg-slate-100 text-slate-700 ring-1 ring-slate-200'
  }
}

function getTipoCurtoLabel(codigo: string): string {
  if (codigo === 'IND') return 'Industrial'
  if (codigo === 'OUTRO') return 'Outros'
  return codigo
}

interface Props {
  initialData: UsinasInitialData
}

export function UsinasApp({ initialData }: Props) {
  const [usinas, setUsinas] = useState<UsinaResumo[]>(initialData.usinas)
  const [clientes, setClientes] = useState<ClienteOption[]>(initialData.clientes)
  const [busca, setBusca] = useState(initialData.filtros_iniciais.q || '')
  const [tipoFiltro, setTipoFiltro] = useState(initialData.filtros_iniciais.tipo || '')
  const [estadoFiltro, setEstadoFiltro] = useState(initialData.filtros_iniciais.estado || '')
  const [operadoraFiltro, setOperadoraFiltro] = useState(
    initialData.filtros_iniciais.operadora || ''
  )

  const [sortField, setSortField] = useState<SortField>('nome')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')

  const [pageSize, setPageSize] = useState<number>(25)
  const [paginaAtual, setPaginaAtual] = useState<number>(1)

  // Estado do Painel Lateral (Drawer)
  const [drawerAberto, setDrawerAberto] = useState(false)
  const [drawerModo, setDrawerModo] = useState<DrawerMode>('visualizar')
  const [drawerCarregando, setDrawerCarregando] = useState(false)
  const [usinaDetalhe, setUsinaDetalhe] = useState<UsinaDetalhe | null>(null)

  const [toast, setToast] = useState<ToastMessage | null>(null)
  const [ufMenuAberto, setUfMenuAberto] = useState(false)
  const searchInputRef = useRef<HTMLInputElement>(null)
  const ufDropdownRef = useRef<HTMLDivElement>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  // Fecha o dropdown de UF ao clicar fora ou apertar Esc
  useEffect(() => {
    if (!ufMenuAberto) return
    function handleClickOutside(e: MouseEvent) {
      if (ufDropdownRef.current && !ufDropdownRef.current.contains(e.target as Node)) {
        setUfMenuAberto(false)
      }
    }
    function handleEsc(e: KeyboardEvent) {
      if (e.key === 'Escape') setUfMenuAberto(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    window.addEventListener('keydown', handleEsc)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      window.removeEventListener('keydown', handleEsc)
    }
  }, [ufMenuAberto])

  // Atalho "/" para busca
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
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
  }, [drawerAberto])

  // Auto-ocultar toast
  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  // Volta para página 1 sempre que filtros ou ordenação mudam
  useEffect(() => {
    setPaginaAtual(1)
  }, [busca, tipoFiltro, estadoFiltro, operadoraFiltro, pageSize])

  // Contadores por tipo para a sidebar
  const contagensPorTipo = useMemo(() => {
    const mapa: Record<string, number> = {}
    usinas.forEach((u) => {
      if (u.tipo) {
        mapa[u.tipo] = (mapa[u.tipo] || 0) + 1
      }
    })
    return initialData.choices.tipos.map((t) => ({
      codigo: t.value,
      label: t.label,
      total: mapa[t.value] || 0,
    }))
  }, [usinas, initialData.choices.tipos])

  // UFs disponíveis com contagem dinâmica (respeitando tipo, operadora e busca)
  const estadosComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, number>()
    let totalSemFiltroUf = 0

    usinas.forEach((u) => {
      if (tipoFiltro && u.tipo !== tipoFiltro) return
      if (operadoraFiltro && String(u.operadora_id ?? '') !== operadoraFiltro) return
      if (termo) {
        const texto = [u.nome, u.codigo_ceg, u.localizacao, u.estado, u.operadora_nome, u.tipo]
          .join(' ')
          .toLowerCase()
        if (!texto.includes(termo)) return
      }

      totalSemFiltroUf += 1
      if (u.estado) {
        const uf = u.estado.toUpperCase()
        mapa.set(uf, (mapa.get(uf) || 0) + 1)
      }
    })

    const lista = Array.from(mapa.entries())
      .map(([uf, total]) => ({ uf, total }))
      .sort((a, b) => a.uf.localeCompare(b.uf, 'pt-BR'))

    return { lista, totalSemFiltroUf }
  }, [usinas, tipoFiltro, operadoraFiltro, busca])

  const operadorasDisponiveis = useMemo(() => {
    const mapa = new Map<number, string>()
    usinas.forEach((u) => {
      if (u.operadora_id && u.operadora_nome) {
        mapa.set(u.operadora_id, u.operadora_nome)
      }
    })
    return Array.from(mapa.entries())
      .map(([id, nome]) => ({ id: String(id), nome }))
      .sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'))
  }, [usinas])

  // Filtragem + Ordenação
  const usinasFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtradas = usinas.filter((u) => {
      if (tipoFiltro && u.tipo !== tipoFiltro) return false
      if (estadoFiltro && u.estado.toUpperCase() !== estadoFiltro.toUpperCase()) return false
      if (operadoraFiltro && String(u.operadora_id ?? '') !== operadoraFiltro) return false

      if (!termo) return true
      const texto = [u.nome, u.codigo_ceg, u.localizacao, u.estado, u.operadora_nome, u.tipo]
        .join(' ')
        .toLowerCase()
      return texto.includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1

    return [...filtradas].sort((a, b) => {
      const getVal = (item: UsinaResumo): string | number | null => {
        if (sortField === 'unidades') {
          return item.n_maquinas ?? item.total_ugs_cadastradas ?? 0
        }
        return item[sortField]
      }

      const valA = getVal(a)
      const valB = getVal(b)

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
  }, [usinas, busca, tipoFiltro, estadoFiltro, operadoraFiltro, sortField, sortDir])

  // Paginação
  const totalPaginas = Math.max(1, Math.ceil(usinasFiltradas.length / pageSize))
  const paginaSegura = Math.min(paginaAtual, totalPaginas)
  const usinasPaginadas = useMemo(() => {
    const inicio = (paginaSegura - 1) * pageSize
    return usinasFiltradas.slice(inicio, inicio + pageSize)
  }, [usinasFiltradas, paginaSegura, pageSize])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    let potenciaKva = 0
    let totalUgs = 0
    const ufs = new Set<string>()
    usinasFiltradas.forEach((u) => {
      potenciaKva += u.potencia_total ?? 0
      totalUgs += u.n_maquinas ?? u.total_ugs_cadastradas ?? 0
      if (u.estado) ufs.add(u.estado)
    })
    return {
      totalExibidas: usinasFiltradas.length,
      potencia: formatPotenciaResumo(potenciaKva),
      totalUgs,
      totalUfs: ufs.size,
    }
  }, [usinasFiltradas])

  const temFiltroAtivo = Boolean(busca.trim() || tipoFiltro || estadoFiltro || operadoraFiltro)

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
      <ArrowUp className="h-3.5 w-3.5 text-teal-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-teal-600" />
    )
  }

  function limparFiltros() {
    setBusca('')
    setTipoFiltro('')
    setEstadoFiltro('')
    setOperadoraFiltro('')
  }

  function abrirCriarUsina() {
    setUsinaDetalhe(null)
    setDrawerModo('criar')
    setDrawerCarregando(false)
    setDrawerAberto(true)
  }

  async function abrirPainelUsina(pk: number, modoInicial: 'visualizar' | 'editar' = 'visualizar') {
    setDrawerAberto(true)
    setDrawerModo(modoInicial)
    setDrawerCarregando(true)
    setUsinaDetalhe(null)

    const url = initialData.urls.api_detalhe_base.replace('/0/', `/${pk}/`)
    try {
      const resp = await fetch(url, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = await resp.json()
      setUsinaDetalhe(data.detalhe)
    } catch {
      setDrawerAberto(false)
      setToast({ type: 'error', text: 'Erro ao carregar os detalhes da usina.' })
    } finally {
      setDrawerCarregando(false)
    }
  }

  function handleUsinaAtualizada(
    resumo: UsinaResumo,
    detalhe: UsinaDetalhe,
    mensagem: string,
    criada?: boolean
  ) {
    setUsinas((prev) => {
      if (criada) {
        return [...prev, resumo].sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'))
      }
      return prev.map((u) => (u.id === resumo.id ? resumo : u))
    })
    setUsinaDetalhe(detalhe)
    setDrawerModo('visualizar')
    setToast({ type: 'success', text: mensagem })
  }

  const nomeOperadoraSelecionada = useMemo(() => {
    if (!operadoraFiltro) return ''
    return operadorasDisponiveis.find((op) => op.id === operadoraFiltro)?.nome || operadoraFiltro
  }, [operadoraFiltro, operadorasDisponiveis])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-teal-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-teal-400/10" />
        <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-teal-300">
                <span className="h-2 w-2 rounded-full bg-teal-400 shadow-[0_0_8px_#2dd4bf]" />
                Usinas Geradoras &amp; Instalações Industriais • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Factory className="h-7 w-7 text-teal-400" />
                Usinas &amp; Instalações
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Gerencie usinas (UHE, PCH, CGH, UTE) e instalações industriais / plantas fabris, operadoras, potência, ponte rolante e unidades.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={abrirCriarUsina}
                className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-500"
              >
                <Plus className="h-4 w-4" />
                Nova Instalação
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
      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs Dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Instalações Exibidas</span>
              <Factory className="h-4 w-4 text-teal-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(kpis.totalExibidas)}
              </span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(usinas.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Potência Instalada</span>
              <Zap className="h-4 w-4 text-amber-500" />
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="text-2xl font-extrabold text-slate-900">{kpis.potencia.valor}</span>
              <span className="text-xs font-bold text-slate-500">{kpis.potencia.unidade}</span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Unidades Geradoras</span>
              <Cpu className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.totalUgs)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Estados (UFs)</span>
              <MapPin className="h-4 w-4 text-sky-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.totalUfs}</div>
          </div>
        </section>

        {/* Layout Sidebar + Tabela */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Sidebar de Tipos */}
          <aside className="lg:col-span-3 xl:col-span-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm lg:sticky lg:top-4">
              <div className="mb-2.5 flex items-center justify-between px-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Tipo de Instalação
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-600">
                  {intFmt.format(usinas.length)}
                </span>
              </div>

              <nav className="flex flex-row gap-1.5 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
                <button
                  type="button"
                  onClick={() => setTipoFiltro('')}
                  className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                    !tipoFiltro
                      ? 'bg-teal-600 text-white shadow-xs'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  <span>Todas as instalações</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      !tipoFiltro ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {intFmt.format(usinas.length)}
                  </span>
                </button>

                {contagensPorTipo.map((item) => {
                  const ativo = tipoFiltro === item.codigo
                  return (
                    <button
                      key={item.codigo}
                      type="button"
                      onClick={() => setTipoFiltro(ativo ? '' : item.codigo)}
                      title={item.label}
                      className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                        ativo
                          ? 'bg-teal-600 text-white shadow-xs'
                          : 'text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      <span className="truncate">{getTipoCurtoLabel(item.codigo)}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                          ativo ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {intFmt.format(item.total)}
                      </span>
                    </button>
                  )
                })}
              </nav>
            </div>
          </aside>

          {/* Área Principal */}
          <div className="space-y-4 lg:col-span-9 xl:col-span-10">
            {/* Barra de Filtros */}
            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
                <div className="md:col-span-5">
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Buscar usina, planta industrial, CEG, município ou cliente
                  </label>
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                    <input
                      ref={searchInputRef}
                      type="text"
                      value={busca}
                      onChange={(e) => setBusca(e.target.value)}
                      placeholder="Ex.: UHE Salto, Planta Suzano, CEG, Copel... (atalho /)"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500/20"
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

                <div className="md:col-span-2" ref={ufDropdownRef}>
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    UF
                  </label>
                  <div className="relative">
                    <button
                      type="button"
                      onClick={() => setUfMenuAberto((prev) => !prev)}
                      className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-sm transition ${
                        ufMenuAberto
                          ? 'border-teal-600 bg-white ring-2 ring-teal-500/20'
                          : 'border-slate-200 bg-slate-50 hover:bg-white'
                      }`}
                    >
                      <span className="flex min-w-0 items-center gap-2 truncate">
                        <span className="font-medium text-slate-900">
                          {estadoFiltro || 'Todas'}
                        </span>
                        <span className="rounded-full bg-slate-200/80 px-1.5 py-0.5 font-mono text-[11px] font-bold text-slate-600">
                          {intFmt.format(
                            estadoFiltro
                              ? estadosComContagem.lista.find((e) => e.uf === estadoFiltro)
                                  ?.total ?? 0
                              : estadosComContagem.totalSemFiltroUf
                          )}
                        </span>
                      </span>
                      <ChevronDown
                        className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${
                          ufMenuAberto ? 'rotate-180 text-teal-600' : ''
                        }`}
                      />
                    </button>

                    {ufMenuAberto && (
                      <div className="absolute left-0 z-30 mt-1.5 max-h-72 w-full min-w-[160px] overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl">
                        <button
                          type="button"
                          onClick={() => {
                            setEstadoFiltro('')
                            setUfMenuAberto(false)
                          }}
                          className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                            !estadoFiltro
                              ? 'bg-teal-600 text-white'
                              : 'text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          <span className="flex items-center gap-1.5">
                            {!estadoFiltro && <Check className="h-3.5 w-3.5" />}
                            Todas
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                              !estadoFiltro
                                ? 'bg-white/20 text-white'
                                : 'bg-slate-100 text-slate-500'
                            }`}
                          >
                            {intFmt.format(estadosComContagem.totalSemFiltroUf)}
                          </span>
                        </button>

                        <div className="my-1 border-t border-slate-100" />

                        {estadosComContagem.lista.map(({ uf, total }) => {
                          const selecionado = estadoFiltro === uf
                          return (
                            <button
                              key={uf}
                              type="button"
                              onClick={() => {
                                setEstadoFiltro(uf)
                                setUfMenuAberto(false)
                              }}
                              className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                                selecionado
                                  ? 'bg-teal-600 text-white'
                                  : 'text-slate-700 hover:bg-slate-100'
                              }`}
                            >
                              <span className="flex items-center gap-1.5">
                                {selecionado && <Check className="h-3.5 w-3.5" />}
                                {uf}
                              </span>
                              <span
                                className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                                  selecionado
                                    ? 'bg-white/20 text-white'
                                    : 'bg-slate-100 text-slate-500'
                                }`}
                              >
                                {intFmt.format(total)}
                              </span>
                            </button>
                          )
                        })}
                      </div>
                    )}
                  </div>
                </div>

                <div className="md:col-span-3">
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Operadora / Cliente
                  </label>
                  <select
                    value={operadoraFiltro}
                    onChange={(e) => setOperadoraFiltro(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  >
                    <option value="">Todas as operadoras</option>
                    {operadorasDisponiveis.map((op) => (
                      <option key={op.id} value={op.id}>
                        {op.nome}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex items-end gap-2 md:col-span-2">
                  <button
                    type="button"
                    onClick={limparFiltros}
                    disabled={!temFiltroAtivo}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45"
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
                  {tipoFiltro && (
                    <button
                      type="button"
                      onClick={() => setTipoFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-700 hover:bg-teal-100"
                    >
                      Tipo: {tipoFiltro} <X className="h-3 w-3" />
                    </button>
                  )}
                  {busca.trim() && (
                    <button
                      type="button"
                      onClick={() => setBusca('')}
                      className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                    >
                      Busca: “{busca.trim()}” <X className="h-3 w-3" />
                    </button>
                  )}
                  {estadoFiltro && (
                    <button
                      type="button"
                      onClick={() => setEstadoFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-700 hover:bg-sky-100"
                    >
                      UF: {estadoFiltro} <X className="h-3 w-3" />
                    </button>
                  )}
                  {operadoraFiltro && (
                    <button
                      type="button"
                      onClick={() => setOperadoraFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                    >
                      <Building2 className="h-3 w-3" />
                      {nomeOperadoraSelecionada} <X className="h-3 w-3" />
                    </button>
                  )}
                </div>
              )}
            </section>

            {/* Tabela de Usinas */}
            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              {usinasPaginadas.length === 0 ? (
                <div className="px-6 py-16 text-center">
                  <Factory className="mx-auto h-10 w-10 text-slate-300" />
                  <h3 className="mt-3 text-base font-semibold text-slate-800">
                    Nenhuma instalação encontrada
                  </h3>
                  <p className="mt-1 text-sm text-slate-500">
                    {temFiltroAtivo
                      ? 'Nenhuma usina ou instalação industrial corresponde aos filtros aplicados.'
                      : 'Cadastre a primeira usina ou planta industrial clicando em "Nova Instalação".'}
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
                              onClick={() => handleSort('codigo_ceg')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Código CEG / Ref. {renderSortIcon('codigo_ceg')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Usina / Instalação {renderSortIcon('nome')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('tipo')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Tipo {renderSortIcon('tipo')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('estado')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Localização / UF {renderSortIcon('estado')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('operadora_nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Operadora / Cliente {renderSortIcon('operadora_nome')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5 text-center">
                            <button
                              type="button"
                              onClick={() => handleSort('unidades')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Unidades {renderSortIcon('unidades')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5 text-right">
                            <button
                              type="button"
                              onClick={() => handleSort('potencia_total')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Potência Total {renderSortIcon('potencia_total')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5 text-right">
                            <button
                              type="button"
                              onClick={() => handleSort('capacidade_ponte_rolante_t')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Ponte Rolante {renderSortIcon('capacidade_ponte_rolante_t')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5 text-right">Ações</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {usinasPaginadas.map((u) => {
                          const qtdUgs = u.n_maquinas ?? u.total_ugs_cadastradas
                          return (
                            <tr
                              key={u.id}
                              onClick={() => abrirPainelUsina(u.id, 'visualizar')}
                              className="cursor-pointer transition hover:bg-teal-50/40"
                            >
                              <td className="whitespace-nowrap px-4 py-3">
                                <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-xs text-slate-700">
                                  {u.codigo_ceg || '—'}
                                </span>
                              </td>
                              <td className="px-4 py-3 font-semibold text-slate-900">{u.nome}</td>
                              <td className="whitespace-nowrap px-4 py-3">
                                {u.tipo ? (
                                  <span
                                    title={u.tipo_display}
                                    className={`inline-flex rounded-md px-2 py-0.5 text-xs font-bold ${getTipoBadgeClass(
                                      u.tipo
                                    )}`}
                                  >
                                    {getTipoCurtoLabel(u.tipo)}
                                  </span>
                                ) : (
                                  <span className="text-slate-400">—</span>
                                )}
                              </td>
                              <td className="px-4 py-3 text-xs text-slate-600">
                                {u.localizacao || '—'}
                                {u.estado && (
                                  <strong className="ml-1 text-slate-900">/ {u.estado}</strong>
                                )}
                              </td>
                              <td className="max-w-[220px] truncate px-4 py-3 text-xs text-slate-700">
                                {u.operadora_nome || '—'}
                              </td>
                              <td className="whitespace-nowrap px-4 py-3 text-center">
                                <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-semibold text-slate-700">
                                  {u.tipo === 'IND' || u.tipo === 'OUTRO'
                                    ? `${qtdUgs} un.`
                                    : `${qtdUgs} UG`}
                                </span>
                              </td>
                              <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs text-slate-700">
                                {u.potencia_total !== null
                                  ? `${numFmt.format(u.potencia_total)} kVA`
                                  : '—'}
                              </td>
                              <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-xs text-slate-700">
                                {u.capacidade_ponte_rolante_t !== null
                                  ? `${numFmt1.format(u.capacidade_ponte_rolante_t)} t`
                                  : '—'}
                              </td>
                              <td
                                className="whitespace-nowrap px-4 py-3 text-right"
                                onClick={(e) => e.stopPropagation()}
                              >
                                <div className="inline-flex items-center gap-1.5">
                                  <button
                                    type="button"
                                    onClick={() => abrirPainelUsina(u.id, 'visualizar')}
                                    className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                                    title="Visualizar detalhes"
                                  >
                                    <Eye className="h-3.5 w-3.5" />
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => abrirPainelUsina(u.id, 'editar')}
                                    className="rounded-lg border border-teal-200 bg-teal-50 p-1.5 text-teal-700 transition hover:bg-teal-600 hover:text-white"
                                    title="Editar instalação"
                                  >
                                    <Pencil className="h-3.5 w-3.5" />
                                  </button>
                                </div>
                              </td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>

                  {/* Rodapé + Paginação */}
                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
                    <div className="flex flex-wrap items-center gap-3">
                      <span>
                        Exibindo{' '}
                        <strong className="text-slate-700">
                          {(paginaSegura - 1) * pageSize + 1}–
                          {Math.min(paginaSegura * pageSize, usinasFiltradas.length)}
                        </strong>{' '}
                        de <strong className="text-slate-700">{intFmt.format(usinasFiltradas.length)}</strong>{' '}
                        instalação(ões)
                      </span>

                      <label className="inline-flex items-center gap-1.5">
                        <span>Por página:</span>
                        <select
                          value={pageSize}
                          onChange={(e) => setPageSize(Number(e.target.value))}
                          className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs font-semibold text-slate-700 focus:border-teal-500 focus:outline-none"
                        >
                          <option value={25}>25</option>
                          <option value={50}>50</option>
                          <option value={100}>100</option>
                        </select>
                      </label>
                    </div>

                    {totalPaginas > 1 && (
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          disabled={paginaSegura <= 1}
                          onClick={() => setPaginaAtual((p) => Math.max(1, p - 1))}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          <ChevronLeft className="h-3.5 w-3.5" />
                          Anterior
                        </button>
                        <span className="px-2 font-semibold text-slate-700">
                          Página {paginaSegura} de {totalPaginas}
                        </span>
                        <button
                          type="button"
                          disabled={paginaSegura >= totalPaginas}
                          onClick={() => setPaginaAtual((p) => Math.min(totalPaginas, p + 1))}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          Próxima
                          <ChevronRight className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    )}
                  </div>
                </>
              )}
            </section>
          </div>
        </div>
      </main>

      {/* Painel Lateral (Drawer) */}
      <UsinaDrawer
        aberto={drawerAberto}
        modo={drawerModo}
        carregando={drawerCarregando}
        detalhe={usinaDetalhe}
        tipoPadraoCriar={tipoFiltro}
        clientes={clientes}
        choices={initialData.choices}
        csrfToken={csrfToken}
        urls={{
          api_criar: initialData.urls.api_criar,
          api_editar_base: initialData.urls.api_editar_base,
          api_ug_criar_base: initialData.urls.api_ug_criar_base,
          api_ug_remover_base: initialData.urls.api_ug_remover_base,
          api_cliente_criar: initialData.urls.api_cliente_criar,
        }}
        onFechar={() => setDrawerAberto(false)}
        onMudarModo={setDrawerModo}
        onUsinaAtualizada={handleUsinaAtualizada}
        onClienteCriado={(novoCliente, mensagem) => {
          setClientes((prev) =>
            [...prev.filter((c) => c.id !== novoCliente.id), novoCliente].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setToast({ type: 'success', text: mensagem })
        }}
        onErroToast={(text) => setToast({ type: 'error', text })}
      />

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-[60]">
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
