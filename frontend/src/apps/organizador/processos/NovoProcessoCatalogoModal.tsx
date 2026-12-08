import React, { useEffect, useState } from 'react'
import { Loader2, Plus, X } from 'lucide-react'
import type { BaseTempo, OpcaoSelect, PayloadNovoProcessoCatalogo, TipoExecucao } from './types'

interface Props {
  aberto: boolean
  opcoesCategorias: OpcaoSelect[]
  opcoesExecucao: OpcaoSelect[]
  opcoesBaseTempo: OpcaoSelect[]
  salvando: boolean
  onCriar: (payload: PayloadNovoProcessoCatalogo) => Promise<void>
  onFechar: () => void
}

export const NovoProcessoCatalogoModal: React.FC<Props> = ({
  aberto,
  opcoesCategorias,
  opcoesExecucao,
  opcoesBaseTempo,
  salvando,
  onCriar,
  onFechar,
}) => {
  const [nome, setNome] = useState('')
  const [categoria, setCategoria] = useState('outro')
  const [descricaoPadrao, setDescricaoPadrao] = useState('')
  const [execucaoPadrao, setExecucaoPadrao] = useState<TipoExecucao>('interna')
  const [tempoPadrao, setTempoPadrao] = useState('')
  const [prazoPadraoDias, setPrazoPadraoDias] = useState('')
  const [baseTempoPadrao, setBaseTempoPadrao] = useState<BaseTempo>('unidade')
  const [erro, setErro] = useState<string | null>(null)

  useEffect(() => {
    if (!aberto) return
    setNome('')
    setCategoria(opcoesCategorias[0]?.value || 'outro')
    setDescricaoPadrao('')
    setExecucaoPadrao('interna')
    setTempoPadrao('')
    setPrazoPadraoDias('')
    setBaseTempoPadrao('unidade')
    setErro(null)
  }, [aberto, opcoesCategorias])

  if (!aberto) return null

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setErro(null)
    if (!nome.trim()) {
      setErro('Informe o nome do processo.')
      return
    }
    const ehTerceiros = execucaoPadrao === 'terceiros'
    const tempoNum = !ehTerceiros && tempoPadrao.trim() ? parseInt(tempoPadrao, 10) : null
    const prazoNum = ehTerceiros && prazoPadraoDias.trim() ? parseInt(prazoPadraoDias, 10) : null
    if (tempoNum !== null && (!Number.isFinite(tempoNum) || tempoNum < 1)) {
      setErro('O tempo padrão deve ser um inteiro maior que zero minutos.')
      return
    }
    if (prazoNum !== null && (!Number.isFinite(prazoNum) || prazoNum < 1)) {
      setErro('O prazo padrão deve ser um inteiro maior que zero dias úteis.')
      return
    }
    try {
      await onCriar({
        nome: nome.trim(),
        categoria,
        descricao_padrao: descricaoPadrao.trim(),
        execucao_padrao: execucaoPadrao,
        tempo_padrao_min: tempoNum,
        prazo_padrao_dias: prazoNum,
        base_tempo_padrao: ehTerceiros ? 'lote' : baseTempoPadrao,
      })
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao cadastrar processo no catálogo.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => !salvando && onFechar()}
    >
      <div
        className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <div>
            <h3 className="text-sm font-bold">Novo Processo no Catálogo</h3>
            <p className="mt-0.5 text-[11px] text-slate-300">
              Complementa o catálogo persistido no banco para uso em qualquer projeto.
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

        <form onSubmit={handleSubmit} className="space-y-3 p-5">
          {erro && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">
              {erro}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-bold text-slate-600">
                Nome do Processo <span className="text-rose-600">*</span>
              </label>
              <input
                type="text"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                placeholder="Ex.: Metalização por Aspersão Térmica"
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-indigo-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-bold text-slate-600">Categoria</label>
              <select
                value={categoria}
                onChange={(e) => setCategoria(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
              >
                {opcoesCategorias.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-bold text-slate-600">Execução Padrão</label>
              <select
                value={execucaoPadrao}
                onChange={(e) => setExecucaoPadrao(e.target.value as TipoExecucao)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
              >
                {opcoesExecucao.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>

            {execucaoPadrao === 'terceiros' ? (
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-bold text-amber-800">
                  Prazo Padrão (dias úteis)
                </label>
                <input
                  type="number"
                  min={1}
                  value={prazoPadraoDias}
                  onChange={(e) => setPrazoPadraoDias(e.target.value)}
                  placeholder="Ex.: 5 (opcional)"
                  className="w-full rounded-xl border border-amber-300 bg-amber-50/40 px-3 py-2 font-mono text-xs"
                />
              </div>
            ) : (
              <>
                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-600">Tempo Padrão (min)</label>
                  <input
                    type="number"
                    min={1}
                    value={tempoPadrao}
                    onChange={(e) => setTempoPadrao(e.target.value)}
                    placeholder="Opcional"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs font-bold text-slate-600">Base de Tempo Padrão</label>
                  <select
                    value={baseTempoPadrao}
                    onChange={(e) => setBaseTempoPadrao(e.target.value as BaseTempo)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                  >
                    {opcoesBaseTempo.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>
              </>
            )}

            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-bold text-slate-600">
                Descrição / Instruções Padrão
              </label>
              <textarea
                rows={2}
                value={descricaoPadrao}
                onChange={(e) => setDescricaoPadrao(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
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
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
              Cadastrar no Catálogo
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
