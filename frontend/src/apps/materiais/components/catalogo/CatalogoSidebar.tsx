import type { FamiliaComContagem } from '../../hooks/catalogo/useMateriaisCatalogo'

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

interface CatalogoSidebarProps {
  familiasComContagem: FamiliaComContagem[]
  totalBaseSidebar: number
  tipoFiltro: string
  onSelecionarTipo: (tipo: string) => void
}

export function CatalogoSidebar({
  familiasComContagem,
  totalBaseSidebar,
  tipoFiltro,
  onSelecionarTipo,
}: CatalogoSidebarProps) {
  return (
    <aside className="lg:col-span-3 xl:col-span-2">
      <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm lg:sticky lg:top-4">
        <div className="mb-2.5 flex items-center justify-between px-2">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Tipos
          </span>
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-600">
            {intFmt.format(totalBaseSidebar)}
          </span>
        </div>

        <nav className="flex flex-row gap-1.5 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
          <button
            type="button"
            onClick={() => onSelecionarTipo('')}
            className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
              !tipoFiltro
                ? 'bg-rose-600 text-white shadow-xs'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <span>Todos os materiais</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                !tipoFiltro ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
              }`}
            >
              {intFmt.format(totalBaseSidebar)}
            </span>
          </button>

          {familiasComContagem.map((fam) => {
            const ativo = tipoFiltro === fam.codigo
            return (
              <button
                key={fam.codigo}
                type="button"
                onClick={() => onSelecionarTipo(ativo ? '' : fam.codigo)}
                className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                  ativo
                    ? 'bg-rose-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                <span className="truncate">{fam.label}</span>
                <span
                  className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${
                    ativo ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  {fam.total}
                </span>
              </button>
            )
          })}
        </nav>
      </div>
    </aside>
  )
}
