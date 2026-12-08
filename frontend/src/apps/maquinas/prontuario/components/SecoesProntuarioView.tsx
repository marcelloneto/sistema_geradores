import { Pencil } from 'lucide-react'
import {
  getFieldDisplay,
  isMultiespirasBobinado,
  splitSectionFields,
} from '../helpers'
import type { ProntuarioSection, ProntuarioTab } from '../types'

interface SecoesProntuarioViewProps {
  activeTab: ProntuarioTab
  onAlternarBarrasIguais: (tabId: string, toggleField: string, novoValor: boolean) => void
  onEditarSecao: (tabId: string, section: ProntuarioSection) => void
}

export function SecoesProntuarioView({
  activeTab,
  onAlternarBarrasIguais,
  onEditarSecao,
}: SecoesProntuarioViewProps) {
  return (
    <div className="space-y-5">
      {activeTab.sections.map((section) => {
        const split = splitSectionFields(section)

        return (
          <section
            key={section.id}
            className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/80 px-5 py-3.5">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{section.title}</h3>
                {section.subtitle && (
                  <p className="mt-0.5 text-xs text-slate-500">{section.subtitle}</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {section.barras_toggle &&
                  !section.barras_toggle.readonly_toggle &&
                  !isMultiespirasBobinado(section) && (
                    <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700">
                      <input
                        type="checkbox"
                        checked={section.barras_toggle.value}
                        onChange={(e) =>
                          onAlternarBarrasIguais(
                            activeTab.id,
                            section.barras_toggle!.field,
                            e.target.checked
                          )
                        }
                        className="h-3.5 w-3.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                      />
                      <span>Barras de fundo e topo iguais</span>
                    </label>
                  )}

                <button
                  type="button"
                  onClick={() => onEditarSecao(activeTab.id, section)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-700"
                >
                  <Pencil className="h-3.5 w-3.5" />
                  Editar
                </button>
              </div>
            </div>

            <div className="p-5">
              <div
                className={
                  section.image_url
                    ? 'grid grid-cols-1 gap-5 lg:grid-cols-12 lg:items-start'
                    : ''
                }
              >
                {section.image_url && (
                  <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200/90 bg-slate-50/70 p-3 lg:col-span-4">
                    <img
                      src={section.image_url}
                      alt={section.image_alt || section.title}
                      className="max-h-60 w-auto rounded-lg object-contain"
                    />
                    <span className="mt-2 text-[11px] font-medium text-slate-400">
                      Referência técnica
                    </span>
                  </div>
                )}

                <div className={section.image_url ? 'space-y-4 lg:col-span-8' : 'space-y-4'}>
                  {split.beforeBarFields.length > 0 && (
                    <div
                      className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                        section.image_url
                          ? ''
                          : section.id === 'calco' || section.id === 'obs_calco'
                          ? 'lg:grid-cols-2'
                          : 'lg:grid-cols-3'
                      }`}
                    >
                      {split.beforeBarFields.map((field) => (
                        <div
                          key={field.name}
                          className={`rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 ${
                            field.type === 'textarea' && section.id !== 'obs_calco'
                              ? 'sm:col-span-2 lg:col-span-3'
                              : ''
                          }`}
                        >
                          <span className="block text-[11px] font-medium text-slate-500">
                            {field.effectiveLabel}
                          </span>
                          <strong className="mt-0.5 block break-words text-sm text-slate-900">
                            {getFieldDisplay(field, activeTab.id)}
                          </strong>
                        </div>
                      ))}
                    </div>
                  )}

                  {split.hasDualBarGroup && (
                    <div className="rounded-xl border border-slate-200/90 bg-slate-50/40 p-3.5">
                      {(split.beforeBarFields.length > 0 || split.afterBarFields.length > 0) && (
                        <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-600">
                          {split.groupTitle}
                        </h4>
                      )}

                      {split.barrasIguais ? (
                        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                          {split.singleBarFields.map((field) => (
                            <div
                              key={field.name}
                              className="rounded-xl border border-slate-200/80 bg-white p-3"
                            >
                              <span className="block text-[11px] font-medium text-slate-500">
                                {field.effectiveLabel}
                              </span>
                              <strong className="mt-0.5 block break-words text-sm text-slate-900">
                                {getFieldDisplay(field, activeTab.id)}
                              </strong>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                          <div className="space-y-2.5 rounded-xl border border-emerald-200/70 bg-white p-3">
                            <div className="border-b border-emerald-100 pb-1.5 text-xs font-bold text-emerald-800">
                              Barra de Topo
                            </div>
                            {split.topoFields.map((field) => (
                              <div
                                key={field.name}
                                className="flex items-center justify-between gap-2 text-xs"
                              >
                                <span className="text-slate-500">{field.effectiveLabel}</span>
                                <strong className="font-mono text-sm text-slate-900">
                                  {getFieldDisplay(field, activeTab.id)}
                                </strong>
                              </div>
                            ))}
                          </div>

                          <div className="space-y-2.5 rounded-xl border border-sky-200/70 bg-white p-3">
                            <div className="border-b border-sky-100 pb-1.5 text-xs font-bold text-sky-800">
                              Barra de Fundo
                            </div>
                            {split.fundoFields.map((field) => (
                              <div
                                key={field.name}
                                className="flex items-center justify-between gap-2 text-xs"
                              >
                                <span className="text-slate-500">{field.effectiveLabel}</span>
                                <strong className="font-mono text-sm text-slate-900">
                                  {getFieldDisplay(field, activeTab.id)}
                                </strong>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {section.cable_groups && (
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                      {(
                        [
                          ['barra_terminal', 'Barra à terminal'],
                          ['fora_carcaca', 'Cabo fora da carcaça'],
                        ] as const
                      ).map(([tipo, titulo]) => (
                        <div
                          key={tipo}
                          className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3"
                        >
                          <h4 className="mb-2 text-[11px] font-semibold text-slate-500">
                            {titulo}
                          </h4>
                          {section.cable_groups?.[tipo].length ? (
                            <div className="space-y-2">
                              {section.cable_groups[tipo].map((cabo) => (
                                <div
                                  key={cabo.numero}
                                  className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs"
                                >
                                  <strong className="text-slate-800">
                                    Registro {cabo.numero}: {cabo.descricao || 'Sem descrição'}
                                  </strong>
                                  <div className="mt-1 text-slate-600">
                                    Comprimento: {cabo.comprimento || '—'} m {'·'} Quantidade:{' '}
                                    {cabo.quantidade}
                                  </div>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <span className="text-xs text-slate-400">Nenhum cabo cadastrado</span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {split.afterBarFields.length > 0 && (
                    <div
                      className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                        section.image_url
                          ? ''
                          : section.id === 'calco' || section.id === 'obs_calco'
                          ? 'lg:grid-cols-2'
                          : 'lg:grid-cols-3'
                      }`}
                    >
                      {split.afterBarFields.map((field) => (
                        <div
                          key={field.name}
                          className={`rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 ${
                            field.type === 'textarea' && section.id !== 'obs_calco'
                              ? 'sm:col-span-2 lg:col-span-3'
                              : ''
                          }`}
                        >
                          <span className="block text-[11px] font-medium text-slate-500">
                            {field.effectiveLabel}
                          </span>
                          <strong className="mt-0.5 block break-words text-sm text-slate-900">
                            {getFieldDisplay(field, activeTab.id)}
                          </strong>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </section>
        )
      })}
    </div>
  )
}
