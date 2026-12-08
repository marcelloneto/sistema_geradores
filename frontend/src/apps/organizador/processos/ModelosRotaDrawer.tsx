import React, { useEffect, useState } from 'react'
import { BookCopy, Check, Layers, Loader2, Plus, Trash2, X } from 'lucide-react'
import type {
  AlvoTipoProcesso,
  BaseTempo,
  ModeloRota,
  OpcaoSelect,
  PayloadNovoModeloRota,
  ProcessoCatalogo,
  TipoAplicacaoModelo,
  TipoExecucao,
} from './types'

interface EtapaRascunhoModelo {
  uid: number
  processo_catalogo_id: number | null
  nome: string
  descricao: string
  tempo_estimado_min: string
  base_tempo: BaseTempo
  tipo_execucao: TipoExecucao
  opcional: boolean
}

interface Props {
  aberto: boolean
  modelos: ModeloRota[]
  catalogo: ProcessoCatalogo[]
  opcoesAplicacao: OpcaoSelect[]
  opcoesExecucao: OpcaoSelect[]
  opcoesBaseTempo: OpcaoSelect[]
  alvoTipo: AlvoTipoProcesso
  alvoId: number
  itemAtualTemEtapas: boolean
  salvando: boolean
  onAplicarModelo: (modeloId: number, substituir: boolean) => Promise<void>
  onCriarModelo: (payload: PayloadNovoModeloRota) => Promise<void>
  onFechar: () => void
}

let draftSeq = 1

