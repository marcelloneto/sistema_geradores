import { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Pause, Play, X } from 'lucide-react'
import type { EtapaPCP, PcpInitialData } from '../types'

export type ModoApontamentoModal = 'iniciar' | 'pausar' | 'concluir'

interface Props {
  etapa: EtapaPCP | null
  modo: ModoApontamentoModal
  dados: PcpInitialData
  salvando: boolean
  onClose: () => void
  onConfirmarIniciar: (
    etapaId: number,
    payload: {
      recurso_id?: number | null
      funcionario_id?: number | null
      quantidade_meta_execucao?: number | null
      tipo_evento?: string
      observacao?: string
    }
  ) => Promise<void>
  onConfirmarPausar: (
    etapaId: number,
    payload: {
      motivo?: string
      bloquear?: boolean
      quantidade_produzida?: number | null
      quantidade_refugo?: number | null
    }
  ) => Promise<void>
  onConfirmarConcluir: (
    etapaId: number,
    payload: {
      observacao?: string
      quantidade_produzida?: number | null
      quantidade_refugo?: number | null
    }
  ) => Promise<void>
}

export function ApontamentoAcaoModal({
  etapa,
  modo,
  dados,
  salvando,
  onClose,
  onConfirmarIniciar,
  onConfirmarPausar,
  onConfirmarConcluir,
}: Props) {
  const [recursoId, setRecursoId] = useState<string>('')
  const [funcionarioId, setFuncionarioId] = useState<string>('')
  const [quantidadeMeta, setQuantidadeMeta] = useState<string>('1')
  const [quantidadeProduzida, setQuantidadeProduzida] = useState<string>('0')
  const [quantidadeRefugo, setQuantidadeRefugo] = useState<string>('0')
  const [tipoEvento, setTipoEvento] = useState<string>('producao')
  const [motivo, setMotivo] = useState<string>('')
  const [bloquear, setBloquear] = useState<boolean>(false)
  const [observacao, setObservacao] = useState<string>('')
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    if (!etapa) return
    const recDefault =
      etapa.recurso_id ??
      (etapa.recursos_sugeridos_ids.length > 0 ? etapa.recursos_sugeridos_ids[0] : null)
    setRecursoId(recDefault ? String(recDefault) : '')
    setFuncionarioId(etapa.funcionario_responsavel_id ? String(etapa.funcionario_responsavel_id) : '')
    const saldo = Math.max(1, etapa.quantidade_restante || etapa.quantidade_planejada || 1)
    setQuantidadeMeta(String(saldo))
    setQuantidadeProduzida(modo === 'concluir' ? String(etapa.quantidade_restante) : '0')
    setQuantidadeRefugo('0')
    setTipoEvento('producao')
    setMotivo('')
    setBloquear(false)
    setObservacao('')
    setErro(null)
  }, [etapa, modo])

  if (!etapa) return null

  const ehTerceiros = etapa.tipo_execucao === 'terceiros'
  const todosRecursos = dados.setores.flatMap((s) => s.recursos)
  const sugeridosSet = new Set(etapa.recursos_sugeridos_ids)
  const funcionariosAtivos = dados.funcionarios.filter((f) => f.ativo)
  const funcionarioSelecionado = funcionariosAtivos.find((f) => String(f.id) === funcionarioId)

  const qtdProdNum = Math.max(0, Number(quantidadeProduzida) || 0)
  const totalPosConclusao = etapa.quantidade_produzida_total + qtdProdNum
  const faltaraoPecasNaConclusao =
    modo === 'concluir' && totalPosConclusao < etapa.quantidade_planejada

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!etapa) return
    setErro(null)
    try {
      if (modo === 'iniciar') {
        await onConfirmarIniciar(etapa.etapa_id, {
          recurso_id: ehTerceiros ? null : recursoId ? Number(recursoId) : null,
          funcionario_id: funcionarioId ? Number(funcionarioId) : null,
          quantidade_meta_execucao: quantidadeMeta ? Number(quantidadeMeta) : null,
          tipo_evento: ehTerceiros ? 'producao' : tipoEvento,
          observacao,
        })
      } else if (modo === 'pausar') {
        await onConfirmarPausar(etapa.etapa_id, {
          motivo,
          bloquear,
          quantidade_produzida: Number(quantidadeProduzida) || 0,
          quantidade_refugo: Number(quantidadeRefugo) || 0,
        })
      } else {
        await onConfirmarConcluir(etapa.etapa_id, {
          observacao,
          quantidade_produzida: Number(quantidadeProduzida) || 0,
          quantidade_refugo: Number(quantidadeRefugo) || 0,
        })
      }
      onClose()
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Não foi possível concluir a operação.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <h3 className="text-base font-bold text-slate-900">
              {modo === 'iniciar'
                ? 'Iniciar / Retomar Execução'
                : modo === 'pausar'
                  ? 'Pausar ou Bloquear Etapa'
                  : 'Concluir Etapa de Produção'}
            </h3>
            <p className="mt-0.5 text-xs text-slate-500">
              {etapa.os_numero} • #{etapa.ordem} {etapa.nome}
            </p>
            <p className="mt-0.5 font-mono text-[11px] font-semibold text-blue-700">
              Progresso atual: {etapa.quantidade_produzida_total}/{etapa.quantidade_planejada} un. (faltam{' '}
              {etapa.quantidade_restante})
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

        <form onSubmit={handleSubmit} className="space-y-4 p-5 text-xs">
          {erro && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 font-semibold text-rose-700">
              {erro}
            </div>
          )}

          {modo === 'iniciar' && (
            <>
              {etapa.etapa_anterior_pendente && (
                <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <div>
                    <strong>Atenção:</strong> há etapa anterior ainda não concluída nesta rota (
                    {etapa.etapas_anteriores_pendentes.join(', ')}).
                  </div>
                </div>
              )}

              {!ehTerceiros && (
                <div>
                  <label className="mb-1 block font-bold text-slate-700">
                    Máquina / Posto de Execução *
                  </label>
                  <select
                    required
                    value={recursoId}
                    onChange={(e) => setRecursoId(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">Selecione a máquina/posto...</option>
                    {todosRecursos.map((r) => (
                      <option key={r.id} value={r.id}>
                        {sugeridosSet.has(r.id) ? `★ ${r.nome}` : r.nome} — {r.setor_nome} [
                        {r.status_vivo === 'em_execucao'
                          ? 'Ocupada'
                          : r.status_operacional_display}
                        ]
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  {ehTerceiros ? 'Responsável pelo Envio / Recebimento' : 'Funcionário / Operador'}
                </label>
                <select
                  value={funcionarioId}
                  onChange={(e) => setFuncionarioId(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                >
                  <option value="">Selecionar funcionário (opcional)...</option>
                  {funcionariosAtivos.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.nome} — {f.cargo}
                      {f.em_execucao_agora.length > 0 ? ' [Em outra máquina]' : ''}
                    </option>
                  ))}
                </select>
                {funcionarioSelecionado && funcionarioSelecionado.em_execucao_agora.length > 0 && (
                  <p className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-amber-700">
                    <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                    Aviso: {funcionarioSelecionado.nome} já está atuando em{' '}
                    {funcionarioSelecionado.em_execucao_agora[0].recurso_nome}.
                  </p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-bold text-slate-700">
                    Qtd. a Fabricar Agora
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={quantidadeMeta}
                    onChange={(e) => setQuantidadeMeta(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="mb-1 block font-bold text-slate-700">Tipo de Apontamento</label>
                  <select
                    value={tipoEvento}
                    onChange={(e) => setTipoEvento(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  >
                    {dados.opcoes.tipos_evento.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Observação (opcional)
                </label>
                <input
                  type="text"
                  value={observacao}
                  onChange={(e) => setObservacao(e.target.value)}
                  placeholder="Ex.: Iniciando sequência de 10 tirantes..."
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>
            </>
          )}

          {modo === 'pausar' && (
            <>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-bold text-slate-700">
                    Peças Boas Concluídas
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={quantidadeProduzida}
                    onChange={(e) => setQuantidadeProduzida(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-slate-700">Refugo (opcional)</label>
                  <input
                    type="number"
                    min={0}
                    value={quantidadeRefugo}
                    onChange={(e) => setQuantidadeRefugo(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Motivo da Pausa / Bloqueio {bloquear ? '*' : '(opcional)'}
                </label>
                <input
                  type="text"
                  required={bloquear}
                  value={motivo}
                  onChange={(e) => setMotivo(e.target.value)}
                  placeholder="Ex.: Fim de turno, troca de inserto, aguardando material..."
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>

              <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-rose-200 bg-rose-50/60 p-3 font-semibold text-rose-800">
                <input
                  type="checkbox"
                  checked={bloquear}
                  onChange={(e) => setBloquear(e.target.checked)}
                  className="h-4 w-4 rounded border-rose-300 text-rose-600"
                />
                Marcar como Bloqueada (impedimento que precisa de ação)
              </label>
            </>
          )}

          {modo === 'concluir' && (
            <>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-bold text-slate-700">
                    Peças Boas nesta Execução
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={quantidadeProduzida}
                    onChange={(e) => setQuantidadeProduzida(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-slate-700">Refugo (opcional)</label>
                  <input
                    type="number"
                    min={0}
                    value={quantidadeRefugo}
                    onChange={(e) => setQuantidadeRefugo(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                  />
                </div>
              </div>

              {faltaraoPecasNaConclusao && (
                <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                  <div>
                    Total acumulado ficará em{' '}
                    <strong>
                      {totalPosConclusao}/{etapa.quantidade_planejada} un.
                    </strong>{' '}
                    (abaixo da meta planejada). Se ainda faltar fabricar o restante, use{' '}
                    <strong>Pausar</strong> em vez de Concluir.
                  </div>
                </div>
              )}

              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-[11px] text-emerald-900">
                Ao concluir, o apontamento em aberto será encerrado e o status da etapa na árvore da
                OS será atualizado para <strong>Concluída</strong>.
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Observação de encerramento (opcional)
                </label>
                <textarea
                  rows={2}
                  value={observacao}
                  onChange={(e) => setObservacao(e.target.value)}
                  placeholder="Ex.: Dimensões conferidas, lote liberado para próxima etapa."
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>
            </>
          )}

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white disabled:opacity-50 ${
                modo === 'concluir'
                  ? 'bg-emerald-600 hover:bg-emerald-700'
                  : modo === 'pausar'
                    ? 'bg-amber-600 hover:bg-amber-700'
                    : 'bg-blue-600 hover:bg-blue-700'
              }`}
            >
              {modo === 'iniciar' && <Play className="h-3.5 w-3.5" />}
              {modo === 'pausar' && <Pause className="h-3.5 w-3.5" />}
              {modo === 'concluir' && <CheckCircle2 className="h-3.5 w-3.5" />}
              {salvando
                ? 'Processando...'
                : modo === 'iniciar'
                  ? 'Confirmar Início'
                  : modo === 'pausar'
                    ? bloquear
                      ? 'Confirmar Bloqueio'
                      : 'Confirmar Pausa'
                    : 'Confirmar Conclusão'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
