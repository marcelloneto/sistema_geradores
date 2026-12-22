import { ArrowLeft, Camera, Play } from 'lucide-react'
import { useFotosLista } from './hooks/useFotosLista'
import type { FotosListaInitialData } from './types'

interface Props {
  initialData: FotosListaInitialData
}

function dataCurta(value: string | null): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat('pt-BR').format(new Date(value + 'T12:00:00'))
}

export function FotosListaApp({ initialData }: Props) {
  const { filtros, pagina, carregando, erro, atualizar } = useFotosLista(initialData.api_os)

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-white/5" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-slate-400/30 bg-white/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-slate-200">
                <span className="h-2 w-2 rounded-full bg-sky-400 shadow-[0_0_8px_#38bdf8]" />
                REGISTRO VISUAL • CAMPO E OFICINA
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Camera className="h-7 w-7 text-sky-400" />
                Registro Fotográfico por OS
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Fotos e vídeos organizados por ordem de serviço.
              </p>
            </div>

            <a
              href={initialData.portal_home}
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/15"
            >
              <ArrowLeft className="h-4 w-4" />
              Voltar ao Portal
            </a>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto -mt-10 max-w-7xl space-y-5 px-4 pb-12 sm:px-6 lg:px-8">
        <section className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <input
            className="min-w-[260px] flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-slate-500/20"
            placeholder="Buscar OS, cliente ou usina"
            value={filtros.q}
            onChange={(event) => atualizar('q', event.target.value)}
          />
          <span className="text-sm text-slate-500">{pagina?.count ?? 0} ordens de serviço</span>
          <label className="flex items-center gap-2 text-sm text-slate-700 sm:ml-2">
            <input
              type="checkbox"
              checked={filtros.com_fotos}
              onChange={(event) => atualizar('com_fotos', event.target.checked)}
            />
            Apenas OSs com mídias
          </label>
        </section>

        {erro && (
          <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {erro}
          </p>
        )}

        {carregando ? (
          <p className="rounded-2xl border border-slate-200 bg-white py-12 text-center text-slate-500 shadow-sm">
            Carregando ordens de serviço…
          </p>
        ) : pagina?.results.length ? (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {pagina.results.map((os) => (
              <article key={os.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex h-28 gap-1 bg-slate-100">
                  {os.capas.length ? (
                    os.capas.map((midia) =>
                      midia.tipo_midia === 'video' ? (
                        <div
                          key={midia.id}
                          className="flex min-w-0 flex-1 flex-col items-center justify-center bg-slate-900 text-white"
                          title="Vídeo MP4"
                        >
                          <Play size={22} />
                          <span className="text-[10px]">MP4</span>
                        </div>
                      ) : (
                        <img
                          key={midia.id}
                          className="h-full min-w-0 flex-1 object-cover"
                          src={midia.thumb_url}
                          loading="lazy"
                          alt={midia.legenda || midia.nome_arquivo}
                        />
                      ),
                    )
                  ) : (
                    <div className="m-auto text-sm text-slate-400">Sem mídias cadastradas</div>
                  )}
                </div>
                <div className="space-y-3 p-4">
                  <div>
                    <div className="text-xs font-semibold uppercase text-blue-700">OS {os.numero}</div>
                    <h2 className="font-semibold text-slate-900">{os.nome || 'Ordem de serviço'}</h2>
                    <p className="text-sm text-slate-600">
                      {[os.cliente, ...os.usinas, os.unidade].filter(Boolean).join(' · ')}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-4 text-sm text-slate-600">
                    <span>{os.total_servicos} serviços</span>
                    <span>{os.total_fotos} mídias</span>
                    <span>Última mídia: {dataCurta(os.ultima_foto_em)}</span>
                  </div>
                  <a
                    className="inline-flex rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
                    href={os.url_galeria}
                  >
                    Abrir galeria
                  </a>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center text-slate-500 shadow-sm">
            Nenhuma OS encontrada para estes filtros.
          </div>
        )}

        {pagina && pagina.pages > 1 && (
          <nav className="flex items-center justify-center gap-3">
            <button
              className="rounded-lg border border-slate-200 bg-white px-3 py-2 disabled:opacity-40"
              disabled={!pagina.has_previous}
              onClick={() => atualizar('page', filtros.page - 1)}
            >
              Anterior
            </button>
            <span className="text-sm text-slate-600">
              Página {pagina.page} de {pagina.pages}
            </span>
            <button
              className="rounded-lg border border-slate-200 bg-white px-3 py-2 disabled:opacity-40"
              disabled={!pagina.has_next}
              onClick={() => atualizar('page', filtros.page + 1)}
            >
              Próxima
            </button>
          </nav>
        )}
      </main>
    </div>
  )
}
