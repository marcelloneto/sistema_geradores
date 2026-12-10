import { Play } from 'lucide-react'
import { useFotosLista } from './hooks/useFotosLista'
import type { FotosListaInitialData } from './types'

interface Props { initialData: FotosListaInitialData }

function dataCurta(value: string | null): string {
  if (!value) return '?'
  return new Intl.DateTimeFormat('pt-BR').format(new Date(value + 'T12:00:00'))
}

export function FotosListaApp({ initialData }: Props) {
  const { filtros, pagina, carregando, erro, atualizar } = useFotosLista(initialData.api_os)
  return <main className="mx-auto max-w-7xl space-y-5 p-4 md:p-8">
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div><p className="text-sm font-semibold uppercase tracking-wide text-blue-700">Engenharia</p><h1 className="text-3xl font-bold text-slate-900">Registro fotogr?fico</h1><p className="mt-1 text-slate-600">Fotos e v?deos de campo e oficina organizados por ordem de servi?o.</p></div>
      <label className="flex items-center gap-2 text-sm text-slate-700"><input type="checkbox" checked={filtros.com_fotos} onChange={(event) => atualizar('com_fotos', event.target.checked)} /> Apenas OSs com m?dias</label>
    </header>
    <section className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <input className="min-w-64 flex-1 rounded-lg border border-slate-300 px-3 py-2" placeholder="Buscar OS, cliente ou usina" value={filtros.q} onChange={(event) => atualizar('q', event.target.value)} />
      <span className="self-center text-sm text-slate-500">{pagina?.count ?? 0} ordens de servi?o</span>
    </section>
    {erro && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{erro}</p>}
    {carregando ? <p className="py-12 text-center text-slate-500">Carregando ordens de servi?o?</p> : pagina?.results.length ? <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {pagina.results.map((os) => <article key={os.id} className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex h-28 gap-1 bg-slate-100">
          {os.capas.length ? os.capas.map((midia) => midia.tipo_midia === 'video'
            ? <div key={midia.id} className="flex min-w-0 flex-1 flex-col items-center justify-center bg-slate-900 text-white" title="V?deo MP4"><Play size={22} /><span className="text-[10px]">MP4</span></div>
            : <img key={midia.id} className="h-full min-w-0 flex-1 object-cover" src={midia.thumb_url} loading="lazy" alt={midia.legenda || midia.nome_arquivo} />) : <div className="m-auto text-sm text-slate-400">Sem m?dias cadastradas</div>}
        </div>
        <div className="space-y-3 p-4">
          <div><div className="text-xs font-semibold uppercase text-blue-700">OS {os.numero}</div><h2 className="font-semibold text-slate-900">{os.nome || 'Ordem de servi?o'}</h2><p className="text-sm text-slate-600">{[os.cliente, ...os.usinas, os.unidade].filter(Boolean).join(' ? ')}</p></div>
          <div className="flex gap-4 text-sm text-slate-600"><span>{os.total_servicos} servi?os</span><span>{os.total_fotos} m?dias</span><span>?ltima m?dia: {dataCurta(os.ultima_foto_em)}</span></div>
          <a className="inline-flex rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800" href={os.url_galeria}>Abrir galeria</a>
        </div>
      </article>)}
    </div> : <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center text-slate-500">Nenhuma OS encontrada para estes filtros.</div>}
    {pagina && pagina.pages > 1 && <nav className="flex items-center justify-center gap-3"><button className="rounded border px-3 py-2 disabled:opacity-40" disabled={!pagina.has_previous} onClick={() => atualizar('page', filtros.page - 1)}>Anterior</button><span className="text-sm text-slate-600">P?gina {pagina.page} de {pagina.pages}</span><button className="rounded border px-3 py-2 disabled:opacity-40" disabled={!pagina.has_next} onClick={() => atualizar('page', filtros.page + 1)}>Pr?xima</button></nav>}
  </main>
}
