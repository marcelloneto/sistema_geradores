import { Camera, Play } from 'lucide-react'
import { CabecalhoListagem } from '../../components/CabecalhoListagem'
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
      <CabecalhoListagem
        titulo="Registro Fotográfico por OS"
        descricao="Fotos e vídeos organizados por ordem de serviço."
        icone={<Camera className="h-7 w-7" />}
        voltarHref={initialData.portal_home}
        variante="slate"
        largura="padrao"
      />

      <main className="mx-auto mt-4 max-w-7xl space-y-5 px-4 pb-12 sm:mt-6 sm:px-6 lg:px-8">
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
