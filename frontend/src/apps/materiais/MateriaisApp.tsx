import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Building2,
  CheckCircle2,
  Layers,
  Loader2,
  Package,
  Plus,
  Settings,
  X,
} from 'lucide-react'
import { ConfiguracoesMateriaisModal } from './ConfiguracoesMateriaisModal'
import { CadastroRapidoBitolaModal } from './components/cadastro-rapido/CadastroRapidoBitolaModal'
import { CadastroRapidoLigaModal } from './components/cadastro-rapido/CadastroRapidoLigaModal'
import { CadastroRapidoNormaModal } from './components/cadastro-rapido/CadastroRapidoNormaModal'
import { CadastroRapidoOpcaoModal } from './components/cadastro-rapido/CadastroRapidoOpcaoModal'
import { AcoesLote } from './components/catalogo/AcoesLote'
import { CatalogoSidebar } from './components/catalogo/CatalogoSidebar'
import { FiltrosCatalogo } from './components/catalogo/FiltrosCatalogo'
import { TabelaMateriais } from './components/catalogo/TabelaMateriais'
import {
  useMateriaisCatalogo,
  type ToastMessage,
} from './hooks/catalogo/useMateriaisCatalogo'
import {
  usePainelMaterial,
  type AbrirBitolaContext,
  type AbrirOpcaoContext,
} from './hooks/drawer/usePainelMaterial'
import type { MateriaisInitialData } from './types'

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

interface Props {
  initialData: MateriaisInitialData
}

