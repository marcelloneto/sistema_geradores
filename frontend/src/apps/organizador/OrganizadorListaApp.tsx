import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  ExternalLink,
  FileText,
  FolderKanban,
  Layers,
  Pencil,
  Plus,
  Search,
  Trash2,
  X,
} from 'lucide-react'
import type { OrganizadorListaInitialData } from './types'
import { correspondeBusca, type ModoBusca } from '../../utils/busca'

type SortField = 'numero_os' | 'descricao' | 'criado_por' | 'criado_em_iso' | 'total_documentos'
type SortDirection = 'asc' | 'desc'

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

interface Props {
  initialData: OrganizadorListaInitialData
}

export function OrganizadorListaApp({ initialData }: Props) {
  const [busca, setBusca] = useState('')
  const [modoBusca, setModoBusca] = useState<ModoBusca>('palavras')
  const [sortField, setSortField] = useState<SortField>('criado_em_iso')
  const [sortDir, setSortDir] = useState<SortDirection>('desc')
  const searchRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const ordensFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const filtradas = initialData.ordens.filter((o) => {
      if (!termo) return true
      const texto = [
        o.numero_os,
        o.nome_os,
        o.descricao,
        o.cliente,
        o.usina_pasta,
        ...(o.usinas || []),
        ...(o.maquinas || []),
        ...(o.tipos_servico || []),
        ...(o.componentes || []),
        o.criado_por,
      ]
        .filter(Boolean)
        .join(' ')
      return correspondeBusca(texto, termo, modoBusca)
    })

    const fator = sortDir === 'asc' ? 1 : -1
    return [...filtradas].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]
      if (typeof valA === 'number' && typeof valB === 'number') {
        return (valA - valB) * fator
      }
      return (
        String(valA).localeCompare(String(valB), 'pt-BR', {
          numeric: true,
          sensitivity: 'base',
        }) * fator
      )
    })
  }, [initialData.ordens, busca, modoBusca, sortField, sortDir])

  const kpis = useMemo(() => {
    let conjuntos = 0
    let docs = 0
    let criticos = 0
    ordensFiltradas.forEach((o) => {
      conjuntos += o.total_conjuntos
      docs += o.total_documentos
      criticos += o.docs_criticos
    })
    return {
      totalOs: ordensFiltradas.length,
      conjuntos,
      docs,
      criticos,
    }
  }, [ordensFiltradas])

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir(field === 'criado_em_iso' ? 'desc' : 'asc')
    }
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-slate-800" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-slate-800" />
    )
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-white/5" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-slate-400/30 bg-white/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-slate-200">
                <span className="h-2 w-2 rounded-full bg-sky-400 shadow-[0_0_8px_#38bdf8]" />
                GED &amp; Documentação Técnica • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <FolderKanban className="h-7 w-7 text-sky-400" />
                Gestão de Documentos (OS)
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Controle hierárquico de Conjuntos, Subconjuntos, Itens, Desenhos CAD, PDFs, revisões e prazos.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <a
                href={initialData.urls.nova_os}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-500"
              >
                <Plus className="h-4 w-4" />
                Criar Nova OS
              </a>
              <a
                href={initialData.urls.portal_home}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/15"
              >
                <ArrowLeft className="h-4 w-4" />
                Voltar ao Portal
              </a>
            </div>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto -mt-10 max-w-7xl px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>OS Organizadas</span>
              <FolderKanban className="h-4 w-4 text-slate-700" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.totalOs)}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Conjuntos (VV)</span>
              <Layers className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.conjuntos)}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Documentos Totais</span>
              <FileText className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.docs)}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Prazos Críticos</span>
              <AlertTriangle className="h-4 w-4 text-rose-500" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.criticos)}
            </div>
          </div>
        </section>

        {/* Pesquisa */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative min-w-[260px] flex-1 max-w-xl">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                ref={searchRef}
                type="text"
                value={busca}
                onChange={(e) => setBusca(e.target.value)}
                placeholder={
                  modoBusca === 'palavras'
                    ? 'Buscar por palavras-chave (espaço = E, ; = OU, "..." = frase)... (/)'
                    : 'Buscar pela frase exata (OS, descrição, cliente)... (/)'
                }
                className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-slate-500/20"
              />
              {busca && (
                <button
                  type="button"
                  onClick={() => setBusca('')}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setModoBusca('palavras')}
                className={`rounded-lg px-3 py-1 transition ${
                  modoBusca === 'palavras'
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Palavras-chave
              </button>
              <button
                type="button"
                onClick={() => setModoBusca('frase')}
                className={`rounded-lg px-3 py-1 transition ${
                  modoBusca === 'frase'
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Frase exata
              </button>
            </div>
          </div>
        </section>

        {/* Tabela */}
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          {ordensFiltradas.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <FolderKanban className="mx-auto h-10 w-10 text-slate-300" />
              <h3 className="mt-3 text-base font-semibold text-slate-800">
                Nenhuma Ordem de Serviço encontrada
              </h3>
              <p className="mt-1 text-sm text-slate-500">
                {busca.trim()
                  ? 'Tente outro termo de pesquisa.'
                  : 'Crie a primeira organização de OS clicando em "Criar Nova OS".'}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('numero_os')}
                        className="inline-flex items-center gap-1 hover:text-slate-900"
                      >
                        Número da OS {renderSortIcon('numero_os')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('descricao')}
                        className="inline-flex items-center gap-1 hover:text-slate-900"
                      >
                        Descrição / Cliente {renderSortIcon('descricao')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('criado_por')}
                        className="inline-flex items-center gap-1 hover:text-slate-900"
                      >
                        Criado por {renderSortIcon('criado_por')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => handleSort('criado_em_iso')}
                        className="inline-flex items-center gap-1 hover:text-slate-900"
                      >
                        Data de Criação {renderSortIcon('criado_em_iso')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-center">
                      <button
                        type="button"
                        onClick={() => handleSort('total_documentos')}
                        className="inline-flex items-center gap-1 hover:text-slate-900"
                      >
                        Estrutura {renderSortIcon('total_documentos')}
                      </button>
                    </th>
                    <th className="px-4 py-3.5 text-right">Ações</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {ordensFiltradas.map((o) => (
                    <tr
                      key={o.id}
                      onDoubleClick={() => {
                        window.location.href = o.detalhe_url
                      }}
                      title="Duplo clique para abrir a árvore de documentos"
                      className="cursor-pointer transition hover:bg-slate-50"
                    >
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono font-bold text-slate-900">
                        {o.numero_os || '—'}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="font-semibold text-slate-800">
                          {o.nome_os || o.descricao || '—'}
                        </div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                          {o.cliente && <span>{o.cliente}</span>}
                          {o.usina_pasta && (
                            <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-medium text-emerald-700 ring-1 ring-emerald-200/70">
                              Pasta: {o.usina_pasta}
                            </span>
                          )}
                          {o.usinas && o.usinas.length > 0 && (
                            <span className="rounded bg-sky-50 px-1.5 py-0.5 font-medium text-sky-700 ring-1 ring-sky-200/70">
                              {o.usinas.join(', ')}
                            </span>
                          )}
                          {o.maquinas && o.maquinas.length > 0 && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-700">
                              {o.maquinas.join(', ')}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-600">{o.criado_por || '—'}</td>
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs text-slate-600">
                        {o.criado_em_br}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-center">
                        <div className="inline-flex items-center gap-1.5">
                          <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                            {o.total_conjuntos} conj.
                          </span>
                          <span className="rounded-md bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700">
                            {o.total_documentos} doc(s)
                          </span>
                          {o.docs_criticos > 0 && (
                            <span
                              className="rounded-md bg-rose-50 px-2 py-0.5 text-xs font-bold text-rose-700 ring-1 ring-rose-200"
                              title="Documentos com prazo crítico"
                            >
                              {o.docs_criticos} crítico(s)
                            </span>
                          )}
                        </div>
                      </td>
                      <td
                        className="whitespace-nowrap px-4 py-3.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1.5">
                          <a
                            href={o.detalhe_url}
                            className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-slate-700"
                          >
                            <ExternalLink className="h-3.5 w-3.5" />
                            Abrir
                          </a>
                          <a
                            href={o.editar_url}
                            className="rounded-lg border border-amber-200 bg-amber-50 p-1.5 text-amber-700 transition hover:bg-amber-500 hover:text-white"
                            title="Editar OS"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </a>
                          <a
                            href={o.excluir_url}
                            className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 transition hover:bg-rose-600 hover:text-white"
                            title="Excluir OS"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </a>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
