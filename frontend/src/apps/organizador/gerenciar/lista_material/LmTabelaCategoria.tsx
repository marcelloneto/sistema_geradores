import React from 'react'
import { Check, Plus, Trash2 } from 'lucide-react'
import { CATEGORIAS_LM_CONFIG, type CategoriaLm, type ItemLm } from '../types'

interface Props {
  itens: ItemLm[]
  atualizarCampo: (uid: string, campo: keyof ItemLm, valor: unknown) => void
  removerLinha: (uid: string) => void
  acionarAutocomplete: (
    uid: string,
    categoria: CategoriaLm,
    valor: string,
    inputEl: HTMLInputElement,
  ) => void
  handleAutocompleteKeyDown: (e: React.KeyboardEvent<HTMLInputElement>, uid: string) => void
  onAbrirCadastroRapido: (item: ItemLm) => void
}

export const LmTabelaCategoria: React.FC<Props> = ({
  itens,
  atualizarCampo,
  removerLinha,
  acionarAutocomplete,
  handleAutocompleteKeyDown,
  onAbrirCadastroRapido,
}) => {
  return (
    <div className="space-y-4">
      {CATEGORIAS_LM_CONFIG.map((cfg) => {
        const doGrupo = itens.filter((it) => it.categoria_item === cfg.codigo)
        if (doGrupo.length === 0) return null

        return (
          <div
            key={cfg.codigo}
            className="overflow-hidden rounded-xl border border-slate-200 bg-white"
          >
            <div className="flex items-center gap-2 border-b border-slate-200 bg-slate-50 px-3.5 py-2">
              <span className={`rounded-md px-2 py-0.5 text-xs font-bold ${cfg.badgeClass}`}>
                {cfg.titulo}
              </span>
              <span className="text-xs font-semibold text-slate-500">
                {doGrupo.length} item(ns)
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full divide-y divide-slate-100 text-left text-xs">
                <thead className="bg-slate-50/70 text-[11px] font-bold uppercase text-slate-500">
                  <tr>
                    <th className="w-9 px-1.5 py-2 text-center" />
                    <th className="w-14 px-1.5 py-2">POS.</th>
                    <th className="w-16 px-1.5 py-2">QTD</th>
                    <th className="px-1.5 py-2">
                      {cfg.usaCatalogo ? 'DESCRIÇÃO (CATÁLOGO)' : 'DESCRIÇÃO'}
                    </th>
                    {cfg.codigo === 'estrutural' && (
                      <th className="w-36 px-1.5 py-2">DIMENSÕES (mm)</th>
                    )}
                    {cfg.usaCatalogo && <th className="w-36 px-1.5 py-2">CÓDIGO</th>}
                    {(cfg.codigo === 'submontagem' || cfg.codigo === 'peca') && (
                      <th className="w-40 px-1.5 py-2">Nº DO DESENHO</th>
                    )}
                    {cfg.codigo === 'fixador' && <th className="w-28 px-1.5 py-2">NORMA</th>}
                    {cfg.codigo === 'transmissao' && (
                      <th className="w-32 px-1.5 py-2">REF. / MODELO</th>
                    )}
                    {cfg.codigo !== 'submontagem' && <th className="w-28 px-1.5 py-2">MATERIAL</th>}
                    <th className="w-24 px-1.5 py-2">PESO (Kg)</th>
                    <th className="w-24 px-1.5 py-2">TIPO</th>
                    <th className="w-9 px-1.5 py-2" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {doGrupo.map((it) => {
                    const uid = it.uid!
                    const temCatalogo = Boolean(it.material_catalogo_id)
                    const podeCadRapido =
                      !temCatalogo &&
                      !it.documento_referencia_codigo &&
                      (cfg.usaCatalogo || it.precisa_cadastro_catalogo)

                    return (
                      <tr key={uid} className="hover:bg-slate-50/70">
                        <td className="px-1.5 py-1.5 text-center">
                          {temCatalogo ? (
                            <span
                              className="inline-flex h-6 w-6 items-center justify-center rounded-md border border-emerald-200 bg-emerald-50 text-emerald-700"
                              title="Vinculado ao Catálogo de Materiais"
                            >
                              <Check className="h-3.5 w-3.5" />
                            </span>
                          ) : podeCadRapido ? (
                            <button
                              type="button"
                              onClick={() => onAbrirCadastroRapido(it)}
                              className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-amber-400 font-bold text-slate-900 shadow-xs transition hover:bg-amber-500"
                              title="Item não registrado no catálogo — clique para cadastrar rapidamente"
                            >
                              <Plus className="h-3.5 w-3.5" />
                            </button>
                          ) : null}
                        </td>

                        <td className="px-1 py-1.5">
                          <input
                            type="text"
                            value={it.pos}
                            onChange={(e) => atualizarCampo(uid, 'pos', e.target.value)}
                            className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                          />
                        </td>
                        <td className="px-1 py-1.5">
                          <input
                            type="text"
                            value={it.qtd}
                            onChange={(e) => atualizarCampo(uid, 'qtd', e.target.value)}
                            className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                          />
                        </td>
                        <td className="px-1 py-1.5">
                          <input
                            type="text"
                            value={it.descricao}
                            autoComplete="off"
                            placeholder={
                              cfg.usaCatalogo
                                ? 'Digite 3+ letras p/ catálogo...'
                                : 'Descrição do desenho'
                            }
                            onChange={(e) => {
                              const v = e.target.value
                              atualizarCampo(uid, 'descricao', v)
                              if (cfg.usaCatalogo) {
                                acionarAutocomplete(uid, cfg.codigo, v, e.currentTarget)
                              }
                            }}
                            onKeyDown={(e) => handleAutocompleteKeyDown(e, uid)}
                            className="w-full rounded-lg border border-slate-200 px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
                          />
                          {temCatalogo && it.material_catalogo_tipo_display && (
                            <div className="mt-1 flex items-center gap-1">
                              <span
                                className="inline-flex items-center rounded border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                                title="Família do material no Catálogo"
                              >
                                Família: {it.material_catalogo_tipo_display}
                              </span>
                            </div>
                          )}
                          {podeCadRapido && it.precisa_cadastro_catalogo && (
                            <div className="mt-0.5 text-[10.5px] text-amber-700">
                              Não cadastrado —{' '}
                              <button
                                type="button"
                                onClick={() => onAbrirCadastroRapido(it)}
                                className="font-semibold text-indigo-700 underline hover:text-indigo-900"
                              >
                                + Registrar ({it.familia_sugerida_label || 'Catálogo'})
                              </button>
                            </div>
                          )}
                        </td>

                        {cfg.codigo === 'estrutural' && (
                          <td className="px-1 py-1.5">
                            <input
                              type="text"
                              value={it.dimensoes_mm}
                              placeholder="Ex.: 1346 × 607"
                              onChange={(e) => atualizarCampo(uid, 'dimensoes_mm', e.target.value)}
                              className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                            />
                            {it.area_unitaria_m2 ? (
                              <div className="mt-0.5 font-mono text-[10px] text-emerald-700">
                                {it.area_unitaria_m2} m²
                                {it.area_total_m2 ? ` (tot. ${it.area_total_m2} m²)` : ''}
                              </div>
                            ) : it.comprimento_unitario_m ? (
                              <div className="mt-0.5 font-mono text-[10px] text-emerald-700">
                                {it.comprimento_unitario_m} m
                              </div>
                            ) : null}
                          </td>
                        )}

                        {cfg.usaCatalogo && (
                          <td className="px-1 py-1.5">
                            <input
                              type="text"
                              value={it.codigo_interno}
                              placeholder="Auto"
                              onChange={(e) =>
                                atualizarCampo(uid, 'codigo_interno', e.target.value)
                              }
                              className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                            />
                          </td>
                        )}

                        {(cfg.codigo === 'submontagem' ||
                          cfg.codigo === 'peca' ||
                          cfg.codigo === 'fixador' ||
                          cfg.codigo === 'transmissao') && (
                          <td className="px-1 py-1.5">
                            <input
                              type="text"
                              value={it.numero_peca}
                              placeholder={
                                cfg.codigo === 'fixador'
                                  ? 'DIN / ISO'
                                  : cfg.codigo === 'transmissao'
                                    ? 'Ref. / Modelo'
                                    : 'DT.xxxx.xxx.xxx'
                              }
                              onChange={(e) => atualizarCampo(uid, 'numero_peca', e.target.value)}
                              className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                            />
                            {it.documento_referencia_codigo && (
                              <div className="mt-0.5 font-mono text-[10px] text-blue-600">
                                ↗ {it.documento_referencia_codigo}
                              </div>
                            )}
                          </td>
                        )}

                        {cfg.codigo !== 'submontagem' && (
                          <td className="px-1 py-1.5">
                            <input
                              type="text"
                              value={it.material}
                              onChange={(e) => atualizarCampo(uid, 'material', e.target.value)}
                              className="w-full rounded-lg border border-slate-200 px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
                            />
                          </td>
                        )}

                        <td className="px-1 py-1.5">
                          <input
                            type="text"
                            value={it.peso_kg}
                            onChange={(e) => atualizarCampo(uid, 'peso_kg', e.target.value)}
                            className="w-full rounded-lg border border-slate-200 px-2 py-1 text-right font-mono text-xs focus:border-indigo-500 focus:outline-none"
                          />
                        </td>

                        <td className="px-1 py-1.5">
                          <select
                            value={it.categoria_item}
                            onChange={(e) =>
                              atualizarCampo(uid, 'categoria_item', e.target.value as CategoriaLm)
                            }
                            className="w-full rounded-lg border border-slate-200 bg-white px-1.5 py-1 text-[11px] focus:border-indigo-500 focus:outline-none"
                          >
                            {CATEGORIAS_LM_CONFIG.map((op) => (
                              <option key={op.codigo} value={op.codigo}>
                                {op.tituloCurto}
                              </option>
                            ))}
                          </select>
                        </td>

                        <td className="px-1 py-1.5 text-center">
                          <button
                            type="button"
                            onClick={() => removerLinha(uid)}
                            className="rounded-lg p-1 text-rose-500 hover:bg-rose-50 hover:text-rose-700"
                            title="Remover linha"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )
      })}
    </div>
  )
}
