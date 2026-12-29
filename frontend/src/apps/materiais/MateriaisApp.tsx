import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Layers,
  Loader2,
  Package,
  Plus,
  Settings,
  X,
} from 'lucide-react'
import { CabecalhoListagem } from '../../components/CabecalhoListagem'
import { ConfiguracoesMateriaisModal } from './ConfiguracoesMateriaisModal'
import { CadastroRapidoBitolaModal } from './components/cadastro-rapido/CadastroRapidoBitolaModal'
import { CadastroRapidoLigaModal } from './components/cadastro-rapido/CadastroRapidoLigaModal'
import { CadastroRapidoNormaModal } from './components/cadastro-rapido/CadastroRapidoNormaModal'
import { CadastroRapidoOpcaoModal } from './components/cadastro-rapido/CadastroRapidoOpcaoModal'
import { AcoesLote } from './components/catalogo/AcoesLote'
import { AgrupamentoModeloCatalogo } from './components/catalogo/AgrupamentoModeloCatalogo'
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
      <CabecalhoListagem
        titulo="Catálogo de Materiais"
        descricao="Gerencie condutores, isolações, fitas, resinas, vernizes, soldas, sensores, fornecedores e cotações."
        icone={<Layers className="h-7 w-7" />}
        voltarHref={initialData.urls.portal_home}
        variante="rose"
        largura="larga"
        acoes={
          <>
            <button
              type="button"
              onClick={() => setModalConfigAberto(true)}
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2.5 text-sm font-semibold text-white transition hover:bg-white/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/90 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900"
              title="Configurações de Materiais (Bitolas, Ligas, Normas e Opções)"
            >
              <Settings className="h-4 w-4" aria-hidden="true" />
              <span>Configurações</span>
            </button>
            <button
              type="button"
              onClick={() => {
                const url = catalogo.tipoFiltro
                  ? `${initialData.urls.novo_painel}?tipo=${encodeURIComponent(catalogo.tipoFiltro)}`
                  : initialData.urls.novo_painel
                painel.abrirPainelMaterial(url)
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/90 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Novo Material
            </button>
          </>
        }
      />

      {/* Conteúdo Principal */}
      <main className="mx-auto mt-4 max-w-[1440px] px-4 pb-12 sm:mt-6 sm:px-6 lg:px-8">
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
              agruparPorModelo={catalogo.agruparPorModelo}
              onAgruparPorModeloChange={catalogo.setAgruparPorModelo}
              temFiltroAtivo={catalogo.temFiltroAtivo}
              onLimparFiltros={catalogo.limparFiltros}
            />

            {!catalogo.agruparPorModelo && (
              <AcoesLote
                quantidadeSelecionada={catalogo.selecionados.size}
                processandoLote={catalogo.processandoLote}
                confirmandoExclusaoLote={catalogo.confirmandoExclusaoLote}
                onAbrirConfirmacaoExclusao={() => catalogo.setConfirmandoExclusaoLote(true)}
                onFecharConfirmacaoExclusao={() => catalogo.setConfirmandoExclusaoLote(false)}
                onExecutarAcao={catalogo.executarAcaoLote}
                onDesmarcarTodos={() => catalogo.setSelecionados(new Set())}
              />
            )}

            {catalogo.agruparPorModelo ? (
              <AgrupamentoModeloCatalogo
                grupos={catalogo.gruposPorModelo}
                temFiltroAtivo={catalogo.temFiltroAtivo}
                onLimparFiltros={catalogo.limparFiltros}
                onAbrirPainel={painel.abrirPainelMaterial}
              />
            ) : (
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
            )}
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
