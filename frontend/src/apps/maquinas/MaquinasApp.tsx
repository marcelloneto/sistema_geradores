import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Building2,
  CheckCircle2,
  Cpu,
  FolderOpen,
  Plus,
  Zap,
} from 'lucide-react'
import {
  NovaInstalacaoModal,
  NovoClienteModal,
} from '../../components/QuickAddCadastrosModals'
import { ExcluirMaquinaModal } from './catalogo/ExcluirMaquinaModal'
import { FiltrosMaquinas } from './catalogo/FiltrosMaquinas'
import {
  FORM_VAZIO,
  NovaMaquinaModal,
  type NovaMaquinaFormState,
} from './catalogo/NovaMaquinaModal'
import { ResultadosMaquinas } from './catalogo/ResultadosMaquinas'
import {
  useMaquinasCatalogo,
  type ToastMessage,
} from './catalogo/useMaquinasCatalogo'
import type { ClienteOption, MaquinaItem, MaquinasInitialData, UsinaOption } from './types'

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

interface Props {
  initialData: MaquinasInitialData
}

export function MaquinasApp({ initialData }: Props) {
  const catalogo = useMaquinasCatalogo(initialData.maquinas)
  const [clientes, setClientes] = useState<ClienteOption[]>(initialData.clientes)
  const [usinas, setUsinas] = useState<UsinaOption[]>(initialData.usinas)

  // Modal Nova Máquina
  const [modalNovoAberto, setModalNovoAberto] = useState(false)
  const [formNovo, setFormNovo] = useState<NovaMaquinaFormState>(FORM_VAZIO)
  const [errosNovo, setErrosNovo] = useState<Record<string, string[]>>({})
  const [salvandoNovo, setSalvandoNovo] = useState(false)

  // Modais de adição rápida (Cliente e Instalação)
  const [modalClienteAberto, setModalClienteAberto] = useState(false)
  const [modalInstalacaoAberto, setModalInstalacaoAberto] = useState(false)

  // Modal Excluir Máquina
  const [maquinaParaExcluir, setMaquinaParaExcluir] = useState<MaquinaItem | null>(null)
  const [excluindo, setExcluindo] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(null)
  const searchInputRef = useRef<HTMLInputElement>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const fecharNovaMaquina = useCallback(() => {
    if (salvandoNovo) return
    const alterado = JSON.stringify(formNovo) !== JSON.stringify(FORM_VAZIO)
    if (alterado && !window.confirm('Descartar os dados preenchidos para a nova máquina?')) return
    setModalNovoAberto(false)
  }, [formNovo, salvandoNovo])

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (modalClienteAberto || modalInstalacaoAberto) return
        if (modalNovoAberto) fecharNovaMaquina()
        if (maquinaParaExcluir && !excluindo) setMaquinaParaExcluir(null)
      }
      if (
        e.key === '/' &&
        !modalNovoAberto &&
        !modalClienteAberto &&
        !modalInstalacaoAberto &&
        !maquinaParaExcluir &&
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
    modalNovoAberto,
    modalClienteAberto,
    modalInstalacaoAberto,
    fecharNovaMaquina,
    maquinaParaExcluir,
    excluindo,
  ])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(t)
  }, [toast])

  async function salvarNovaMaquina(e: React.FormEvent) {
    e.preventDefault()
    setSalvandoNovo(true)
    setErrosNovo({})

    try {
      const resp = await fetch(initialData.urls.api_criar, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(formNovo),
      })

      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) {
          setErrosNovo(data.errors)
        } else {
          setToast({ type: 'error', text: 'Não foi possível cadastrar a máquina.' })
        }
        return
      }

      if (data.redirect_url) {
        window.location.href = data.redirect_url
        return
      }

      catalogo.adicionarMaquinaLocal(data.maquina)
      setModalNovoAberto(false)
      setFormNovo(FORM_VAZIO)
      setToast({ type: 'success', text: data.mensagem })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao cadastrar a máquina.' })
    } finally {
      setSalvandoNovo(false)
    }
  }

  async function confirmarExclusao() {
    if (!maquinaParaExcluir) return
    setExcluindo(true)

    try {
      const resp = await fetch(maquinaParaExcluir.delete_url, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken },
        credentials: 'same-origin',
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)

      const serie = maquinaParaExcluir.numero_serie
      const idRemovido = maquinaParaExcluir.id
      catalogo.removerMaquinaLocal(idRemovido)
      setMaquinaParaExcluir(null)
      setToast({ type: 'success', text: `Máquina ${serie} excluída com sucesso.` })
    } catch {
      setToast({
        type: 'error',
        text: 'Não foi possível excluir a máquina (verifique se há OS vinculadas).',
      })
    } finally {
      setExcluindo(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-emerald-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-emerald-400/10" />
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
                Catálogo de Ativos • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Cpu className="h-7 w-7 text-emerald-400" />
                Cadastro de Máquinas
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Acesse o prontuário técnico completo de geradores, estatores, geometria, periféricos e usinas vinculadas.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => {
                  setFormNovo(FORM_VAZIO)
                  setErrosNovo({})
                  setModalNovoAberto(true)
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-500"
              >
                <Plus className="h-4 w-4" />
                Nova Máquina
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
      <main className="relative z-10 mx-auto -mt-10 max-w-7xl px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs Dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Máquinas Exibidas</span>
              <Cpu className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(catalogo.kpis.total)}
              </span>
              {catalogo.temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(catalogo.maquinas.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Clientes</span>
              <Building2 className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {catalogo.kpis.clientesUnicos}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Potência Somada</span>
              <Zap className="h-4 w-4 text-amber-500" />
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="text-2xl font-extrabold text-slate-900">
                {catalogo.kpis.potencia.valor}
              </span>
              <span className="text-xs font-bold text-slate-500">
                {catalogo.kpis.potencia.unidade}
              </span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>OS Vinculadas</span>
              <FolderOpen className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {catalogo.kpis.totalOs}
            </div>
          </div>
        </section>

        <FiltrosMaquinas
          searchInputRef={searchInputRef}
          busca={catalogo.busca}
          onBuscaChange={catalogo.setBusca}
          clienteFiltro={catalogo.clienteFiltro}
          onClienteChange={catalogo.setClienteFiltro}
          clientesComContagem={catalogo.clientesComContagem}
          tipoPlantaFiltro={catalogo.tipoPlantaFiltro}
          onTipoPlantaChange={catalogo.setTipoPlantaFiltro}
          tiposPlanta={initialData.tipos_planta}
          tipoFiltro={catalogo.tipoFiltro}
          onTipoChange={catalogo.setTipoFiltro}
          tiposMaquina={initialData.tipos_maquina}
          viewMode={catalogo.viewMode}
          onViewModeChange={catalogo.setViewMode}
          temFiltroAtivo={catalogo.temFiltroAtivo}
          onLimparFiltros={catalogo.limparFiltros}
        />

        <ResultadosMaquinas
          maquinasFiltradas={catalogo.maquinasFiltradas}
          viewMode={catalogo.viewMode}
          temFiltroAtivo={catalogo.temFiltroAtivo}
          onLimparFiltros={catalogo.limparFiltros}
          sortField={catalogo.sortField}
          sortDir={catalogo.sortDir}
          onSort={catalogo.handleSort}
          onSolicitarExclusao={setMaquinaParaExcluir}
        />
      </main>

      <NovaMaquinaModal
        aberto={modalNovoAberto}
        salvando={salvandoNovo}
        form={formNovo}
        setForm={setFormNovo}
        erros={errosNovo}
        clientes={clientes}
        usinas={usinas}
        tiposPlanta={initialData.tipos_planta}
        tiposAcionamento={initialData.tipos_acionamento}
        onFechar={fecharNovaMaquina}
        onSubmit={salvarNovaMaquina}
        onAbrirNovoCliente={() => setModalClienteAberto(true)}
        onAbrirNovaInstalacao={() => setModalInstalacaoAberto(true)}
      />

      {/* Modais de Adição Rápida (Cliente e Instalação) */}
      <NovoClienteModal
        aberto={modalClienteAberto}
        apiUrl={initialData.urls.api_cliente_criar}
        csrfToken={csrfToken}
        accent="emerald"
        onFechar={() => setModalClienteAberto(false)}
        onCriado={(novoCliente, mensagem) => {
          setClientes((prev) =>
            [...prev.filter((c) => c.id !== novoCliente.id), novoCliente].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setFormNovo((prev) => ({ ...prev, cliente: String(novoCliente.id) }))
          setToast({ type: 'success', text: mensagem })
        }}
      />

      <NovaInstalacaoModal
        aberto={modalInstalacaoAberto}
        apiUrl={initialData.urls.api_usina_criar}
        apiClienteUrl={initialData.urls.api_cliente_criar}
        csrfToken={csrfToken}
        clientes={clientes}
        tiposUsina={initialData.tipos_usina}
        clienteInicial={formNovo.cliente}
        onFechar={() => setModalInstalacaoAberto(false)}
        onClienteCriado={(novoCliente, mensagem) => {
          setClientes((prev) =>
            [...prev.filter((c) => c.id !== novoCliente.id), novoCliente].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setToast({ type: 'success', text: mensagem })
        }}
        onCriada={(novaUsina, mensagem) => {
          setUsinas((prev) =>
            [...prev.filter((u) => u.id !== novaUsina.id), novaUsina].sort((a, b) =>
              a.nome.localeCompare(b.nome, 'pt-BR')
            )
          )
          setFormNovo((prev) => ({ ...prev, usina: String(novaUsina.id) }))
          setToast({ type: 'success', text: mensagem })
        }}
      />

      <ExcluirMaquinaModal
        maquina={maquinaParaExcluir}
        excluindo={excluindo}
        onFechar={() => setMaquinaParaExcluir(null)}
        onConfirmar={confirmarExclusao}
      />

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success' ? 'bg-emerald-600' : 'bg-rose-600'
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
