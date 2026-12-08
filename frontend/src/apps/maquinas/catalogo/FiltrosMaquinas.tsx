import type { RefObject } from 'react'
import { LayoutGrid, List, Search, X } from 'lucide-react'
import { CountFilterDropdown } from '../../../components/CountFilterDropdown'
import type { ChoiceOption } from '../types'
import type { ViewMode } from './useMaquinasCatalogo'

interface FiltrosMaquinasProps {
  searchInputRef: RefObject<HTMLInputElement | null>
  busca: string
  onBuscaChange: (valor: string) => void
  clienteFiltro: string
  onClienteChange: (valor: string) => void
  clientesComContagem: { options: Array<{ value: string; label: string; count: number }>; total: number }
  tipoPlantaFiltro: string
  onTipoPlantaChange: (valor: string) => void
  tiposPlanta: ChoiceOption[]
  tipoFiltro: string
  onTipoChange: (valor: string) => void
  tiposMaquina: ChoiceOption[]
  viewMode: ViewMode
  onViewModeChange: (mode: ViewMode) => void
  temFiltroAtivo: boolean
  onLimparFiltros: () => void
}

export function FiltrosMaquinas({
  searchInputRef,
  busca,
  onBuscaChange,
  clienteFiltro,
  onClienteChange,
  clientesComContagem,
  tipoPlantaFiltro,
  onTipoPlantaChange,
  tiposPlanta,
  tipoFiltro,
  onTipoChange,
  tiposMaquina,
  viewMode,
  onViewModeChange,
  temFiltroAtivo,
  onLimparFiltros,
}: FiltrosMaquinasProps) {
  return (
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
              onChange={(e) => onBuscaChange(e.target.value)}
              placeholder="Nº de série, cliente, usina/planta, TAG... (atalho /)"
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
            />
            {busca && (
              <button
                type="button"
                onClick={() => onBuscaChange('')}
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
            onChange={onClienteChange}
          />
        </div>

        <div className="md:col-span-2">
          <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
            Tipo de Planta
          </label>
          <select
            value={tipoPlantaFiltro}
            onChange={(e) => onTipoPlantaChange(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
          >
            <option value="">Todas</option>
            {tiposPlanta.map((tp) => (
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
            onChange={(e) => onTipoChange(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-sm text-slate-900 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
          >
            <option value="">Todos</option>
            {tiposMaquina.map((t) => (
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
              onClick={() => onViewModeChange('table')}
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
              onClick={() => onViewModeChange('cards')}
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
            onClick={onLimparFiltros}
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
              onClick={() => onBuscaChange('')}
              className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
            >
              Busca: “{busca.trim()}” <X className="h-3 w-3" />
            </button>
          )}
          {clienteFiltro && (
            <button
              type="button"
              onClick={() => onClienteChange('')}
              className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
            >
              Cliente: {clienteFiltro} <X className="h-3 w-3" />
            </button>
          )}
          {tipoFiltro && (
            <button
              type="button"
              onClick={() => onTipoChange('')}
              className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
            >
              Tipo: {tipoFiltro} <X className="h-3 w-3" />
            </button>
          )}
        </div>
      )}
    </section>
  )
}
