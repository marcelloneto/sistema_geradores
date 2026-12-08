import React from 'react'
import type { ArvoreModalOpcoes, ArvoreModalSpec } from './types'

type DocumentoSpec = Extract<ArvoreModalSpec, { kind: 'documento' }>

interface Props {
  spec: DocumentoSpec
  opcoes: ArvoreModalOpcoes
  tipoDocumento: string
  setTipoDocumento: (v: string) => void
  disciplina: string
  setDisciplina: (v: string) => void
  responsavel: string
  setResponsavel: (v: string) => void
  criadoPor: string
  setCriadoPor: (v: string) => void
  dataEmissaoIni: string
  setDataEmissaoIni: (v: string) => void
  dataEmissaoFim: string
  setDataEmissaoFim: (v: string) => void
  esconderT2: boolean
  setEsconderT2: (v: boolean) => void
  esconderT3: boolean
  setEsconderT3: (v: boolean) => void
  t2Custom: string
  setT2Custom: (v: string) => void
  t3Custom: string
  setT3Custom: (v: string) => void
}

export const FormDocumento: React.FC<Props> = ({
  spec,
  opcoes,
  tipoDocumento,
  setTipoDocumento,
  disciplina,
  setDisciplina,
  responsavel,
  setResponsavel,
  criadoPor,
  setCriadoPor,
  dataEmissaoIni,
  setDataEmissaoIni,
  dataEmissaoFim,
  setDataEmissaoFim,
  esconderT2,
  setEsconderT2,
  esconderT3,
  setEsconderT3,
  t2Custom,
  setT2Custom,
  t3Custom,
  setT3Custom,
}) => {
  return (
    <>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
        <div className="sm:col-span-7">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Tipo de Documento *
          </label>
          <select
            required
            value={tipoDocumento}
            onChange={(e) => setTipoDocumento(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          >
            <option value="">Selecione...</option>
            {opcoes.tipos_documento.map((t) => (
              <option key={t.codigo} value={t.codigo}>
                {t.codigo} — {t.nome}
              </option>
            ))}
          </select>
        </div>
        <div className="sm:col-span-5">
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Disciplina *
          </label>
          <select
            required
            value={disciplina}
            onChange={(e) => setDisciplina(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          >
            {opcoes.disciplinas.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Responsável
          </label>
          <select
            value={responsavel}
            onChange={(e) => setResponsavel(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          >
            <option value="">Sem responsável definido</option>
            {opcoes.responsaveis.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Criado por *
          </label>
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
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Data de Emissão Inicial
          </label>
          <input
            type="date"
            value={dataEmissaoIni}
            onChange={(e) => setDataEmissaoIni(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            Data de Emissão Final
          </label>
          <input
            type="date"
            value={dataEmissaoFim}
            onChange={(e) => setDataEmissaoFim(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-2">
        <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={esconderT2}
            onChange={(e) => setEsconderT2(e.target.checked)}
            className="rounded text-blue-600"
          />
          {spec.ehModelo2 ? 'Ocultar nome do Componente' : 'Ocultar Título 2'}
        </label>
        <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={esconderT3}
            onChange={(e) => setEsconderT3(e.target.checked)}
            className="rounded text-blue-600"
          />
          {spec.ehModelo2 ? 'Ocultar nome do Item' : 'Ocultar Título 3'}
        </label>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nome do Componente (Customizado)' : 'Título 2 Customizado'}
          </label>
          <input
            type="text"
            value={t2Custom}
            onChange={(e) => setT2Custom(e.target.value)}
            placeholder="Opcional"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
            {spec.ehModelo2 ? 'Nome do Item (Customizado)' : 'Título 3 Customizado'}
          </label>
          <input
            type="text"
            value={t3Custom}
            onChange={(e) => setT3Custom(e.target.value)}
            placeholder="Opcional"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
          />
        </div>
      </div>
    </>
  )
}
