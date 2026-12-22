import type React from 'react'
import { useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Folder,
  FolderOpen,
  Layers,
  Pencil,
  Settings,
  Trash2,
} from 'lucide-react'
import type { LinhaListaDocumento } from '../../hooks/useListaDocumentos'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type {
  CampoOrdenacaoLista,
  DirecaoOrdenacaoLista,
  DocumentoItemNode,
} from '../../types'
import { contarArquivosDocumento, getPrazoStyles } from '../../utils/documentos'

const ITENS_POR_PAGINA = 25

function gerarPaginasVisiveis(paginaAtual: number, totalPaginas: number): (number | 'ellipsis')[] {
  if (totalPaginas <= 7) {
    return Array.from({ length: totalPaginas }, (_, idx) => idx + 1)
  }
  const paginas: (number | 'ellipsis')[] = [1]
  const inicio = Math.max(2, paginaAtual - 1)
  const fim = Math.min(totalPaginas - 1, paginaAtual + 1)
  if (inicio > 2) paginas.push('ellipsis')
  for (let p = inicio; p <= fim; p += 1) paginas.push(p)
  if (fim < totalPaginas - 1) paginas.push('ellipsis')
  paginas.push(totalPaginas)
  return paginas
}

interface Props {
  linhas: LinhaListaDocumento[]
  totalItensSemDocumentos: number
  totalConjuntosSemDocumentos: number
  temAlgumFiltro: boolean
  usuarioAtualNome: string
  ordenarPor: CampoOrdenacaoLista
  direcao: DirecaoOrdenacaoLista
  docsSelecionados: Set<number>
  todosVisiveisSelecionados: boolean
  menuArquivosAbertoDocId: number | null
  onAlternarOrdenacaoColuna: (campo: CampoOrdenacaoLista) => void
  onToggleSelecionarTodosVisiveis: () => void
  onToggleSelecaoDoc: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
  onLimparFiltros: () => void
  onVerHierarquia: () => void
}

function CabecalhoOrdenavel({
  campo,
  label,
  ordenarPor,
  direcao,
  onClick,
  className = '',
}: {
  campo: CampoOrdenacaoLista
  label: string
  ordenarPor: CampoOrdenacaoLista
  direcao: DirecaoOrdenacaoLista
  onClick: (campo: CampoOrdenacaoLista) => void
  className?: string
}) {
  const ativo = ordenarPor === campo
  return (
    <th
      scope="col"
      aria-sort={ativo ? (direcao === 'asc' ? 'ascending' : 'descending') : 'none'}
      className={`px-3 py-2.5 text-left text-[11px] font-bold uppercase tracking-wide whitespace-nowrap ${className}`}
    >
      <button
        type="button"
        onClick={() => onClick(campo)}
        className={`inline-flex items-center gap-1 rounded px-1 py-0.5 transition cursor-pointer ${
          ativo ? 'text-blue-700' : 'text-slate-600 hover:text-slate-900'
        }`}
      >
        <span>{label}</span>
        {ativo ? (
          direcao === 'asc' ? (
            <ArrowUp className="h-3.5 w-3.5 text-blue-600" />
          ) : (
            <ArrowDown className="h-3.5 w-3.5 text-blue-600" />
          )
        ) : (
          <ArrowUpDown className="h-3 w-3 text-slate-400" />
        )}
      </button>
    </th>
  )
}

