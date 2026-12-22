import { useEffect, useRef, useState } from 'react'
import { Info, X } from 'lucide-react'
import type { MemoriaCalculo } from './types'

interface Props {
  memoria?: MemoriaCalculo | null
  alinhar?: 'left' | 'right'
  label?: string
}

export function FormulaInfoTooltip({
  memoria,
  alinhar = 'right',
  label = 'Ver memória de cálculo',
}: Props) {
  const [hover, setHover] = useState(false)
  const [fixado, setFixado] = useState(false)
  const containerRef = useRef<HTMLSpanElement | null>(null)

  const aberto = hover || fixado

  useEffect(() => {
    if (!aberto) return
    function handleOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setFixado(false)
        setHover(false)
      }
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setFixado(false)
        setHover(false)
      }
    }
    document.addEventListener('mousedown', handleOutside)
    document.addEventListener('keydown', handleKey)
    return () => {
      document.removeEventListener('mousedown', handleOutside)
      document.removeEventListener('keydown', handleKey)
    }
  }, [aberto])

  if (!memoria || !memoria.passos?.length) return null

  return (
    <span
      ref={containerRef}
      className="relative inline-flex items-center"
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
    >
      <button
        type="button"
        aria-label={label}
        aria-expanded={aberto}
        onFocus={() => setHover(true)}
        onBlur={(event) => {
          if (!containerRef.current?.contains(event.relatedTarget as Node)) {
            setHover(false)
          }
        }}
        onClick={(event) => {
          event.stopPropagation()
          setFixado((prev) => !prev)
        }}
        className={`inline-flex h-6 w-6 items-center justify-center rounded-full transition focus:outline-none focus:ring-2 focus:ring-amber-500/40 ${
          fixado
            ? 'bg-amber-500 text-slate-950'
            : 'bg-slate-100 text-slate-600 hover:bg-amber-100 hover:text-amber-800'
        }`}
      >
        <Info className="h-3.5 w-3.5" />
      </button>

      {aberto && (
        <div
          role="tooltip"
          className={`absolute top-full z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-2xl border border-slate-200 bg-white text-left shadow-xl sm:w-[420px] ${
            alinhar === 'right' ? 'right-0' : 'left-0'
          }`}
        >
          <div className="flex items-center justify-between gap-2 border-b border-slate-100 bg-slate-50 px-3.5 py-2.5 rounded-t-2xl">
            <div className="min-w-0">
              <span className="block text-[10px] font-bold uppercase tracking-wider text-amber-700">
                Memória de cálculo
              </span>
              <h5 className="truncate text-xs font-bold text-slate-900">{memoria.titulo}</h5>
            </div>
            {fixado && (
              <button
                type="button"
                aria-label="Fechar memória de cálculo"
                onClick={(event) => {
                  event.stopPropagation()
                  setFixado(false)
                  setHover(false)
                }}
                className="rounded-md p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <div className="max-h-80 space-y-2.5 overflow-y-auto p-3.5">
            {memoria.passos.map((passo, index) => (
              <div
                key={`${passo.titulo}-${index}`}
                className="rounded-xl border border-slate-100 bg-slate-50/70 p-2.5"
              >
                <div className="text-[11px] font-bold text-slate-800">{passo.titulo}</div>
                <p className="mt-0.5 text-[11px] leading-snug text-slate-600">{passo.formula}</p>
                <div className="mt-1.5 rounded-lg bg-white px-2 py-1 font-mono text-[11px] font-semibold text-slate-900 ring-1 ring-slate-200/80">
                  {passo.substituicao}
                </div>
              </div>
            ))}

            {memoria.observacao && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] font-medium text-amber-900">
                {memoria.observacao}
              </div>
            )}
          </div>
        </div>
      )}
    </span>
  )
}
