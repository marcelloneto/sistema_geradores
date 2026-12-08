import type { Dispatch, SetStateAction } from 'react'
import { Check, Loader2, X } from 'lucide-react'
import {
  PRONTUARIO_INPUT_BASE,
  formatDecimalPlaces,
  isMultiespirasBobinado,
  splitSectionFields,
} from '../helpers'
import type {
  CableGroupKey,
  PerifericoCable,
  ProntuarioField,
  ProntuarioSection,
} from '../types'

interface EditarSecaoModalProps {
  editingSection: { tabId: string; section: ProntuarioSection } | null
  modalValues: Record<string, string | boolean>
  setModalValues: Dispatch<SetStateAction<Record<string, string | boolean>>>
  modalBarrasIguais: boolean
  setModalBarrasIguais: Dispatch<SetStateAction<boolean>>
  modalCables: Record<CableGroupKey, PerifericoCable[]>
  setModalCables: Dispatch<SetStateAction<Record<CableGroupKey, PerifericoCable[]>>>
  modalErrors: Record<string, string[]>
  salvandoModal: boolean
  onFechar: () => void
  onSubmit: (e: React.FormEvent) => void
}

export function EditarSecaoModal({
  editingSection,
  modalValues,
  setModalValues,
  modalBarrasIguais,
  setModalBarrasIguais,
  modalCables,
  setModalCables,
  modalErrors,
  salvandoModal,
  onFechar,
  onSubmit,
}: EditarSecaoModalProps) {
  if (!editingSection) return null

  function atualizarCabo(tipo: CableGroupKey, index: number, values: Partial<PerifericoCable>) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: prev[tipo].map((cabo, i) => (i === index ? { ...cabo, ...values } : cabo)),
    }))
  }

  function adicionarCabo(tipo: CableGroupKey) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: [...prev[tipo], { numero: null, descricao: '', comprimento: '', quantidade: '' }],
    }))
  }

  function renderModalInput(field: ProntuarioField & { effectiveLabel: string }) {
    const rawVal = modalValues[field.name]
    const strVal = typeof rawVal === 'boolean' ? (rawVal ? 'true' : '') : String(rawVal ?? '')
    const fieldErr = modalErrors[field.name]
    const formatGeometricDecimal =
      editingSection?.tabId === 'geometricos' && field.type === 'number'

    return (
      <div
        key={field.name}
        className={
          field.type === 'textarea' && !field.name.startsWith('obs_calco_') ? 'sm:col-span-2' : ''
        }
      >
        <label className="mb-1 block text-xs font-semibold text-slate-700">
          {field.effectiveLabel}
          {field.required ? ' *' : ''}
        </label>

        {field.type === 'select' ? (
          <select
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            className={PRONTUARIO_INPUT_BASE}
          >
            <option value="">— Selecione —</option>
            {field.options?.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        ) : field.type === 'textarea' ? (
          <textarea
            rows={field.name.startsWith('obs_calco_') ? 2 : 3}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            className={PRONTUARIO_INPUT_BASE}
          />
        ) : field.type === 'checkbox' ? (
          <input
            type="checkbox"
            checked={Boolean(rawVal)}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.checked }))
            }
            className="h-4 w-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
          />
        ) : (
          <input
            type={
              field.type === 'number' && !formatGeometricDecimal
                ? 'number'
                : field.type === 'date'
                ? 'date'
                : 'text'
            }
            inputMode={formatGeometricDecimal ? 'decimal' : undefined}
            step={formatGeometricDecimal ? undefined : field.step || undefined}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            onBlur={
              formatGeometricDecimal
                ? (e) =>
                    setModalValues((prev) => ({
                      ...prev,
                      [field.name]: formatDecimalPlaces(e.target.value),
                    }))
                : undefined
            }
            className={PRONTUARIO_INPUT_BASE}
          />
        )}

        {fieldErr && <p className="mt-1 text-xs text-rose-600">{fieldErr.join(' ')}</p>}
      </div>
    )
  }

  const sec = editingSection.section
  let modalImgUrl = sec.image_url
  if (sec.image_selector_field && sec.image_map) {
    const selVal = String(modalValues[sec.image_selector_field] ?? '')
    if (selVal && sec.image_map[selVal]) {
      modalImgUrl = sec.image_map[selVal]
    }
  }

  const modalTipoBobina =
    sec.id === 'bobinado' ? String(modalValues['tipo_bobina'] ?? '') : undefined
  const split = splitSectionFields(
    sec,
    sec.barras_toggle ? modalBarrasIguais : undefined,
    modalTipoBobina
  )
  const mostrarToggle =
    Boolean(sec.barras_toggle) &&
    !sec.barras_toggle?.readonly_toggle &&
    !isMultiespirasBobinado(sec, modalTipoBobina)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-[1px]"
      onClick={() => {
        if (!salvandoModal) onFechar()
      }}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-emerald-700 px-5 py-3.5 text-white">
          <div>
            <span className="block text-[11px] font-semibold uppercase tracking-wider text-emerald-200">
              Editar Seção
            </span>
            <h3 className="text-base font-bold">{sec.title}</h3>
          </div>
          <button
            type="button"
            disabled={salvandoModal}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={onSubmit} className="space-y-4 overflow-y-auto p-5">
          {modalImgUrl && (
            <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <img
                src={modalImgUrl}
                alt={sec.image_alt || sec.title}
                className="max-h-52 w-auto rounded-lg object-contain"
              />
            </div>
          )}

          {mostrarToggle && (
            <label className="flex cursor-pointer items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs font-semibold text-emerald-900">
              <span>Barras de fundo e topo iguais</span>
              <input
                type="checkbox"
                checked={modalBarrasIguais}
                onChange={(e) => setModalBarrasIguais(e.target.checked)}
                className="h-4 w-4 rounded border-emerald-300 text-emerald-600 focus:ring-emerald-500"
              />
            </label>
          )}

          {split.beforeBarFields.length > 0 && (
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {split.beforeBarFields.map(renderModalInput)}
            </div>
          )}

          {split.hasDualBarGroup && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4">
              {(split.beforeBarFields.length > 0 || split.afterBarFields.length > 0) && (
                <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-600">
                  {split.groupTitle}
                </h4>
              )}

              {split.barrasIguais ? (
                <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                  {split.singleBarFields.map(renderModalInput)}
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div className="space-y-3 rounded-xl border border-emerald-200/80 bg-white p-3.5">
                    <div className="border-b border-emerald-100 pb-1.5 text-xs font-bold text-emerald-800">
                      Barra de Topo
                    </div>
                    {split.topoFields.map(renderModalInput)}
                  </div>

                  <div className="space-y-3 rounded-xl border border-sky-200/80 bg-white p-3.5">
                    <div className="border-b border-sky-100 pb-1.5 text-xs font-bold text-sky-800">
                      Barra de Fundo
                    </div>
                    {split.fundoFields.map(renderModalInput)}
                  </div>
                </div>
              )}
            </div>
          )}

          {split.afterBarFields.length > 0 && (
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {split.afterBarFields.map(renderModalInput)}
            </div>
          )}

          {editingSection.tabId === 'perifericos' && sec.id === 'inferior' && (
            <div className="space-y-4">
              {(
                [
                  ['barra_terminal', 'Barra à terminal'],
                  ['fora_carcaca', 'Cabo fora da carcaça'],
                ] as const
              ).map(([tipo, titulo]) => {
                const current = modalCables[tipo]
                const nextNumber = Math.max(0, ...current.map((c) => c.numero || 0))
                return (
                  <section key={tipo} className="rounded-xl border border-slate-200 p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <h4 className="text-xs font-bold text-slate-800">{titulo}</h4>
                      <button
                        type="button"
                        onClick={() => adicionarCabo(tipo)}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Adicionar cabo
                      </button>
                    </div>
                    {current.length === 0 && (
                      <p className="text-xs text-slate-400">Nenhum cabo cadastrado.</p>
                    )}
                    <div className="space-y-3">
                      {current.map((cabo, index) => (
                        <div
                          key={tipo + '-' + index}
                          className="grid grid-cols-1 gap-3 rounded-lg bg-slate-50 p-3 sm:grid-cols-12 sm:items-end"
                        >
                          <div className="sm:col-span-1">
                            <span className="block text-[10px] font-semibold text-slate-500">
                              Nº
                            </span>
                            <strong className="text-sm">
                              {cabo.numero ??
                                nextNumber +
                                  current.slice(0, index).filter((item) => item.numero === null)
                                    .length}
                            </strong>
                          </div>
                          <label className="sm:col-span-5">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Descrição
                            </span>
                            <input
                              value={cabo.descricao}
                              maxLength={150}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { descricao: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <label className="sm:col-span-3">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Comprimento (m)
                            </span>
                            <input
                              type="number"
                              min="0"
                              step="0.01"
                              value={cabo.comprimento}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { comprimento: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <label className="sm:col-span-2">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Quantidade
                            </span>
                            <input
                              type="number"
                              min="1"
                              step="1"
                              value={cabo.quantidade}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { quantidade: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <button
                            type="button"
                            onClick={() =>
                              setModalCables((prev) => ({
                                ...prev,
                                [tipo]: prev[tipo].filter((_, i) => i !== index),
                              }))
                            }
                            className="rounded-lg p-2 text-rose-600 hover:bg-rose-50 sm:col-span-1"
                            aria-label={'Remover registro ' + (cabo.numero ?? index + 1)}
                          >
                            <X className="h-4 w-4" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </section>
                )
              })}
            </div>
          )}

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
            <button
              type="button"
              disabled={salvandoModal}
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvandoModal}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-60"
            >
              {salvandoModal ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
              Salvar Alterações
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
