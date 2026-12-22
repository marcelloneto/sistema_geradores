import React from 'react'
import type { FormOsInitialData, OsCadastroOption } from './types'

interface Props {
  initialData: FormOsInitialData
  ordemCadastrosId: string
  osSelecionada: OsCadastroOption | null
  usinasEscopo: NonNullable<OsCadastroOption['usinas']>
  usinaId: string
  setUsinaId: (v: string) => void
  modeloCodigo: 'modelo_1' | 'modelo_2'
  ehModelo2: boolean
  descricao: string
  setDescricao: (v: string) => void
  criadoPor: string
  setCriadoPor: (v: string) => void
  onTrocarOs: (novoId: string) => void
  onTrocarModelo: (novoMod: 'modelo_1' | 'modelo_2') => void
}

export const EtapaDadosOs: React.FC<Props> = ({
  initialData,
  ordemCadastrosId,
  osSelecionada,
  usinasEscopo,
  usinaId,
  setUsinaId,
  modeloCodigo,
  ehModelo2,
  descricao,
  setDescricao,
  criadoPor,
  setCriadoPor,
  onTrocarOs,
  onTrocarModelo,
}) => {
  return (
    <div className="space-y-5">
      <div>
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
          Ordem de Serviço Oficial <span className="text-red-600">*</span>
        </label>
        <select
          value={ordemCadastrosId}
          onChange={(e) => onTrocarOs(e.target.value)}
          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
        >
          <option value="">Selecione uma Ordem de Serviço...</option>
          {initialData.os_cadastros.map((os) => (
            <option key={os.id} value={os.id}>
              {os.label}
            </option>
          ))}
        </select>

        {osSelecionada && (
          <div className="mt-3 rounded-xl border border-blue-200 bg-gradient-to-b from-slate-50 to-blue-50/70 p-4 grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
            <div className="rounded-lg bg-white border border-slate-200 p-2.5">
              <div className="text-[10px] font-bold uppercase text-slate-500">Número</div>
              <div className="font-mono font-bold text-blue-700 mt-0.5">
                {osSelecionada.numero || '—'}
              </div>
            </div>
            <div className="rounded-lg bg-white border border-slate-200 p-2.5">
              <div className="text-[10px] font-bold uppercase text-slate-500">Nome</div>
              <div className="font-bold text-slate-900 mt-0.5">{osSelecionada.nome || '—'}</div>
            </div>
            <div className="rounded-lg bg-white border border-slate-200 p-2.5">
              <div className="text-[10px] font-bold uppercase text-slate-500">Cliente</div>
              <div className="font-bold text-slate-900 mt-0.5">
                {osSelecionada.cliente || 'Não informado'}
              </div>
            </div>
          </div>
        )}
      </div>

      {(!osSelecionada || (osSelecionada.tipo_planta || 'usina') === 'usina') && (
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
            Usina da Pasta
          </label>
          <select
            value={usinaId}
            onChange={(e) => setUsinaId(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
          >
            <option value="">
              {usinasEscopo.length === 0
                ? 'Sem usina vinculada (pasta direto em Cliente / OS)'
                : 'Automática (conforme escopo da OS)'}
            </option>
            {usinasEscopo.map((u) => (
              <option key={u.id} value={String(u.id)}>
                {u.estado ? `${u.nome} (${u.estado})` : u.nome}
              </option>
            ))}
          </select>
        </div>
      )}

      <div>
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
          Modelo de Estruturação / Código <span className="text-red-600">*</span>
        </label>
        <select
          value={modeloCodigo}
          onChange={(e) => onTrocarModelo(e.target.value === 'modelo_2' ? 'modelo_2' : 'modelo_1')}
          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
        >
          {initialData.modelos.map((m) => (
            <option key={m.value} value={m.value}>
              {m.label}
            </option>
          ))}
        </select>
        <div className="mt-2 rounded-xl border border-blue-200 bg-blue-50/60 p-3 text-xs text-slate-700 space-y-1">
          <div>
            <strong>Formato:</strong>{' '}
            <code className="bg-white px-1.5 py-0.5 rounded border border-blue-200 text-blue-700">
              {ehModelo2
                ? 'XX.YYYY.VVV.TTT (ex.: DT.2788.001.001)'
                : 'XX.YYYY.VV.UU.TT (ex.: DT.2788.01.01.01)'}
            </code>
          </div>
          <div>
            <strong>Hierarquia:</strong>{' '}
            {ehModelo2
              ? 'OS → Componente (001, 002...) → Item (001, 002...) → Documentos'
              : 'OS → Conjunto (01, 02...) → Subconjunto (01, 02...) → Item (01, 02...) → Documentos'}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
            Título nos Documentos / Complemento (opcional)
          </label>
          <input
            type="text"
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            placeholder="Padrão: usa o Nome da OS oficial"
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
          />
          <p className="mt-1 text-[11px] text-slate-500">
            Se preenchido, substitui o Nome da OS nos títulos dos documentos sem alterar o nome da pasta.
          </p>
        </div>
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
            Criado por
          </label>
          <select
            value={criadoPor}
            onChange={(e) => setCriadoPor(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
          >
            <option value="">Selecione o responsável...</option>
            {initialData.usuarios.map((u) => (
              <option key={u.value} value={u.value}>
                {u.label}
              </option>
            ))}
          </select>
        </div>
      </div>
    </div>
  )
}
