import React from 'react'
import { Clock } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../../gerenciar/types'

interface Props {
  ativa: boolean
  historico: GerenciarDocumentoInitialData['historico']
}

export const AbaHistorico: React.FC<Props> = ({ ativa, historico }) => {
  return (
    <div className={ativa ? 'space-y-2.5' : 'hidden'}>
      {historico.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
          Nenhuma movimentação registrada ainda para este documento.
        </div>
      ) : (
        historico.map((h) => (
          <div
            key={h.id}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 text-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
              <span className="font-bold text-slate-800">{h.usuario}</span>
              <span className="inline-flex items-center gap-1 font-mono">
                <Clock className="h-3 w-3" /> {h.criado_em}
              </span>
            </div>
            <div className="mt-1 text-slate-700">{h.acao}</div>
          </div>
        ))
      )}
    </div>
  )
}
