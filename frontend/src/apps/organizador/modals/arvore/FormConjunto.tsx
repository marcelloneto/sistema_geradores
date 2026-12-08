import React from 'react'
import { Layers, Plus, Trash2 } from 'lucide-react'
import type { ArvoreModalOpcoes, ArvoreModalSpec, CascataFilhoRow } from './types'

type ConjuntoSpec = Extract<ArvoreModalSpec, { kind: 'conjunto' }>

interface Props {
  spec: ConjuntoSpec
  opcoes: ArvoreModalOpcoes
  codigo: string
  setCodigo: (v: string) => void
  titulo: string
  setTitulo: (v: string) => void
  criadoPor: string
  setCriadoPor: (v: string) => void
  cascataFilhos: CascataFilhoRow[]
  setCascataFilhos: React.Dispatch<React.SetStateAction<CascataFilhoRow[]>>
  adicionarLinhaFilho: () => void
}

export const FormConjunto: React.FC<Props> = ({
  spec,
  opcoes,
  codigo,
  setCodigo,
  titulo,
  setTitulo,
  criadoPor,
  setCriadoPor,
  cascataFilhos,
  setCascataFilhos,
  adicionarLinhaFilho,
}) => {
  return (
    <>
      <div className="rounded-xl border border-blue-200 bg-blue-50/70 px-3.5 py-2.5 text-xs text-slate-700">
        <div>
          <strong>Código gerado:</strong>{' '}
          <code className="rounded border border-blue-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
            {spec.ehModelo2
              ? `XX.${spec.numeroDoc}.${codigo || '001'}.TTT`
              : `XX.${spec.numeroDoc}.${codigo || '01'}.UU.TT`}
          </code>
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          {spec.nomeOs.toUpperCase()} —{' '}
          {(titulo || (spec.ehModelo2 ? 'COMPONENTE' : 'CONJUNTO')).toUpperCase()} — ITEM — TIPO
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
        <div className="sm:col-span-4">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nº Componente (VVV) *' : 'Nº Conjunto (VV) *'}
          </label>
          <input
            type="text"
            required
            value={codigo}
            onChange={(e) => setCodigo(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
          />
        </div>
        <div className="sm:col-span-8">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nome do Componente' : 'Título 1 (Nome do Conjunto)'}
          </label>
          <input
            type="text"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            placeholder={spec.ehModelo2 ? 'Ex.: Estator Completo' : 'Ex.: Estrutura'}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
          />
        </div>
      </div>

      {spec.ehModelo2 && opcoes.componentes_sugeridos.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
          <div className="mb-1.5 text-[11px] font-bold text-slate-600">
            Sugestões de Componentes:
          </div>
          <div className="flex flex-wrap gap-1">
            {opcoes.componentes_sugeridos.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setTitulo(c)}
                className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-700 hover:border-blue-400 hover:text-blue-700"
              >
                {c}
              </button>
            ))}
          </div>
        </div>
      )}

      <div>
        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">Criado por *</label>
        <select
          required
          value={criadoPor}
          onChange={(e) => setCriadoPor(e.target.value)}
          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
        >
          <option value="">Selecione...</option>
          {opcoes.responsaveis.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
      </div>

      {spec.mode === 'create' && (
        <div className="border-t border-slate-200 pt-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="flex items-center gap-1.5 text-xs font-bold uppercase text-slate-600">
              <Layers className="h-3.5 w-3.5 text-blue-600" />
              {spec.ehModelo2
                ? 'Itens iniciais em cascata (opcional)'
                : 'Subconjuntos iniciais em cascata (opcional)'}
            </span>
            <button
              type="button"
              onClick={adicionarLinhaFilho}
              className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700 hover:bg-blue-100"
            >
              <Plus className="h-3 w-3" />
              {spec.ehModelo2 ? 'Adicionar Item' : 'Adicionar Subconjunto'}
            </button>
          </div>
          <div className="space-y-2">
            {cascataFilhos.map((row) => (
              <div
                key={row.uid}
                className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3"
              >
                <div className="grid grid-cols-12 items-center gap-2">
                  <input
                    type="text"
                    value={row.codigo}
                    onChange={(e) =>
                      setCascataFilhos((prev) =>
                        prev.map((r) => (r.uid === row.uid ? { ...r, codigo: e.target.value } : r)),
                      )
                    }
                    placeholder={spec.ehModelo2 ? '001' : '01'}
                    className="col-span-3 rounded-lg border border-slate-300 bg-white px-2 py-1 font-mono text-xs"
                  />
                  <input
                    type="text"
                    value={row.nome}
                    onChange={(e) =>
                      setCascataFilhos((prev) =>
                        prev.map((r) => (r.uid === row.uid ? { ...r, nome: e.target.value } : r)),
                      )
                    }
                    placeholder={spec.ehModelo2 ? 'Nome do Item' : 'Nome do Subconjunto'}
                    className="col-span-8 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => setCascataFilhos((prev) => prev.filter((r) => r.uid !== row.uid))}
                    className="col-span-1 flex justify-end text-rose-600 hover:text-rose-800"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <div className="flex flex-wrap gap-1">
                  {opcoes.tipos_documento.map((td) => {
                    const on = row.tipos_doc.includes(td.codigo)
                    return (
                      <button
                        key={td.codigo}
                        type="button"
                        title={`${td.codigo} — ${td.nome}`}
                        onClick={() =>
                          setCascataFilhos((prev) =>
                            prev.map((r) => {
                              if (r.uid !== row.uid) return r
                              const novosTipos = on
                                ? r.tipos_doc.filter((x) => x !== td.codigo)
                                : [...r.tipos_doc, td.codigo]
                              const novosCfg = { ...r.docs_config }
                              if (!on && !novosCfg[td.codigo]) {
                                novosCfg[td.codigo] = { disciplina: 'MEC', responsavel: '' }
                              }
                              return { ...r, tipos_doc: novosTipos, docs_config: novosCfg }
                            }),
                          )
                        }
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold cursor-pointer ${
                          on
                            ? 'border-blue-600 bg-blue-600 text-white'
                            : 'border-slate-300 bg-white text-slate-600 hover:border-blue-400'
                        }`}
                      >
                        {td.codigo}
                      </button>
                    )
                  })}
                </div>
                {row.tipos_doc.length > 0 && (
                  <div className="space-y-1.5 border-t border-slate-200 pt-2">
                    {row.tipos_doc.map((codDoc) => {
                      const cfgDoc = row.docs_config[codDoc] || {
                        disciplina: 'MEC',
                        responsavel: '',
                      }
                      return (
                        <div
                          key={codDoc}
                          className="grid grid-cols-1 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 sm:grid-cols-12"
                        >
                          <div className="flex items-center gap-1.5 sm:col-span-3">
                            <span className="rounded bg-blue-600 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                              {codDoc}
                            </span>
                            <span className="truncate text-[11px] font-semibold text-slate-600">
                              {opcoes.tipos_documento.find((t) => t.codigo === codDoc)?.nome ||
                                codDoc}
                            </span>
                          </div>
                          <div className="sm:col-span-4">
                            <select
                              value={cfgDoc.disciplina}
                              onChange={(e) =>
                                setCascataFilhos((prev) =>
                                  prev.map((r) =>
                                    r.uid === row.uid
                                      ? {
                                          ...r,
                                          docs_config: {
                                            ...r.docs_config,
                                            [codDoc]: { ...cfgDoc, disciplina: e.target.value },
                                          },
                                        }
                                      : r,
                                  ),
                                )
                              }
                              aria-label={`Disciplina de ${codDoc}`}
                              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs font-semibold"
                            >
                              {opcoes.disciplinas.map((d) => (
                                <option key={d.value} value={d.value}>
                                  {d.label}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div className="sm:col-span-5">
                            <select
                              value={cfgDoc.responsavel}
                              onChange={(e) =>
                                setCascataFilhos((prev) =>
                                  prev.map((r) =>
                                    r.uid === row.uid
                                      ? {
                                          ...r,
                                          docs_config: {
                                            ...r.docs_config,
                                            [codDoc]: { ...cfgDoc, responsavel: e.target.value },
                                          },
                                        }
                                      : r,
                                  ),
                                )
                              }
                              aria-label={`Responsável de ${codDoc}`}
                              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs"
                            >
                              <option value="">Sem responsável</option>
                              {opcoes.responsaveis.map((u) => (
                                <option key={u} value={u}>
                                  {u}
                                </option>
                              ))}
                            </select>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
