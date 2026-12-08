import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Pause,
  Play,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import type { EtapaPCP, RecursoPCP } from '../types'
import {
  badgePrioridadeClasses,
  badgeSituacaoClasses,
  calcularMinutosDecorridos,
  formatarHorasDecimais,
  formatarMinutos,
  statusVivoMeta,
} from '../utils'

interface Props {
  recurso: RecursoPCP | null
  etapasPorId: Map<number, EtapaPCP>
  agoraMs: number
  podePlanejar: boolean
  podeApontar: boolean
  onClose: () => void
  onAlocarEtapa: (etapa: EtapaPCP) => void
  onIniciarEtapa: (etapa: EtapaPCP) => void
  onPausarEtapa: (etapa: EtapaPCP) => void
  onConcluirEtapa: (etapa: EtapaPCP) => void
}

export function FilaRecursoDrawer({
  recurso,
  etapasPorId,
  agoraMs,
  podePlanejar,
  podeApontar,
  onClose,
  onAlocarEtapa,
  onIniciarEtapa,
  onPausarEtapa,
  onConcluirEtapa,
}: Props) {
  if (!recurso) return null

  const meta = statusVivoMeta(recurso.status_vivo)
  const filaEtapas = recurso.fila_etapas_ids
    .map((id) => etapasPorId.get(id))
    .filter((e): e is EtapaPCP => e !== undefined && e.situacao_execucao !== 'em_execucao')

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/45 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-xl flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <div className="flex items-center gap-2">
              <span className={`h-2.5 w-2.5 rounded-full ${meta.dot}`} />
              <h3 className="text-base font-bold text-slate-900">{recurso.nome}</h3>
              <span
                className={`rounded-full border px-2 py-0.5 text-[11px] font-bold ${meta.badge}`}
              >
                {meta.label}
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              {recurso.setor_nome} • {recurso.tipo_recurso_display} • Capacidade:{' '}
              {formatarHorasDecimais(recurso.capacidade_diaria_min)}/dia (
              {formatarHorasDecimais(recurso.capacidade_semanal_min)}/sem.)
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Corpo */}
        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {/* Em execução agora */}
          <section>
            <h4 className="mb-2 text-xs font-bold uppercase tracking-wider text-blue-700">
              Em Execução Agora ({recurso.apontamentos_ativos.length})
            </h4>
            {recurso.apontamentos_ativos.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                Nenhum serviço em execução nesta máquina no momento.
              </div>
            ) : (
              <div className="space-y-2.5">
                {recurso.apontamentos_ativos.map((ap) => {
                  const etapa = etapasPorId.get(ap.etapa_id)
                  const decorridos = calcularMinutosDecorridos(ap.inicio_em, agoraMs)
                  return (
                    <div
                      key={ap.id}
                      className="rounded-xl border border-blue-200 bg-blue-50/70 p-3.5 text-xs"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-bold text-blue-950">
                            {ap.os_numero} — {ap.etapa_nome}
                          </div>
                          <div className="mt-0.5 text-slate-600">{ap.alvo_label}</div>
                          <div className="mt-1 text-[11px] text-slate-500">
                            Tipo: {ap.tipo_evento_display} • Peças:{' '}
                            <strong>
                              {ap.quantidade_produzida_acumulada}/{ap.quantidade_planejada} un.
                            </strong>
                            {ap.quantidade_meta_execucao
                              ? ` (meta exec.: ${ap.quantidade_meta_execucao})`
                              : ''}
                            {ap.funcionario_nome
                              ? ` • ${ap.funcionario_nome}${ap.funcionario_cargo ? ` (${ap.funcionario_cargo})` : ''}`
                              : ap.operador_nome
                                ? ` • Op.: ${ap.operador_nome}`
                                : ''}
                          </div>
                        </div>
                        <span className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2 py-1 font-mono text-xs font-bold text-white">
                          <Clock className="h-3.5 w-3.5" />
                          {formatarMinutos(decorridos)}
                        </span>
                      </div>

                      {podeApontar && etapa && (
                        <div className="mt-3 flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => onPausarEtapa(etapa)}
                            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-50"
                          >
                            <Pause className="h-3.5 w-3.5" />
                            Pausar / Bloquear
                          </button>
                          <button
                            type="button"
                            onClick={() => onConcluirEtapa(etapa)}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Concluir Etapa
                          </button>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </section>

          {/* Fila programada */}
          <section>
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Fila Programada ({filaEtapas.length})
              </h4>
              <span className="text-xs font-semibold text-slate-500">
                Carga total: {formatarHorasDecimais(recurso.carga_programada_min)} (
                {recurso.taxa_ocupacao_semanal_pct}%)
              </span>
            </div>

            {filaEtapas.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                Nenhuma etapa aguardando na fila desta máquina.
              </div>
            ) : (
              <div className="space-y-2.5">
                {filaEtapas.map((et, idx) => (
                  <div
                    key={et.etapa_id}
                    className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-2xs"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                            Pos. {idx + 1}
                          </span>
                          <span className="font-bold text-slate-900">
                            {et.os_numero} • #{et.ordem} {et.nome}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${badgePrioridadeClasses(
                              et.prioridade
                            )}`}
                          >
                            {et.prioridade_display}
                          </span>
                        </div>
                        <p className="mt-1 text-slate-600">{et.alvo_caminho}</p>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                          <span
                            className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${badgeSituacaoClasses(
                              et.situacao_execucao
                            )}`}
                          >
                            {et.situacao_execucao_display}
                          </span>
                          <span>
                            Peças:{' '}
                            <strong>
                              {et.quantidade_produzida_total}/{et.quantidade_planejada} un.
                            </strong>
                          </span>
                          <span>Restante: {formatarMinutos(et.tempo_previsto_restante_min)}</span>
                          {et.funcionario_responsavel_nome && (
                            <span>Op.: {et.funcionario_responsavel_nome}</span>
                          )}
                        </div>
                        {et.etapa_anterior_pendente && (
                          <div className="mt-1.5 inline-flex items-center gap-1 rounded bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                            <AlertTriangle className="h-3 w-3" />
                            Pré-requisito pendente: {et.etapas_anteriores_pendentes.join(', ')}
                          </div>
                        )}
                        {et.motivo_bloqueio_ou_pausa && (
                          <div className="mt-1 text-[11px] text-rose-700">
                            Motivo: {et.motivo_bloqueio_ou_pausa}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="mt-2.5 flex items-center gap-2 border-t border-slate-100 pt-2.5">
                      {podeApontar && (
                        <button
                          type="button"
                          onClick={() => onIniciarEtapa(et)}
                          className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-blue-700"
                        >
                          <Play className="h-3 w-3" />
                          {et.situacao_execucao === 'pausada' ? 'Retomar' : 'Iniciar na máquina'}
                        </button>
                      )}
                      {podePlanejar && (
                        <button
                          type="button"
                          onClick={() => onAlocarEtapa(et)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                        >
                          <SlidersHorizontal className="h-3 w-3" />
                          Reprogramar
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}
