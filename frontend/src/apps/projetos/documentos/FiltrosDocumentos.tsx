import { Search } from 'lucide-react'
import type { DocumentosInitialData } from './types'

const estiloCampo = 'w-full rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2 text-sm text-slate-900 transition-colors focus:border-blue-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-200/70 motion-reduce:transition-none [html.dark_&]:border-slate-600 [html.dark_&]:bg-slate-800 [html.dark_&]:text-slate-100 [html.dark_&]:focus:bg-slate-800 [html.dark_&]:focus:ring-blue-800'

export function FiltrosDocumentos({ dados }: { dados: DocumentosInitialData }) {
  return (
    <form action={dados.url_consulta} method="get" role="search" aria-label="Filtrar documentos"
      className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5 [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900">
      <input type="hidden" name="modo" value={dados.modo} />
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 2xl:grid-cols-7">
        {dados.filtros.map((campo) => {
          const id = 'documentos-' + campo.nome
          const descricao = [campo.nome === 'os' && id + '-ajuda', campo.erros.length > 0 && id + '-erro']
            .filter(Boolean).join(' ') || undefined
          const atributos = {
            id,
            name: campo.nome,
            className: estiloCampo,
            defaultValue: campo.valor,
            'aria-invalid': campo.erros.length > 0 || undefined,
            'aria-describedby': descricao,
          }

          return (
            <div key={campo.nome} className={campo.nome === 'q' ? 'min-w-0 sm:col-span-2' : 'min-w-0'}>
              <label className="mb-1.5 block text-sm font-medium text-slate-700 [html.dark_&]:text-slate-200" htmlFor={id}>
                {campo.rotulo}
              </label>
              {campo.opcoes.length > 0 ? (
                <select {...atributos}>
                  {campo.opcoes.map((opcao) => <option key={opcao.valor} value={opcao.valor}>{opcao.rotulo}</option>)}
                </select>
              ) : (
                <input {...atributos} type={campo.nome === 'q' ? 'search' : 'text'}
                  placeholder={campo.placeholder} maxLength={campo.max_length ?? undefined} />
              )}
              {campo.nome === 'os' && (
                <p id={id + '-ajuda'} className="mt-1 text-xs text-slate-500 [html.dark_&]:text-slate-400">
                  Número completo ou «sem-os»
                </p>
              )}
              {campo.erros.length > 0 && (
                <p id={id + '-erro'} className="mt-1 text-xs text-rose-700 [html.dark_&]:text-rose-300">{campo.erros.join(' ')}</p>
              )}
            </div>
          )
        })}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-slate-100 pt-4 [html.dark_&]:border-slate-800">
        <button type="submit"
          className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-800 motion-reduce:transition-none [html.dark_&]:bg-blue-600 [html.dark_&]:hover:bg-blue-500">
          <Search aria-hidden="true" className="size-4" /> Buscar
        </button>
        <a className="text-sm font-medium text-slate-600 hover:underline [html.dark_&]:text-slate-300" href={dados.url_limpar}>Limpar filtros</a>
        {dados.url_cadastro && (
          <a className="text-sm font-medium text-blue-700 hover:underline sm:ml-auto [html.dark_&]:text-blue-300" href={dados.url_cadastro}>
            Cadastrar acervo
          </a>
        )}
      </div>
    </form>
  )
}
