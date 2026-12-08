import React from 'react'
import { ChevronDown, ChevronRight, Clock, History } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../types'

interface Props {
  historico: GerenciarDocumentoInitialData['historico']
  aberto: boolean
  onToggle: () => void
}

export const HistoricoLateral: React.FC<Props> = ({ historico, aberto, onToggle }) => {
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm xl:sticky xl:top-4">
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-center justify-between bg-slate-900 px-4 py-3 text-left text-white transition hover:bg-slate-800"
      >
        <span className="flex items-center gap-2 text-sm font-bold">
          <History className="h-4 w-4 text-slate-300" />
          Histórico Recente
        </span>
        {aberto ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
      </button>
      {aberto && (
        <div className="max-h-[550px] space-y-3 overflow-y-auto p-4">
          {historico.length > 0 ? (
            historico.map((log) => (
              <div key={log.id} className="relative border-l-2 border-blue-500 pl-3">
                <span className="absolute -left-[5px] top-1 h-2 w-2 rounded-full bg-blue-600 ring-2 ring-white" />
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                    {log.usuario}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-slate-400">
                    <Clock className="h-3 w-3" />
                    {log.criado_em}
                  </span>
                </div>
                <p className="text-xs leading-snug text-slate-700">{log.acao}</p>
              </div>
            ))
          ) : (
            <div className="rounded-xl border border-slate-200 bg-slate-50 py-4 text-center text-xs text-slate-400">
              Nenhuma ação registrada.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
