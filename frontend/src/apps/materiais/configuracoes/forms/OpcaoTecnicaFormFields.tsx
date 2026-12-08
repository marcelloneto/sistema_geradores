import type { Dispatch, SetStateAction } from 'react'
import type { ConfigChoices, FormState } from '../types'

interface OpcaoTecnicaFormFieldsProps {
  formState: FormState
  setFormState: Dispatch<SetStateAction<FormState>>
  choices: ConfigChoices
}

export function OpcaoTecnicaFormFields({
  formState,
  setFormState,
  choices,
}: OpcaoTecnicaFormFieldsProps) {
  return (
    <>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Grupo *
        </label>
        <select
          value={String(formState.grupo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, grupo: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          {choices.grupos_opcoes.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Nome / Valor *
        </label>
        <input
          type="text"
          value={String(formState.nome ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, nome: e.target.value }))}
          placeholder="Ex.: M14 ou Nomex"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Código (opcional)
        </label>
        <input
          type="text"
          value={String(formState.codigo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, codigo: e.target.value }))}
          placeholder="Auto"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
    </>
  )
}
