import { ChevronLeft, ChevronRight, FolderTree, List } from 'lucide-react'
import { FiltrosDocumentos } from './FiltrosDocumentos'
import { HierarquiaDocumentos, ListaDocumentos } from './ResultadosDocumentos'
import type { DocumentosInitialData } from './types'

const estiloPaginacao = 'inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-2 font-medium text-slate-700 transition-colors hover:border-blue-200 hover:bg-blue-50 motion-reduce:transition-none [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900 [html.dark_&]:text-slate-200 [html.dark_&]:hover:bg-slate-800'

export function DocumentosProjetosApp({ dados }: { dados: DocumentosInitialData }) {
  const hierarquia = dados.modo === 'hierarquia'
  const pagina = dados.paginacao
  const rotuloResultados = hierarquia
    ? (pagina.total_resultados === 1 ? 'projeto' : 'projetos')
    : (pagina.total_resultados === 1 ? 'documento' : 'documentos')

  return (
    <div className="mx-auto w-full max-w-[90rem] space-y-4 px-4 pb-24 pt-5 sm:px-7 lg:px-9 lg:pt-7">
      <header className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-linear-to-br from-white via-slate-50 to-blue-50/80 px-5 py-5 shadow-sm sm:px-6 [html.dark_&]:border-slate-700 [html.dark_&]:from-slate-900 [html.dark_&]:via-slate-900 [html.dark_&]:to-slate-800">
        <div>
          <p className="text-sm font-medium text-slate-600 [html.dark_&]:text-slate-300">Todos os projetos</p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl [html.dark_&]:text-slate-50">Documentos</h1>
        </div>
        <nav aria-label="Visualização dos documentos" className="inline-flex flex-wrap gap-1 rounded-xl border border-slate-200 bg-white/80 p-1 [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900/75">
          {[
            { modo: 'hierarquia', titulo: 'Hierarquia', url: dados.url_hierarquia, Icone: FolderTree },
            { modo: 'lista', titulo: 'Lista', url: dados.url_lista, Icone: List },
          ].map(({ modo, titulo, url, Icone }) => (
            <a key={modo} href={url} aria-current={modo === dados.modo ? 'page' : undefined}
              className={'inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition-colors motion-reduce:transition-none ' + (
                modo === dados.modo ? 'bg-blue-100/80 text-blue-900 [html.dark_&]:bg-blue-900/55 [html.dark_&]:text-blue-100'
                  : 'text-slate-600 hover:bg-slate-100 [html.dark_&]:text-slate-300 [html.dark_&]:hover:bg-slate-800'
              )}>
              <Icone aria-hidden="true" className="size-4" /> {titulo}
            </a>
          ))}
        </nav>
      </header>
      <FiltrosDocumentos dados={dados} />
      {pagina.total_resultados === 0 ? (
        <p className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600 [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900 [html.dark_&]:text-slate-300">
          {hierarquia ? 'Nenhum acervo encontrado para os filtros aplicados.' : 'Nenhum documento encontrado para os filtros aplicados.'}
        </p>
      ) : (
        <>
          <p className="px-1 text-sm text-slate-600 [html.dark_&]:text-slate-300">{pagina.total_resultados} {rotuloResultados}</p>
          {hierarquia ? <HierarquiaDocumentos grupos={dados.grupos} /> : <ListaDocumentos documentos={dados.documentos} />}
        </>
      )}
      {pagina.total_paginas > 1 && (
        <nav aria-label="Paginação dos documentos" className="flex flex-wrap items-center justify-end gap-3 text-sm text-slate-600 [html.dark_&]:text-slate-300">
          {pagina.anterior && <a className={estiloPaginacao} href={pagina.anterior}><ChevronLeft aria-hidden="true" className="size-4" /> Anterior</a>}
          <span>Página {pagina.atual} de {pagina.total_paginas}</span>
          {pagina.proxima && <a className={estiloPaginacao} href={pagina.proxima}>Próxima <ChevronRight aria-hidden="true" className="size-4" /></a>}
        </nav>
      )}
    </div>
  )
}
