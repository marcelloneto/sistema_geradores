import { AlertTriangle, Ban, Trash2, X } from 'lucide-react'

interface AcoesLoteProps {
  quantidadeSelecionada: number
  processandoLote: boolean
  confirmandoExclusaoLote: boolean
  onAbrirConfirmacaoExclusao: () => void
  onFecharConfirmacaoExclusao: () => void
  onExecutarAcao: (acao: 'inativar' | 'excluir') => void
  onDesmarcarTodos: () => void
}

export function AcoesLote({
  quantidadeSelecionada,
  processandoLote,
  confirmandoExclusaoLote,
  onAbrirConfirmacaoExclusao,
  onFecharConfirmacaoExclusao,
  onExecutarAcao,
  onDesmarcarTodos,
}: AcoesLoteProps) {
  return (
    <>
      {quantidadeSelecionada > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 shadow-xs">
          <span className="text-xs font-bold text-rose-900">
            {quantidadeSelecionada} material(is) selecionado(s)
          </span>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={processandoLote}
              onClick={() => onExecutarAcao('inativar')}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
            >
              <Ban className="h-3.5 w-3.5" />
              Inativar Selecionados
            </button>
            <button
              type="button"
              disabled={processandoLote}
              onClick={onAbrirConfirmacaoExclusao}
              className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Excluir Selecionados
            </button>
            <button
              type="button"
              onClick={onDesmarcarTodos}
              className="rounded-xl px-2 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
            >
              Desmarcar
            </button>
          </div>
        </div>
      )}

      {confirmandoExclusaoLote && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!processandoLote) onFecharConfirmacaoExclusao()
          }}
        >
          <div
            className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-rose-600 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <AlertTriangle className="h-4 w-4" />
                Excluir em Lote
              </h2>
              <button
                type="button"
                disabled={processandoLote}
                onClick={onFecharConfirmacaoExclusao}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="px-5 py-5 text-center">
              <p className="text-sm text-slate-600">
                Confirma a exclusão de{' '}
                <strong className="text-rose-600">{quantidadeSelecionada} material(is)</strong>?
              </p>
              <p className="mt-2 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Materiais vinculados a máquinas ou orçamentos serão preservados automaticamente.
              </p>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={processandoLote}
                onClick={onFecharConfirmacaoExclusao}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={processandoLote}
                onClick={() => onExecutarAcao('excluir')}
                className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                {processandoLote ? 'Excluindo...' : 'Confirmar Exclusão'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
