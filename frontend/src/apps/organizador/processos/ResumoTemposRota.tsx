import React from 'react'
import { Building2, Clock, Factory } from 'lucide-react'
import type { ContextoProcessosItem } from './types'

interface Props {
  resumo: ContextoProcessosItem['rota']['resumo']
}

export const ResumoTemposRota: React.FC<Props> = ({ resumo }) => {
  return (
    <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
          <Clock className="h-3.5 w-3.5 text-indigo-600" />
          Total Estimado ({resumo.quantidade_referencia} un.)
        </div>
        <div className="mt-1 font-mono text-sm font-extrabold text-slate-900">
          {resumo.tempo_total_formatado}
        </div>
        <div className="mt-0.5 text-[10.5px] text-slate-500">
          {resumo.tempo_unitario_base_min} min/un + {resumo.tempo_lote_fixo_min} min/lote
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
          <Factory className="h-3.5 w-3.5 text-sky-600" />
          Execução Interna
        </div>
        <div className="mt-1 font-mono text-sm font-extrabold text-sky-800">
          {resumo.tempo_interno_formatado}
        </div>
        <div className="mt-0.5 text-[10.5px] text-slate-500">
          {resumo.etapas_ativas} etapa(s) ativa(s)
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
          <Building2 className="h-3.5 w-3.5 text-amber-600" />
          Execução Terceiros
        </div>
        <div className="mt-1 font-mono text-sm font-extrabold text-amber-800">
          {resumo.prazo_terceiros_formatado || resumo.tempo_terceiros_formatado}
        </div>
        <div className="mt-0.5 text-[10.5px] text-slate-500">Prazo externo em dias úteis</div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
          Situação da Rota
        </div>
        <div className="mt-1 text-sm font-extrabold text-slate-900">
          {resumo.estado_rota_label}
        </div>
        <div className="mt-0.5 text-[10.5px] text-slate-500">
          {resumo.etapas_concluidas}/{resumo.etapas_ativas} concluída(s)
          {resumo.etapas_dispensadas > 0 ? ` • ${resumo.etapas_dispensadas} dispensada(s)` : ''}
        </div>
      </div>
    </div>
  )
}
