import React, { useEffect, useMemo, useState } from 'react'
import { Loader2, Save, X } from 'lucide-react'
import type {
  BaseTempo,
  EtapaRotaItem,
  OpcaoSelect,
  PayloadEtapaRota,
  ProcessoCatalogo,
  StatusEtapa,
  TipoExecucao,
} from './types'

interface Props {
  aberto: boolean
  etapaEditando: EtapaRotaItem | null
  catalogo: ProcessoCatalogo[]
  opcoesExecucao: OpcaoSelect[]
  opcoesBaseTempo: OpcaoSelect[]
  salvando: boolean
  onSalvar: (payload: PayloadEtapaRota) => Promise<void>
  onFechar: () => void
}

export const EtapaRotaFormModal: React.FC<Props> = ({
  aberto,
  etapaEditando,
  catalogo,
  opcoesExecucao,
  opcoesBaseTempo,
  salvando,
  onSalvar,
  onFechar,
}) => {
  const [processoId, setProcessoId] = useState<string>('')
  const [nome, setNome] = useState('')
  const [descricao, setDescricao] = useState('')
  const [tempoMin, setTempoMin] = useState('30')
  const [prazoDias, setPrazoDias] = useState('5')
  const [baseTempo, setBaseTempo] = useState<BaseTempo>('unidade')
  const [tipoExecucao, setTipoExecucao] = useState<TipoExecucao>('interna')
  const [opcional, setOpcional] = useState(false)
  const [status, setStatus] = useState<StatusEtapa>('prevista')
  const [erroLocal, setErroLocal] = useState<string | null>(null)

  const catalogoPorCategoria = useMemo(() => {
    const mapa = new Map<string, ProcessoCatalogo[]>()
    for (const proc of catalogo) {
      const lista = mapa.get(proc.categoria_display) || []
      lista.push(proc)
      mapa.set(proc.categoria_display, lista)
    }
    return Array.from(mapa.entries())
  }, [catalogo])

  useEffect(() => {
    if (!aberto) return
    setErroLocal(null)
    if (etapaEditando) {
      setProcessoId(etapaEditando.processo_catalogo_id ? String(etapaEditando.processo_catalogo_id) : '')
      setNome(etapaEditando.nome)
      setDescricao(etapaEditando.descricao)
      setTempoMin(String(etapaEditando.tempo_estimado_min ?? 30))
      setPrazoDias(String(etapaEditando.prazo_estimado_dias ?? 5))
      setBaseTempo(etapaEditando.base_tempo)
      setTipoExecucao(etapaEditando.tipo_execucao)
      setOpcional(etapaEditando.opcional)
      setStatus(etapaEditando.status)
    } else {
      setProcessoId('')
      setNome('')
      setDescricao('')
      setTempoMin('30')
      setPrazoDias('5')
      setBaseTempo('unidade')
      setTipoExecucao('interna')
      setOpcional(false)
      setStatus('prevista')
    }
  }, [aberto, etapaEditando])

  if (!aberto) return null

  function handleSelecionarCatalogo(val: string) {
    setProcessoId(val)
    if (!val) return
    const proc = catalogo.find((p) => String(p.id) === val)
    if (!proc) return
    setNome(proc.nome)
    if (!descricao.trim() && proc.descricao_padrao) {
      setDescricao(proc.descricao_padrao)
    }
    if (proc.tempo_padrao_min) {
      setTempoMin(String(proc.tempo_padrao_min))
    }
    if (proc.prazo_padrao_dias) {
      setPrazoDias(String(proc.prazo_padrao_dias))
    }
    setBaseTempo(proc.base_tempo_padrao)
    setTipoExecucao(proc.execucao_padrao)
  }

  const ehTerceiros = tipoExecucao === 'terceiros'

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setErroLocal(null)
    if (!nome.trim()) {
      setErroLocal('Informe o nome da etapa.')
      return
    }
    const tempoNum = parseInt(tempoMin, 10)
    const prazoNum = parseInt(prazoDias, 10)
    if (ehTerceiros) {
      if (!Number.isFinite(prazoNum) || prazoNum < 1) {
        setErroLocal('Informe um prazo estimado em dias úteis maior que zero.')
        return
      }
    } else {
      if (!Number.isFinite(tempoNum) || tempoNum < 1) {
        setErroLocal('Informe um tempo estimado em minutos maior que zero.')
        return
      }
    }
    try {
      await onSalvar({
        processo_catalogo_id: processoId ? Number(processoId) : null,
        nome: nome.trim(),
        descricao: descricao.trim(),
        tempo_estimado_min: ehTerceiros ? null : tempoNum,
        prazo_estimado_dias: ehTerceiros ? prazoNum : null,
        base_tempo: ehTerceiros ? 'lote' : baseTempo,
        tipo_execucao: tipoExecucao,
        opcional,
        ...(etapaEditando ? { status } : {}),
      })
    } catch (err) {
      setErroLocal(err instanceof Error ? err.message : 'Erro ao salvar etapa.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => !salvando && onFechar()}
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <div>
            <h3 className="text-sm font-bold">
              {etapaEditando ? `Editar Etapa #${etapaEditando.ordem}` : 'Adicionar Etapa de Fabricação'}
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-300">
              Selecione um processo do catálogo como base ou informe uma etapa personalizada.
            </p>
          </div>
          <button
            type="button"
            disabled={salvando}
            onClick={onFechar}
            className="rounded-lg p-1 text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 p-5">
          {erroLocal && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">
              {erroLocal}
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-bold text-slate-600">
              Processo do Catálogo (opcional)
            </label>
            <select
              value={processoId}
              onChange={(e) => handleSelecionarCatalogo(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-indigo-600 focus:outline-none"
            >
              <option value="">Etapa personalizada (sem vínculo ao catálogo)</option>
              {catalogoPorCategoria.map(([cat, procs]) => (
                <optgroup key={cat} label={cat}>
                  {procs.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.nome}
                      {p.execucao_padrao === 'terceiros' && p.prazo_padrao_dias
                        ? ` — padrão ${p.prazo_padrao_dias} dia(s) útil(eis)`
                        : p.tempo_padrao_min
                          ? ` — padrão ${p.tempo_padrao_min} min`
                          : ''}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-bold text-slate-600">
              Nome da Etapa <span className="text-rose-600">*</span>
            </label>
            <input
              type="text"
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Ex.: Usinagem pós-montagem, Balanceamento dinâmico..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-indigo-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-bold text-slate-600">
              Descrição / Instruções
            </label>
            <textarea
              rows={3}
              value={descricao}
              onChange={(e) => setDescricao(e.target.value)}
              placeholder="Instruções técnicas, cuidados, tolerâncias ou observações operacionais..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-indigo-600 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-bold text-slate-600">Execução</label>
              <select
                value={tipoExecucao}
                onChange={(e) => setTipoExecucao(e.target.value as TipoExecucao)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold focus:border-indigo-600 focus:outline-none"
              >
                {opcoesExecucao.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>

            {ehTerceiros ? (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-bold text-amber-800">
                  Prazo Estimado (dias úteis) <span className="text-rose-600">*</span>
                </label>
                <input
                  type="number"
                  min={1}
                  step={1}
                  value={prazoDias}
                  onChange={(e) => setPrazoDias(e.target.value)}
                  className="w-full rounded-xl border border-amber-300 bg-amber-50/40 px-3 py-2 font-mono text-xs font-bold text-amber-950 focus:border-amber-600 focus:outline-none"
                />
                <p className="mt-1 text-[10.5px] leading-snug text-amber-800/90">
                  Lead time externo por envio/lote em dias úteis. Não consome horas-máquina internas no PCP.
                </p>
              </div>
            ) : (
              <>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-600">
                    Tempo Estimado (min) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="number"
                    min={1}
                    step={1}
                    value={tempoMin}
                    onChange={(e) => setTempoMin(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs focus:border-indigo-600 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-600">Base da Estimativa</label>
                  <select
                    value={baseTempo}
                    onChange={(e) => setBaseTempo(e.target.value as BaseTempo)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-indigo-600 focus:outline-none"
                  >
                    {opcoesBaseTempo.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                  <p className="mt-1 text-[10.5px] leading-snug text-slate-500">
                    {baseTempo === 'lote'
                      ? 'Tempo fixo para o lote inteiro (não multiplica pela Qtd. Ref.).'
                      : 'Tempo multiplicado pela Qtd. Ref. do item.'}
                  </p>
                </div>
              </>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-700">
              <input
                type="checkbox"
                checked={opcional}
                onChange={(e) => setOpcional(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              Etapa opcional (pode ser dispensada se não se aplicar)
            </label>

            {etapaEditando && (
              <div className="flex items-center gap-2">
                <label className="text-[11px] font-bold text-slate-600">Status:</label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as StatusEtapa)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
                >
                  {etapaEditando.transicoes_permitidas.map((op) => (
                    <option key={op.value} value={op.value}>
                      {op.label}
                    </option>
                  ))}
                  {opcional &&
                    etapaEditando.status === 'prevista' &&
                    !etapaEditando.transicoes_permitidas.some((t) => t.value === 'dispensada') && (
                      <option value="dispensada">Dispensada (não aplicável)</option>
                    )}
                </select>
              </div>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              disabled={salvando}
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-indigo-700 disabled:opacity-50"
            >
              {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              {etapaEditando ? 'Salvar Alterações' : 'Adicionar Etapa'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
