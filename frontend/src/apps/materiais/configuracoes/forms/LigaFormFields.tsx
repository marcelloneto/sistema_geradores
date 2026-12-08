import type { Dispatch, SetStateAction } from 'react'
import type { FormState } from '../types'

interface LigaFormFieldsProps {
  formState: FormState
  setFormState: Dispatch<SetStateAction<FormState>>
}

export function LigaFormFields({ formState, setFormState }: LigaFormFieldsProps) {
  return (
    <>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Código *
        </label>
        <input
          type="text"
          value={String(formState.codigo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, codigo: e.target.value }))}
          placeholder="AISI 304"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Nome de Exibição
        </label>
        <input
          type="text"
          value={String(formState.nome ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, nome: e.target.value }))}
          placeholder="Aço Inox AISI 304"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Sigla Código
        </label>
        <input
          type="text"
          value={String(formState.sigla_codigo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, sigla_codigo: e.target.value }))}
          placeholder="304"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Densidade (kg/m³) *
        </label>
        <input
          type="text"
          value={String(formState.densidade_kg_m3 ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, densidade_kg_m3: e.target.value }))}
          placeholder="7850.00"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Sinônimos PDF (CSV)
        </label>
        <input
          type="text"
          value={String(formState.aliases ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, aliases: e.target.value }))}
          placeholder="304,INOX 304,AISI 304"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Ordem
        </label>
        <input
          type="number"
          value={String(formState.ordem ?? '50')}
          onChange={(e) => setFormState((p) => ({ ...p, ordem: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
    </>
  )
}
