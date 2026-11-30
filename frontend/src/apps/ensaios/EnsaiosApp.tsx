import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  CheckCircle2,
  Eye,
  FileText,
  Pencil,
  Plus,
  Search,
  Trash2,
  X,
  XCircle,
} from 'lucide-react'
import { CountFilterDropdown } from '../../components/CountFilterDropdown'
import type { EnsaioItem, EnsaiosInitialData } from './types'

type SortField =
  | 'data_sort'
  | 'os_numero'
  | 'maquina_serie'
  | 'tipo_nome'
  | 'responsavel_nome'
  | 'resultado'

type SortDirection = 'asc' | 'desc'

interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

function getResultadoBadge(resultado: string): string {
  switch (resultado) {
    case 'AP':
      return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
    case 'RP':
      return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
    case 'AR':
      return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
    default:
      return 'bg-slate-100 text-slate-600 ring-1 ring-slate-200'
  }
}

interface Props {
  initialData: EnsaiosInitialData
}

export function EnsaiosApp({ initialData }: Props) {
  const [ensaios, setEnsaios] = useState<EnsaioItem[]>(initialData.ensaios)
  const [busca, setBusca] = useState(initialData.filtros_iniciais.os || '')
  const [maquinaFiltro, setMaquinaFiltro] = useState(initialData.filtros_iniciais.maquina || '')
  const [tipoFiltro, setTipoFiltro] = useState(initialData.filtros_iniciais.tipo || '')
  const [responsavelFiltro, setResponsavelFiltro] = useState(
    initialData.filtros_iniciais.responsavel || ''
  )
  const [resultadoFiltro, setResultadoFiltro] = useState('')
  const [dataInicio, setDataInicio] = useState(initialData.filtros_iniciais.data_inicio || '')
  const [dataFim, setDataFim] = useState(initialData.filtros_iniciais.data_fim || '')

  const [sortField, setSortField] = useState<SortField>('data_sort')
  const [sortDir, setSortDir] = useState<SortDirection>('desc')

  const [ensaioParaExcluir, setEnsaioParaExcluir] = useState<EnsaioItem | null>(null)
  const [excluindo, setExcluindo] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(() => {
    const first = initialData.mensagens[0]
    if (!first) return null
    return {
      type: first.tags.includes('error') ? 'error' : 'success',
      text: first.text,
    }
  })

  const searchInputRef = useRef<HTMLInputElement>(null)
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && ensaioParaExcluir && !excluindo) {
        setEnsaioParaExcluir(null)
      }
      if (
        e.key === '/' &&
        !ensaioParaExcluir &&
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
  }, [ensaioParaExcluir, excluindo])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  // Helper para verificar correspondência com filtros excluindo uma dimensão (para contadores cruzados)
  function passaFiltros(
    e: EnsaioItem,
    ignorar?: 'maquina' | 'tipo' | 'responsavel'
  ): boolean {
    if (ignorar !== 'maquina' && maquinaFiltro && String(e.maquina_id ?? '') !== maquinaFiltro)
      return false
    if (ignorar !== 'tipo' && tipoFiltro && String(e.tipo_id ?? '') !== tipoFiltro) return false
    if (
      ignorar !== 'responsavel' &&
      responsavelFiltro &&
      String(e.responsavel_id ?? '') !== responsavelFiltro
    )
      return false
    if (resultadoFiltro && e.resultado !== resultadoFiltro) return false
    if (dataInicio && e.data_iso && e.data_iso < dataInicio) return false
    if (dataFim && e.data_iso && e.data_iso > dataFim) return false

    const termo = busca.trim().toLowerCase()
    if (termo) {
      const txt = [
        e.os_numero,
        e.maquina_serie,
        e.tipo_nome,
        e.norma_referencia,
        e.responsavel_nome,
        e.resultado_display,
        e.observacoes,
      ]
        .join(' ')
        .toLowerCase()
      if (!txt.includes(termo)) return false
    }
    return true
  }

  // Dropdowns com contagens cruzadas
  const maquinasComContagem = useMemo(() => {
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0
    ensaios.forEach((e) => {
      if (!passaFiltros(e, 'maquina')) return
      total += 1
      if (e.maquina_id && e.maquina_serie) {
        const key = String(e.maquina_id)
        const cur = mapa.get(key)
        if (cur) cur.count += 1
        else mapa.set(key, { label: e.maquina_serie, count: 1 })
      }
    })
    return {
      total,
      options: Array.from(mapa.entries())
        .map(([value, info]) => ({ value, label: info.label, count: info.count }))
        .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR', { numeric: true })),
    }
  }, [ensaios, busca, tipoFiltro, responsavelFiltro, resultadoFiltro, dataInicio, dataFim])

  const tiposComContagem = useMemo(() => {
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0
    ensaios.forEach((e) => {
      if (!passaFiltros(e, 'tipo')) return
      total += 1
      if (e.tipo_id && e.tipo_nome) {
        const key = String(e.tipo_id)
        const cur = mapa.get(key)
        if (cur) cur.count += 1
        else mapa.set(key, { label: e.tipo_nome, count: 1 })
      }
    })
    return {
      total,
      options: Array.from(mapa.entries())
        .map(([value, info]) => ({ value, label: info.label, count: info.count }))
        .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR')),
    }
  }, [ensaios, busca, maquinaFiltro, responsavelFiltro, resultadoFiltro, dataInicio, dataFim])

  const responsaveisComContagem = useMemo(() => {
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0
    ensaios.forEach((e) => {
      if (!passaFiltros(e, 'responsavel')) return
      total += 1
      if (e.responsavel_id && e.responsavel_nome) {
        const key = String(e.responsavel_id)
        const cur = mapa.get(key)
        if (cur) cur.count += 1
        else mapa.set(key, { label: e.responsavel_nome, count: 1 })
      }
    })
    return {
      total,
      options: Array.from(mapa.entries())
        .map(([value, info]) => ({ value, label: info.label, count: info.count }))
        .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR')),
    }
  }, [ensaios, busca, maquinaFiltro, tipoFiltro, resultadoFiltro, dataInicio, dataFim])

  // Lista filtrada + ordenada
  const ensaiosFiltrados = useMemo(() => {
    const filtrados = ensaios.filter((e) => passaFiltros(e))
    const fator = sortDir === 'asc' ? 1 : -1

    return [...filtrados].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]
      return (
        String(valA).localeCompare(String(valB), 'pt-BR', {
          numeric: true,
          sensitivity: 'base',
        }) * fator
      )
    })
  }, [
    ensaios,
    busca,
    maquinaFiltro,
    tipoFiltro,
    responsavelFiltro,
    resultadoFiltro,
    dataInicio,
    dataFim,
    sortField,
    sortDir,
  ])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    const total = ensaiosFiltrados.length
    const aprovados = ensaiosFiltrados.filter((e) => e.resultado === 'AP').length
    const alertas = ensaiosFiltrados.filter(
      (e) => e.resultado === 'RP' || e.resultado === 'AR'
    ).length
    const comLaudo = ensaiosFiltrados.filter((e) => Boolean(e.laudo_url)).length
    const taxaAprovacao = total > 0 ? Math.round((aprovados / total) * 100) : 0
    return { total, aprovados, taxaAprovacao, alertas, comLaudo }
  }, [ensaiosFiltrados])

  const temFiltroAtivo = Boolean(
    busca.trim() ||
      maquinaFiltro ||
      tipoFiltro ||
      responsavelFiltro ||
      resultadoFiltro ||
      dataInicio ||
      dataFim
  )

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir(field === 'data_sort' ? 'desc' : 'asc')
    }
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-cyan-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-cyan-600" />
    )
  }

  function limparFiltros() {
    setBusca('')
    setMaquinaFiltro('')
    setTipoFiltro('')
    setResponsavelFiltro('')
    setResultadoFiltro('')
    setDataInicio('')
    setDataFim('')
  }

  async function confirmarExclusao() {
    if (!ensaioParaExcluir) return
    setExcluindo(true)

    try {
      const resp = await fetch(ensaioParaExcluir.excluir_url, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'same-origin',
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)

      const idRemovido = ensaioParaExcluir.id
      const nomeRemovido = `${ensaioParaExcluir.tipo_nome} (${ensaioParaExcluir.os_numero})`
      setEnsaios((prev) => prev.filter((item) => item.id !== idRemovido))
      setEnsaioParaExcluir(null)
      setToast({ type: 'success', text: `Ensaio "${nomeRemovido}" excluído com sucesso.` })
    } catch {
      setToast({ type: 'error', text: 'Não foi possível excluir o ensaio. Tente novamente.' })
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-cyan-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-cyan-400/10" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-cyan-200">
                <span className="h-2 w-2 rounded-full bg-cyan-400 shadow-[0_0_8px_#22d3ee]" />
                Qualidade &amp; Diagnóstico • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Activity className="h-7 w-7 text-cyan-400" />
                Ensaios e Testes
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Acompanhe ensaios de Hipot, Surge Test, Bump Test, Loop Test, resultados e laudos em PDF.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <a
                href={initialData.urls.novo_ensaio}
                className="inline-flex items-center gap-2 rounded-xl bg-cyan-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-cyan-500"
              >
                <Plus className="h-4 w-4" />
                Novo Ensaio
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
              <span>Ensaios Exibidos</span>
              <Activity className="h-4 w-4 text-cyan-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(kpis.total)}
              </span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(ensaios.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Aprovados</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">{kpis.aprovados}</span>
              {kpis.total > 0 && (
                <span className="text-xs font-bold text-emerald-600">
                  {kpis.taxaAprovacao}%
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Reprov. / Ressalvas</span>
              <XCircle className="h-4 w-4 text-rose-500" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.alertas}</div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Laudos PDF</span>
              <FileText className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.comLaudo}</div>
          </div>
        </section>

        {/* Barra de Filtros */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
            <div className="md:col-span-4">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Pesquisa (OS, máquina, norma, obs.)
              </label>
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="Nº da OS, máquina, IEEE 43... (/)"
                  className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 placeholder:text-slate-400 focus:border-cyan-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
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
                label="Máquina"
                allLabel="Todas as máquinas"
                allCount={maquinasComContagem.total}
                value={maquinaFiltro}
                options={maquinasComContagem.options}
                accent="cyan"
                onChange={setMaquinaFiltro}
              />
            </div>

            <div className="md:col-span-3">
              <CountFilterDropdown
                label="Tipo de Ensaio"
                allLabel="Todos os tipos"
                allCount={tiposComContagem.total}
                value={tipoFiltro}
                options={tiposComContagem.options}
                accent="cyan"
                onChange={setTipoFiltro}
              />
            </div>

            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Resultado
              </label>
              <select
                value={resultadoFiltro}
                onChange={(e) => setResultadoFiltro(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-cyan-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
              >
                <option value="">Todos</option>
                {initialData.resultados_choices.map((r) => (
                  <option key={r.value} value={r.value}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-4">
              <CountFilterDropdown
                label="Responsável Técnico"
                allLabel="Todos os responsáveis"
                allCount={responsaveisComContagem.total}
                value={responsavelFiltro}
                options={responsaveisComContagem.options}
                accent="cyan"
                onChange={setResponsavelFiltro}
              />
            </div>

            <div className="md:col-span-3">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Data Inicial
              </label>
              <input
                type="date"
                value={dataInicio}
                onChange={(e) => setDataInicio(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-cyan-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
              />
            </div>

            <div className="md:col-span-3">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Data Final
              </label>
              <input
                type="date"
                value={dataFim}
                onChange={(e) => setDataFim(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-cyan-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
              />
            </div>

            <div className="flex items-end md:col-span-2">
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
        </section>

        {/* Tabela */}
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {ensaiosFiltrados.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <Activity className="mx-auto h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-base font-semibold text-slate-800">
                Nenhum ensaio encontrado
              </h3>
              <p className="mt-1 text-sm text-slate-500">
                {temFiltroAtivo
                  ? 'Nenhum ensaio corresponde aos filtros selecionados.'
                  : 'Registre o primeiro ensaio clicando em "Novo Ensaio".'}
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
                          onClick={() => handleSort('data_sort')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          Data {renderSortIcon('data_sort')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('os_numero')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          OS {renderSortIcon('os_numero')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('maquina_serie')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          Máquina {renderSortIcon('maquina_serie')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('tipo_nome')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          Tipo de Ensaio {renderSortIcon('tipo_nome')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('responsavel_nome')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          Responsável {renderSortIcon('responsavel_nome')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5">
                        <button
                          type="button"
                          onClick={() => handleSort('resultado')}
                          className="inline-flex items-center gap-1 hover:text-slate-900"
                        >
                          Resultado {renderSortIcon('resultado')}
                        </button>
                      </th>
                      <th className="px-4 py-3.5 text-center">Laudo</th>
                      <th className="px-4 py-3.5 text-right">Ações</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {ensaiosFiltrados.map((e) => (
                      <tr
                        key={e.id}
                        onDoubleClick={() => {
                          window.location.href = e.detalhe_url
                        }}
                        title="Duplo clique para abrir detalhes do ensaio"
                        className="cursor-pointer transition hover:bg-cyan-50/40"
                      >
                        <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs text-slate-600">
                          {e.data_br}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5 font-bold text-slate-900">
                          {e.os_numero}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5">
                          {e.maquina_url ? (
                            <a
                              href={e.maquina_url}
                              onClick={(ev) => ev.stopPropagation()}
                              className="font-mono text-xs font-semibold text-cyan-700 hover:underline"
                            >
                              {e.maquina_serie}
                            </a>
                          ) : (
                            <span className="font-mono text-xs text-slate-600">
                              {e.maquina_serie || '—'}
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3.5">
                          <div className="font-semibold text-slate-800">{e.tipo_nome}</div>
                          {e.norma_referencia && (
                            <div className="text-xs text-slate-400">{e.norma_referencia}</div>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-xs text-slate-700">
                          {e.responsavel_nome || '—'}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3.5">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold ${getResultadoBadge(
                              e.resultado
                            )}`}
                          >
                            {e.resultado_display}
                          </span>
                        </td>
                        <td
                          className="whitespace-nowrap px-4 py-3.5 text-center"
                          onClick={(ev) => ev.stopPropagation()}
                        >
                          {e.laudo_url ? (
                            <a
                              href={e.laudo_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 rounded-lg bg-blue-50 px-2 py-1 text-xs font-semibold text-blue-700 ring-1 ring-blue-200 hover:bg-blue-600 hover:text-white"
                              title="Abrir Laudo PDF"
                            >
                              <FileText className="h-3.5 w-3.5" />
                              PDF
                            </a>
                          ) : (
                            <span className="text-xs text-slate-300">—</span>
                          )}
                        </td>
                        <td
                          className="whitespace-nowrap px-4 py-3.5 text-right"
                          onClick={(ev) => ev.stopPropagation()}
                        >
                          <div className="inline-flex items-center gap-1.5">
                            <a
                              href={e.detalhe_url}
                              className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                              title="Visualizar"
                            >
                              <Eye className="h-3.5 w-3.5" />
                            </a>
                            <a
                              href={e.editar_url}
                              className="rounded-lg border border-cyan-200 bg-cyan-50 p-1.5 text-cyan-700 transition hover:bg-cyan-600 hover:text-white"
                              title="Editar"
                            >
                              <Pencil className="h-3.5 w-3.5" />
                            </a>
                            <button
                              type="button"
                              onClick={() => setEnsaioParaExcluir(e)}
                              className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 transition hover:bg-rose-600 hover:text-white"
                              title="Excluir"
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
                  Dica: dê <strong>duplo clique</strong> em um registro para abrir o relatório completo do ensaio.
                </span>
                <span className="font-medium text-slate-600">
                  {ensaiosFiltrados.length} ensaio{ensaiosFiltrados.length === 1 ? '' : 's'}
                </span>
              </div>
            </>
          )}
        </section>
      </main>

      {/* Modal de Exclusão */}
      {ensaioParaExcluir && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!excluindo) setEnsaioParaExcluir(null)
          }}
        >
          <div
            className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(ev) => ev.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-rose-600 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <AlertTriangle className="h-4 w-4" />
                Confirmar Exclusão
              </h2>
              <button
                type="button"
                disabled={excluindo}
                onClick={() => setEnsaioParaExcluir(null)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="px-5 py-5 text-center">
              <p className="text-sm text-slate-600">Tem certeza que deseja excluir este ensaio?</p>
              <div className="mt-2 text-base font-extrabold text-rose-600">
                {ensaioParaExcluir.tipo_nome}
              </div>
              <p className="mt-1 font-mono text-xs text-slate-500">
                OS {ensaioParaExcluir.os_numero} • {ensaioParaExcluir.maquina_serie}
              </p>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={excluindo}
                onClick={() => setEnsaioParaExcluir(null)}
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
