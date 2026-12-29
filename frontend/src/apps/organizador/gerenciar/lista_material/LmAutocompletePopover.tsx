import React from 'react'
import type { SugestaoCatalogoAutocomplete } from '../types'

interface Props {
  acUid: string | null
  acRect: { left: number; top: number; width: number } | null
  acItens: SugestaoCatalogoAutocomplete[]
  acIdx: number
  onSelecionar: (uid: string, sug: SugestaoCatalogoAutocomplete) => void
}

export const LmAutocompletePopover: React.FC<Props> = ({
  acUid,
  acRect,
  acItens,
  acIdx,
  onSelecionar,
}) => {
  if (!acUid || !acRect || acItens.length === 0) return null

  return (
    <div
      style={{ left: acRect.left, top: acRect.top, width: acRect.width }}
      className="fixed z-[65] max-h-64 overflow-y-auto rounded-xl border border-slate-300 bg-white shadow-xl"
    >
      {acItens.map((sug, idx) => (
        <button
          key={sug.id}
          type="button"
          onMouseDown={(e) => {
            e.preventDefault()
            onSelecionar(acUid, sug)
          }}
          className={`block w-full border-b border-slate-100 px-3 py-2 text-left text-xs last:border-b-0 ${
            idx === acIdx ? 'bg-indigo-50' : 'hover:bg-indigo-50/70'
          }`}
        >
          <div className="font-semibold text-slate-900">{sug.nome}</div>
          <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[11px]">
            {sug.codigo_material && (
              <span className="rounded bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white">
                {sug.codigo_material}
              </span>
            )}
            <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] text-slate-600">
              {sug.categoria_label || sug.tipo_display}
            </span>
            {sug.resumo_curto && <span className="text-slate-600">· {sug.resumo_curto}</span>}
            {sug.liga_metalica && <span className="text-slate-400">· {sug.liga_metalica}</span>}
          </div>
        </button>
      ))}
    </div>
  )
}
