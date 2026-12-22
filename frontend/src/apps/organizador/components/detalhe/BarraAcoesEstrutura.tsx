import {
  ArrowDown,
  ArrowUp,
  CheckSquare,
  Folder,
  FolderOpen,
  Layers,
  List,
  SlidersHorizontal,
  UserCheck,
} from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type {
  CampoOrdenacaoLista,
  ConjuntoNode,
  DirecaoOrdenacaoLista,
  ModoVisualizacaoEstrutura,
  OrganizadorDetalheInitialData,
} from '../../types'
import { MenuNovoRegistro } from './MenuNovoRegistro'

const OPCOES_ORDENACAO: { value: CampoOrdenacaoLista; label: string }[] = [
  { value: 'codigo', label: 'Código' },
  { value: 'titulo', label: 'Título' },
  { value: 'responsavel', label: 'Responsável' },
  { value: 'data', label: 'Data' },
]

interface Props {
  os: OrganizadorDetalheInitialData['os']
  urls: OrganizadorDetalheInitialData['urls']
  conjuntos: ConjuntoNode[]
  usuarioAtualNome: string
  modo: ModoVisualizacaoEstrutura
  ordenarPor: CampoOrdenacaoLista
  direcao: DirecaoOrdenacaoLista
  idsVisiveis: number[]
  docsSelecionados: Set<number>
  todosVisiveisSelecionados: boolean
  meusItensAtivo: boolean
  onChangeModo: (modo: ModoVisualizacaoEstrutura) => void
  onChangeOrdenarPor: (campo: CampoOrdenacaoLista) => void
  onAlternarDirecao: () => void
  onExpandirTodos: (abrir: boolean) => void
  onFiltrarMeusItens: () => void
  onToggleSelecionarTodosVisiveis: () => void
  onAbrirModalLote: () => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
}

export function BarraAcoesEstrutura({
  os,
  urls,
  conjuntos,
  usuarioAtualNome,
  modo,
  ordenarPor,
  direcao,
  idsVisiveis,
  docsSelecionados,
  todosVisiveisSelecionados,
  meusItensAtivo,
  onChangeModo,
  onChangeOrdenarPor,
  onAlternarDirecao,
  onExpandirTodos,
  onFiltrarMeusItens,
  onToggleSelecionarTodosVisiveis,
  onAbrirModalLote,
  onAbrirArvoreModal,
}: Props) {
  return (
    <div className="space-y-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            {modo === 'hierarquia' ? (
              <Layers className="h-4 w-4 text-blue-600" />
            ) : (
              <List className="h-4 w-4 text-blue-600" />
            )}
            {modo === 'hierarquia' ? 'Estrutura Hierárquica do Projeto' : 'Lista de Documentos do Projeto'}
          </h2>

          <div
            role="group"
            aria-label="Modo de visualização"
            className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5"
          >
            <button
              type="button"
              aria-pressed={modo === 'hierarquia'}
              onClick={() => onChangeModo('hierarquia')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold transition cursor-pointer ${
                modo === 'hierarquia'
                  ? 'bg-white text-blue-700 shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Layers className="h-3.5 w-3.5" />
              Hierarquia
            </button>
            <button
              type="button"
              aria-pressed={modo === 'lista'}
              onClick={() => onChangeModo('lista')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold transition cursor-pointer ${
                modo === 'lista'
                  ? 'bg-white text-blue-700 shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <List className="h-3.5 w-3.5" />
              Lista
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <MenuNovoRegistro os={os} urls={urls} conjuntos={conjuntos} onAbrir={onAbrirArvoreModal} />

          {modo === 'hierarquia' ? (
            <>
              <button
                type="button"
                onClick={() => onExpandirTodos(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
              >
                <FolderOpen className="h-3.5 w-3.5" />
                Expandir Todos
              </button>
              <button
                type="button"
                onClick={() => onExpandirTodos(false)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
              >
                <Folder className="h-3.5 w-3.5" />
                Recolher Todos
              </button>
            </>
          ) : (
            <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1">
              <label
                htmlFor="organizador-lista-ordenar"
                className="text-[11px] font-bold uppercase tracking-wide text-slate-500"
              >
                Ordenar:
              </label>
              <select
                id="organizador-lista-ordenar"
                value={ordenarPor}
                onChange={(e) => onChangeOrdenarPor(e.target.value as CampoOrdenacaoLista)}
                className="rounded-md bg-white px-2 py-0.5 text-xs font-semibold text-slate-800 border border-slate-200 focus:border-blue-500 focus:outline-none"
              >
                {OPCOES_ORDENACAO.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={onAlternarDirecao}
                title={direcao === 'asc' ? 'Ordem crescente (clique para inverter)' : 'Ordem decrescente (clique para inverter)'}
                className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-0.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
              >
                {direcao === 'asc' ? (
                  <>
                    <ArrowUp className="h-3.5 w-3.5 text-blue-600" />
                    <span>A→Z</span>
                  </>
                ) : (
                  <>
                    <ArrowDown className="h-3.5 w-3.5 text-blue-600" />
                    <span>Z→A</span>
                  </>
                )}
              </button>
            </div>
          )}

          {usuarioAtualNome && (
            <button
              type="button"
              onClick={onFiltrarMeusItens}
              className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition cursor-pointer ${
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
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              <CheckSquare className="h-3.5 w-3.5" />
              {todosVisiveisSelecionados ? 'Desmarcar Visíveis' : 'Selecionar Visíveis'}
            </button>
          )}
          <button
            type="button"
            disabled={docsSelecionados.size === 0}
            onClick={onAbrirModalLote}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-bold text-slate-950 shadow-2xs transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400 cursor-pointer"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Atualizar em Lote{docsSelecionados.size > 0 ? ` (${docsSelecionados.size})` : ''}
          </button>
        </div>
      </div>
    </div>
  )
}
