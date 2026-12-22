import React from 'react'
import { FileText, Layers, Plus, Trash2 } from 'lucide-react'
import { toggleTipoEmLista } from './hierarquiaUtils'
import type { ConjuntoNode, FormOsInitialData, ItemNode, SubconjuntoNode } from './types'

interface Props {
  initialData: FormOsInitialData
  ehModelo2: boolean
  hierarquia: ConjuntoNode[]
  totalItens: number
  tiposLoteItens: string[]
  setTiposLoteItens: React.Dispatch<React.SetStateAction<string[]>>
  docsPadraoSemArvore: string[]
  setDocsPadraoSemArvore: React.Dispatch<React.SetStateAction<string[]>>
  adicionarConjunto: () => void
  removerConjunto: (conjUid: string) => void
  atualizarConjunto: (
    conjUid: string,
    patch: Partial<Pick<ConjuntoNode, 'acronimo_vv' | 'titulo_1'>>,
  ) => void
  adicionarSubconjunto: (conjUid: string) => void
  removerSubconjunto: (conjUid: string, subUid: string) => void
  atualizarSubconjunto: (
    conjUid: string,
    subUid: string,
    patch: Partial<Pick<SubconjuntoNode, 'acronimo_uu' | 'titulo_2'>>,
  ) => void
  adicionarItemM2: (conjUid: string) => void
  removerItemM2: (conjUid: string, itUid: string) => void
  atualizarItemM2: (
    conjUid: string,
    itUid: string,
    patch: Partial<Pick<ItemNode, 'acronimo_tt' | 'titulo_3' | 'tipos_doc'>>,
  ) => void
  adicionarItemM1: (conjUid: string, subUid: string) => void
  removerItemM1: (conjUid: string, subUid: string, itUid: string) => void
  atualizarItemM1: (
    conjUid: string,
    subUid: string,
    itUid: string,
    patch: Partial<Pick<ItemNode, 'acronimo_tt' | 'titulo_3' | 'tipos_doc'>>,
  ) => void
  aplicarTiposATodosItens: () => void
}

