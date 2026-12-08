import type { Dispatch, SetStateAction } from 'react'
import type { ConfigChoices, FormState } from '../types'

interface NormaFormFieldsProps {
  formState: FormState
  setFormState: Dispatch<SetStateAction<FormState>>
  choices: ConfigChoices
}

export function NormaFormFields({ formState, setFormState, choices }: NormaFormFieldsProps) {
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
          placeholder="DIN 912"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Órgão
        </label>
        <select
          value={String(formState.orgao ?? 'DIN')}
          onChange={(e) => setFormState((p) => ({ ...p, orgao: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          {choices.orgaos_norma.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Categoria LM
        </label>
        <select
          value={String(formState.categoria_lm ?? 'fixador')}
          onChange={(e) => setFormState((p) => ({ ...p, categoria_lm: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          {choices.categorias_lm_norma.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Prefixo Código
        </label>
        <input
          type="text"
          value={String(formState.prefixo_codigo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, prefixo_codigo: e.target.value }))}
          placeholder="PA, PS, AR..."
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Descrição
        </label>
        <input
          type="text"
          value={String(formState.descricao ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, descricao: e.target.value }))}
          placeholder="Parafuso Allen Cabeça Cilíndrica"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Palavras-chave PDF (CSV)
        </label>
        <input
          type="text"
          value={String(formState.palavras_chave ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, palavras_chave: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
    </>
  )
}
