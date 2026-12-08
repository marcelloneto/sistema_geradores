import { useMemo } from 'react'
import { AlertTriangle, BarChart3, Layers } from 'lucide-react'
import type { RecursoPCP, ResumoPCP, SegmentoFilaRecurso, SetorPCP } from '../types'
import { corSetorAccent, formatarHorasDecimais, formatarMinutos, statusVivoMeta } from '../utils'

interface Props {
  setores: SetorPCP[]
  resumo: ResumoPCP
  filtroSetorId: string
  onSelecionarSetor: (setorId: string) => void
  onSelecionarRecurso: (recurso: RecursoPCP) => void
}

function corSegmento(seg: SegmentoFilaRecurso): string {
  if (seg.situacao === 'em_execucao') return 'bg-blue-600 hover:bg-blue-700'
  if (seg.situacao === 'bloqueada') return 'bg-rose-500 hover:bg-rose-600'
  if (seg.situacao === 'pausada') return 'bg-amber-500 hover:bg-amber-600'
  if (seg.prioridade === 'urgente') return 'bg-orange-500 hover:bg-orange-600'
  return 'bg-indigo-500 hover:bg-indigo-600'
}

export function MapaOcupacaoVisual({
  setores,
  resumo,
  filtroSetorId,
  onSelecionarSetor,
  onSelecionarRecurso,
}: Props) {
  const totalRecursos = Math.max(
    1,
    resumo.recursos_em_execucao + resumo.recursos_livres + resumo.recursos_manutencao
  )
  const pctExec = Math.round((resumo.recursos_em_execucao / totalRecursos) * 100)
  const pctLivre = Math.round((resumo.recursos_livres / totalRecursos) * 100)
  const pctManut = Math.max(0, 100 - pctExec - pctLivre)

  const recursosComCarga = useMemo(() => {
    const lista = setores
      .filter((s) => filtroSetorId === 'todos' || String(s.id) === filtroSetorId)
      .flatMap((s) => s.recursos)
    // Prioriza máquinas rodando, sobrecarregadas ou com fila
    return [...lista].sort((a, b) => {
      const scoreA =
        (a.status_vivo === 'em_execucao' ? 1000 : 0) +
        (a.sobrecarregado ? 500 : 0) +
        a.taxa_ocupacao_semanal_pct
      const scoreB =
        (b.status_vivo === 'em_execucao' ? 1000 : 0) +
        (b.sobrecarregado ? 500 : 0) +
        b.taxa_ocupacao_semanal_pct
      return scoreB - scoreA
    })
  }, [setores, filtroSetorId])

  // Escala horizontal para o gráfico de setores (permite ver além de 100% quando há sobrecarga)
  const escalaSetorMaxPct = useMemo(() => {
    const maxPct = Math.max(100, ...setores.map((s) => s.taxa_ocupacao_semanal_pct))
    return Math.min(200, Math.ceil(maxPct / 20) * 20)
  }, [setores])

  const posicaoLinha100Pct = (100 / escalaSetorMaxPct) * 100

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* Esquerda: Mapa de Capacidade por Setor */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs lg:col-span-5">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-blue-600" />
            <h3 className="text-sm font-bold text-slate-900">Ocupação Semanal por Setor</h3>
          </div>
          <span className="text-[11px] font-medium text-slate-500">Clique para filtrar</span>
        </div>

        {/* Barra de disponibilidade geral da fábrica */}
        <div className="mb-4 rounded-xl border border-slate-100 bg-slate-50 p-3">
          <div className="mb-1.5 flex items-center justify-between text-[11px] font-semibold text-slate-600">
            <span>Status do Parque de Máquinas</span>
            <span>{totalRecursos} recursos</span>
          </div>
          <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
            {pctExec > 0 && (
              <div
                className="bg-blue-600 transition-all"
                style={{ width: `${pctExec}%` }}
                title={`Em execução: ${resumo.recursos_em_execucao}`}
              />
            )}
            {pctLivre > 0 && (
              <div
                className="bg-emerald-500 transition-all"
                style={{ width: `${pctLivre}%` }}
                title={`Livres: ${resumo.recursos_livres}`}
              />
            )}
            {pctManut > 0 && (
              <div
                className="bg-rose-500 transition-all"
                style={{ width: `${pctManut}%` }}
                title={`Manutenção: ${resumo.recursos_manutencao}`}
              />
            )}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-[10px] font-semibold text-slate-600">
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-blue-600" />
              Em execução ({resumo.recursos_em_execucao})
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              Livres ({resumo.recursos_livres})
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-rose-500" />
              Manutenção ({resumo.recursos_manutencao})
            </span>
          </div>
        </div>

        {/* Barras comparativas por setor */}
        <div className="space-y-2.5">
          {setores.map((setor) => {
            const ativo = filtroSetorId === String(setor.id)
            const execPct =
              setor.capacidade_semanal_min > 0
                ? (setor.carga_em_execucao_min / setor.capacidade_semanal_min) * 100
                : 0
            const filaPct =
              setor.capacidade_semanal_min > 0
                ? (setor.carga_fila_min / setor.capacidade_semanal_min) * 100
                : 0

            const larguraExec = Math.min(100, (execPct / escalaSetorMaxPct) * 100)
            const larguraFila = Math.min(
              Math.max(0, 100 - larguraExec),
              (filaPct / escalaSetorMaxPct) * 100
            )
            const sobrecarregado = setor.taxa_ocupacao_semanal_pct > 100

            return (
              <button
                key={setor.id}
                type="button"
                onClick={() => onSelecionarSetor(ativo ? 'todos' : String(setor.id))}
                className={`w-full rounded-xl border p-2.5 text-left transition ${
                  ativo
                    ? 'border-blue-400 bg-blue-50/50 ring-1 ring-blue-200'
                    : 'border-slate-100 hover:border-slate-300 hover:bg-slate-50/70'
                }`}
              >
                <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2 truncate">
                    <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${corSetorAccent(setor.cor_badge)}`} />
                    <span className="truncate font-bold text-slate-800">{setor.nome}</span>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5 font-mono text-[11px]">
                    <span className="text-slate-500">
                      {formatarHorasDecimais(setor.carga_programada_min)}/
                      {formatarHorasDecimais(setor.capacidade_semanal_min)}
                    </span>
                    <span
                      className={`inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-bold ${
                        sobrecarregado
                          ? 'bg-rose-100 text-rose-700'
                          : setor.taxa_ocupacao_semanal_pct >= 80
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {sobrecarregado && <AlertTriangle className="h-3 w-3" />}
                      {setor.taxa_ocupacao_semanal_pct}%
                    </span>
                  </div>
                </div>

                {/* Barra empilhada com linha de corte 100% */}
                <div className="relative h-3 w-full overflow-hidden rounded-full bg-slate-100">
                  <div className="flex h-full w-full">
                    {larguraExec > 0 && (
                      <div
                        className="h-full bg-blue-600 transition-all"
                        style={{ width: `${larguraExec}%` }}
                      />
                    )}
                    {larguraFila > 0 && (
                      <div
                        className={`h-full transition-all ${
                          sobrecarregado ? 'bg-rose-500' : 'bg-indigo-400'
                        }`}
                        style={{ width: `${larguraFila}%` }}
                      />
                    )}
                  </div>
                  <div
                    className="pointer-events-none absolute inset-y-0 border-r-2 border-dashed border-slate-500/60"
                    style={{ left: `${posicaoLinha100Pct}%` }}
                    title="100% da capacidade semanal"
                  />
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Direita: Mapa Segmentado de Fila por Máquina (Gantt Compacto) */}
      <div className="flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs lg:col-span-7">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-orange-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Mapa Visual de Carga por Máquina (Fila Proporcional)
            </h3>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 text-[10px] font-semibold text-slate-600">
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-blue-600" /> Em execução
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-indigo-500" /> Programada
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-orange-500" /> Urgente
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-amber-500" /> Pausada
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-xs bg-rose-500" /> Bloqueada
            </span>
          </div>
        </div>

        <div className="relative flex-1 min-h-[420px]">
          <div className="max-h-[520px] space-y-2.5 overflow-y-auto pr-1 lg:absolute lg:inset-0 lg:max-h-none">
            {recursosComCarga.map((rec) => {
            const meta = statusVivoMeta(rec.status_vivo)
            const capSem = Math.max(1, rec.capacidade_semanal_min)
            const escalaRec = Math.max(capSem, rec.carga_programada_min)
            const linha100Rec = (capSem / escalaRec) * 100

            return (
              <div
                key={rec.id}
                onClick={() => onSelecionarRecurso(rec)}
                className="cursor-pointer rounded-xl border border-slate-100 bg-slate-50/50 p-2.5 transition hover:border-blue-300 hover:bg-blue-50/30"
              >
                <div className="mb-1.5 flex items-center justify-between gap-2 text-xs">
                  <div className="flex min-w-0 items-center gap-2">
                    <span className={`h-2 w-2 shrink-0 rounded-full ${meta.dot}`} />
                    <span className="truncate font-bold text-slate-800">{rec.nome}</span>
                    <span className="hidden truncate text-[11px] text-slate-400 sm:inline">
                      ({rec.setor_nome})
                    </span>
                  </div>
                  <div className="flex shrink-0 items-center gap-2 font-mono text-[11px]">
                    <span className="text-slate-500">
                      {rec.fila_count} etapa{rec.fila_count === 1 ? '' : 's'}
                    </span>
                    <span
                      className={`font-bold ${
                        rec.sobrecarregado ? 'text-rose-600' : 'text-slate-700'
                      }`}
                    >
                      {formatarHorasDecimais(rec.carga_programada_min)} ({rec.taxa_ocupacao_semanal_pct}%)
                    </span>
                  </div>
                </div>

                {/* Barra segmentada onde cada bloco é uma etapa/OS na fila */}
                <div className="relative flex h-6 w-full items-center gap-0.5 overflow-hidden rounded-lg border border-slate-200 bg-white p-0.5">
                  {rec.segmentos_fila.length === 0 ? (
                    <span className="px-2 text-[10px] font-medium text-slate-400">
                      {rec.status_vivo === 'manutencao'
                        ? 'Indisponível — Em manutenção'
                        : 'Livre — Sem etapas na fila'}
                    </span>
                  ) : (
                    rec.segmentos_fila.map((seg) => {
                      const pctLargura = Math.max(4, (seg.minutos / escalaRec) * 100)
                      const tooltip = [
                        `${seg.os_numero} — ${seg.etapa_nome}`,
                        seg.alvo_label,
                        `Peças: ${seg.quantidade_produzida}/${seg.quantidade_planejada} un.`,
                        `Carga restante: ${formatarMinutos(seg.minutos)}`,
                        seg.funcionario_nome ? `Operador: ${seg.funcionario_nome}` : '',
                      ]
                        .filter(Boolean)
                        .join(' | ')

                      return (
                        <div
                          key={seg.etapa_id}
                          title={tooltip}
                          className={`flex h-full items-center justify-center overflow-hidden rounded-md px-1.5 text-[10px] font-bold text-white transition ${corSegmento(
                            seg
                          )}`}
                          style={{ width: `${pctLargura}%` }}
                        >
                          <span className="truncate">
                            {seg.os_numero} ({seg.quantidade_produzida}/{seg.quantidade_planejada})
                          </span>
                        </div>
                      )
                    })
                  )}

                  {rec.sobrecarregado && (
                    <div
                      className="pointer-events-none absolute inset-y-0 border-r-2 border-dashed border-rose-600"
                      style={{ left: `${linha100Rec}%` }}
                      title="Limite de 100% da capacidade semanal"
                    />
                  )}
                </div>
              </div>
            )
          })}
          </div>
        </div>
      </div>
    </div>
  )
}
