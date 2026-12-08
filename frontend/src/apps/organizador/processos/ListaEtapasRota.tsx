import React from 'react'
import {
  ArrowDown,
  ArrowUp,
  BookCopy,
  Calendar,
  Clock,
  ExternalLink,
  Pencil,
  Plus,
  Trash2,
  Wrench,
} from 'lucide-react'
import type { EtapaRotaItem, StatusEtapa } from './types'

const STATUS_BADGE_CLASS: Record<StatusEtapa, string> = {
  prevista: 'border-slate-200 bg-slate-100 text-slate-700',
  em_andamento: 'border-blue-200 bg-blue-50 text-blue-700',
  concluida: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  dispensada: 'border-amber-200 bg-amber-50 text-amber-800',
}

interface Props {
  etapas: EtapaRotaItem[]
  quantidadeReferencia: number
  totalModelos: number
  podeGerenciarCatalogo: boolean
  urlAdminCatalogo: string
  salvando: boolean
  onAbrirNovoCatalogo: () => void
  onAbrirModelos: () => void
  onAdicionarEtapa: () => void
  onEditarEtapa: (etapa: EtapaRotaItem) => void
  onRemoverEtapa: (etapa: EtapaRotaItem) => void
  onMoverEtapa: (index: number, direcao: -1 | 1) => void
  onMudarStatusEtapa: (etapa: EtapaRotaItem, novoStatus: StatusEtapa) => void
}

export const ListaEtapasRota: React.FC<Props> = ({
  etapas,
  quantidadeReferencia,
  totalModelos,
  podeGerenciarCatalogo,
  urlAdminCatalogo,
  salvando,
  onAbrirNovoCatalogo,
  onAbrirModelos,
  onAdicionarEtapa,
  onEditarEtapa,
  onRemoverEtapa,
  onMoverEtapa,
  onMudarStatusEtapa,
}) => {
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
          Sequência de Etapas ({etapas.length})
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {podeGerenciarCatalogo && (
            <>
              <button
                type="button"
                onClick={onAbrirNovoCatalogo}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Plus className="h-3.5 w-3.5" />
                Novo no Catálogo
              </button>
              {urlAdminCatalogo && (
                <a
                  href={urlAdminCatalogo}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100"
                  title="Gerenciar catálogo de processos no Admin"
                >
                  <ExternalLink className="h-3 w-3" />
                  Admin Catálogo
                </a>
              )}
            </>
          )}
          <button
            type="button"
            onClick={onAbrirModelos}
            className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
          >
            <BookCopy className="h-3.5 w-3.5" />
            Modelos de Rota ({totalModelos})
          </button>
          <button
            type="button"
            onClick={onAdicionarEtapa}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-indigo-700"
          >
            <Plus className="h-3.5 w-3.5" />
            Adicionar Etapa
          </button>
        </div>
      </div>

      {etapas.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-10 text-center">
          <Wrench className="mx-auto h-7 w-7 text-slate-400" />
          <p className="mt-2 text-xs font-semibold text-slate-700">
            Nenhuma etapa cadastrada para este item ainda.
          </p>
          <p className="mt-1 text-[11px] text-slate-500">
            Crie a rota manualmente adicionando etapas ou aplique um modelo reutilizável como ponto de partida.
          </p>
          <div className="mt-3 flex flex-wrap justify-center gap-2">
            <button
              type="button"
              onClick={onAdicionarEtapa}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-700"
            >
              <Plus className="h-3.5 w-3.5" />
              Adicionar Primeira Etapa
            </button>
            <button
              type="button"
              onClick={onAbrirModelos}
              className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-3.5 py-2 text-xs font-bold text-indigo-700 hover:bg-indigo-50"
            >
              <BookCopy className="h-3.5 w-3.5" />
              Usar / Criar Modelo
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2">
          {etapas.map((etapa, idx) => {
            const dispensada = etapa.status === 'dispensada'
            return (
              <div
                key={etapa.id}
                className={`rounded-xl border px-3.5 py-3 transition ${
                  dispensada
                    ? 'border-amber-200 bg-amber-50/40 opacity-80'
                    : 'border-slate-200 bg-white hover:border-slate-300'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex min-w-0 flex-1 items-start gap-2.5">
                    <div className="flex flex-col items-center gap-0.5 pt-0.5">
                      <button
                        type="button"
                        disabled={salvando || idx === 0}
                        onClick={() => onMoverEtapa(idx, -1)}
                        className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-25"
                        title="Mover para cima"
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <span className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                        #{etapa.ordem}
                      </span>
                      <button
                        type="button"
                        disabled={salvando || idx === etapas.length - 1}
                        onClick={() => onMoverEtapa(idx, 1)}
                        className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-25"
                        title="Mover para baixo"
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                    </div>

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <strong
                          className={`text-xs font-bold ${
                            dispensada ? 'text-slate-500 line-through' : 'text-slate-900'
                          }`}
                        >
                          {etapa.nome}
                        </strong>
                        {etapa.processo_catalogo_categoria && (
                          <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                            {etapa.processo_catalogo_categoria}
                          </span>
                        )}
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                            etapa.tipo_execucao === 'terceiros'
                              ? 'bg-amber-100 text-amber-800'
                              : 'bg-sky-100 text-sky-800'
                          }`}
                        >
                          {etapa.tipo_execucao_display}
                        </span>
                        {etapa.opcional && (
                          <span className="rounded border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700">
                            Opcional
                          </span>
                        )}
                      </div>

                      {etapa.descricao && (
                        <p className="mt-1 whitespace-pre-line text-[11.5px] leading-relaxed text-slate-600">
                          {etapa.descricao}
                        </p>
                      )}

                      <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                        {etapa.tipo_execucao === 'terceiros' ? (
                          <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono font-semibold text-amber-900">
                            <Calendar className="h-3 w-3 text-amber-600" />
                            {etapa.prazo_estimado_formatado ||
                              `${etapa.prazo_estimado_dias ?? 0} dias úteis`}
                            <span className="font-sans text-[10px] font-medium text-amber-700">
                              (Prazo externo / envio)
                            </span>
                          </span>
                        ) : (
                          <>
                            <span className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono font-semibold text-slate-800">
                              <Clock className="h-3 w-3 text-slate-500" />
                              {etapa.tempo_estimado_formatado}
                              <span className="font-sans text-[10px] font-medium text-slate-500">
                                ({etapa.base_tempo_display})
                              </span>
                            </span>
                            {!dispensada && quantidadeReferencia > 1 && (
                              <span className="font-mono text-[11px] font-bold text-indigo-700">
                                Total ({quantidadeReferencia} un.):{' '}
                                {etapa.tempo_total_calculado_formatado}
                              </span>
                            )}
                          </>
                        )}
                        {dispensada && (
                          <span className="text-[10.5px] italic text-amber-800">
                            Dispensada — não entra no total da rota
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-1.5">
                    <select
                      disabled={salvando}
                      value={etapa.status}
                      onChange={(e) => onMudarStatusEtapa(etapa, e.target.value as StatusEtapa)}
                      className={`rounded-lg border px-2 py-1 text-[11px] font-bold ${
                        STATUS_BADGE_CLASS[etapa.status]
                      }`}
                    >
                      {etapa.transicoes_permitidas.map((op) => (
                        <option key={op.value} value={op.value}>
                          {op.label}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      disabled={salvando}
                      onClick={() => onEditarEtapa(etapa)}
                      className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-100"
                      title="Editar etapa"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      disabled={salvando}
                      onClick={() => onRemoverEtapa(etapa)}
                      className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                      title="Remover etapa"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </>
  )
}
