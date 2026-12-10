import { ArrowLeft, Camera, Download, Plus, Upload } from 'lucide-react'
import type { OrdemServicoFotos } from '../types'

interface Props {
  os: OrdemServicoFotos
  totalServicos: number
  totalFotos: number
  filtro: string
  onFiltroChange: (value: string) => void
  onNovoServico: () => void
  onUpload: () => void
}

export function OsFotosHeader({ os, totalServicos, totalFotos, filtro, onFiltroChange, onNovoServico, onUpload }: Props) {
  return <>
    <a className="inline-flex items-center gap-2 text-sm font-medium text-blue-700 hover:underline" href="/fotos/"><ArrowLeft size={16} /> Todas as OSs</a>
    <header className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm md:p-7">
      <div className="flex flex-wrap items-start justify-between gap-4"><div><p className="text-sm font-semibold uppercase text-blue-700">Ordem de serviço {os.numero}</p><h1 className="mt-1 text-2xl font-bold text-slate-900 md:text-3xl">{os.nome || 'Registro fotográfico'}</h1><p className="mt-1 text-slate-600">{[os.cliente, ...os.usinas, os.unidade].filter(Boolean).join(' · ')}</p><p className="mt-3 text-sm text-slate-500">{totalServicos} serviços · {totalFotos} mídias</p></div>
        <div className="flex flex-wrap gap-2"><button className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm" onClick={onNovoServico}><Plus size={16} /> Novo serviço</button><button disabled={!totalServicos} className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white disabled:opacity-40" onClick={onUpload}><Upload size={16} /> Enviar fotos e vídeos</button><a className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm" href={'/fotos/os/' + os.id + '/zip/'}><Download size={16} /> ZIP da OS</a></div>
      </div>
      <div className="mt-5 flex flex-wrap gap-2"><input className="min-w-64 flex-1 rounded-lg border px-3 py-2 text-sm" placeholder="Filtrar serviços desta OS" value={filtro} onChange={(e) => onFiltroChange(e.target.value)} /><span className="inline-flex items-center gap-2 self-center text-sm text-slate-500"><Camera size={16} /> Galeria por serviço</span></div>
    </header>
  </>
}