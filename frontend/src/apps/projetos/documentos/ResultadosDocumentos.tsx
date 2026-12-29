import { useRef, useState } from 'react'
import { ChevronRight, FileText, Folder } from 'lucide-react'
import type { Documento, DocumentoLista, NoDocumental, ProjetoDocumental, RamoDocumental } from './types'

const textoAuxiliar = 'text-sm text-slate-600 [html.dark_&]:text-slate-300'
const link = 'font-medium text-blue-700 hover:underline [html.dark_&]:text-blue-300'
const codigo = 'shrink-0 rounded-md bg-blue-50 px-2 py-1 font-mono text-xs text-blue-800 [html.dark_&]:bg-slate-800 [html.dark_&]:text-blue-200'

function LinkDocumento({ documento }: { documento: Documento }) {
  return (
    <a href={documento.url} className="group/documento flex min-w-0 items-start gap-2">
      <FileText aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-blue-600 [html.dark_&]:text-blue-300" />
      <span className="min-w-0 wrap-break-word">
        <strong className="block text-blue-800 group-hover/documento:underline [html.dark_&]:text-blue-200">{documento.codigo}</strong>
        <span className={textoAuxiliar}>{documento.titulo}</span>
      </span>
    </a>
  )
}

function NoArvore({ no }: { no: NoDocumental }) {
  return (
    <details className="group/no min-w-0 rounded-lg border border-slate-200 bg-white/90 [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900/70">
      <summary className="flex cursor-pointer list-none items-center gap-2 rounded-lg px-2.5 py-2.5 text-sm text-slate-800 transition-colors hover:bg-blue-50/60 motion-reduce:transition-none [html.dark_&]:text-slate-100 [html.dark_&]:hover:bg-slate-800 [&::-webkit-details-marker]:hidden">
        <ChevronRight aria-hidden="true" className="size-4 shrink-0 text-slate-500 transition-transform group-open/no:rotate-90 motion-reduce:transition-none [html.dark_&]:text-slate-400" />
        <span className={codigo}>{no.codigo}</span>
        <span className="min-w-0 wrap-break-word">{no.titulo}</span>
      </summary>
      <div className="grid gap-2 border-t border-slate-100 p-2 sm:px-3 [html.dark_&]:border-slate-700">
        {no.nivel === 'item' ? (
          no.documentos.length > 0 ? (
            <ul className="divide-y divide-slate-100 [html.dark_&]:divide-slate-700">
              {no.documentos.map((doc) => (
                <li key={doc.id} className="flex flex-wrap justify-between gap-x-3 gap-y-1 px-1 py-2.5 text-sm">
                  <LinkDocumento documento={doc} />
                  <span className={textoAuxiliar}>{[doc.revisao, doc.disciplina, doc.status].filter(Boolean).join(' · ')}</span>
                </li>
              ))}
            </ul>
          ) : <p className={textoAuxiliar}>Nenhum documento cadastrado neste item.</p>
        ) : no.filhos.length > 0 ? (
          no.filhos.map((filho) => <NoArvore key={filho.nivel + '-' + filho.id} no={filho} />)
        ) : <p className={textoAuxiliar}>Nenhum {no.nivel === 'conjunto' ? 'subconjunto' : 'item'} cadastrado.</p>}
      </div>
    </details>
  )
}

