import React, { useEffect, useState } from 'react'
import { Wrench, X } from 'lucide-react'
import { AbaProcessosItem } from './AbaProcessosItem'
import type { EntidadeProcessoInfo, ResumoProcessoArvore } from './types'

export interface AlvoProcessosModal {
  url: string
  titulo: string
  subtitulo: string
  tipoLabel: string
}

interface Props {
  alvo: AlvoProcessosModal | null
  csrfToken: string
  onFechar: () => void
  onResumoAtualizado?: (entidade: EntidadeProcessoInfo, resumo: ResumoProcessoArvore) => void
}

export const ProcessosItemModal: React.FC<Props> = ({
  alvo,
  csrfToken,
  onFechar,
  onResumoAtualizado,
}) => {
  const [toastLocal, setToastLocal] = useState<string | null>(null)

  useEffect(() => {
    if (!toastLocal) return
    const t = window.setTimeout(() => setToastLocal(null), 4000)
    return () => window.clearTimeout(t)
  }, [toastLocal])

  useEffect(() => {
    if (!alvo) setToastLocal(null)
  }, [alvo])

  if (!alvo) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/65 p-3 backdrop-blur-xs sm:p-5"
      onClick={onFechar}
    >
      <div
        className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho dedicado à entidade da estrutura do projeto */}
        <div className="flex items-start justify-between gap-3 bg-slate-900 px-5 py-4 text-white">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
              <span>Processos de Fabricação</span>
              <span>•</span>
              <span className="rounded bg-indigo-500/30 px-1.5 py-0.5 text-white">
                {alvo.tipoLabel}
              </span>
            </div>
            <h2 className="mt-1 flex items-center gap-2 truncate text-lg font-bold">
              <Wrench className="h-5 w-5 shrink-0 text-indigo-400" />
              <span className="truncate">{alvo.titulo}</span>
            </h2>
            {alvo.subtitulo && (
              <p className="mt-0.5 truncate text-xs text-slate-300">{alvo.subtitulo}</p>
            )}
          </div>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
            title="Fechar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Conteúdo */}
        <div className="flex-1 overflow-y-auto bg-white p-5">
          {toastLocal && (
            <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
              {toastLocal}
            </div>
          )}

          <AbaProcessosItem
            key={alvo.url}
            obterUrl={alvo.url}
            csrfToken={csrfToken}
            ativo={Boolean(alvo)}
            onToast={(msg) => setToastLocal(msg)}
            onResumoAtualizado={onResumoAtualizado}
          />
        </div>
      </div>
    </div>
  )
}
