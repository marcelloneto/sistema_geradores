import React from 'react'
import { Plus, Trash2 } from 'lucide-react'
import type { ArvoreModalOpcoes, ArvoreModalSpec, CascataDocRow } from './types'

type ItemSpec = Extract<ArvoreModalSpec, { kind: 'item' }>

interface Props {
  spec: ItemSpec
  opcoes: ArvoreModalOpcoes
  subconjuntoOpcoes: Array<{ id: number; label: string }>
  subconjuntoId: string
  setSubconjuntoId: (v: string) => void
  codigo: string
  setCodigo: (v: string) => void
  titulo: string
  setTitulo: (v: string) => void
  criadoPor: string
  setCriadoPor: (v: string) => void
  cascataDocs: CascataDocRow[]
  setCascataDocs: React.Dispatch<React.SetStateAction<CascataDocRow[]>>
  adicionarLinhaDoc: (tipoPre?: string) => void
}

export const FormItem: React.FC<Props> = ({
  spec,
  opcoes,
  subconjuntoOpcoes,
  subconjuntoId,
  setSubconjuntoId,
  codigo,
  setCodigo,
  titulo,
  setTitulo,
  criadoPor,
  setCriadoPor,
  cascataDocs,
  setCascataDocs,
  adicionarLinhaDoc,
}) => {
  return (
    <>
      {subconjuntoOpcoes.length > 0 && (
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Componente *' : 'Subconjunto *'}
          </label>
          <select
            required
            value={subconjuntoId}
            onChange={(e) => setSubconjuntoId(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          >
            {subconjuntoOpcoes.map((s) => (
              <option key={s.id} value={String(s.id)}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
      )}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
        <div className="sm:col-span-4">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nº Item (TTT) *' : 'Nº Item (TT) *'}
          </label>
          <input
            type="text"
            required
            value={codigo}
            onChange={(e) => setCodigo(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm"
          />
        </div>
        <div className="sm:col-span-8">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nome do Item' : 'Título 3 (Opcional)'}
          </label>
          <input
            type="text"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            placeholder="Ex.: Enrolamento do Estator"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          />
        </div>
      </div>
      <div>
        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">Criado por *</label>
        <select
          required
          value={criadoPor}
          onChange={(e) => setCriadoPor(e.target.value)}
          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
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
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase text-slate-600">
              Documentos iniciais (opcional)
            </span>
            <div className="flex flex-wrap gap-1">
              {['DT', 'LM', 'PRO', 'MC'].map((cod) => (
                <button
                  key={cod}
                  type="button"
                  onClick={() => adicionarLinhaDoc(cod)}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  + {cod}
                </button>
              ))}
              <button
                type="button"
                onClick={() => adicionarLinhaDoc('')}
                className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700"
              >
                <Plus className="h-3 w-3" /> Doc
              </button>
            </div>
          </div>
          <div className="space-y-2">
            {cascataDocs.map((row) => (
              <div
                key={row.uid}
                className="grid grid-cols-12 items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 p-2.5"
              >
                <select
                  value={row.tipo_documento}
                  onChange={(e) =>
                    setCascataDocs((prev) =>
                      prev.map((r) =>
                        r.uid === row.uid ? { ...r, tipo_documento: e.target.value } : r,
                      ),
                    )
                  }
                  className="col-span-4 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="">Tipo...</option>
                  {opcoes.tipos_documento.map((t) => (
                    <option key={t.codigo} value={t.codigo}>
                      {t.codigo} — {t.nome}
                    </option>
                  ))}
                </select>
                <select
                  value={row.disciplina}
                  onChange={(e) =>
                    setCascataDocs((prev) =>
                      prev.map((r) =>
                        r.uid === row.uid ? { ...r, disciplina: e.target.value } : r,
                      ),
                    )
                  }
                  className="col-span-2 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-semibold"
                >
                  {opcoes.disciplinas.map((d) => (
                    <option key={d.value} value={d.value}>
                      {d.label}
                    </option>
                  ))}
                </select>
                <select
                  value={row.responsavel}
                  onChange={(e) =>
                    setCascataDocs((prev) =>
                      prev.map((r) =>
                        r.uid === row.uid ? { ...r, responsavel: e.target.value } : r,
                      ),
                    )
                  }
                  className="col-span-3 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="">Sem responsável</option>
                  {opcoes.responsaveis.map((u) => (
                    <option key={u} value={u}>
                      {u}
                    </option>
                  ))}
                </select>
                <select
                  value={row.revisao}
                  onChange={(e) =>
                    setCascataDocs((prev) =>
                      prev.map((r) => (r.uid === row.uid ? { ...r, revisao: e.target.value } : r)),
                    )
                  }
                  className="col-span-2 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  {opcoes.revisoes.map((rv) => (
                    <option key={rv} value={rv}>
                      {rv}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={() => setCascataDocs((prev) => prev.filter((r) => r.uid !== row.uid))}
                  className="col-span-1 flex justify-end text-rose-600"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