export const ModelosRotaDrawer: React.FC<Props> = ({
  aberto,
  modelos,
  catalogo,
  opcoesAplicacao,
  opcoesExecucao,
  opcoesBaseTempo,
  alvoTipo,
  alvoId,
  itemAtualTemEtapas,
  salvando,
  onAplicarModelo,
  onCriarModelo,
  onFechar,
}) => {
  const [modo, setModo] = useState<'aplicar' | 'criar'>('aplicar')
  const [modeloSelId, setModeloSelId] = useState<number | null>(null)
  const [substituirEtapas, setSubstituirEtapas] = useState(true)

  // Criação de novo modelo
  const [origemCriacao, setOrigemCriacao] = useState<'rota_atual' | 'manual'>('manual')
  const [nomeModelo, setNomeModelo] = useState('')
  const [descModelo, setDescModelo] = useState('')
  const [tipoAplicacao, setTipoAplicacao] = useState<TipoAplicacaoModelo>('ambos')
  const [etapasDraft, setEtapasDraft] = useState<EtapaRascunhoModelo[]>([])
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    if (!aberto) return
    setErro(null)
    setModo(modelos.length > 0 ? 'aplicar' : 'criar')
    setModeloSelId(modelos[0]?.id ?? null)
    setSubstituirEtapas(true)
    setOrigemCriacao(itemAtualTemEtapas ? 'rota_atual' : 'manual')
    setNomeModelo('')
    setDescModelo('')
    setTipoAplicacao('ambos')
    setEtapasDraft([
      {
        uid: ++draftSeq,
        processo_catalogo_id: null,
        nome: '',
        descricao: '',
        tempo_estimado_min: '30',
        base_tempo: 'unidade',
        tipo_execucao: 'interna',
        opcional: false,
      },
    ])
  }, [aberto, modelos, itemAtualTemEtapas])

  if (!aberto) return null

  const modeloSelecionado = modelos.find((m) => m.id === modeloSelId) || null

  function adicionarLinhaDraft() {
    setEtapasDraft((prev) => [
      ...prev,
      {
        uid: ++draftSeq,
        processo_catalogo_id: null,
        nome: '',
        descricao: '',
        tempo_estimado_min: '30',
        base_tempo: 'unidade',
        tipo_execucao: 'interna',
        opcional: false,
      },
    ])
  }

  function atualizarDraft(uid: number, patch: Partial<EtapaRascunhoModelo>) {
    setEtapasDraft((prev) => prev.map((row) => (row.uid === uid ? { ...row, ...patch } : row)))
  }

  function selecionarCatalogoDraft(uid: number, procIdStr: string) {
    const proc = catalogo.find((p) => String(p.id) === procIdStr)
    if (!proc) {
      atualizarDraft(uid, { processo_catalogo_id: null })
      return
    }
    atualizarDraft(uid, {
      processo_catalogo_id: proc.id,
      nome: proc.nome,
      descricao: proc.descricao_padrao || '',
      tempo_estimado_min: String(proc.tempo_padrao_min || 30),
      base_tempo: proc.base_tempo_padrao,
      tipo_execucao: proc.execucao_padrao,
    })
  }

  async function handleAplicar() {
    if (!modeloSelecionado) return
    setErro(null)
    try {
      await onAplicarModelo(modeloSelecionado.id, substituirEtapas)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao aplicar modelo.')
    }
  }

  async function handleCriarModelo(e: React.FormEvent) {
    e.preventDefault()
    setErro(null)
    if (!nomeModelo.trim()) {
      setErro('Informe o nome do modelo reutilizável.')
      return
    }

    const payload: PayloadNovoModeloRota = {
      nome: nomeModelo.trim(),
      descricao: descModelo.trim(),
      tipo_aplicacao: tipoAplicacao,
    }

    if (origemCriacao === 'rota_atual' && itemAtualTemEtapas) {
      payload.origem_alvo_tipo = alvoTipo
      payload.origem_alvo_id = alvoId
    } else {
      const validas = etapasDraft.filter((et) => et.nome.trim() || et.processo_catalogo_id)
      if (validas.length === 0) {
        setErro('Adicione ao menos uma etapa ao modelo.')
        return
      }
      const convertidas = []
      for (let i = 0; i < validas.length; i++) {
        const et = validas[i]
        const tempo = parseInt(et.tempo_estimado_min, 10)
        if (!et.nome.trim()) {
          setErro(`Informe o nome da etapa #${i + 1}.`)
          return
        }
        if (!Number.isFinite(tempo) || tempo < 1) {
          setErro(`Informe tempo > 0 min na etapa #${i + 1}.`)
          return
        }
        convertidas.push({
          processo_catalogo_id: et.processo_catalogo_id,
          nome: et.nome.trim(),
          descricao: et.descricao.trim(),
          tempo_estimado_min: tempo,
          base_tempo: et.base_tempo,
          tipo_execucao: et.tipo_execucao,
          opcional: et.opcional,
        })
      }
      payload.etapas = convertidas
    }

    try {
      await onCriarModelo(payload)
      setModo('aplicar')
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao criar modelo.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => !salvando && onFechar()}
    >
      <div
        className="flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <div className="flex items-center gap-2.5">
            <BookCopy className="h-4 w-4 text-indigo-400" />
            <div>
              <h3 className="text-sm font-bold">Modelos Reutilizáveis de Rota</h3>
              <p className="text-[11px] text-slate-300">
                Ao aplicar um modelo, suas etapas são copiadas como rota independente para este item.
              </p>
            </div>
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

        {/* Seletor de modo */}
        <div className="flex items-center gap-2 border-b border-slate-200 bg-slate-50 px-5 py-2.5">
          <button
            type="button"
            onClick={() => {
              setErro(null)
              setModo('aplicar')
            }}
            className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              modo === 'aplicar'
                ? 'bg-indigo-600 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100'
            }`}
          >
            Aplicar Modelo Existente ({modelos.length})
          </button>
          <button
            type="button"
            onClick={() => {
              setErro(null)
              setModo('criar')
            }}
            className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              modo === 'criar'
                ? 'bg-indigo-600 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100'
            }`}
          >
            <Plus className="h-3.5 w-3.5" />
            Criar Novo Modelo
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {erro && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-semibold text-rose-700">
              {erro}
            </div>
          )}

          {modo === 'aplicar' ? (
            modelos.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center">
                <Layers className="mx-auto h-7 w-7 text-slate-400" />
                <p className="mt-2 text-xs font-semibold text-slate-600">
                  Nenhum modelo reutilizável cadastrado ainda.
                </p>
                <button
                  type="button"
                  onClick={() => setModo('criar')}
                  className="mt-3 inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-700"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Criar Primeiro Modelo
                </button>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
                {/* Lista de modelos */}
                <div className="space-y-2 md:col-span-5">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Selecione um modelo
                  </div>
                  <div className="max-h-80 space-y-1.5 overflow-y-auto pr-1">
                    {modelos.map((m) => {
                      const ativo = m.id === modeloSelId
                      return (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => setModeloSelId(m.id)}
                          className={`w-full rounded-xl border px-3 py-2.5 text-left transition ${
                            ativo
                              ? 'border-indigo-500 bg-indigo-50 ring-1 ring-indigo-300'
                              : 'border-slate-200 bg-white hover:bg-slate-50'
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-bold text-slate-800">{m.nome}</span>
                            <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                              {m.total_etapas} et.
                            </span>
                          </div>
                          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[10.5px] text-slate-500">
                            <span>{m.tipo_aplicacao_display}</span>
                            <span>•</span>
                            <span className="font-mono">{m.tempo_total_ref_1un_formatado} (1 un.)</span>
                          </div>
                        </button>
                      )
                    })}
                  </div>
                </div>

                {/* Preview das etapas do modelo */}
                <div className="space-y-3 md:col-span-7">
                  {modeloSelecionado ? (
                    <>
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h4 className="text-sm font-bold text-slate-900">{modeloSelecionado.nome}</h4>
                            {modeloSelecionado.descricao && (
                              <p className="mt-0.5 text-xs text-slate-600">
                                {modeloSelecionado.descricao}
                              </p>
                            )}
                          </div>
                          <span className="shrink-0 rounded-md bg-indigo-100 px-2 py-0.5 text-[10.5px] font-bold text-indigo-700">
                            {modeloSelecionado.tipo_aplicacao_display}
                          </span>
                        </div>
                      </div>

                      <div className="overflow-hidden rounded-xl border border-slate-200">
                        <div className="border-b border-slate-200 bg-slate-50 px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                          Etapas que serão copiadas ({modeloSelecionado.etapas.length})
                        </div>
                        <div className="max-h-56 divide-y divide-slate-100 overflow-y-auto">
                          {modeloSelecionado.etapas.map((et) => (
                            <div key={et.id} className="flex items-start justify-between gap-2 px-3 py-2 text-xs">
                              <div className="min-w-0">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                                    #{et.ordem}
                                  </span>
                                  <strong className="text-slate-800">{et.nome}</strong>
                                  <span
                                    className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                                      et.tipo_execucao === 'terceiros'
                                        ? 'bg-amber-100 text-amber-800'
                                        : 'bg-sky-100 text-sky-800'
                                    }`}
                                  >
                                    {et.tipo_execucao_display}
                                  </span>
                                  {et.opcional && (
                                    <span className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                                      Opcional
                                    </span>
                                  )}
                                </div>
                                {et.descricao && (
                                  <p className="mt-1 text-[11px] text-slate-500">{et.descricao}</p>
                                )}
                              </div>
                              <div className="shrink-0 text-right font-mono text-[11px] text-slate-700">
                                <div>{et.tempo_estimado_formatado}</div>
                                <div className="text-[10px] text-slate-400">{et.base_tempo_display}</div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {itemAtualTemEtapas && (
                        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
                          <div className="font-bold">Este item já possui etapas cadastradas:</div>
                          <div className="mt-1.5 flex flex-wrap gap-4">
                            <label className="inline-flex cursor-pointer items-center gap-1.5">
                              <input
                                type="radio"
                                checked={substituirEtapas}
                                onChange={() => setSubstituirEtapas(true)}
                              />
                              Substituir etapas atuais
                            </label>
                            <label className="inline-flex cursor-pointer items-center gap-1.5">
                              <input
                                type="radio"
                                checked={!substituirEtapas}
                                onChange={() => setSubstituirEtapas(false)}
                              />
                              Acrescentar ao final da rota atual
                            </label>
                          </div>
                        </div>
                      )}

                      <div className="flex justify-end">
                        <button
                          type="button"
                          disabled={salvando}
                          onClick={handleAplicar}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-50"
                        >
                          {salvando ? (
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          ) : (
                            <Check className="h-3.5 w-3.5" />
                          )}
                          Aplicar Modelo neste Item
                        </button>
                      </div>
                    </>
                  ) : null}
                </div>
              </div>
            )
          ) : (
            <form onSubmit={handleCriarModelo} className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-bold text-slate-600">
                    Nome do Modelo <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={nomeModelo}
                    onChange={(e) => setNomeModelo(e.target.value)}
                    placeholder="Ex.: Rotor Completo (Solda + Usinagem + Balanceamento)"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-600">Aplicação</label>
                  <select
                    value={tipoAplicacao}
                    onChange={(e) => setTipoAplicacao(e.target.value as TipoAplicacaoModelo)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                  >
                    {opcoesAplicacao.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="sm:col-span-3">
                  <label className="mb-1 block text-xs font-bold text-slate-600">Descrição</label>
                  <input
                    type="text"
                    value={descModelo}
                    onChange={(e) => setDescModelo(e.target.value)}
                    placeholder="Quando utilizar este modelo de referência..."
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
              </div>

              {itemAtualTemEtapas && (
                <div className="flex flex-wrap gap-4 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-700">
                    <input
                      type="radio"
                      checked={origemCriacao === 'rota_atual'}
                      onChange={() => setOrigemCriacao('rota_atual')}
                    />
                    Copiar etapas atuais deste item para o novo modelo
                  </label>
                  <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-700">
                    <input
                      type="radio"
                      checked={origemCriacao === 'manual'}
                      onChange={() => setOrigemCriacao('manual')}
                    />
                    Definir etapas manualmente
                  </label>
                </div>
              )}

              {(origemCriacao === 'manual' || !itemAtualTemEtapas) && (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Etapas do Modelo
                    </span>
                    <button
                      type="button"
                      onClick={adicionarLinhaDraft}
                      className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Etapa
                    </button>
                  </div>

                  <div className="space-y-2">
                    {etapasDraft.map((row, idx) => (
                      <div
                        key={row.uid}
                        className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3 sm:grid-cols-12"
                      >
                        <div className="sm:col-span-3">
                          <label className="mb-0.5 block text-[10.5px] font-bold text-slate-500">
                            #{idx + 1} Catálogo
                          </label>
                          <select
                            value={row.processo_catalogo_id ?? ''}
                            onChange={(e) => selecionarCatalogoDraft(row.uid, e.target.value)}
                            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                          >
                            <option value="">Personalizado</option>
                            {catalogo.map((p) => (
                              <option key={p.id} value={p.id}>
                                {p.nome}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="sm:col-span-3">
                          <label className="mb-0.5 block text-[10.5px] font-bold text-slate-500">
                            Nome *
                          </label>
                          <input
                            type="text"
                            value={row.nome}
                            onChange={(e) => atualizarDraft(row.uid, { nome: e.target.value })}
                            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="mb-0.5 block text-[10.5px] font-bold text-slate-500">
                            Tempo (min) *
                          </label>
                          <input
                            type="number"
                            min={1}
                            value={row.tempo_estimado_min}
                            onChange={(e) =>
                              atualizarDraft(row.uid, { tempo_estimado_min: e.target.value })
                            }
                            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="mb-0.5 block text-[10.5px] font-bold text-slate-500">
                            Base
                          </label>
                          <select
                            value={row.base_tempo}
                            onChange={(e) =>
                              atualizarDraft(row.uid, { base_tempo: e.target.value as BaseTempo })
                            }
                            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                          >
                            {opcoesBaseTempo.map((op) => (
                              <option key={op.value} value={op.value}>
                                {op.label}
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="sm:col-span-2">
                          <label className="mb-0.5 block text-[10.5px] font-bold text-slate-500">
                            Execução
                          </label>
                          <div className="flex items-center gap-1">
                            <select
                              value={row.tipo_execucao}
                              onChange={(e) =>
                                atualizarDraft(row.uid, {
                                  tipo_execucao: e.target.value as TipoExecucao,
                                })
                              }
                              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                            >
                              {opcoesExecucao.map((op) => (
                                <option key={op.value} value={op.value}>
                                  {op.label}
                                </option>
                              ))}
                            </select>
                            {etapasDraft.length > 1 && (
                              <button
                                type="button"
                                onClick={() =>
                                  setEtapasDraft((prev) => prev.filter((r) => r.uid !== row.uid))
                                }
                                className="rounded-lg p-1 text-rose-500 hover:bg-rose-50"
                                title="Remover etapa"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>
                        </div>
                        <div className="sm:col-span-9">
                          <input
                            type="text"
                            value={row.descricao}
                            onChange={(e) => atualizarDraft(row.uid, { descricao: e.target.value })}
                            placeholder="Descrição / instruções da etapa (opcional)"
                            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px]"
                          />
                        </div>
                        <div className="flex items-center sm:col-span-3">
                          <label className="inline-flex cursor-pointer items-center gap-1.5 text-[11px] font-medium text-slate-600">
                            <input
                              type="checkbox"
                              checked={row.opcional}
                              onChange={(e) => atualizarDraft(row.uid, { opcional: e.target.checked })}
                            />
                            Etapa opcional
                          </label>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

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
                  {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
                  Salvar Modelo Reutilizável
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
