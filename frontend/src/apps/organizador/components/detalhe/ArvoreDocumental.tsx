import type React from 'react'
import {
  CheckSquare,
  Folder,
  FolderOpen,
  Layers,
  Plus,
  SlidersHorizontal,
  UserCheck,
} from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { AlvoProcessosModal } from '../../processos/ProcessosItemModal'
import type { ConjuntoNode, DocumentoItemNode, OrganizadorDetalheInitialData } from '../../types'
import { ConjuntoCard } from './ConjuntoCard'

interface Props {
  os: OrganizadorDetalheInitialData['os']
  urls: OrganizadorDetalheInitialData['urls']
  usuarioAtualNome: string
  arvoreFiltrada: ConjuntoNode[]
  temAlgumFiltro: boolean
  idsVisiveis: number[]
  docsSelecionados: Set<number>
  todosVisiveisSelecionados: boolean
  meusItensAtivo: boolean
  menuArquivosAbertoDocId: number | null
  noEstaAberto: (chave: string) => boolean
  onToggleNo: (chave: string) => void
  onExpandirTodos: (abrir: boolean) => void
  onFiltrarMeusItens: () => void
  onToggleSelecionarTodosVisiveis: () => void
  onAbrirModalLote: () => void
  onLimparFiltros: () => void
  onToggleSelecaoDoc: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
  onAbrirProcessosModal: (alvo: AlvoProcessosModal) => void
}

export function ArvoreDocumental({
  os,
  urls,
  usuarioAtualNome,
  arvoreFiltrada,
  temAlgumFiltro,
  idsVisiveis,
  docsSelecionados,
  todosVisiveisSelecionados,
  meusItensAtivo,
  menuArquivosAbertoDocId,
  noEstaAberto,
  onToggleNo,
  onExpandirTodos,
  onFiltrarMeusItens,
  onToggleSelecionarTodosVisiveis,
  onAbrirModalLote,
  onLimparFiltros,
  onToggleSelecaoDoc,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
  onAbrirProcessosModal,
}: Props) {
  return (
    <section className="space-y-4 lg:col-span-9">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <Layers className="h-4 w-4 text-blue-600" />
          Estrutura Hierárquica do Projeto
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'conjunto',
                mode: 'create',
                url: urls.novo_conjunto,
                title:
                  os.modelo_codigo === 'modelo_2'
                    ? `Novo Componente (OS: ${os.numero_os})`
                    : `Novo Conjunto (OS: ${os.numero_os})`,
                osId: os.id,
                ehModelo2: os.modelo_codigo === 'modelo_2',
                numeroDoc: os.numero_doc || 'YYYY',
                nomeOs: os.nome_os || os.descricao || 'OS',
                modeloDisplay: os.modelo_codigo_display || '',
              })
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-500 cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            {os.modelo_codigo === 'modelo_2' ? 'Componente (VVV)' : 'Conjunto (VV)'}
          </button>
          <button
            type="button"
            onClick={() => onExpandirTodos(true)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            <FolderOpen className="h-3.5 w-3.5" />
            Expandir Todos
          </button>
          <button
            type="button"
            onClick={() => onExpandirTodos(false)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            <Folder className="h-3.5 w-3.5" />
            Recolher Todos
          </button>
          {usuarioAtualNome && (
            <button
              type="button"
              onClick={onFiltrarMeusItens}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                meusItensAtivo
                  ? 'bg-blue-600 text-white'
                  : 'border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100'
              }`}
            >
              <UserCheck className="h-3.5 w-3.5" />
              Meus Itens
            </button>
          )}
          {idsVisiveis.length > 0 && (
            <button
              type="button"
              onClick={onToggleSelecionarTodosVisiveis}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <CheckSquare className="h-3.5 w-3.5" />
              {todosVisiveisSelecionados ? 'Desmarcar Visíveis' : 'Selecionar Visíveis'}
            </button>
          )}
          <button
            type="button"
            disabled={docsSelecionados.size === 0}
            onClick={onAbrirModalLote}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-bold text-slate-950 shadow-2xs transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Atualizar em Lote{docsSelecionados.size > 0 ? ` (${docsSelecionados.size})` : ''}
          </button>
        </div>
      </div>

      {arvoreFiltrada.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center shadow-sm">
          <Folder className="mx-auto h-10 w-10 text-slate-300" />
          <p className="mt-3 text-sm font-semibold text-slate-700">
            Nenhum registro encontrado para os filtros aplicados.
          </p>
          {temAlgumFiltro && (
            <button
              type="button"
              onClick={onLimparFiltros}
              className="mt-3 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Limpar filtros
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {arvoreFiltrada.map((conj) => (
            <ConjuntoCard
              key={conj.id}
              conj={conj}
              os={os}
              usuarioAtualNome={usuarioAtualNome}
              noEstaAberto={noEstaAberto}
              docsSelecionados={docsSelecionados}
              menuArquivosAbertoDocId={menuArquivosAbertoDocId}
              onToggleNo={onToggleNo}
              onToggleSelecaoDoc={onToggleSelecaoDoc}
              onAlternarMenuArquivos={onAlternarMenuArquivos}
              onAbrirStatusModal={onAbrirStatusModal}
              onAbrirArvoreModal={onAbrirArvoreModal}
              onAbrirProcessosModal={onAbrirProcessosModal}
            />
          ))}
        </div>
      )}
    </section>
  )
}
