import { AlertTriangle, Eye, FileCode2, FileText } from 'lucide-react'
import type { KpisArvore } from '../../utils/documentos'

interface Props {
  kpis: KpisArvore
}

export function IndicadoresOS({ kpis }: Props) {
  return (
    <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
          <span>Documentos Exibidos</span>
          <FileText className="h-4 w-4 text-blue-600" />
        </div>
        <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.totalDocs}</div>
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
          <span>Com PDF Anexado</span>
          <Eye className="h-4 w-4 text-cyan-600" />
        </div>
        <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.comPdf}</div>
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
          <span>Com Editável (CAD/Office)</span>
          <FileCode2 className="h-4 w-4 text-emerald-600" />
        </div>
        <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.comEditavel}</div>
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
          <span>Prazo Crítico</span>
          <AlertTriangle className="h-4 w-4 text-rose-500" />
        </div>
        <div className="mt-2 text-2xl font-extrabold text-slate-900">{kpis.criticos}</div>
      </div>
    </section>
  )
}
