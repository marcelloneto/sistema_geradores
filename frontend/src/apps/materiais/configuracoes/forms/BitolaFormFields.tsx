import type { Dispatch, SetStateAction } from 'react'
import type { AbaId, ConfigChoices, FormState } from '../types'

interface BitolaFormFieldsProps {
  abaAtiva: AbaId
  formState: FormState
  setFormState: Dispatch<SetStateAction<FormState>>
  choices: ConfigChoices
}

export function BitolaFormFields({
  abaAtiva,
  formState,
  setFormState,
  choices,
}: BitolaFormFieldsProps) {
  if (abaAtiva === 'bitola_chapa') {
    return (
      <>
        <div className="col-span-2">
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Rótulo Comercial
          </label>
          <input
            type="text"
            value={String(formState.rotulo ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
            placeholder='Ex.: 6,35 mm (1/4")'
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Espessura (mm) *
          </label>
          <input
            type="text"
            value={String(formState.espessura_mm ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
            placeholder="6.35"
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Tolerância (mm)
          </label>
          <input
            type="text"
            value={String(formState.tolerancia_mm ?? '0.200')}
            onChange={(e) => setFormState((p) => ({ ...p, tolerancia_mm: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
      </>
    )
  }

  if (abaAtiva === 'bitola_barra_chata') {
    return (
      <>
        <div className="col-span-2">
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Rótulo Comercial
          </label>
          <input
            type="text"
            value={String(formState.rotulo ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
            placeholder='Ex.: 2" × 1/4"'
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Largura (mm) *
          </label>
          <input
            type="text"
            value={String(formState.largura_mm ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
            placeholder="50.8"
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Espessura (mm) *
          </label>
          <input
            type="text"
            value={String(formState.espessura_mm ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
            placeholder="6.35"
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
      </>
    )
  }

  if (abaAtiva === 'bitola_cantoneira') {
    return (
      <>
        <div className="col-span-2">
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Rótulo Comercial
          </label>
          <input
            type="text"
            value={String(formState.rotulo ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
            placeholder='Ex.: 2.1/2" × 1/4"'
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Tipo de Abas
          </label>
          <select
            value={String(formState.tipo_abas ?? 'iguais')}
            onChange={(e) => setFormState((p) => ({ ...p, tipo_abas: e.target.value }))}
            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
          >
            {choices.tipos_abas.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            {formState.tipo_abas === 'desiguais' ? 'Aba A (mm) *' : 'Aba (mm) *'}
          </label>
          <input
            type="text"
            value={String(formState.largura_mm ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
            placeholder="63.5"
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
        {formState.tipo_abas === 'desiguais' && (
          <div>
            <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
              Aba B (mm) *
            </label>
            <input
              type="text"
              value={String(formState.aba_b_mm ?? '')}
              onChange={(e) => setFormState((p) => ({ ...p, aba_b_mm: e.target.value }))}
              placeholder="50.8"
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
            />
          </div>
        )}
        <div>
          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
            Espessura (mm) *
          </label>
          <input
            type="text"
            value={String(formState.espessura_mm ?? '')}
            onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
            placeholder="6.35"
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
          />
        </div>
      </>
    )
  }

  return (
    <>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Rótulo Comercial
        </label>
        <input
          type="text"
          value={String(formState.rotulo ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
          placeholder="Ex.: 50 × 50 × 3,0 mm"
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div className="col-span-2">
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Formato
        </label>
        <select
          value={String(formState.formato ?? 'tubo_quadrado')}
          onChange={(e) => setFormState((p) => ({ ...p, formato: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
        >
          {choices.formatos_tubo.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Diâm. Ext. (mm)
        </label>
        <input
          type="text"
          value={String(formState.diametro_externo_mm ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, diametro_externo_mm: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Altura / Lado (mm)
        </label>
        <input
          type="text"
          value={String(formState.altura_mm ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, altura_mm: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Largura (mm)
        </label>
        <input
          type="text"
          value={String(formState.largura_mm ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
      <div>
        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
          Parede (mm)
        </label>
        <input
          type="text"
          value={String(formState.espessura_mm ?? '')}
          onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
        />
      </div>
    </>
  )
}
