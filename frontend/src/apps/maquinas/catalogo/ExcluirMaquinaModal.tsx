import { AlertTriangle, Trash2, X } from 'lucide-react'
import type { MaquinaItem } from '../types'

interface ExcluirMaquinaModalProps {
  maquina: MaquinaItem | null
  excluindo: boolean
  onFechar: () => void
  onConfirmar: () => void
}

export function ExcluirMaquinaModal({
  maquina,
  excluindo,
  onFechar,
  onConfirmar,
}: ExcluirMaquinaModalProps) {
  if (!maquina) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={() => {
        if (!excluindo) onFechar()
      }}
    >
      <div
        className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-rose-600 px-5 py-3.5 text-white">
          <h2 className="flex items-center gap-2 text-sm font-bold">
            <AlertTriangle className="h-4 w-4" />
            Confirmar Exclusão
          </h2>
          <button
            type="button"
            disabled={excluindo}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="px-5 py-5 text-center">
          <p className="text-sm text-slate-600">Tem certeza que deseja excluir a máquina?</p>
          <div className="mt-2 font-mono text-xl font-extrabold text-rose-600">
            {maquina.numero_serie}
          </div>
          <p className="mt-1 text-xs font-medium text-slate-500">
            {maquina.cliente_nome}
          </p>
          <p className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
            Esta ação apagará todo o prontuário técnico e histórico associado a este ativo.
          </p>
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
          <button
            type="button"
            disabled={excluindo}
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={excluindo}
            onClick={onConfirmar}
            className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
          >
            <Trash2 className="h-3.5 w-3.5" />
            {excluindo ? 'Excluindo...' : 'Excluir'}
          </button>
        </div>
      </div>
    </div>
  )
}
