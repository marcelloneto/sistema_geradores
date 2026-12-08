import React from 'react'
import { ClipboardCheck } from 'lucide-react'
import type { DocPrevisto, OsCadastroOption } from './types'

interface Props {
  osSelecionada: OsCadastroOption | null
  ehModelo2: boolean
  totalConjuntos: number
  totalSubconjuntos: number
  totalItens: number
  documentosPrevistos: DocPrevisto[]
  totalComResponsavel: number
  disciplinasDocs: Record<string, string>
  responsaveisDocs: Record<string, string>
}

export const EtapaRevisaoOs: React.FC<Props> = ({
  osSelecionada,
  ehModelo2,
  totalConjuntos,
  totalSubconjuntos,
  totalItens,
  documentosPrevistos,
  totalComResponsavel,
  disciplinasDocs,
  responsaveisDocs,
}) => {
  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-blue-200 bg-gradient-to-b from-slate-50 to-blue-50/70 p-4">
        <div className="text-xs font-bold uppercase tracking-wider text-blue-700 mb-3 flex items-center gap-1.5">
          <ClipboardCheck className="h-4 w-4" /> Resumo Final da Ordem de Serviço
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
          <div className="rounded-lg bg-white border border-slate-200 p-2.5 sm:col-span-2">
            <div className="text-[10px] font-bold uppercase text-slate-500">OS Oficial</div>
            <div className="font-bold text-slate-900 mt-0.5">
              {osSelecionada?.label || 'Não selecionada'}
            </div>
          </div>
          <div className="rounded-lg bg-white border border-slate-200 p-2.5">
            <div className="text-[10px] font-bold uppercase text-slate-500">Modelo</div>
            <div className="font-bold text-blue-700 mt-0.5">
              {ehModelo2 ? 'Modelo 2 (VVV.TTT)' : 'Modelo 1 (VV.UU.TT)'}
            </div>
          </div>
          <div className="rounded-lg bg-white border border-slate-200 p-2.5">
            <div className="text-[10px] font-bold uppercase text-slate-500">
              {ehModelo2 ? 'Componentes' : 'Conjuntos'}
            </div>
            <div className="text-base font-extrabold text-slate-900 mt-0.5">{totalConjuntos}</div>
          </div>
          {!ehModelo2 && (
            <div className="rounded-lg bg-white border border-slate-200 p-2.5">
              <div className="text-[10px] font-bold uppercase text-slate-500">Subconjuntos</div>
              <div className="text-base font-extrabold text-slate-900 mt-0.5">
                {totalSubconjuntos}
              </div>
            </div>
          )}
          <div className="rounded-lg bg-white border border-slate-200 p-2.5">
            <div className="text-[10px] font-bold uppercase text-slate-500">Itens</div>
            <div className="text-base font-extrabold text-slate-900 mt-0.5">{totalItens}</div>
          </div>
          <div className="rounded-lg bg-white border border-slate-200 p-2.5 sm:col-span-3">
            <div className="text-[10px] font-bold uppercase text-slate-500">
              Documentos Previstos &amp; Responsáveis
            </div>
            <div className="font-bold text-slate-900 mt-0.5">
              {documentosPrevistos.length} documento(s) • {totalComResponsavel} com responsável atribuído
            </div>
          </div>
        </div>
      </div>

      {documentosPrevistos.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2 max-h-64 overflow-y-auto">
          <div className="text-xs font-bold uppercase tracking-wider text-slate-600">
            Lista de Documentos que Serão Criados
          </div>
          {documentosPrevistos.map((d) => (
            <div
              key={d.docKey}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white border border-slate-200 px-3 py-1.5 text-xs"
            >
              <div>
                <code className="font-bold text-blue-700 mr-2">{d.codigoPrevisto}</code>
                <span className="text-slate-600">{d.contexto}</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="rounded bg-indigo-50 border border-indigo-200 px-2 py-0.5 text-[11px] font-bold text-indigo-700">
                  {disciplinasDocs[d.docKey] || 'MEC'}
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                  {responsaveisDocs[d.docKey] || 'Sem responsável'}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