function GrupoDocumentos({ grupo }: { grupo: ProjetoDocumental }) {
  const [ramos, setRamos] = useState(grupo.ramos)
  const [status, setStatus] = useState<'carregando' | 'erro' | null>(null)
  const requisicao = useRef(false)

  async function carregarRamo() {
    if (ramos !== null || requisicao.current) return
    requisicao.current = true
    setStatus('carregando')
    try {
      const resposta = await fetch(grupo.url_ramo, { headers: { Accept: 'application/json' } })
      if (!resposta.ok) throw new Error()
      const dados = await resposta.json() as { ramos: RamoDocumental[] }
      setRamos(dados.ramos)
      setStatus(null)
    } catch {
      setStatus('erro')
    } finally {
      requisicao.current = false
    }
  }

  return (
    <details id={grupo.chave} open={grupo.ramos !== null || undefined}
      onToggle={(evento) => { if (evento.currentTarget.open) void carregarRamo() }}
      className="group/raiz min-w-0 rounded-xl border border-slate-200 bg-white shadow-xs [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900">
      <summary className="flex cursor-pointer list-none items-center gap-3 rounded-xl px-3 py-3.5 transition-colors hover:bg-blue-50/70 group-open/raiz:rounded-b-none group-open/raiz:bg-blue-50/60 motion-reduce:transition-none sm:px-5 [html.dark_&]:hover:bg-slate-800 [html.dark_&]:group-open/raiz:bg-slate-800 [&::-webkit-details-marker]:hidden">
        <ChevronRight aria-hidden="true" className="size-4 shrink-0 text-slate-500 transition-transform group-open/raiz:rotate-90 motion-reduce:transition-none [html.dark_&]:text-slate-400" />
        <Folder aria-hidden="true" className="hidden size-4 shrink-0 text-blue-600 sm:block [html.dark_&]:text-blue-300" />
        <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1">
          {grupo.numero_os && <span className={codigo}>OS {grupo.numero_os}</span>}
          <span className="min-w-0 wrap-break-word text-sm font-semibold text-slate-900 [html.dark_&]:text-slate-100">{grupo.titulo}</span>
          <span className="text-xs text-slate-600 sm:ml-auto [html.dark_&]:text-slate-300">
            {grupo.total} {grupo.total === 1 ? 'documento' : 'documentos'}
          </span>
        </span>
      </summary>
      <div className="grid gap-4 border-t border-slate-200 bg-slate-50/70 p-2.5 sm:p-4 [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-950/35"
        aria-busy={status === 'carregando'}>
        {ramos === null ? (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm">
            <span className={textoAuxiliar} role="status">
              {status === 'erro' ? 'Não foi possível carregar os documentos.' : 'Carregando documentos…'}
            </span>
            {status === 'erro' && (
              <button type="button" className={link} onClick={() => void carregarRamo()}>Tentar novamente</button>
            )}
            <a className={link} href={grupo.url_projeto}>{grupo.numero_os ? 'Abrir documentos da OS' : 'Abrir no Organizador'}</a>
          </div>
        ) : (
          ramos.length > 0 ? ramos.map((ramo) => (
            <section key={ramo.id} className="grid gap-2">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 px-1 pb-1 text-sm text-slate-800 [html.dark_&]:text-slate-100">
                {ramos.length > 1 && <strong>{ramo.titulo}</strong>}
                <a className={link} href={ramo.url}>{ramo.rotulo_url}</a>
              </div>
              {ramo.nos.length > 0 ? ramo.nos.map((no) => <NoArvore key={no.id} no={no} />)
                : <p className={textoAuxiliar}>Este acervo ainda não possui estrutura documental.</p>}
            </section>
          )) : <p className={textoAuxiliar}>Nenhum documento corresponde aos filtros neste projeto.</p>
        )}
      </div>
    </details>
  )
}

export function HierarquiaDocumentos({ grupos }: { grupos: ProjetoDocumental[] }) {
  return (
    <div className="grid gap-2.5">
      {grupos.map((grupo, indice) => (
        <div key={grupo.chave} className="min-w-0">
          {!grupo.numero_os && (indice === 0 || grupos[indice - 1].numero_os) && (
            <h2 className="mb-2.5 mt-3 px-1 text-sm font-semibold text-slate-600 [html.dark_&]:text-slate-300">Sem OS vinculada</h2>
          )}
          <GrupoDocumentos grupo={grupo} />
        </div>
      ))}
    </div>
  )
}

export function ListaDocumentos({ documentos }: { documentos: DocumentoLista[] }) {
  return (
    <div tabIndex={0} role="region" aria-label="Lista de documentos"
      className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-xs [html.dark_&]:border-slate-700 [html.dark_&]:bg-slate-900">
      <table className="w-full min-w-[48rem] table-auto text-left text-sm">
        <thead className="bg-slate-100/75 text-slate-700 [html.dark_&]:bg-slate-800 [html.dark_&]:text-slate-200">
          <tr>
            {['OS / Projeto', 'Código e título', 'Tipo', 'Disciplina', 'Revisão', 'Situação'].map((coluna) => (
              <th key={coluna} scope="col" className="px-3 py-3 font-semibold first:pl-5 last:pr-5">{coluna}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-slate-700 [html.dark_&]:divide-slate-800 [html.dark_&]:text-slate-300">
          {documentos.map((doc) => (
            <tr key={doc.id} className="align-top transition-colors hover:bg-blue-50/50 motion-reduce:transition-none [html.dark_&]:hover:bg-slate-800/70">
              <td className="min-w-36 py-3 pl-5 pr-3">
                {doc.url_projeto ? <a className={link} href={doc.url_projeto}>{doc.numero_os}</a> : 'Sem OS vinculada'}
                <span className="block text-xs text-slate-600 [html.dark_&]:text-slate-300">{doc.projeto}</span>
              </td>
              <td className="min-w-48 px-3 py-3"><LinkDocumento documento={doc} /></td>
              <td className="px-3 py-3">{doc.tipo}</td>
              <td className="px-3 py-3">{doc.disciplina}</td>
              <td className="px-3 py-3">{doc.revisao}</td>
              <td className="py-3 pl-3 pr-5">{doc.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
