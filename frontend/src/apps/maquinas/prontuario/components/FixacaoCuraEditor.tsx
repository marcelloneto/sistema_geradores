import { Plus, Trash2 } from 'lucide-react'
import type { FixacaoCura } from '../types'

interface Props {
  value: FixacaoCura[]
  onChange: (items: FixacaoCura[]) => void
}

const input = 'w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100'

export function FixacaoCuraEditor({ value, onChange }: Props) {
  function update(index: number, patch: Partial<FixacaoCura>) {
    onChange(value.map((item, i) => i === index ? { ...item, ...patch } : item))
  }

  return (
    <section className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h4 className="text-sm font-bold text-slate-800">Fixações da cura da isolação</h4>
          <p className="mt-1 text-xs text-slate-500">Cadastre cada bitola em uma linha. O comprimento pode ficar vazio para porcas.</p>
        </div>
        <button type="button" onClick={() => onChange([...value, { tipo: 'barra_roscada', tamanho: '', comprimento_mm: '', quantidade: '1' }])}
          className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700">
          <Plus className="h-3.5 w-3.5" /> Adicionar
        </button>
      </div>
      {value.length === 0 && <p className="rounded-lg border border-dashed border-slate-300 bg-white p-4 text-center text-xs text-slate-500">Nenhuma fixação cadastrada.</p>}
      {value.map((item, index) => (
        <div key={item.id ?? index} className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-white p-3 sm:grid-cols-12 sm:items-end">
          <label className="sm:col-span-3">
            <span className="mb-1 block text-[11px] font-semibold text-slate-600">Tipo</span>
            <select value={item.tipo} onChange={(event) => update(index, { tipo: event.target.value as FixacaoCura['tipo'] })} className={input}>
              <option value="barra_roscada">Barra roscada</option><option value="porca">Porca</option>
            </select>
          </label>
          <label className="sm:col-span-3">
            <span className="mb-1 block text-[11px] font-semibold text-slate-600">Tamanho / bitola</span>
            <input value={item.tamanho} maxLength={60} placeholder="M10, 3/8..." onChange={(event) => update(index, { tamanho: event.target.value })} className={input} />
          </label>
          <label className="sm:col-span-3">
            <span className="mb-1 block text-[11px] font-semibold text-slate-600">Comprimento (mm, opcional)</span>
            <input type="number" min="0.01" step="0.01" value={item.comprimento_mm} onChange={(event) => update(index, { comprimento_mm: event.target.value })} className={input} />
          </label>
          <label className="sm:col-span-2">
            <span className="mb-1 block text-[11px] font-semibold text-slate-600">Quantidade</span>
            <input type="number" min="1" step="1" value={item.quantidade} onChange={(event) => update(index, { quantidade: event.target.value })} className={input} />
          </label>
          <button type="button" onClick={() => onChange(value.filter((_, i) => i !== index))} aria-label={'Remover fixacao ' + (index + 1)} className="rounded-lg p-2 text-rose-600 hover:bg-rose-50 sm:col-span-1">
            <Trash2 className="mx-auto h-4 w-4" />
          </button>
        </div>
      ))}
    </section>
  )
}
