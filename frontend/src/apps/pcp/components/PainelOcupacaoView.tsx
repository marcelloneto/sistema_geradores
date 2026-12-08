import { useMemo, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Layers,
  Pause,
  Play,
  Wrench,
} from 'lucide-react'
import type { EtapaPCP, RecursoPCP, ResumoPCP, SetorPCP } from '../types'
import { MapaOcupacaoVisual } from './MapaOcupacaoVisual'
import {
  calcularMinutosDecorridos,
  corSetorAccent,
  formatarHorasDecimais,
  formatarMinutos,
  statusVivoMeta,
} from '../utils'

interface Props {
  setores: SetorPCP[]
  resumo: ResumoPCP
  etapasPorId: Map<number, EtapaPCP>
  agoraMs: number
  podeApontar: boolean
  podeGerenciarRecursos: boolean
  onSelecionarRecurso: (recurso: RecursoPCP) => void
  onPausarEtapa: (etapa: EtapaPCP) => void
  onConcluirEtapa: (etapa: EtapaPCP) => void
  onAlternarManutencao: (recurso: RecursoPCP) => void
}

export function PainelOcupacaoView({
  setores,
  resumo,
  etapasPorId,
  agoraMs,
  podeApontar,
  podeGerenciarRecursos,
  onSelecionarRecurso,
  onPausarEtapa,
  onConcluirEtapa,
  onAlternarManutencao,
}: Props) {
  const [filtroSetorId, setFiltroSetorId] = useState<string>('todos')
  const [apenasOcupadasOuGargalo, setApenasOcupadasOuGargalo] = useState(false)

  const setoresVisiveis = useMemo(() => {
    return setores
      .filter((s) => filtroSetorId === 'todos' || String(s.id) === filtroSetorId)
      .map((s) => ({
        ...s,
        recursos: apenasOcupadasOuGargalo
          ? s.recursos.filter(
              (r) =>
                r.status_vivo === 'em_execucao' ||
                r.status_vivo === 'manutencao' ||
                r.sobrecarregado ||
                r.fila_count > 0
            )
          : s.recursos,
      }))
      .filter((s) => !apenasOcupadasOuGargalo || s.recursos.length > 0)
  }, [setores, filtroSetorId, apenasOcupadasOuGargalo])

  return (
    <div className="space-y-6">
      {/* Mapa visual de ocupação por setor e fila proporcional por máquina */}
      <MapaOcupacaoVisual
        setores={setores}
        resumo={resumo}
        filtroSetorId={filtroSetorId}
        onSelecionarSetor={setFiltroSetorId}
        onSelecionarRecurso={onSelecionarRecurso}
      />

      {/* Filtros rápidos do painel de ocupação */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-2xs">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setFiltroSetorId('todos')}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
              filtroSetorId === 'todos'
                ? 'bg-slate-900 text-white'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            Todos os setores ({setores.length})
          </button>
          {setores.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setFiltroSetorId(String(s.id))}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold transition ${
                filtroSetorId === String(s.id)
                  ? 'bg-slate-900 text-white'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${corSetorAccent(s.cor_badge)}`} />
              {s.nome}
              {s.em_execucao_count > 0 && (
                <span className="rounded-full bg-blue-100 px-1.5 py-0.2 text-[10px] font-bold text-blue-700">
                  {s.em_execucao_count}
                </span>
              )}
            </button>
          ))}
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-600">
          <input
            type="checkbox"
            checked={apenasOcupadasOuGargalo}
            onChange={(e) => setApenasOcupadasOuGargalo(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
          />
          Apenas com fila, em execução ou manutenção
        </label>
      </div>

      {setoresVisiveis.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          Nenhuma máquina ou posto corresponde ao filtro selecionado.
        </div>
      ) : (
        setoresVisiveis.map((setor) => (
          <section
            key={setor.id}
            className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xs"
          >
            {/* Cabeçalho do setor */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/80 px-5 py-3.5">
              <div className="flex items-center gap-3">
                <span className={`h-3.5 w-3.5 rounded-full ${corSetorAccent(setor.cor_badge)}`} />
                <div>
                  <h3 className="text-base font-bold text-slate-900">{setor.nome}</h3>
                  <p className="text-xs text-slate-500">
                    {setor.total_recursos} recurso{setor.total_recursos === 1 ? '' : 's'} •{' '}
                    <span className="font-semibold text-blue-700">
                      {setor.em_execucao_count} em execução
                    </span>{' '}
                    •{' '}
                    <span className="font-semibold text-emerald-700">
                      {setor.livres_count} livres
                    </span>
                    {setor.manutencao_count > 0 && (
                      <>
                        {' '}
                        •{' '}
                        <span className="font-semibold text-rose-700">
                          {setor.manutencao_count} manutenção
                        </span>
                      </>
                    )}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3 text-xs">
                <div className="text-right">
                  <div className="font-semibold text-slate-700">
                    Carga: {formatarHorasDecimais(setor.carga_programada_min)} /{' '}
                    {formatarHorasDecimais(setor.capacidade_semanal_min)} sem.
                  </div>
                  <div className="mt-1 h-1.5 w-36 overflow-hidden rounded-full bg-slate-200">
                    <div
                      className={`h-full rounded-full transition-all ${
                        setor.taxa_ocupacao_semanal_pct > 100
                          ? 'bg-rose-500'
                          : setor.taxa_ocupacao_semanal_pct >= 80
                            ? 'bg-amber-500'
                            : 'bg-blue-500'
                      }`}
                      style={{ width: `${Math.min(100, setor.taxa_ocupacao_semanal_pct)}%` }}
                    />
                  </div>
                </div>
                <span
                  className={`rounded-lg px-2 py-1 font-mono text-xs font-bold ${
                    setor.taxa_ocupacao_semanal_pct > 100
                      ? 'bg-rose-100 text-rose-700'
                      : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {setor.taxa_ocupacao_semanal_pct}%
                </span>
              </div>
            </div>

            {/* Grade de máquinas/recursos */}
            <div className="grid grid-cols-1 gap-4 p-4 md:grid-cols-2 xl:grid-cols-3">
              {setor.recursos.map((recurso) => {
                const meta = statusVivoMeta(recurso.status_vivo)
                return (
                  <div
                    key={recurso.id}
                    className={`flex flex-col justify-between rounded-xl border bg-white p-4 transition hover:shadow-md ${meta.cardBorder}`}
                  >
                    <div>
                      {/* Topo do card da máquina */}
                      <div className="flex items-start justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => onSelecionarRecurso(recurso)}
                          className="text-left group"
                        >
                          <div className="flex items-center gap-2">
                            <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${meta.dot}`} />
                            <h4 className="text-sm font-bold text-slate-900 group-hover:text-blue-700">
                              {recurso.nome}
                            </h4>
                          </div>
                          <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                            <span>{recurso.tipo_recurso_display}</span>
                            {recurso.permite_execucao_simultanea && (
                              <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-600">
                                Lote / Simultâneo
                              </span>
                            )}
                          </div>
                        </button>

                        <span
                          className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-[11px] font-bold ${meta.badge}`}
                        >
                          {meta.label}
                        </span>
                      </div>

                      {/* Serviço(s) em execução agora */}
                      {recurso.apontamentos_ativos.length > 0 ? (
                        <div className="mt-3 space-y-2">
                          {recurso.apontamentos_ativos.map((ap) => {
                            const etapaObj = etapasPorId.get(ap.etapa_id)
                            const decorridos = calcularMinutosDecorridos(ap.inicio_em, agoraMs)
                            return (
                              <div
                                key={ap.id}
                                className="rounded-lg border border-blue-200 bg-blue-50/70 p-2.5 text-xs"
                              >
                                <div className="flex items-center justify-between gap-2">
                                  <span className="font-bold text-blue-900">
                                    {ap.os_numero} • {ap.etapa_nome}
                                  </span>
                                  <span className="inline-flex items-center gap-1 rounded bg-blue-600 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                                    <Clock className="h-3 w-3" />
                                    {formatarMinutos(decorridos)}
                                  </span>
                                </div>
                                <p className="mt-0.5 truncate text-[11px] text-slate-600">
                                  {ap.alvo_label}
                                </p>
                                <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                                  <span className="rounded bg-white/80 px-1.5 py-0.5 font-mono font-bold text-blue-800">
                                    Peças: {ap.quantidade_produzida_acumulada}/{ap.quantidade_planejada} un.
                                    {ap.quantidade_meta_execucao
                                      ? ` (meta exec.: ${ap.quantidade_meta_execucao})`
                                      : ''}
                                  </span>
                                  {(ap.funcionario_nome || ap.operador_nome) && (
                                    <span className="truncate font-semibold text-slate-700">
                                      {ap.funcionario_nome
                                        ? `${ap.funcionario_nome}${ap.funcionario_cargo ? ` (${ap.funcionario_cargo})` : ''}`
                                        : `Op.: ${ap.operador_nome}`}
                                    </span>
                                  )}
                                </div>
                                {podeApontar && etapaObj && (
                                  <div className="mt-2 flex items-center gap-1.5">
                                    <button
                                      type="button"
                                      onClick={() => onPausarEtapa(etapaObj)}
                                      className="inline-flex items-center gap-1 rounded-md border border-amber-300 bg-white px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-50"
                                    >
                                      <Pause className="h-3 w-3" />
                                      Pausar
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => onConcluirEtapa(etapaObj)}
                                      className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
                                    >
                                      <CheckCircle2 className="h-3 w-3" />
                                      Concluir
                                    </button>
                                  </div>
                                )}
                              </div>
                            )
                          })}
                        </div>
                      ) : (
                        <div className="mt-3 rounded-lg border border-dashed border-slate-200 bg-slate-50/60 px-3 py-2 text-[11px] text-slate-500">
                          {recurso.status_vivo === 'manutencao'
                            ? recurso.observacoes || 'Recurso indisponível em manutenção.'
                            : 'Nenhum serviço em execução no momento.'}
                        </div>
                      )}
                    </div>

                    {/* Rodapé: carga semanal + fila + ações */}
                    <div className="mt-3 border-t border-slate-100 pt-3">
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="font-semibold text-slate-600">
                          Carga: {formatarHorasDecimais(recurso.carga_programada_min)} /{' '}
                          {formatarHorasDecimais(recurso.capacidade_semanal_min)}
                        </span>
                        <span
                          className={`inline-flex items-center gap-1 font-mono font-bold ${
                            recurso.sobrecarregado ? 'text-rose-600' : 'text-slate-600'
                          }`}
                        >
                          {recurso.sobrecarregado && <AlertTriangle className="h-3 w-3" />}
                          {recurso.taxa_ocupacao_semanal_pct}%
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${
                            recurso.sobrecarregado
                              ? 'bg-rose-500'
                              : recurso.taxa_ocupacao_semanal_pct >= 80
                                ? 'bg-amber-500'
                                : 'bg-emerald-500'
                          }`}
                          style={{ width: `${Math.min(100, recurso.taxa_ocupacao_semanal_pct)}%` }}
                        />
                      </div>

                      <div className="mt-2.5 flex items-center justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => onSelecionarRecurso(recurso)}
                          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                        >
                          <Layers className="h-3.5 w-3.5" />
                          Fila ({recurso.fila_count})
                        </button>

                        {podeGerenciarRecursos && (
                          <button
                            type="button"
                            onClick={() => onAlternarManutencao(recurso)}
                            disabled={recurso.apontamentos_ativos.length > 0}
                            title={
                              recurso.apontamentos_ativos.length > 0
                                ? 'Pause o serviço atual antes de alterar manutenção'
                                : recurso.status_operacional === 'manutencao'
                                  ? 'Liberar recurso para operação'
                                  : 'Colocar recurso em manutenção'
                            }
                            className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-semibold transition disabled:cursor-not-allowed disabled:opacity-40 ${
                              recurso.status_operacional === 'manutencao'
                                ? 'border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                                : 'border-slate-200 bg-white text-slate-600 hover:bg-rose-50 hover:text-rose-700'
                            }`}
                          >
                            {recurso.status_operacional === 'manutencao' ? (
                              <>
                                <Play className="h-3 w-3" />
                                Liberar
                              </>
                            ) : (
                              <>
                                <Wrench className="h-3 w-3" />
                                Manutenção
                              </>
                            )}
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </section>
        ))
      )}
    </div>
  )
}
