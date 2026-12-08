import type { RefObject } from 'react'
import { Calendar, Search, X } from 'lucide-react'
import type { ModoBusca } from '../../../../utils/busca'
import type { ConjuntoNode } from '../../types'
import type { AlertaFiltro, ArquivoFiltro } from '../../utils/documentos'

interface Props {
  searchRef: RefObject<HTMLInputElement | null>
  busca: string
  onChangeBusca: (val: string) => void
  modoBusca: ModoBusca
  onChangeModoBusca: (modo: ModoBusca) => void
  dataEntrega: string
  onChangeDataEntrega: (val: string) => void
  arquivoFiltro: ArquivoFiltro
  onChangeArquivoFiltro: (val: ArquivoFiltro) => void
  prazoFiltro: AlertaFiltro
  onChangePrazoFiltro: (val: AlertaFiltro) => void
  conjuntos: ConjuntoNode[]
  conjuntosSel: Set<string>
  onToggleConjunto: (vv: string) => void
  tiposSel: Set<string>
  onToggleTipo: (tipo: string) => void
  respSel: Set<string>
  onToggleResp: (resp: string) => void
  etapasSel: Set<string>
  onToggleEtapa: (etapa: string) => void
  opcoesFiltros: {
    tipos: Array<[string, number]>
    responsaveis: Array<[string, number]>
    etapas: Array<[string, number]>
    semArquivo: number
    comArquivo: number
  }
  temAlgumFiltro: boolean
  onLimparFiltros: () => void
}