export const EtapaHierarquiaDocs: React.FC<Props> = ({
  initialData,
  ehModelo2,
  hierarquia,
  totalItens,
  tiposLoteItens,
  setTiposLoteItens,
  docsPadraoSemArvore,
  setDocsPadraoSemArvore,
  adicionarConjunto,
  removerConjunto,
  atualizarConjunto,
  adicionarSubconjunto,
  removerSubconjunto,
  atualizarSubconjunto,
  adicionarItemM2,
  removerItemM2,
  atualizarItemM2,
  adicionarItemM1,
  removerItemM1,
  atualizarItemM1,
  aplicarTiposATodosItens,
}) => {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700 flex items-center gap-2">
            <Layers className="h-4 w-4 text-blue-600" />
            {ehModelo2
              ? 'Componentes, Itens e Documentos (Modelo 2)'
              : 'Conjuntos, Subconjuntos, Itens e Documentos (Modelo 1)'}
            <span className="rounded-full bg-blue-100 text-blue-700 px-2 py-0.5 text-xs">
              {hierarquia.length}
            </span>
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Monte a árvore e selecione os tipos de documento em cada Item. Se preferir, deixe vazio para criar apenas a OS ou usar a estrutura padrão.
          </p>
        </div>
        <button
          type="button"
          onClick={adicionarConjunto}
          className="inline-flex items-center gap-1.5 rounded-lg border border-blue-600 bg-blue-50 hover:bg-blue-100 px-3 py-1.5 text-xs font-bold text-blue-700 transition cursor-pointer"
        >
          <Plus className="h-3.5 w-3.5" />
          {ehModelo2 ? 'Adicionar Componente (VVV)' : 'Adicionar Conjunto (VV)'}
        </button>
      </div>

      {totalItens > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold text-slate-700 flex items-center gap-1.5">
              <FileText className="h-3.5 w-3.5 text-blue-600" />
              Aplicar tipos de documento em lote a todos os {totalItens} item(ns):
            </span>
            <button
              type="button"
              disabled={tiposLoteItens.length === 0}
              onClick={aplicarTiposATodosItens}
              className="rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-40 px-3 py-1 text-xs font-semibold text-white transition cursor-pointer"
            >
              Aplicar a todos os itens
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {initialData.tipos_documento.map((td) => {
              const ativo = tiposLoteItens.includes(td.codigo)
              return (
                <button
                  key={td.codigo}
                  type="button"
                  title={`${td.codigo} — ${td.nome}`}
                  onClick={() => setTiposLoteItens((prev) => toggleTipoEmLista(prev, td.codigo))}
                  className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold transition cursor-pointer ${
                    ativo
                      ? 'border-blue-600 bg-blue-600 text-white'
                      : 'border-slate-300 bg-white text-slate-700 hover:border-blue-400'
                  }`}
                >
                  {td.codigo}
                </button>
              )
            })}
          </div>
        </div>
      )}

      {hierarquia.length === 0 ? (
        <div className="space-y-4">
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-6 px-4 text-center text-xs text-slate-500">
            Nenhum {ehModelo2 ? 'componente' : 'conjunto'} adicionado. Clique no botão acima para montar a árvore agora ou selecione documentos iniciais padrão abaixo.
          </div>
          <div className="rounded-xl border border-slate-200 p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600">
                Documentos Iniciais Padrão (cria {ehModelo2 ? '001/001' : '01/01/01'})
              </span>
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={() =>
                    setDocsPadraoSemArvore(initialData.tipos_documento.map((t) => t.codigo))
                  }
                  className="text-xs font-semibold text-blue-600 hover:underline cursor-pointer"
                >
                  Marcar todos
                </button>
                <span className="text-slate-300">|</span>
                <button
                  type="button"
                  onClick={() => setDocsPadraoSemArvore([])}
                  className="text-xs font-semibold text-slate-500 hover:underline cursor-pointer"
                >
                  Limpar
                </button>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
              {initialData.tipos_documento.map((td) => {
                const checked = docsPadraoSemArvore.includes(td.codigo)
                return (
                  <label
                    key={td.codigo}
                    className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold cursor-pointer transition ${
                      checked
                        ? 'border-blue-600 bg-blue-50 text-blue-800'
                        : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-blue-300'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        setDocsPadraoSemArvore((prev) => toggleTipoEmLista(prev, td.codigo))
                      }
                      className="rounded text-blue-600"
                    />
                    <span className="font-mono text-[11px] bg-slate-200/80 px-1.5 py-0.5 rounded">
                      {td.codigo}
                    </span>
                    <span className="truncate">{td.nome}</span>
                  </label>
                )
              })}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {hierarquia.map((conj) => (
            <div
              key={conj.uid}
              className="rounded-xl border border-slate-300 bg-slate-50 p-4 space-y-3"
            >
              <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-end">
                <div className="sm:col-span-2">
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">
                    {ehModelo2 ? 'Nº Comp. *' : 'Nº Conj. *'}
                  </label>
                  <input
                    type="text"
                    maxLength={10}
                    value={conj.acronimo_vv}
                    onChange={(e) => atualizarConjunto(conj.uid, { acronimo_vv: e.target.value })}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-mono"
                  />
                </div>
                <div className="sm:col-span-8">
                  <label className="block text-[11px] font-bold text-slate-600 mb-1">
                    {ehModelo2 ? 'Nome do Componente' : 'Nome do Conjunto'}
                  </label>
                  <input
                    type="text"
                    maxLength={150}
                    value={conj.titulo_1}
                    onChange={(e) => atualizarConjunto(conj.uid, { titulo_1: e.target.value })}
                    placeholder={ehModelo2 ? 'Ex.: Estator' : 'Ex.: Estrutura'}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end gap-1">
                  <button
                    type="button"
                    onClick={() =>
                      ehModelo2 ? adicionarItemM2(conj.uid) : adicionarSubconjunto(conj.uid)
                    }
                    className="rounded-lg border border-blue-500 bg-white hover:bg-blue-50 px-2 py-1.5 text-xs font-bold text-blue-700 cursor-pointer"
                  >
                    {ehModelo2 ? '+ Item' : '+ Sub'}
                  </button>
                  <button
                    type="button"
                    onClick={() => removerConjunto(conj.uid)}
                    title="Remover"
                    className="rounded-lg border border-red-200 bg-white hover:bg-red-50 p-1.5 text-red-600 cursor-pointer"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {ehModelo2 && conj.itens.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-slate-200">
                  {conj.itens.map((it) => (
                    <div
                      key={it.uid}
                      className="rounded-lg border border-slate-200 bg-white p-3 space-y-2"
                    >
                      <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                        <div className="sm:col-span-2">
                          <input
                            type="text"
                            maxLength={10}
                            value={it.acronimo_tt}
                            onChange={(e) =>
                              atualizarItemM2(conj.uid, it.uid, { acronimo_tt: e.target.value })
                            }
                            placeholder="001"
                            className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-mono"
                          />
                        </div>
                        <div className="sm:col-span-9">
                          <input
                            type="text"
                            maxLength={150}
                            value={it.titulo_3}
                            onChange={(e) =>
                              atualizarItemM2(conj.uid, it.uid, { titulo_3: e.target.value })
                            }
                            placeholder="Nome do Item (TTT)"
                            className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                          />
                        </div>
                        <div className="sm:col-span-1 flex justify-end">
                          <button
                            type="button"
                            onClick={() => removerItemM2(conj.uid, it.uid)}
                            className="rounded-lg border border-red-200 hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-1 pt-1">
                        <span className="text-[11px] text-slate-500 mr-1">Docs:</span>
                        {initialData.tipos_documento.map((td) => {
                          const ativo = it.tipos_doc.includes(td.codigo)
                          return (
                            <button
                              key={td.codigo}
                              type="button"
                              title={`${td.codigo} — ${td.nome}`}
                              onClick={() =>
                                atualizarItemM2(conj.uid, it.uid, {
                                  tipos_doc: toggleTipoEmLista(it.tipos_doc, td.codigo),
                                })
                              }
                              className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                                ativo
                                  ? 'border-blue-600 bg-blue-600 text-white'
                                  : 'border-slate-300 bg-slate-50 text-slate-600 hover:border-blue-400'
                              }`}
                            >
                              {td.codigo}
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {!ehModelo2 && conj.subconjuntos.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-slate-200">
                  {conj.subconjuntos.map((sub) => (
                    <div
                      key={sub.uid}
                      className="rounded-lg border border-slate-200 border-l-4 border-l-blue-500 bg-white p-3 space-y-2"
                    >
                      <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                        <div className="sm:col-span-2">
                          <input
                            type="text"
                            maxLength={10}
                            value={sub.acronimo_uu}
                            onChange={(e) =>
                              atualizarSubconjunto(conj.uid, sub.uid, {
                                acronimo_uu: e.target.value,
                              })
                            }
                            placeholder="01"
                            className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-mono"
                          />
                        </div>
                        <div className="sm:col-span-7">
                          <input
                            type="text"
                            maxLength={150}
                            value={sub.titulo_2}
                            onChange={(e) =>
                              atualizarSubconjunto(conj.uid, sub.uid, {
                                titulo_2: e.target.value,
                              })
                            }
                            placeholder="Nome do Subconjunto (UU)"
                            className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                          />
                        </div>
                        <div className="sm:col-span-3 flex justify-end gap-1">
                          <button
                            type="button"
                            onClick={() => adicionarItemM1(conj.uid, sub.uid)}
                            className="rounded-lg border border-blue-500 hover:bg-blue-50 px-2 py-1 text-xs font-bold text-blue-700 cursor-pointer"
                          >
                            + Item
                          </button>
                          <button
                            type="button"
                            onClick={() => removerSubconjunto(conj.uid, sub.uid)}
                            className="rounded-lg border border-red-200 hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>

                      {sub.itens.length > 0 && (
                        <div className="space-y-2 pl-3 border-l-2 border-slate-200">
                          {sub.itens.map((it) => (
                            <div
                              key={it.uid}
                              className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-2"
                            >
                              <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                                <div className="sm:col-span-2">
                                  <input
                                    type="text"
                                    maxLength={10}
                                    value={it.acronimo_tt}
                                    onChange={(e) =>
                                      atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                        acronimo_tt: e.target.value,
                                      })
                                    }
                                    placeholder="01"
                                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-mono"
                                  />
                                </div>
                                <div className="sm:col-span-9">
                                  <input
                                    type="text"
                                    maxLength={150}
                                    value={it.titulo_3}
                                    onChange={(e) =>
                                      atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                        titulo_3: e.target.value,
                                      })
                                    }
                                    placeholder="Nome do Item (TT)"
                                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                                  />
                                </div>
                                <div className="sm:col-span-1 flex justify-end">
                                  <button
                                    type="button"
                                    onClick={() => removerItemM1(conj.uid, sub.uid, it.uid)}
                                    className="rounded-lg border border-red-200 bg-white hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" />
                                  </button>
                                </div>
                              </div>
                              <div className="flex flex-wrap items-center gap-1">
                                <span className="text-[11px] text-slate-500 mr-1">Docs:</span>
                                {initialData.tipos_documento.map((td) => {
                                  const ativo = it.tipos_doc.includes(td.codigo)
                                  return (
                                    <button
                                      key={td.codigo}
                                      type="button"
                                      title={`${td.codigo} — ${td.nome}`}
                                      onClick={() =>
                                        atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                          tipos_doc: toggleTipoEmLista(it.tipos_doc, td.codigo),
                                        })
                                      }
                                      className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                                        ativo
                                          ? 'border-blue-600 bg-blue-600 text-white'
                                          : 'border-slate-300 bg-white text-slate-600 hover:border-blue-400'
                                      }`}
                                    >
                                      {td.codigo}
                                    </button>
                                  )
                                })}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
