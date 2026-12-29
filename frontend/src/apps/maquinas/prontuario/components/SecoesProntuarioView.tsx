import { Pencil } from 'lucide-react'
import type { ReactNode } from 'react'
import {
  formatDecimalPlaces,
  getFieldDisplay,
  isMultiespirasBobinado,
  mostrarCampoResinaImpregnacao,
  splitSectionFields,
} from '../helpers'
import type { ProntuarioSection, ProntuarioTab } from '../types'

interface SecoesProntuarioViewProps {
  activeTab: ProntuarioTab
  onAlternarBarrasIguais: (tabId: string, toggleField: string, novoValor: boolean) => void
  onEditarSecao: (tabId: string, section: ProntuarioSection) => void
  renderAcaoSecao?: (section: ProntuarioSection) => ReactNode
  podeEditarSecao?: (section: ProntuarioSection) => boolean
}

export function SecoesProntuarioView({
  activeTab,
  onAlternarBarrasIguais,
  onEditarSecao,
  renderAcaoSecao,
  podeEditarSecao,
}: SecoesProntuarioViewProps) {
  return (
    <div className="space-y-5">
      {activeTab.sections.map((section) => {
        const split = splitSectionFields(section)
        const tipoCalco = String(section.fields.find((field) => field.name === 'tipo_calco')?.value || '')
        const selectorValue = section.image_selector_field
          ? String(section.fields.find((field) => field.name === section.image_selector_field)?.value || '')
          : ''
        const dynamicHiddenFields = new Set(
          selectorValue ? section.hidden_fields_by_selector?.[selectorValue] || [] : []
        )
        const filtrarCampos = (fields: typeof split.beforeBarFields) =>
          fields.filter((field) => field.name !== 'potencia_unidade' &&
            !dynamicHiddenFields.has(field.name) &&
            !(section.id === 'isolacao_barras' && field.name === 'resina_impregnacao' &&
              !mostrarCampoResinaImpregnacao(section)) &&
            !(section.id === 'calco_geo' && tipoCalco === 'retangular' && field.name === 'calco_c'))
        const beforeBarFields = filtrarCampos(split.beforeBarFields).filter(
          (field) => !(section.id === 'passos_cavalete' && section.variacoes_bobina_ativas && field.name === 'passo')
        )
        const afterBarFields = filtrarCampos(split.afterBarFields)
        const passosCavalete = section.id === 'passos_cavalete'
        const medidasCavalete = section.id === 'croqui' && section.tipo_bobinado === 'cavalete'
        const variacoes = (passosCavalete || medidasCavalete) && section.variacoes_bobina_ativas
          ? section.variacoes_bobina || []
          : null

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
                {renderAcaoSecao?.(section)}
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
                  disabled={podeEditarSecao && !podeEditarSecao(section)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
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
                  {beforeBarFields.length > 0 && (
                    <div
                      className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                        section.image_url
                          ? ''
                          : section.id === 'calco' || section.id === 'obs_calco'
                          ? 'lg:grid-cols-2'
                          : 'lg:grid-cols-3'
                      }`}
                    >
                      {beforeBarFields.map((field) => (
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

                  {variacoes !== null && (
                    variacoes.length > 0 ? (
                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        {variacoes.map((item) => (
                          <div key={item.id ?? item.ordem} className="rounded-xl border border-slate-200 bg-slate-50/60 p-3 text-xs text-slate-700">
                            <strong className="block text-sm text-slate-900">Bobina {item.ordem}</strong>
                            {passosCavalete ? (
                              <div className="mt-1.5">Passo {item.passo || '\u2014'} | {item.quantidade || '\u2014'} bobinas</div>
                            ) : (
                              <dl className="mt-1.5 grid grid-cols-[1fr_auto] gap-x-3 gap-y-1">
                                {[
                                  ['Parte reta A', item.parte_reta_mm],
                                  ['Comprimento da cabeceira', item.cabeceira_a_mm],
                                  ['Raio da cabeceira', item.raio_cabeceira_mm],
                                  ['Comprimento da ponta', item.ponta_mm],
                                ].map(([label, valor]) => (
                                  <div key={label} className="contents">
                                    <dt>{label}</dt>
                                    <dd>{valor ? formatDecimalPlaces(valor) + ' mm' : '\u2014'}</dd>
                                  </div>
                                ))}
                              </dl>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : <p className="text-xs text-slate-500">Cadastre os passos na aba Estator.</p>
                  )}

                  {split.hasDualBarGroup && (
                    <div className="rounded-xl border border-slate-200/90 bg-slate-50/40 p-3.5">
                      {(beforeBarFields.length > 0 || afterBarFields.length > 0) && (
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

                  {section.shim_groups && (
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      {([
                        ['fundo', 'Fundo'],
                        ['meio', 'Meio'],
                        ['topo', 'Topo'],
                      ] as const).map(([posicao, titulo]) => {
                        const itens = section.shim_groups!.filter((item) => item.posicao === posicao)
                        return (
                          <div key={posicao} className="rounded-xl border border-amber-200/80 bg-amber-50/50 p-3">
                            <h4 className="mb-2 text-[11px] font-semibold text-amber-900">Calços de {titulo.toLowerCase()}</h4>
                            {itens.length ? (
                              <div className="space-y-2">
                                {itens.map((item, index) => (
                                  <div key={item.id ?? posicao + '-' + index} className="rounded-lg border border-amber-100 bg-white p-2.5 text-xs">
                                    <strong className="text-slate-800">Registro {index + 1}</strong>
                                    <div className="mt-1 text-slate-600">
                                      Espessura: {item.espessura_mm} mm {'×'} Quantidade: {item.quantidade}
                                      {item.total_mm ? <> {'→'} Total empilhado: <strong>{item.total_mm} mm</strong></> : null}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <span className="text-xs text-slate-400">Nenhum calço cadastrado</span>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  )}

                  {section.fixacao_groups && (
                    <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3">
                      {section.fixacao_groups.length ? (
                        <div className="space-y-2">
                          {section.fixacao_groups.map((item, index) => (
                            <div key={item.id ?? index} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-indigo-100 bg-white p-2.5 text-xs">
                              <strong>{item.tipo === 'porca' ? 'Porca' : 'Barra roscada'} {item.tamanho}</strong>
                              <span className="text-slate-600">{item.comprimento_mm ? `${item.comprimento_mm} mm — ` : ''}Quantidade: {item.quantidade}</span>
                            </div>
                          ))}
                        </div>
                      ) : <p className="text-xs text-slate-500">Nenhuma fixação cadastrada.</p>}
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

                  {afterBarFields.length > 0 && (
                    <div
                      className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                        section.image_url
                          ? ''
                          : section.id === 'calco' || section.id === 'obs_calco'
                          ? 'lg:grid-cols-2'
                          : 'lg:grid-cols-3'
                      }`}
                    >
                      {afterBarFields.map((field) => (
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