export function FiltrosArvore({
  searchRef,
  busca,
  onChangeBusca,
  modoBusca,
  onChangeModoBusca,
  dataEntrega,
  onChangeDataEntrega,
  arquivoFiltro,
  onChangeArquivoFiltro,
  prazoFiltro,
  onChangePrazoFiltro,
  conjuntos,
  conjuntosSel,
  onToggleConjunto,
  tiposSel,
  onToggleTipo,
  respSel,
  onToggleResp,
  etapasSel,
  onToggleEtapa,
  opcoesFiltros,
  temAlgumFiltro,
  onLimparFiltros,
}: Props) {
  return (
    <aside className="lg:col-span-3">
      <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm lg:sticky lg:top-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-900">Filtros Instantâneos</h2>
          {temAlgumFiltro && (
            <button
              type="button"
              onClick={onLimparFiltros}
              className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-200"
            >
              <X className="h-3 w-3" />
              Limpar
            </button>
          )}
        </div>

        {/* Busca */}
        <div className="space-y-1.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              ref={searchRef}
              type="text"
              value={busca}
              onChange={(e) => onChangeBusca(e.target.value)}
              placeholder={
                modoBusca === 'palavras'
                  ? 'Ex.: estator R01; rotor... (/)'
                  : 'Frase exata... (/)'
              }
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-xs text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />
            {busca && (
              <button
                type="button"
                onClick={() => onChangeBusca('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
          <div className="flex items-center justify-between gap-1">
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[10px] font-semibold">
              <button
                type="button"
                onClick={() => onChangeModoBusca('palavras')}
                className={`rounded-md px-2 py-0.5 transition ${
                  modoBusca === 'palavras'
                    ? 'bg-slate-900 text-white shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Palavras-chave
              </button>
              <button
                type="button"
                onClick={() => onChangeModoBusca('frase')}
                className={`rounded-md px-2 py-0.5 transition ${
                  modoBusca === 'frase'
                    ? 'bg-slate-900 text-white shadow-2xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Frase exata
              </button>
            </div>
            {modoBusca === 'palavras' && (
              <span
                className="text-[10px] text-slate-400"
                title='Espaço = E (todas as palavras) | ";" ou "," = OU (grupos) | "..." = trecho exato'
              >
                espaço=E • ;=OU
              </span>
            )}
          </div>
        </div>

        {/* Entrega Final (Até) */}
        <div>
          <div className="mb-1 flex items-center justify-between">
            <label className="flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <Calendar className="h-3 w-3" />
              Entrega Final (Até)
            </label>
            {dataEntrega && (
              <button
                type="button"
                onClick={() => onChangeDataEntrega('')}
                className="text-[11px] font-semibold text-rose-600 hover:underline"
              >
                Limpar
              </button>
            )}
          </div>
          <input
            type="date"
            value={dataEntrega}
            onChange={(e) => onChangeDataEntrega(e.target.value)}
            className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
          />
        </div>

        {/* Filtro de Arquivos Anexados */}
        <div>
          <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Arquivos Anexados
          </div>
          <div className="space-y-1.5">
            <button
              type="button"
              onClick={() =>
                onChangeArquivoFiltro(arquivoFiltro === 'sem_arquivo' ? '' : 'sem_arquivo')
              }
              className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                arquivoFiltro === 'sem_arquivo'
                  ? 'bg-rose-600 text-white shadow-xs'
                  : 'border border-rose-200 bg-rose-50/70 text-rose-700 hover:bg-rose-100'
              }`}
            >
              <span>Sem nenhum arquivo</span>
              <span
                className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                  arquivoFiltro === 'sem_arquivo'
                    ? 'bg-white/20 text-white'
                    : 'bg-rose-200/70 text-rose-800'
                }`}
              >
                {opcoesFiltros.semArquivo}
              </span>
            </button>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                onClick={() => onChangeArquivoFiltro('')}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  arquivoFiltro === ''
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                }`}
              >
                Todos
              </button>
              <button
                type="button"
                onClick={() =>
                  onChangeArquivoFiltro(arquivoFiltro === 'com_arquivo' ? '' : 'com_arquivo')
                }
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  arquivoFiltro === 'com_arquivo'
                    ? 'bg-emerald-600 text-white'
                    : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                }`}
              >
                Com arquivo ({opcoesFiltros.comArquivo})
              </button>
            </div>
          </div>
        </div>

        {/* Filtro de Prazo */}
        <div>
          <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Alerta de Prazo
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            {(
              [
                { id: '', label: 'Todos' },
                { id: 'green', label: 'No prazo' },
                { id: 'yellow', label: 'Atenção' },
                { id: 'red', label: 'Crítico' },
              ] as const
            ).map((p) => (
              <button
                key={p.id || 'all'}
                type="button"
                onClick={() => onChangePrazoFiltro(p.id)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  prazoFiltro === p.id
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        {/* Conjuntos */}
        {conjuntos.length > 0 && (
          <div>
            <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Conjuntos ({conjuntos.length})
            </div>
            <div className="flex max-h-44 flex-col gap-1 overflow-y-auto pr-1">
              {conjuntos.map((c) => {
                const ativo = conjuntosSel.has(c.acronimo_vv)
                return (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => onToggleConjunto(c.acronimo_vv)}
                    className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                      ativo
                        ? 'bg-blue-600 text-white'
                        : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span className="truncate">
                      <strong>{c.acronimo_vv}</strong> — {c.titulo_1 || 'Sem título'}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Tipo de Documento */}
        {opcoesFiltros.tipos.length > 0 && (
          <div>
            <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Tipo de Documento
            </div>
            <div className="flex flex-wrap gap-1.5">
              {opcoesFiltros.tipos.map(([tipo, count]) => {
                const ativo = tiposSel.has(tipo)
                return (
                  <button
                    key={tipo}
                    type="button"
                    onClick={() => onToggleTipo(tipo)}
                    className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold transition ${
                      ativo
                        ? 'bg-blue-600 text-white'
                        : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span>{tipo}</span>
                    <span
                      className={`rounded-full px-1.5 text-[10px] font-bold ${
                        ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                      }`}
                    >
                      {count}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Responsável */}
        {opcoesFiltros.responsaveis.length > 0 && (
          <div>
            <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Responsável
            </div>
            <div className="flex flex-col gap-1">
              {opcoesFiltros.responsaveis.map(([resp, count]) => {
                const ativo = respSel.has(resp)
                return (
                  <button
                    key={resp}
                    type="button"
                    onClick={() => onToggleResp(resp)}
                    className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                      ativo
                        ? 'bg-blue-600 text-white'
                        : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span className="truncate">{resp}</span>
                    <span
                      className={`rounded-full px-1.5 text-[10px] font-bold ${
                        ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                      }`}
                    >
                      {count}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {/* Etapa / Status */}
        {opcoesFiltros.etapas.length > 0 && (
          <div>
            <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Etapa / Status
            </div>
            <div className="flex flex-col gap-1">
              {opcoesFiltros.etapas.map(([etapa, count]) => {
                const ativo = etapasSel.has(etapa)
                return (
                  <button
                    key={etapa}
                    type="button"
                    onClick={() => onToggleEtapa(etapa)}
                    className={`flex items-center justify-between gap-2 rounded-xl px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                      ativo
                        ? 'bg-blue-600 text-white'
                        : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span className="truncate">{etapa}</span>
                    <span
                      className={`rounded-full px-1.5 text-[10px] font-bold ${
                        ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                      }`}
                    >
                      {count}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}
      </div>
    </aside>
  )
}
