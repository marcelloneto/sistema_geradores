import { useState, type DragEvent } from 'react'
import { MoreHorizontal, Play, RefreshCw, Upload } from 'lucide-react'
import type { ServicoFoto } from '../types'

interface Props {
  servico: ServicoFoto
  onUpload: (files?: File[]) => void
  onVerTodas: () => void
  onEditar: () => void
  onExcluir: () => void
  onSincronizar: () => void
}

function dataCurta(value?: string) {
  return value ? new Intl.DateTimeFormat('pt-BR').format(new Date(value)) : '?'
}

export function ServicoGaleriaCard({ servico, onUpload, onVerTodas, onEditar, onExcluir, onSincronizar }: Props) {
  const [menu, setMenu] = useState(false)
  function drop(event: DragEvent) {
    event.preventDefault()
    const arquivos = Array.from(event.dataTransfer.files)
    if (arquivos.length) onUpload(arquivos)
  }

  return <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm" onDragOver={(event) => event.preventDefault()} onDrop={drop}>
    <header className="flex flex-wrap items-start justify-between gap-3">
      <div>
        <div className="flex items-center gap-2"><h2 className="text-lg font-bold text-slate-900">{servico.nome}</h2><span className="rounded-full bg-blue-50 px-2 py-1 text-xs text-blue-800">{servico.total_fotos} m?dias</span></div>
        {servico.descricao && <p className="mt-1 text-sm text-slate-600">{servico.descricao}</p>}
        <p className="mt-2 text-xs text-slate-500">Primeira altera??o: {dataCurta(servico.primeira_alteracao_em)} ? ?ltima altera??o: {dataCurta(servico.ultima_alteracao_em)}</p>
      </div>
      <div className="relative flex items-center gap-2">
        <button className="rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white" onClick={() => onUpload()}>+ Enviar m?dia</button>
        <button aria-label="A??es do servi?o" className="rounded-lg border p-2" onClick={() => setMenu(!menu)}><MoreHorizontal size={18} /></button>
        {menu && <div className="absolute right-0 top-full z-10 mt-2 rounded-lg border bg-white p-1 shadow-lg">
          <button className="block w-full px-3 py-2 text-left text-sm hover:bg-slate-50" onClick={() => { setMenu(false); onEditar() }}>Renomear / editar</button>
          <button className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-slate-50" onClick={() => { setMenu(false); onSincronizar() }}><RefreshCw size={14} /> Sincronizar pasta</button>
          <a className="block px-3 py-2 text-sm hover:bg-slate-50" href={'/fotos/servicos/' + servico.id + '/zip/'}>Baixar ZIP</a>
          <button className="block w-full px-3 py-2 text-left text-sm text-red-700 hover:bg-red-50" onClick={() => { setMenu(false); onExcluir() }}>Excluir servi?o</button>
        </div>}
      </div>
    </header>
    {servico.fotos_preview?.length
      ? <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-5">
          {servico.fotos_preview.map((midia) => <button key={midia.id} onClick={onVerTodas} className="group relative overflow-hidden rounded-lg bg-slate-100">
            {midia.tipo_midia === 'video'
              ? <div className="flex aspect-[4/3] w-full flex-col items-center justify-center bg-slate-900 text-white"><Play size={24} /><span className="mt-1 text-xs font-semibold">V?deo MP4</span></div>
              : <img className="aspect-[4/3] w-full object-cover transition group-hover:scale-105" src={midia.thumb_url} loading="lazy" alt={midia.legenda || midia.nome_arquivo} />}
            <span className="absolute inset-x-0 bottom-0 truncate bg-slate-950/60 px-2 py-1 text-left text-xs text-white">{midia.nome_arquivo}{midia.etapa ? ' ? ' + midia.etapa : ''}{midia.fotografo_nome ? ' ? ' + midia.fotografo_nome : ''}</span>
          </button>)}
          {servico.total_fotos > 5 && <button onClick={onVerTodas} className="col-span-2 rounded-lg bg-slate-100 p-3 text-sm font-semibold text-blue-800 sm:col-span-5">+{servico.total_fotos - 5} m?dias ? Ver todas</button>}
        </div>
      : <div className="mt-4 rounded-lg border border-dashed p-6 text-center text-sm text-slate-400"><Upload className="mx-auto mb-2" size={20} />Arraste fotos ou v?deos MP4 aqui ou use ?Enviar m?dia?.</div>}
    <button onClick={onVerTodas} className="mt-3 text-sm font-semibold text-blue-700 hover:underline">Ver todas as m?dias</button>
  </article>
}
