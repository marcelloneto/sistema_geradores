import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Eye,
  Package,
  Pencil,
  Trash2,
} from 'lucide-react'
import type { SortDirection, SortField } from '../../hooks/catalogo/useMateriaisCatalogo'
import type { MaterialItem } from '../../types'

const currencyFmt = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
})
const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

interface TabelaMateriaisProps {
  materiaisFiltradosTotal: number
  materiaisPaginados: MaterialItem[]
  temFiltroAtivo: boolean
  onLimparFiltros: () => void
  selecionados: Set<number>
  todosVisiveisSelecionados: boolean
  onToggleSelecionarTodos: () => void
  onToggleSelecionado: (id: number) => void
  sortField: SortField
  sortDir: SortDirection
  onSort: (field: SortField) => void
  onAbrirPainel: (url: string) => void
  indiceInicio: number
  indiceFim: number
  paginaSegura: number
  totalPaginas: number
  paginasVisiveis: Array<number | 'ellipsis'>
  onPaginaChange: (pagina: number) => void
}

export function TabelaMateriais({
  materiaisFiltradosTotal,
  materiaisPaginados,
  temFiltroAtivo,
  onLimparFiltros,
  selecionados,
  todosVisiveisSelecionados,
  onToggleSelecionarTodos,
  onToggleSelecionado,
  sortField,
  sortDir,
  onSort,
  onAbrirPainel,
  indiceInicio,
  indiceFim,
  paginaSegura,
  totalPaginas,
  paginasVisiveis,
  onPaginaChange,
}: TabelaMateriaisProps) {
  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-rose-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-rose-600" />
    )
  }

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      {materiaisFiltradosTotal === 0 ? (
        <div className="px-6 py-16 text-center">
          <Package className="mx-auto h-10 w-10 text-slate-300" />
          <h3 className="mt-3 text-base font-semibold text-slate-800">
            Nenhum material encontrado
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            {temFiltroAtivo
              ? 'Nenhum material corresponde aos filtros aplicados.'
              : 'Cadastre o primeiro material clicando em "Novo Material".'}
          </p>
          {temFiltroAtivo && (
            <button
              type="button"
              onClick={onLimparFiltros}
              className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Limpar filtros
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="w-9 px-3 py-3">
                    <input
                      type="checkbox"
                      checked={todosVisiveisSelecionados}
                      onChange={onToggleSelecionarTodos}
                      className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                      title="Selecionar todos desta página"
                    />
                  </th>
                  <th className="px-2.5 py-3">
                    <button
                      type="button"
                      onClick={() => onSort('codigo_material')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Código {renderSortIcon('codigo_material')}
                    </button>
                  </th>
                  <th className="px-2.5 py-3">
                    <button
                      type="button"
                      onClick={() => onSort('nome')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Material {renderSortIcon('nome')}
                    </button>
                  </th>
                  <th className="px-2.5 py-3">
                    <button
                      type="button"
                      onClick={() => onSort('tipo_display')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Tipo / Família {renderSortIcon('tipo_display')}
                    </button>
                  </th>
                  <th className="px-2.5 py-3">
                    <button
                      type="button"
                      onClick={() => onSort('fornecedor_nome')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Fornecedor {renderSortIcon('fornecedor_nome')}
                    </button>
                  </th>
                  <th className="px-2.5 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => onSort('preco')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Preço {renderSortIcon('preco')}
                    </button>
                  </th>
                  <th className="px-2.5 py-3">
                    <button
                      type="button"
                      onClick={() => onSort('ativo')}
                      className="inline-flex items-center gap-1 hover:text-slate-900"
                    >
                      Status {renderSortIcon('ativo')}
                    </button>
                  </th>
                  <th className="sticky right-0 bg-slate-50 px-3 py-3 text-right shadow-[-6px_0_8px_-6px_rgba(15,23,42,0.12)]">
                    Ações
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {materiaisPaginados.map((m) => (
                  <tr
                    key={m.id}
                    onClick={() => onAbrirPainel(m.painel_url)}
                    className={`group cursor-pointer transition hover:bg-rose-50/40 ${
                      !m.ativo ? 'bg-slate-50/70 opacity-65' : ''
                    }`}
                  >
                    <td
                      className="px-3 py-2.5"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <input
                        type="checkbox"
                        checked={selecionados.has(m.id)}
                        onChange={() => onToggleSelecionado(m.id)}
                        className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                      />
                    </td>
                    <td className="max-w-[140px] whitespace-nowrap px-2.5 py-2.5">
                      <span
                        className="inline-block max-w-full truncate rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700"
                        title={m.codigo_material || ''}
                      >
                        {m.codigo_material || '—'}
                      </span>
                      {m.ncm && (
                        <div className="mt-1 truncate font-mono text-[11px] text-slate-500">
                          NCM: {m.ncm}
                        </div>
                      )}
                      {m.codigo_fornecedor && (
                        <div
                          className="mt-0.5 truncate font-mono text-[11px] text-slate-400"
                          title={m.codigo_fornecedor}
                        >
                          Ref: {m.codigo_fornecedor}
                        </div>
                      )}
                    </td>
                    <td className="max-w-[240px] px-2.5 py-2.5">
                      <div className="truncate font-semibold text-slate-900" title={m.nome}>
                        {m.nome}
                      </div>
                      {m.descricao && (
                        <div className="truncate text-xs text-slate-400" title={m.descricao}>
                          {m.descricao}
                        </div>
                      )}
                    </td>
                    <td className="max-w-[170px] px-2.5 py-2.5">
                      <span
                        className="inline-block max-w-full truncate rounded-md bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700 ring-1 ring-blue-200/70"
                        title={m.tipo_display}
                      >
                        {m.tipo_display}
                      </span>
                      {m.grupo_material_display && (
                        <div
                          className="mt-1 truncate text-[11px] font-medium text-amber-700"
                          title={m.grupo_material_display}
                        >
                          {m.grupo_material_display}
                        </div>
                      )}
                    </td>
                    <td
                      className="max-w-[175px] px-2.5 py-2.5 text-xs text-slate-700"
                      title={
                        (m.fornecedores_nomes && m.fornecedores_nomes.length > 0
                          ? m.fornecedores_nomes.join(', ')
                          : m.fornecedor_nome) || ''
                      }
                    >
                      <div className="flex items-center gap-1.5">
                        <span className="truncate font-medium text-slate-700">
                          {m.fornecedor_nome || '—'}
                        </span>
                        {(m.total_fornecedores ?? 0) > 1 && (
                          <span
                            className="shrink-0 rounded-full bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700 ring-1 ring-indigo-200"
                            title={`${m.total_fornecedores} fornecedores ativos: ${(
                              m.fornecedores_nomes || []
                            ).join(', ')}`}
                          >
                            +{(m.total_fornecedores ?? 0) - 1}
                          </span>
                        )}
                      </div>
                      {(m.total_fornecedores ?? 0) > 0 ? (
                        <div className="mt-0.5 text-[10px] text-slate-400">
                          {m.total_fornecedores === 1
                            ? '1 fornecedor'
                            : `${m.total_fornecedores} fornecedores`}
                          {(m.total_cotacoes ?? 0) > (m.total_fornecedores ?? 0) &&
                            ` (${m.total_cotacoes} cot.)`}
                        </div>
                      ) : (m.total_cotacoes ?? 0) > 0 ? (
                        <div className="mt-0.5 text-[10px] text-slate-400">
                          {m.total_cotacoes} cotação(ões)
                        </div>
                      ) : null}
                    </td>
                    <td className="whitespace-nowrap px-2.5 py-2.5 text-right font-mono text-xs text-slate-700">
                      {m.preco !== null ? (
                        <div>
                          <div>
                            {currencyFmt.format(m.preco)}
                            {m.unidade_preco && (
                              <span className="text-slate-400"> / {m.unidade_preco}</span>
                            )}
                          </div>
                          {m.data_cotacao && (
                            <div className="mt-0.5 font-sans text-[10px] text-slate-400">
                              Cot. {m.data_cotacao}
                            </div>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-2.5 py-2.5">
                      {m.ativo ? (
                        <span className="inline-flex rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
                          Ativo
                        </span>
                      ) : (
                        <span className="inline-flex rounded-full bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-500 ring-1 ring-slate-200">
                          Inativo
                        </span>
                      )}
                    </td>
                    <td
                      className="sticky right-0 whitespace-nowrap bg-white px-3 py-2.5 text-right shadow-[-6px_0_8px_-6px_rgba(15,23,42,0.10)] group-hover:bg-rose-50/40"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => onAbrirPainel(m.painel_url)}
                          className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                          title="Visualizar"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onAbrirPainel(m.editar_painel_url)}
                          className="rounded-lg border border-rose-200 bg-rose-50 p-1.5 text-rose-700 transition hover:bg-rose-600 hover:text-white"
                          title="Editar"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <a
                          href={m.remover_url}
                          className="rounded-lg border border-slate-200 bg-white p-1.5 text-rose-600 transition hover:border-rose-300 hover:bg-rose-600 hover:text-white"
                          title="Remover"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
            <span className="font-medium text-slate-600">
              Mostrando {intFmt.format(indiceInicio)}–{intFmt.format(indiceFim)} de{' '}
              {intFmt.format(materiaisFiltradosTotal)} material(is) • Página {paginaSegura} de{' '}
              {totalPaginas}
            </span>

            {totalPaginas > 1 && (
              <nav className="flex flex-wrap items-center gap-1" aria-label="Paginação">
                <button
                  type="button"
                  disabled={paginaSegura <= 1}
                  onClick={() => onPaginaChange(Math.max(1, paginaSegura - 1))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                  Anterior
                </button>

                {paginasVisiveis.map((item, idx) =>
                  item === 'ellipsis' ? (
                    <span key={`el-${idx}`} className="px-1.5 text-slate-400">
                      …
                    </span>
                  ) : (
                    <button
                      key={item}
                      type="button"
                      onClick={() => onPaginaChange(item)}
                      className={`min-w-[30px] rounded-lg px-2 py-1.5 text-xs font-semibold transition ${
                        item === paginaSegura
                          ? 'bg-rose-600 text-white shadow-xs'
                          : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      {item}
                    </button>
                  )
                )}

                <button
                  type="button"
                  disabled={paginaSegura >= totalPaginas}
                  onClick={() => onPaginaChange(Math.min(totalPaginas, paginaSegura + 1))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45"
                >
                  Próxima
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </nav>
            )}
          </div>
        </>
      )}
    </section>
  )
}
