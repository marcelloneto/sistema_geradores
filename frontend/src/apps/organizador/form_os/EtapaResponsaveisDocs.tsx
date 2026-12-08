import React from 'react'
import { Users } from 'lucide-react'
import type { DocPrevisto, FormOsInitialData } from './types'

interface Props {
  initialData: FormOsInitialData
  ehModelo2: boolean
  documentosPrevistos: DocPrevisto[]
  documentosFiltrados: DocPrevisto[]
  opcoesFiltroTipo: Array<{ codigo: string; nome: string }>
  opcoesFiltroEscopo: Array<{ value: string; label: string }>
  filtroTipoDoc: string
  setFiltroTipoDoc: (v: string) => void
  filtroEscopo: string
  setFiltroEscopo: (v: string) => void
  temFiltroAtivo: boolean
  todosVisiveisSelecionados: boolean
  toggleSelecionarTodos: (marcar: boolean) => void
  discLoteSel: string
  setDiscLoteSel: (v: string) => void
  respLoteSel: string
  setRespLoteSel: (v: string) => void
  aplicarResponsavelSelecionados: () => void
  aplicarResponsavelTodos: () => void
  aplicarResponsavelAoTipo: () => void
  aplicarResponsavelAoEscopo: () => void
  docsSelecionadosLote: Record<string, boolean>
  setDocsSelecionadosLote: React.Dispatch<React.SetStateAction<Record<string, boolean>>>
  disciplinasDocs: Record<string, string>
  setDisciplinasDocs: React.Dispatch<React.SetStateAction<Record<string, string>>>
  responsaveisDocs: Record<string, string>
  setResponsaveisDocs: React.Dispatch<React.SetStateAction<Record<string, string>>>
}

