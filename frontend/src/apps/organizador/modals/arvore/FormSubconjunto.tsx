import React from 'react'
import { ItensIniciais } from './ItensIniciais'
import type { ArvoreModalOpcoes, CascataItem } from './types'

interface Props {
  opcoes: ArvoreModalOpcoes
  codigo: string
  setCodigo: (v: string) => void
  titulo: string
  setTitulo: (v: string) => void
  criadoPor: string
  setCriadoPor: (v: string) => void
  itens: CascataItem[]
  onMudarItens?: (itens: CascataItem[]) => void
}

export const FormSubconjunto: React.FC<Props> = ({
  opcoes,
  codigo,
  setCodigo,
  titulo,
  setTitulo,
  criadoPor,
  setCriadoPor,
  itens,
  onMudarItens,
}) => {
  return (
    <>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
        <div className="sm:col-span-4">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Nº Subconjunto (UU) *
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
            Título 2 (Opcional)
          </label>
          <input
            type="text"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            placeholder="Ex.: Base / Carcaça"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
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
      {onMudarItens && <ItensIniciais itens={itens} onChange={onMudarItens} opcoes={opcoes} />}
    </>
  )
}