export function MateriaisApp({ initialData }: Props) {
  const [modalConfigAberto, setModalConfigAberto] = useState(false)
  const [modalLigaAberto, setModalLigaAberto] = useState(false)
  const [modalBitolaCtx, setModalBitolaCtx] = useState<AbrirBitolaContext | null>(null)
  const [modalOpcaoCtx, setModalOpcaoCtx] = useState<AbrirOpcaoContext | null>(null)
  const [modalNormaAberto, setModalNormaAberto] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(() => {
    const first = initialData.mensagens[0]
    if (!first) return null
    return {
      type: first.tags.includes('error')
        ? 'error'
        : first.tags.includes('warning')
        ? 'warning'
        : 'success',
      text: first.text,
    }
  })

  const searchInputRef = useRef<HTMLInputElement>(null)
  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const notificar = useCallback((msg: ToastMessage) => {
    setToast(msg)
  }, [])

  const catalogo = useMateriaisCatalogo({
    initialData,
    csrfToken,
    onNotificar: notificar,
  })

  const abrirModalLiga = useCallback(() => setModalLigaAberto(true), [])
  const abrirModalBitola = useCallback((ctx: AbrirBitolaContext) => setModalBitolaCtx(ctx), [])
  const abrirModalOpcao = useCallback((ctx: AbrirOpcaoContext) => setModalOpcaoCtx(ctx), [])
  const abrirModalNorma = useCallback(() => setModalNormaAberto(true), [])

  const painel = usePainelMaterial({
    novoPainelUrl: initialData.urls.novo_painel,
    csrfToken,
    onMaterialSalvo: catalogo.recarregarListaApi,
    onNotificar: notificar,
    onAbrirModalLiga: abrirModalLiga,
    onAbrirModalBitola: abrirModalBitola,
    onAbrirModalOpcao: abrirModalOpcao,
    onAbrirModalNorma: abrirModalNorma,
  })

  // Atalho "/" e "Esc"
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (catalogo.confirmandoExclusaoLote && !catalogo.processandoLote) {
          catalogo.setConfirmandoExclusaoLote(false)
        } else if (painel.drawerAberto) {
          painel.fecharDrawer()
        }
      }
      if (
        e.key === '/' &&
        !painel.drawerAberto &&
        !catalogo.confirmandoExclusaoLote &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'SELECT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [
    painel.drawerAberto,
    painel.fecharDrawer,
    catalogo.confirmandoExclusaoLote,
    catalogo.processandoLote,
    catalogo.setConfirmandoExclusaoLote,
  ])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4500)
    return () => window.clearTimeout(t)
  }, [toast])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-rose-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-rose-400/10" />
        <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-rose-400/30 bg-rose-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-rose-200">
                <span className="h-2 w-2 rounded-full bg-rose-400 shadow-[0_0_8px_#fb7185]" />
                Matérias-Primas &amp; Insumos • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Layers className="h-7 w-7 text-rose-400" />
                Catálogo de Materiais
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Gerencie condutores, isolações, fitas, resinas, vernizes, soldas, sensores, fornecedores e cotações.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => setModalConfigAberto(true)}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2.5 text-sm font-semibold text-white transition hover:bg-white/20"
                title="Configurações de Materiais (Bitolas, Ligas, Normas e Opções)"
              >
                <Settings className="h-4 w-4" />
                <span className="hidden sm:inline">Configurações</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  const url = catalogo.tipoFiltro
                    ? `${initialData.urls.novo_painel}?tipo=${encodeURIComponent(catalogo.tipoFiltro)}`
                    : initialData.urls.novo_painel
                  painel.abrirPainelMaterial(url)
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-500"
              >
                <Plus className="h-4 w-4" />
                Novo Material
              </button>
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

      {/* Conteúdo Principal */}
      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs Dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Materiais Exibidos</span>
              <Package className="h-4 w-4 text-rose-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(catalogo.kpis.total)}
              </span>
              {catalogo.temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(catalogo.materiais.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Materiais Ativos</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(catalogo.kpis.ativos)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Tipos</span>
              <Layers className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {catalogo.kpis.familiasUnicas}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Fornecedores</span>
              <Building2 className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {catalogo.kpis.fornecedoresUnicos}
            </div>
          </div>
        </section>

        {/* Layout Sidebar + Tabela */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <CatalogoSidebar
            familiasComContagem={catalogo.familiasComContagem}
            totalBaseSidebar={catalogo.totalBaseSidebar}
            tipoFiltro={catalogo.tipoFiltro}
            onSelecionarTipo={catalogo.setTipoFiltro}
          />

          <div className="space-y-4 lg:col-span-9 xl:col-span-10">
            <FiltrosCatalogo
              searchInputRef={searchInputRef}
              busca={catalogo.busca}
              onBuscaChange={catalogo.setBusca}
              tipoFiltro={catalogo.tipoFiltro}
              onLimparTipo={() => catalogo.setTipoFiltro('')}
              labelFamiliaAtiva={catalogo.labelFamiliaAtiva}
              grupoMaterialFiltro={catalogo.grupoMaterialFiltro}
              onGrupoMaterialChange={catalogo.setGrupoMaterialFiltro}
              labelGrupoMaterialAtivo={catalogo.labelGrupoMaterialAtivo}
              gruposMateriaisComContagem={catalogo.gruposMateriaisComContagem}
              fornecedorFiltro={catalogo.fornecedorFiltro}
              onFornecedorChange={catalogo.setFornecedorFiltro}
              nomeFornecedorAtivo={catalogo.nomeFornecedorAtivo}
              fornecedoresComContagem={catalogo.fornecedoresComContagem}
              statusFiltro={catalogo.statusFiltro}
              onStatusChange={catalogo.setStatusFiltro}
              temFiltroAtivo={catalogo.temFiltroAtivo}
              onLimparFiltros={catalogo.limparFiltros}
            />

            <AcoesLote
              quantidadeSelecionada={catalogo.selecionados.size}
              processandoLote={catalogo.processandoLote}
              confirmandoExclusaoLote={catalogo.confirmandoExclusaoLote}
              onAbrirConfirmacaoExclusao={() => catalogo.setConfirmandoExclusaoLote(true)}
              onFecharConfirmacaoExclusao={() => catalogo.setConfirmandoExclusaoLote(false)}
              onExecutarAcao={catalogo.executarAcaoLote}
              onDesmarcarTodos={() => catalogo.setSelecionados(new Set())}
            />

            <TabelaMateriais
              materiaisFiltradosTotal={catalogo.materiaisFiltrados.length}
              materiaisPaginados={catalogo.materiaisPaginados}
              temFiltroAtivo={catalogo.temFiltroAtivo}
              onLimparFiltros={catalogo.limparFiltros}
              selecionados={catalogo.selecionados}
              todosVisiveisSelecionados={catalogo.todosVisiveisSelecionados}
              onToggleSelecionarTodos={catalogo.toggleSelecionarTodos}
              onToggleSelecionado={catalogo.toggleSelecionado}
              sortField={catalogo.sortField}
              sortDir={catalogo.sortDir}
              onSort={catalogo.handleSort}
              onAbrirPainel={painel.abrirPainelMaterial}
              indiceInicio={catalogo.indiceInicio}
              indiceFim={catalogo.indiceFim}
              paginaSegura={catalogo.paginaSegura}
              totalPaginas={catalogo.totalPaginas}
              paginasVisiveis={catalogo.paginasVisiveis}
              onPaginaChange={catalogo.setPaginaAtual}
            />
          </div>
        </div>
      </main>

      {/* Painel Lateral (Drawer) */}
      {painel.drawerAberto && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-slate-900/55 backdrop-blur-[1px]"
          onClick={painel.fecharDrawer}
        >
          <aside
            className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {painel.drawerCarregando ? (
              <div className="flex flex-1 flex-col items-center justify-center p-12 text-slate-500">
                <Loader2 className="h-8 w-8 animate-spin text-rose-600" />
                <span className="mt-3 text-sm font-medium">Carregando dados do material...</span>
              </div>
            ) : painel.drawerErro ? (
              <div className="p-6">
                <div className="flex items-start justify-between gap-3">
                  <div className="rounded-xl bg-rose-50 p-4 text-sm font-semibold text-rose-700 ring-1 ring-rose-200">
                    {painel.drawerErro}
                  </div>
                  <button
                    type="button"
                    onClick={painel.fecharDrawer}
                    className="rounded-xl p-2 text-slate-400 hover:bg-slate-100"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
              </div>
            ) : (
              <div
                ref={painel.drawerContentRef}
                className="mat-drawer-legacy"
                dangerouslySetInnerHTML={{ __html: painel.drawerHtml }}
              />
            )}
          </aside>
        </div>
      )}

      {/* Modais de Cadastro Rápido disparados a partir do Drawer */}
      <CadastroRapidoLigaModal
        aberto={modalLigaAberto}
        onFechar={() => setModalLigaAberto(false)}
        drawerContentRef={painel.drawerContentRef}
        csrfToken={csrfToken}
        onNotificar={notificar}
      />

      <CadastroRapidoBitolaModal
        contexto={modalBitolaCtx}
        onFechar={() => setModalBitolaCtx(null)}
        drawerContentRef={painel.drawerContentRef}
        csrfToken={csrfToken}
        onNotificar={notificar}
      />

      <CadastroRapidoOpcaoModal
        contexto={modalOpcaoCtx}
        onFechar={() => setModalOpcaoCtx(null)}
        drawerContentRef={painel.drawerContentRef}
        csrfToken={csrfToken}
        onNotificar={notificar}
      />

      <CadastroRapidoNormaModal
        aberto={modalNormaAberto}
        onFechar={() => setModalNormaAberto(false)}
        drawerContentRef={painel.drawerContentRef}
        csrfToken={csrfToken}
        onNotificar={notificar}
      />

      {/* Modal de Configurações de Materiais */}
      <ConfiguracoesMateriaisModal
        aberto={modalConfigAberto}
        onFechar={() => setModalConfigAberto(false)}
        apiUrl={initialData.urls.api_configuracoes || '/materiais/api/configuracoes/'}
        csrfToken={csrfToken}
        onNotificar={notificar}
      />

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-[70]">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success'
                ? 'bg-emerald-600'
                : toast.type === 'warning'
                ? 'bg-amber-600'
                : 'bg-rose-600'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <AlertTriangle className="h-4 w-4" />
            )}
            <span>{toast.text}</span>
          </div>
        </div>
      )}
    </div>
  )
}
