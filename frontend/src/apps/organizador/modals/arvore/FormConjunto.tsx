import React from 'react'
import { Plus } from 'lucide-react'
import { CamposLinhaInicial, ItensIniciais, proximoCodigoLocal } from './ItensIniciais'
import type { ArvoreModalOpcoes, ArvoreModalSpec, CascataItem, CascataSubconjunto } from './types'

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
  subconjuntos: CascataSubconjunto[]
  onMudarSubconjuntos: (linhas: CascataSubconjunto[]) => void
  itens: CascataItem[]
  onMudarItens: (itens: CascataItem[]) => void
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
  subconjuntos,
  onMudarSubconjuntos,
  itens,
  onMudarItens,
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
          {(titulo || (spec.ehModelo2 ? 'COMPONENTE' : 'CONJUNTO')).toUpperCase()}
          {!spec.ehModelo2 && ' — SUBCONJUNTO'} — ITEM — TIPO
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

      {spec.mode === 'create' && (spec.ehModelo2 ? (
        <ItensIniciais itens={itens} onChange={onMudarItens} opcoes={opcoes} digitos={3} />
      ) : (
        <section className="space-y-3 border-t border-slate-200 pt-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-bold text-slate-700">Subconjuntos iniciais (opcional)</h3>
            <button type="button" onClick={() => onMudarSubconjuntos([
              ...subconjuntos,
              {
                uid: subconjuntos.reduce((maior, linha) => Math.max(maior, linha.uid), 0) + 1,
                codigo: proximoCodigoLocal(subconjuntos, 2), nome: '', itens: [],
              },
            ])} className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700 hover:bg-blue-100">
              <Plus className="h-3 w-3" aria-hidden="true" /> Adicionar Subconjunto
            </button>
          </div>
          {subconjuntos.map((sub) => (
            <div key={sub.uid} className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
              <CamposLinhaInicial
                linha={sub}
                rotuloCodigo="Nº do Subconjunto (UU)"
                rotuloNome="Nome do Subconjunto"
                rotuloRemover="Remover Subconjunto"
                onAlterar={(alteracoes) => onMudarSubconjuntos(subconjuntos.map((linha) => linha.uid === sub.uid ? { ...linha, ...alteracoes } : linha))}
                onRemover={() => onMudarSubconjuntos(subconjuntos.filter((linha) => linha.uid !== sub.uid))}
              />
              <ItensIniciais
                itens={sub.itens}
                opcoes={opcoes}
                onChange={(novosItens) => onMudarSubconjuntos(subconjuntos.map((linha) => linha.uid === sub.uid ? { ...linha, itens: novosItens } : linha))}
              />
            </div>
          ))}
        </section>
      ))}
    </>
  )
}