export const EtapaResponsaveisDocs: React.FC<Props> = ({
  initialData,
  ehModelo2,
  documentosPrevistos,
  documentosFiltrados,
  opcoesFiltroTipo,
  opcoesFiltroEscopo,
  filtroTipoDoc,
  setFiltroTipoDoc,
  filtroEscopo,
  setFiltroEscopo,
  temFiltroAtivo,
  todosVisiveisSelecionados,
  toggleSelecionarTodos,
  discLoteSel,
  setDiscLoteSel,
  respLoteSel,
  setRespLoteSel,
  aplicarResponsavelSelecionados,
  aplicarResponsavelTodos,
  aplicarResponsavelAoTipo,
  aplicarResponsavelAoEscopo,
  docsSelecionadosLote,
  setDocsSelecionadosLote,
  disciplinasDocs,
  setDisciplinasDocs,
  responsaveisDocs,
  setResponsaveisDocs,
}) => {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700 flex items-center gap-2">
          <Users className="h-4 w-4 text-blue-600" />
          Responsáveis por Documento
          <span className="rounded-full bg-blue-100 text-blue-700 px-2 py-0.5 text-xs">
            {documentosPrevistos.length}
          </span>
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Defina o responsável individualmente ou selecione vários documentos para aplicar em lote.
        </p>
      </div>

      {documentosPrevistos.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-8 px-4 text-center text-xs text-slate-500">
          Nenhum documento previsto. Volte à <strong>Etapa 2</strong> para marcar os tipos de documento nos itens, ou avance para criar a OS sem documentos.
        </div>
      ) : (
        <>
          <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3 grid grid-cols-1 md:grid-cols-12 gap-2.5 items-end">
            <div className="md:col-span-5">
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                Filtrar por Tipo de Documento
              </label>
              <select
                value={filtroTipoDoc}
                onChange={(e) => setFiltroTipoDoc(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="">Todos os tipos ({opcoesFiltroTipo.length})</option>
                {opcoesFiltroTipo.map((t) => (
                  <option key={t.codigo} value={t.codigo}>
                    {t.codigo} — {t.nome}
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-5">
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                {ehModelo2 ? 'Filtrar por Componente' : 'Filtrar por Conjunto / Subconjunto'}
              </label>
              <select
                value={filtroEscopo}
                onChange={(e) => setFiltroEscopo(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="">
                  {ehModelo2 ? 'Todos os componentes' : 'Todos os conjuntos / subconjuntos'}
                </option>
                {opcoesFiltroEscopo.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2 flex items-center justify-between md:justify-end gap-2">
              {temFiltroAtivo ? (
                <button
                  type="button"
                  onClick={() => {
                    setFiltroTipoDoc('')
                    setFiltroEscopo('')
                  }}
                  className="w-full rounded-lg border border-slate-300 bg-white hover:bg-slate-100 px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition cursor-pointer"
                >
                  Limpar filtros
                </button>
              ) : (
                <span className="text-[11px] text-slate-500">
                  {documentosFiltrados.length}/{documentosPrevistos.length}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2.5">
            <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 items-center">
              <label className="md:col-span-4 flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={todosVisiveisSelecionados}
                  onChange={(e) => toggleSelecionarTodos(e.target.checked)}
                  className="rounded text-blue-600"
                />
                Selecionar todos {temFiltroAtivo ? `(${documentosFiltrados.length} filtrados)` : ''}
              </label>
              <div className="md:col-span-4">
                <select
                  value={discLoteSel}
                  onChange={(e) => setDiscLoteSel(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                >
                  <option value="">Disciplina: manter atual</option>
                  {initialData.disciplinas.map((d) => (
                    <option key={d.value} value={d.value}>
                      Disciplina: {d.label} ({d.value})
                    </option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-4">
                <select
                  value={respLoteSel}
                  onChange={(e) => setRespLoteSel(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                >
                  <option value="">Responsável: Sem responsável</option>
                  <option value="__MANTER__">Responsável: manter atual</option>
                  {initialData.usuarios.map((u) => (
                    <option key={u.value} value={u.value}>
                      {u.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-slate-200">
              <button
                type="button"
                onClick={aplicarResponsavelSelecionados}
                className="rounded-lg bg-blue-600 hover:bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white transition cursor-pointer"
              >
                Aplicar aos selecionados
              </button>
              <button
                type="button"
                onClick={aplicarResponsavelTodos}
                className="rounded-lg border border-blue-600 bg-white hover:bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 transition cursor-pointer"
              >
                {temFiltroAtivo ? 'Aplicar aos filtrados' : 'Aplicar a todos'}
              </button>
              <button
                type="button"
                disabled={!filtroTipoDoc}
                title={
                  filtroTipoDoc
                    ? `Aplicar a todos os documentos do tipo ${filtroTipoDoc}`
                    : 'Selecione um Tipo de Documento no filtro acima'
                }
                onClick={aplicarResponsavelAoTipo}
                className="rounded-lg border border-indigo-600 bg-white hover:bg-indigo-50 disabled:opacity-40 disabled:cursor-not-allowed px-3 py-1.5 text-xs font-semibold text-indigo-700 transition cursor-pointer"
              >
                Aplicar ao tipo{filtroTipoDoc ? ` (${filtroTipoDoc})` : ''}
              </button>
              <button
                type="button"
                disabled={!filtroEscopo}
                title={
                  filtroEscopo
                    ? 'Aplicar a todos os documentos do escopo selecionado no filtro'
                    : ehModelo2
                      ? 'Selecione um Componente no filtro acima'
                      : 'Selecione um Conjunto ou Subconjunto no filtro acima'
                }
                onClick={aplicarResponsavelAoEscopo}
                className="rounded-lg border border-teal-600 bg-white hover:bg-teal-50 disabled:opacity-40 disabled:cursor-not-allowed px-3 py-1.5 text-xs font-semibold text-teal-700 transition cursor-pointer"
              >
                {ehModelo2 ? 'Aplicar ao componente' : 'Aplicar ao conjunto/subconjunto'}
              </button>
            </div>
          </div>

          {documentosFiltrados.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-6 px-4 text-center text-xs text-slate-500">
              Nenhum documento corresponde aos filtros ativos.
            </div>
          ) : (
            <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
              {documentosFiltrados.map((doc) => (
                <div
                  key={doc.docKey}
                  className="rounded-xl border border-slate-200 bg-white p-3 grid grid-cols-1 md:grid-cols-12 gap-2 items-center"
                >
                  <div className="md:col-span-6 flex items-start gap-2.5 min-w-0">
                    <input
                      type="checkbox"
                      checked={Boolean(docsSelecionadosLote[doc.docKey])}
                      onChange={(e) =>
                        setDocsSelecionadosLote((prev) => ({
                          ...prev,
                          [doc.docKey]: e.target.checked,
                        }))
                      }
                      className="mt-1 rounded text-blue-600"
                    />
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <code className="text-xs font-bold text-blue-700">
                          {doc.codigoPrevisto}
                        </code>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-slate-600">
                          {doc.tipoNome}
                        </span>
                      </div>
                      <div className="text-xs text-slate-500 truncate">{doc.contexto}</div>
                    </div>
                  </div>
                  <div className="md:col-span-2">
                    <select
                      value={disciplinasDocs[doc.docKey] || 'MEC'}
                      onChange={(e) => {
                        const val = e.target.value || 'MEC'
                        setDisciplinasDocs((prev) => ({ ...prev, [doc.docKey]: val }))
                      }}
                      title="Disciplina do documento"
                      className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1.5 text-xs font-semibold focus:bg-white focus:border-blue-600"
                    >
                      {initialData.disciplinas.map((d) => (
                        <option key={d.value} value={d.value}>
                          {d.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="md:col-span-4">
                    <select
                      value={responsaveisDocs[doc.docKey] || ''}
                      onChange={(e) => {
                        const val = e.target.value
                        setResponsaveisDocs((prev) => {
                          const next = { ...prev }
                          if (val) next[doc.docKey] = val
                          else delete next[doc.docKey]
                          return next
                        })
                      }}
                      className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs focus:bg-white focus:border-blue-600"
                    >
                      <option value="">Sem responsável</option>
                      {initialData.usuarios.map((u) => (
                        <option key={u.value} value={u.value}>
                          {u.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