export function ListaDocumental({
  linhas,
  totalItensSemDocumentos,
  totalConjuntosSemDocumentos,
  temAlgumFiltro,
  usuarioAtualNome,
  ordenarPor,
  direcao,
  docsSelecionados,
  todosVisiveisSelecionados,
  menuArquivosAbertoDocId,
  onAlternarOrdenacaoColuna,
  onToggleSelecionarTodosVisiveis,
  onToggleSelecaoDoc,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
  onLimparFiltros,
  onVerHierarquia,
}: Props) {
  const [paginaAtual, setPaginaAtual] = useState(1)
  const topoListaRef = useRef<HTMLDivElement>(null)

  const totalPaginas = Math.max(1, Math.ceil(linhas.length / ITENS_POR_PAGINA))
  const paginaSegura = Math.min(paginaAtual, totalPaginas)

  useEffect(() => {
    setPaginaAtual(1)
  }, [ordenarPor, direcao, linhas.length])

  const indiceInicio = (paginaSegura - 1) * ITENS_POR_PAGINA
  const indiceFim = Math.min(indiceInicio + ITENS_POR_PAGINA, linhas.length)

  const linhasPagina = useMemo(
    () => linhas.slice(indiceInicio, indiceFim),
    [linhas, indiceInicio, indiceFim],
  )

  const paginasVisiveis = useMemo(
    () => gerarPaginasVisiveis(paginaSegura, totalPaginas),
    [paginaSegura, totalPaginas],
  )

  const irParaPagina = (novaPagina: number) => {
    const alvo = Math.min(Math.max(1, novaPagina), totalPaginas)
    setPaginaAtual(alvo)
    topoListaRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }

  if (linhas.length === 0) {
    const existemEstruturasSemDoc = totalConjuntosSemDocumentos > 0 || totalItensSemDocumentos > 0
    return (
      <div className="rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center shadow-sm">
        <Folder className="mx-auto h-10 w-10 text-slate-300" />
        <p className="mt-3 text-sm font-semibold text-slate-700">
          {existemEstruturasSemDoc
            ? 'Nenhum documento cadastrado ainda para os conjuntos/itens exibidos.'
            : 'Nenhum documento encontrado para os filtros aplicados.'}
        </p>
        {existemEstruturasSemDoc && (
          <p className="mt-1 text-xs text-slate-500">
            Há estruturas criadas sem documentos. Você pode usar o botão <strong>+ Novo → Documento</strong> ou visualizar na hierarquia.
          </p>
        )}
        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          {temAlgumFiltro && (
            <button
              type="button"
              onClick={onLimparFiltros}
              className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
            >
              Limpar filtros
            </button>
          )}
          {existemEstruturasSemDoc && (
            <button
              type="button"
              onClick={onVerHierarquia}
              className="inline-flex items-center gap-1.5 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer"
            >
              <Layers className="h-3.5 w-3.5" />
              Ver na Hierarquia
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div ref={topoListaRef} className="space-y-3">
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="w-full overflow-x-auto">
          <table className="w-full min-w-[1200px] divide-y divide-slate-200 text-left">
            <thead className="bg-slate-50/90">
              <tr>
                <th scope="col" className="w-10 px-3 py-2.5">
                  <input
                    type="checkbox"
                    checked={todosVisiveisSelecionados && linhas.length > 0}
                    onChange={onToggleSelecionarTodosVisiveis}
                    aria-label="Selecionar todos os documentos visíveis"
                    className="h-4 w-4 cursor-pointer rounded border-slate-300 text-amber-600 focus:ring-amber-500"
                  />
                </th>
                <CabecalhoOrdenavel
                  campo="codigo"
                  label="Código"
                  ordenarPor={ordenarPor}
                  direcao={direcao}
                  onClick={onAlternarOrdenacaoColuna}
                />
                <CabecalhoOrdenavel
                  campo="titulo"
                  label="Título"
                  ordenarPor={ordenarPor}
                  direcao={direcao}
                  onClick={onAlternarOrdenacaoColuna}
                  className="min-w-[440px]"
                />
                <th
                  scope="col"
                  className="px-3 py-2.5 text-left text-[11px] font-bold uppercase tracking-wide whitespace-nowrap text-slate-600"
                >
                  Status
                </th>
                <CabecalhoOrdenavel
                  campo="responsavel"
                  label="Responsável"
                  ordenarPor={ordenarPor}
                  direcao={direcao}
                  onClick={onAlternarOrdenacaoColuna}
                />
                <CabecalhoOrdenavel
                  campo="data"
                  label="Data"
                  ordenarPor={ordenarPor}
                  direcao={direcao}
                  onClick={onAlternarOrdenacaoColuna}
                />
                <th
                  scope="col"
                  className="px-3 py-2.5 text-right text-[11px] font-bold uppercase tracking-wide whitespace-nowrap text-slate-600"
                >
                  Ações
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {linhasPagina.map(({ doc, item, isModelo2, caminhoHierarquico }) => {
                const marcado = docsSelecionados.has(doc.id)
                const prazoSt = getPrazoStyles(doc.alerta_prazo)
                const totalArquivos = contarArquivosDocumento(doc)
                const menuAberto = menuArquivosAbertoDocId === doc.id

                return (
                  <tr
                    key={doc.id}
                    className={`border-l-4 transition ${prazoSt.border} ${
                      marcado ? 'bg-amber-50/50' : 'hover:bg-slate-50/80'
                    }`}
                  >
                    <td className="px-3 py-3 align-middle">
                      <input
                        type="checkbox"
                        checked={marcado}
                        onChange={() => onToggleSelecaoDoc(doc.id)}
                        aria-label={`Selecionar ${doc.codigo_completo}`}
                        className="h-4 w-4 cursor-pointer rounded border-slate-300 text-amber-600 focus:ring-amber-500"
                      />
                    </td>

                    <td className="px-3 py-3 align-middle whitespace-nowrap">
                      <div className="flex items-center gap-1.5">
                        <span className="font-mono text-xs font-bold text-slate-900">
                          {doc.codigo_completo}
                        </span>
                        <span className="rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[11px] font-bold text-blue-700">
                          {doc.revisao}
                        </span>
                      </div>
                      <div className="mt-0.5 flex items-center gap-1.5 text-[11px] text-slate-500">
                        <span className="font-semibold text-slate-600">{doc.tipo_documento}</span>
                        {doc.disciplina && (
                          <>
                            <span>•</span>
                            <span>{doc.disciplina}</span>
                          </>
                        )}
                      </div>
                    </td>

                    <td className="min-w-[440px] px-3 py-3 align-middle" title={caminhoHierarquico}>
                      <div className="text-xs font-semibold text-slate-800">
                        {doc.nome_completo_formatado}
                      </div>
                    </td>

                    <td className="px-3 py-3 align-middle whitespace-nowrap">
                      <span className="inline-flex rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                        {doc.status}
                      </span>
                    </td>

                    <td className="px-3 py-3 align-middle whitespace-nowrap text-xs">
                      {doc.responsavel ? (
                        <span className="font-medium text-slate-700">{doc.responsavel}</span>
                      ) : (
                        <span className="text-slate-400">Não definido</span>
                      )}
                    </td>

                    <td className="px-3 py-3 align-middle whitespace-nowrap">
                      {doc.data_emissao_final_br ? (
                        <div>
                          <span className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-bold ${prazoSt.badge}`}>
                            {doc.data_emissao_final_br}
                          </span>
                          {doc.data_emissao_inicial_br && (
                            <div className="mt-0.5 text-[10px] text-slate-400">
                              Início: {doc.data_emissao_inicial_br}
                            </div>
                          )}
                        </div>
                      ) : doc.data_emissao_inicial_br ? (
                        <span className="text-xs text-slate-600">{doc.data_emissao_inicial_br}</span>
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>

                    <td className="px-3 py-3 align-middle whitespace-nowrap">
                      <div className="flex items-center justify-end gap-1.5">
                        {totalArquivos === 0 ? (
                          <span className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-400">
                            <Folder className="h-3 w-3" /> 0
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={(e) => onAlternarMenuArquivos(e, doc)}
                            className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-semibold transition cursor-pointer ${
                              menuAberto
                                ? 'border-cyan-500 bg-cyan-600 text-white shadow-xs'
                                : 'border-cyan-200 bg-cyan-50 text-cyan-800 hover:bg-cyan-100'
                            }`}
                            title="Ver arquivos anexados"
                          >
                            <FolderOpen className="h-3 w-3" />
                            <span>{totalArquivos}</span>
                            <ChevronDown className="h-3 w-3" />
                          </button>
                        )}

                        <button
                          type="button"
                          onClick={() => onAbrirStatusModal(doc.gerenciar_url)}
                          className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-blue-500 cursor-pointer"
                          title="Status e Arquivos"
                        >
                          <Settings className="h-3 w-3" />
                          <span>Status</span>
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            onAbrirArvoreModal({
                              kind: 'documento',
                              mode: 'edit',
                              url: doc.editar_url,
                              title: `Informações do Documento: ${doc.codigo_completo}`,
                              itemId: item.id,
                              ehModelo2: isModelo2,
                              codigoAtual: doc.codigo_completo,
                              initial: {
                                tipo_documento: doc.tipo_documento,
                                disciplina: doc.disciplina || 'MEC',
                                responsavel: doc.responsavel || '',
                                data_emissao_inicial: doc.data_emissao_inicial_iso || '',
                                data_emissao_final: doc.data_emissao_final_iso || '',
                                esconder_titulo_2: Boolean(doc.esconder_titulo_2),
                                esconder_titulo_3: Boolean(doc.esconder_titulo_3),
                                titulo_2_custom: doc.titulo_2_custom || '',
                                titulo_3_custom: doc.titulo_3_custom || '',
                                criado_por: doc.criado_por || usuarioAtualNome,
                              },
                            })
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
                          title="Editar informações e vínculo do documento"
                        >
                          <Pencil className="h-3 w-3" />
                          <span>Info</span>
                        </button>

                        <a
                          href={doc.excluir_url}
                          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
                          title="Excluir documento"
                        >
                          <Trash2 className="h-3 w-3" />
                        </a>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/70 px-4 py-2.5 text-xs text-slate-500">
          <div className="flex flex-wrap items-center gap-2">
            <span>
              Exibindo{' '}
              <strong className="text-slate-700">
                {indiceInicio + 1}–{indiceFim}
              </strong>{' '}
              de <strong className="text-slate-700">{linhas.length}</strong> documento(s)
            </span>
            {(totalItensSemDocumentos > 0 || totalConjuntosSemDocumentos > 0) && (
              <>
                <span className="text-slate-300">•</span>
                <span>
                  {totalItensSemDocumentos > 0
                    ? `${totalItensSemDocumentos} item(ns) sem documentos`
                    : `${totalConjuntosSemDocumentos} estrutura(s) sem documentos`}
                </span>
                <button
                  type="button"
                  onClick={onVerHierarquia}
                  className="font-semibold text-blue-700 hover:underline cursor-pointer"
                >
                  Ver na Hierarquia
                </button>
              </>
            )}
          </div>

          {totalPaginas > 1 && (
            <nav aria-label="Paginação da lista de documentos" className="flex items-center gap-1">
              <button
                type="button"
                disabled={paginaSegura <= 1}
                onClick={() => irParaPagina(paginaSegura - 1)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Anterior
              </button>

              {paginasVisiveis.map((itemPag, idx) =>
                itemPag === 'ellipsis' ? (
                  <span key={`ellipsis-${idx}`} className="px-1.5 text-slate-400">
                    …
                  </span>
                ) : (
                  <button
                    key={itemPag}
                    type="button"
                    aria-current={itemPag === paginaSegura ? 'page' : undefined}
                    onClick={() => irParaPagina(itemPag)}
                    className={`min-w-[2rem] rounded-lg px-2 py-1 text-xs font-semibold transition cursor-pointer ${
                      itemPag === paginaSegura
                        ? 'bg-blue-600 text-white shadow-2xs'
                        : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    {itemPag}
                  </button>
                ),
              )}

              <button
                type="button"
                disabled={paginaSegura >= totalPaginas}
                onClick={() => irParaPagina(paginaSegura + 1)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
              >
                Próxima
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </nav>
          )}
        </div>
      </div>
    </div>
  )
}
