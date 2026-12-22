import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ClipboardList,
  Cpu,
  Factory,
  Trash2,
} from 'lucide-react'
import type { MaquinaItem } from '../types'
import {
  formatNumber,
  type SortDirection,
  type SortField,
  type ViewMode,
} from './useMaquinasCatalogo'

interface ResultadosMaquinasProps {
  maquinasFiltradas: MaquinaItem[]
  viewMode: ViewMode
  temFiltroAtivo: boolean
  onLimparFiltros: () => void
  sortField: SortField
  sortDir: SortDirection
  onSort: (field: SortField) => void
  onSolicitarExclusao: (m: MaquinaItem) => void
}

function formatarPotencia(maquina: MaquinaItem): string {
  if (maquina.potencia_kw != null) return `${formatNumber(maquina.potencia_kw)} kW`
  if (maquina.potencia_kva != null) return `${formatNumber(maquina.potencia_kva)} kVA`
  return '—'
}

export function ResultadosMaquinas({
  maquinasFiltradas,
  viewMode,
  temFiltroAtivo,
  onLimparFiltros,
  sortField,
  sortDir,
  onSort,
  onSolicitarExclusao,
}: ResultadosMaquinasProps) {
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

  if (maquinasFiltradas.length === 0) {
    return (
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
            onClick={onLimparFiltros}
            className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Limpar filtros
          </button>
        )}
      </div>
    )
  }

  if (viewMode === 'table') {
    return (
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-3.5">
                  <button
                    type="button"
                    onClick={() => onSort('numero_serie')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Máquina / Nº Série {renderSortIcon('numero_serie')}
                  </button>
                </th>
                <th className="px-4 py-3.5">
                  <button
                    type="button"
                    onClick={() => onSort('cliente_nome')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Cliente Proprietário {renderSortIcon('cliente_nome')}
                  </button>
                </th>
                <th className="px-4 py-3.5">
                  <button
                    type="button"
                    onClick={() => onSort('local_instalacao')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Instalação / TAG {renderSortIcon('local_instalacao')}
                  </button>
                </th>
                <th className="px-4 py-3.5 text-right">
                  <button
                    type="button"
                    onClick={() => onSort('potencia_kva')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Potência {renderSortIcon('potencia_kva')}
                  </button>
                </th>
                <th className="px-4 py-3.5 text-right">
                  <button
                    type="button"
                    onClick={() => onSort('numero_polos')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Polos {renderSortIcon('numero_polos')}
                  </button>
                </th>
                <th className="px-4 py-3.5 text-right">
                  <button
                    type="button"
                    onClick={() => onSort('rotacao_rpm')}
                    className="inline-flex items-center gap-1.5 hover:text-slate-900"
                  >
                    Rotação [rpm] {renderSortIcon('rotacao_rpm')}
                  </button>
                </th>
                <th className="px-4 py-3.5 text-center">
                  <button
                    type="button"
                    onClick={() => onSort('total_os')}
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
                    {formatarPotencia(m)}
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
                        onClick={() => onSolicitarExclusao(m)}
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
    )
  }

  return (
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
                  {formatarPotencia(m)}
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
              onClick={() => onSolicitarExclusao(m)}
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-rose-600 hover:bg-rose-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Excluir
            </button>
          </div>
        </div>
      ))}
    </section>
  )
}
