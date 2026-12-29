import type { RefObject } from 'react'
import { Layers, List, Search, X } from 'lucide-react'
import { CountFilterDropdown } from '../../../../components/CountFilterDropdown'

interface OpcaoContagem {
  value: string
  label: string
  count: number
}

interface FiltrosCatalogoProps {
  searchInputRef: RefObject<HTMLInputElement | null>
  busca: string
  onBuscaChange: (valor: string) => void
  tipoFiltro: string
  onLimparTipo: () => void
  labelFamiliaAtiva: string
  grupoMaterialFiltro: string
  onGrupoMaterialChange: (valor: string) => void
  labelGrupoMaterialAtivo: string
  gruposMateriaisComContagem: { options: OpcaoContagem[]; total: number }
  fornecedorFiltro: string
  onFornecedorChange: (valor: string) => void
  nomeFornecedorAtivo: string
  fornecedoresComContagem: { options: OpcaoContagem[]; total: number }
  statusFiltro: string
  onStatusChange: (valor: string) => void
  agruparPorModelo: boolean
  onAgruparPorModeloChange: (valor: boolean) => void
  temFiltroAtivo: boolean
  onLimparFiltros: () => void
}

export function FiltrosCatalogo({
  searchInputRef,
  busca,
  onBuscaChange,
  tipoFiltro,
  onLimparTipo,
  labelFamiliaAtiva,
  grupoMaterialFiltro,
  onGrupoMaterialChange,
  labelGrupoMaterialAtivo,
  gruposMateriaisComContagem,
  fornecedorFiltro,
  onFornecedorChange,
  nomeFornecedorAtivo,
  fornecedoresComContagem,
  statusFiltro,
  onStatusChange,
  agruparPorModelo,
  onAgruparPorModeloChange,
  temFiltroAtivo,
  onLimparFiltros,
}: FiltrosCatalogoProps) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
        <div className="md:col-span-4">
          <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
            Buscar por código, nome, especificação ou fornecedor
          </label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              ref={searchInputRef}
              type="text"
              value={busca}
              onChange={(e) => onBuscaChange(e.target.value)}
              placeholder="Ex.: FIX-PA-M12, CHAPA, Nomex... (/)"
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 placeholder:text-slate-400 focus:border-rose-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-rose-500/20"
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
            label="Família"
            allLabel="Todas as famílias"
            allCount={gruposMateriaisComContagem.total}
            value={grupoMaterialFiltro}
            options={gruposMateriaisComContagem.options}
            accent="rose"
            onChange={onGrupoMaterialChange}
          />
        </div>

        <div className="md:col-span-2">
          <CountFilterDropdown
            label="Fornecedor"
            allLabel="Todos"
            allCount={fornecedoresComContagem.total}
            value={fornecedorFiltro}
            options={fornecedoresComContagem.options}
            accent="rose"
            onChange={onFornecedorChange}
          />
        </div>

        <div className="md:col-span-2">
          <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
            Status
          </label>
          <select
            value={statusFiltro}
            onChange={(e) => onStatusChange(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-rose-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-rose-500/20"
          >
            <option value="">Todos</option>
            <option value="ativos">Somente Ativos</option>
            <option value="inativos">Somente Inativos</option>
          </select>
        </div>

        <div className="flex items-end md:col-span-1">
          <button
            type="button"
            onClick={onLimparFiltros}
            disabled={!temFiltroAtivo}
            className="inline-flex w-full items-center justify-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45"
            title="Limpar filtros"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <div className="flex flex-wrap items-center gap-2">
          {temFiltroAtivo ? (
            <>
              <span className="text-xs font-medium text-slate-500">Filtros ativos:</span>
              {tipoFiltro && (
                <button
                  type="button"
                  onClick={onLimparTipo}
                  className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                >
                  Tipo: {labelFamiliaAtiva} <X className="h-3 w-3" />
                </button>
              )}
              {grupoMaterialFiltro && (
                <button
                  type="button"
                  onClick={() => onGrupoMaterialChange('')}
                  className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800 hover:bg-amber-100"
                >
                  Família: {labelGrupoMaterialAtivo} <X className="h-3 w-3" />
                </button>
              )}
              {busca.trim() && (
                <button
                  type="button"
                  onClick={() => onBuscaChange('')}
                  className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                >
                  Busca: “{busca.trim()}” <X className="h-3 w-3" />
                </button>
              )}
              {fornecedorFiltro && (
                <button
                  type="button"
                  onClick={() => onFornecedorChange('')}
                  className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                >
                  Fornecedor: {nomeFornecedorAtivo} <X className="h-3 w-3" />
                </button>
              )}
              {statusFiltro && (
                <button
                  type="button"
                  onClick={() => onStatusChange('')}
                  className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Status: {statusFiltro} <X className="h-3 w-3" />
                </button>
              )}
            </>
          ) : (
            <span className="text-xs text-slate-400">Visualização do catálogo</span>
          )}
        </div>

        <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-xs font-semibold">
          <button
            type="button"
            onClick={() => onAgruparPorModeloChange(false)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 transition ${
              !agruparPorModelo
                ? 'bg-white text-slate-900 shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <List className="h-3.5 w-3.5" />
            Lista
          </button>
          <button
            type="button"
            onClick={() => onAgruparPorModeloChange(true)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 transition ${
              agruparPorModelo
                ? 'bg-rose-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Layers className="h-3.5 w-3.5" />
            Agrupar por modelo
          </button>
        </div>
      </div>
    </section>
  )
}
