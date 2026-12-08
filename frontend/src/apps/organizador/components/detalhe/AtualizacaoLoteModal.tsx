import { Loader2, X } from 'lucide-react'
import type React from 'react'

interface Props {
  aberto: boolean
  quantidadeSelecionados: number
  statusOptions: string[]
  responsaveisOptions: string[]
  loteStatus: string
  loteResp: string
  salvando: boolean
  onChangeStatus: (val: string) => void
  onChangeResp: (val: string) => void
  onConfirmar: (e: React.FormEvent) => void
  onFechar: () => void
}

export function AtualizacaoLoteModal({
  aberto,
  quantidadeSelecionados,
  statusOptions,
  responsaveisOptions,
  loteStatus,
  loteResp,
  salvando,
  onChangeStatus,
  onChangeResp,
  onConfirmar,
  onFechar,
}: Props) {
  if (!aberto) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-[1px]"
      onClick={onFechar}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-3.5">
          <h3 className="text-sm font-bold text-slate-900">
            Atualizar Documentos em Lote ({quantidadeSelecionados})
          </h3>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <form onSubmit={onConfirmar} className="space-y-4 p-5">
          <div>
            <label className="mb-1 block text-xs font-bold text-slate-700">Novo Status</label>
            <select
              value={loteStatus}
              onChange={(e) => onChangeStatus(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
            >
              <option value="">-- Manter / Não alterar --</option>
              {statusOptions.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-bold text-slate-700">Novo Responsável</label>
            <select
              value={loteResp}
              onChange={(e) => onChangeResp(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:bg-white focus:outline-none"
            >
              <option value="">-- Manter / Não alterar --</option>
              {responsaveisOptions.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-bold text-white hover:bg-blue-500 disabled:opacity-60"
            >
              {salvando && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Confirmar Atualização
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
