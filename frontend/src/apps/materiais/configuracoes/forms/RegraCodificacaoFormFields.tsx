import type { Dispatch, SetStateAction } from 'react'
import type { ConfigChoices, FormState } from '../types'

interface RegraCodificacaoFormFieldsProps {
  formState: FormState
  setFormState: Dispatch<SetStateAction<FormState>>
  choices: ConfigChoices
}

export function RegraCodificacaoFormFields({
  formState,
  setFormState,
  choices,
}: RegraCodificacaoFormFieldsProps) {
  const tipoSel = String(formState.tipo_material ?? 'fixador')
  const opcoesSub = choices.subtipos_por_tipo?.[tipoSel] || []
  const valAtual = String(formState.subtipo ?? '')
  const temAtual = !valAtual || opcoesSub.some((o) => o.value === valAtual)

  return (
    <>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Tipo Material *
        </label>
        <select
          value={tipoSel}
          onChange={(e) => {
            const novoTipo = e.target.value
            const opcoesNovo = choices.subtipos_por_tipo?.[novoTipo] || []
            const subAtual = String(formState.subtipo ?? '')
            const subValido = opcoesNovo.some((o) => o.value === subAtual)
            setFormState((p) => ({
              ...p,
              tipo_material: novoTipo,
              subtipo: subValido ? subAtual : '',
            }))
          }}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          {choices.tipos_material.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Subtipo
        </label>
        <select
          value={valAtual}
          onChange={(e) => setFormState((p) => ({ ...p, subtipo: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          <option value="">— (Padrão / Geral)</option>
          {opcoesSub.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
          {!temAtual && <option value={valAtual}>{valAtual}</option>}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Prefixo *
        </label>
        <input
          type="text"
          value={String(formState.prefixo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, prefixo: e.target.value }))}
          placeholder="FIX-PA"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Prioridade
        </label>
        <input
          type="number"
          value={String(formState.prioridade ?? '50')}
          onChange={(e) => setFormState((p) => ({ ...p, prioridade: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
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
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Descrição / Exemplo
        </label>
        <input
          type="text"
          value={String(formState.descricao ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, descricao: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
    </>
  )
}
