import { useEffect, useMemo, useState } from 'react'
import { Save, Sparkles, Truck, X } from 'lucide-react'
import type { EtapaPCP, PcpInitialData } from '../types'
import { adicionarDiasUteisIso, formatarDiasUteis, formatarMinutos } from '../utils'

interface Props {
  etapa: EtapaPCP | null
  dados: PcpInitialData
  salvando: boolean
  onClose: () => void
  onSalvar: (etapaId: number, payload: Record<string, unknown>) => Promise<void>
}

export function AlocarEtapaModal({ etapa, dados, salvando, onClose, onSalvar }: Props) {
  const [setorId, setSetorId] = useState<string>('')
  const [recursoId, setRecursoId] = useState<string>('')
  const [prioridade, setPrioridade] = useState<string>('normal')
  const [ordemFila, setOrdemFila] = useState<string>('100')
  const [quantidadePlanejada, setQuantidadePlanejada] = useState<string>('')
  const [funcionarioId, setFuncionarioId] = useState<string>('')
  const [dataInicio, setDataInicio] = useState<string>('')
  const [dataFim, setDataFim] = useState<string>('')
  const [fornecedorId, setFornecedorId] = useState<string>('')
  const [observacoes, setObservacoes] = useState<string>('')
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    if (!etapa) return
    const ehTerc = etapa.tipo_execucao === 'terceiros'
    if (ehTerc) {
      setSetorId('')
      setRecursoId('')
    } else {
      const setorInicial =
        etapa.setor_id ??
        (etapa.setores_sugeridos_ids.length > 0 ? etapa.setores_sugeridos_ids[0] : null)
      setSetorId(setorInicial ? String(setorInicial) : '')
      setRecursoId(etapa.recurso_id ? String(etapa.recurso_id) : '')
    }
    setPrioridade(etapa.prioridade || 'normal')
    setOrdemFila(String(etapa.ordem_fila || 100))
    setQuantidadePlanejada(String(etapa.quantidade_planejada || etapa.quantidade_referencia || 1))
    setFuncionarioId(etapa.funcionario_responsavel_id ? String(etapa.funcionario_responsavel_id) : '')
    setDataInicio(etapa.data_inicio_prevista || '')
    setDataFim(etapa.data_fim_prevista || '')
    setFornecedorId(etapa.fornecedor_terceiro_id ? String(etapa.fornecedor_terceiro_id) : '')
    setObservacoes(etapa.observacoes_pcp || '')
    setErro(null)
  }, [etapa])

  const recursosDisponiveis = useMemo(() => {
    const lista = dados.setores.flatMap((s) => s.recursos)
    if (!setorId) return lista
    return lista.filter((r) => String(r.setor_id) === setorId)
  }, [dados.setores, setorId])

  if (!etapa) return null

  const ehTerceiros = etapa.tipo_execucao === 'terceiros'
  const sugeridosSetorSet = new Set(etapa.setores_sugeridos_ids)
  const sugeridosRecursoSet = new Set(etapa.recursos_sugeridos_ids)
  const funcionariosAtivos = dados.funcionarios.filter((f) => f.ativo)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!etapa) return
    setErro(null)
    try {
      const payload: Record<string, unknown> = ehTerceiros
        ? {
            setor_id: null,
            recurso_id: null,
            prioridade,
            quantidade_planejada: quantidadePlanejada ? Number(quantidadePlanejada) : null,
            funcionario_responsavel_id: funcionarioId ? Number(funcionarioId) : null,
            data_inicio_prevista: dataInicio || null,
            data_fim_prevista: dataFim || null,
            fornecedor_terceiro_id: fornecedorId ? Number(fornecedorId) : null,
            observacoes,
          }
        : {
            setor_id: setorId ? Number(setorId) : null,
            recurso_id: recursoId ? Number(recursoId) : null,
            prioridade,
            ordem_fila: Number(ordemFila) || 100,
            quantidade_planejada: quantidadePlanejada ? Number(quantidadePlanejada) : null,
            funcionario_responsavel_id: funcionarioId ? Number(funcionarioId) : null,
            data_inicio_prevista: dataInicio || null,
            data_fim_prevista: dataFim || null,
            fornecedor_terceiro_id: null,
            observacoes,
          }

      await onSalvar(etapa.etapa_id, payload)
      onClose()
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao salvar programação.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-base font-bold text-slate-900">
                {ehTerceiros ? 'Programar Serviço Terceirizado' : 'Alocar / Programar Etapa no PCP'}
              </h3>
              {ehTerceiros && (
                <span className="inline-flex items-center gap-1 rounded-full bg-purple-100 px-2 py-0.5 text-[10px] font-bold text-purple-800">
                  <Truck className="h-3 w-3" />
                  Terceiros
                </span>
              )}
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              {etapa.os_numero} • #{etapa.ordem} {etapa.nome} (
              {ehTerceiros
                ? formatarDiasUteis(etapa.prazo_estimado_dias)
                : formatarMinutos(etapa.tempo_previsto_total_min)}
              )
            </p>
            <p className="text-[11px] text-slate-400">{etapa.alvo_caminho}</p>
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

          {!ehTerceiros && etapa.recursos_sugeridos_ids.length > 0 && (
            <div className="flex items-center gap-2 rounded-xl border border-blue-100 bg-blue-50/70 px-3 py-2 text-[11px] text-blue-800">
              <Sparkles className="h-4 w-4 shrink-0 text-blue-600" />
              <span>
                Recursos marcados com <strong>★</strong> estão habilitados para{' '}
                <strong>{etapa.processo_catalogo_nome || etapa.nome}</strong>.
              </span>
            </div>
          )}

          {ehTerceiros ? (
            /* Formulário enxuto para serviços terceirizados (sem setor/máquina/fila interna) */
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block font-bold text-purple-800">
                  Fornecedor Terceirizado
                </label>
                <select
                  value={fornecedorId}
                  onChange={(e) => setFornecedorId(e.target.value)}
                  className="w-full rounded-xl border border-purple-200 bg-purple-50/40 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                >
                  <option value="">Selecionar fornecedor...</option>
                  {dados.opcoes.fornecedores.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.nome}
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-2">
                <label className="mb-1 block font-bold text-slate-700">
                  Responsável pelo Recebimento
                </label>
                <select
                  value={funcionarioId}
                  onChange={(e) => setFuncionarioId(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                >
                  <option value="">Selecionar responsável...</option>
                  {funcionariosAtivos.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.nome} — {f.cargo}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Prioridade</label>
                <select
                  value={prioridade}
                  onChange={(e) => setPrioridade(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                >
                  {dados.opcoes.prioridades.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Qtd. Enviada (Eng.: {etapa.quantidade_referencia} un.)
                </label>
                <input
                  type="number"
                  min={1}
                  value={quantidadePlanejada}
                  onChange={(e) => setQuantidadePlanejada(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Envio Previsto (PCP)</label>
                <input
                  type="date"
                  value={dataInicio}
                  onChange={(e) => {
                    const novaData = e.target.value
                    setDataInicio(novaData)
                    if (etapa.prazo_estimado_dias && novaData) {
                      const sugestao = adicionarDiasUteisIso(novaData, etapa.prazo_estimado_dias)
                      if (sugestao) setDataFim(sugestao)
                    }
                  }}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Retorno Previsto (+{etapa.prazo_estimado_dias ?? 0}d úteis)
                </label>
                <input
                  type="date"
                  value={dataFim}
                  onChange={(e) => setDataFim(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
                />
              </div>
            </div>
          ) : (
            /* Formulário completo para execução interna */
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-bold text-slate-700">Setor Produtivo</label>
                <select
                  value={setorId}
                  onChange={(e) => {
                    setSetorId(e.target.value)
                    setRecursoId('')
                  }}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                >
                  <option value="">Sem setor definido</option>
                  {dados.setores.map((s) => (
                    <option key={s.id} value={s.id}>
                      {sugeridosSetorSet.has(s.id) ? `★ ${s.nome}` : s.nome}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Máquina / Posto</label>
                <select
                  value={recursoId}
                  onChange={(e) => {
                    const val = e.target.value
                    setRecursoId(val)
                    if (val && !setorId) {
                      const rec = dados.setores
                        .flatMap((s) => s.recursos)
                        .find((r) => String(r.id) === val)
                      if (rec) setSetorId(String(rec.setor_id))
                    }
                  }}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                >
                  <option value="">Apenas na fila do setor</option>
                  {recursosDisponiveis.map((r) => (
                    <option key={r.id} value={r.id}>
                      {sugeridosRecursoSet.has(r.id) ? `★ ${r.nome}` : r.nome} (
                      {r.taxa_ocupacao_semanal_pct}% sem.)
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Prioridade</label>
                <select
                  value={prioridade}
                  onChange={(e) => setPrioridade(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                >
                  {dados.opcoes.prioridades.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Ordem na Fila</label>
                <input
                  type="number"
                  min={1}
                  value={ordemFila}
                  onChange={(e) => setOrdemFila(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">
                  Qtd. Planejada (Eng.: {etapa.quantidade_referencia} un.)
                </label>
                <input
                  type="number"
                  min={1}
                  value={quantidadePlanejada}
                  onChange={(e) => setQuantidadePlanejada(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Funcionário / Operador</label>
                <select
                  value={funcionarioId}
                  onChange={(e) => setFuncionarioId(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                >
                  <option value="">Definir ao iniciar</option>
                  {funcionariosAtivos.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.nome} — {f.cargo}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Início Previsto (PCP)</label>
                <input
                  type="date"
                  value={dataInicio}
                  onChange={(e) => setDataInicio(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-bold text-slate-700">Fim Previsto (PCP)</label>
                <input
                  type="date"
                  value={dataFim}
                  onChange={(e) => setDataFim(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>
          )}

          <div>
            <label className="mb-1 block font-bold text-slate-700">
              {ehTerceiros ? 'Observações de Envio / Recebimento' : 'Observações do PCP'}
            </label>
            <textarea
              rows={2}
              value={observacoes}
              onChange={(e) => setObservacoes(e.target.value)}
              placeholder={
                ehTerceiros
                  ? 'Ex.: Enviar com desenho R01, solicitar certificado de tratamento, conferência no recebimento...'
                  : 'Instruções de sequenciamento, preparação de ferramental...'
              }
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
            />
          </div>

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
                ehTerceiros ? 'bg-purple-700 hover:bg-purple-800' : 'bg-blue-600 hover:bg-blue-700'
              }`}
            >
              <Save className="h-3.5 w-3.5" />
              {salvando ? 'Salvando...' : 'Salvar Programação'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
