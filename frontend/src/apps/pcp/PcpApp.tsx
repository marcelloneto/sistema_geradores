import { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ClipboardList,
  Factory,
  Gauge,
  Plus,
  RefreshCw,
  Settings,
  Truck,
  Users,
} from 'lucide-react'
import {
  alterarStatusRecursoPcp,
  atualizarFuncionarioPcp,
  carregarPainelPcp,
  concluirExecucaoPcp,
  criarFuncionarioPcp,
  criarRecursoPcp,
  iniciarExecucaoPcp,
  pausarExecucaoPcp,
  programarEtapaPcp,
  reabrirExecucaoPcp,
} from './api'
import { AlocarEtapaModal } from './components/AlocarEtapaModal'
import { ApontamentoAcaoModal, type ModoApontamentoModal } from './components/ApontamentoAcaoModal'
import { CarteiraProcessosView } from './components/CarteiraProcessosView'
import { FilaRecursoDrawer } from './components/FilaRecursoDrawer'
import { FuncionariosView } from './components/FuncionariosView'
import { NovoRecursoModal } from './components/NovoRecursoModal'
import { PainelOcupacaoView } from './components/PainelOcupacaoView'
import type { EtapaPCP, PcpInitialData, RecursoPCP } from './types'
import { formatarHorasDecimais } from './utils'

type AbaPcp = 'ocupacao' | 'carteira' | 'terceiros' | 'funcionarios'

interface Props {
  initialData: PcpInitialData
}

export function PcpApp({ initialData }: Props) {
  const [dados, setDados] = useState<PcpInitialData>(initialData)
  const [aba, setAba] = useState<AbaPcp>('ocupacao')
  const [atualizando, setAtualizando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [mensagem, setMensagem] = useState<{ tipo: 'ok' | 'erro'; texto: string } | null>(null)
  const [agoraMs, setAgoraMs] = useState(() => Date.now())

  // Modais / Drawer
  const [recursoSelecionadoId, setRecursoSelecionadoId] = useState<number | null>(null)
  const [etapaAlocar, setEtapaAlocar] = useState<EtapaPCP | null>(null)
  const [etapaAcao, setEtapaAcao] = useState<{ etapa: EtapaPCP; modo: ModoApontamentoModal } | null>(
    null
  )
  const [novoRecursoAberto, setNovoRecursoAberto] = useState(false)

  // Atualiza cronômetro ao vivo a cada 30s
  useEffect(() => {
    const timer = window.setInterval(() => setAgoraMs(Date.now()), 30000)
    return () => window.clearInterval(timer)
  }, [])

  // Fecha o modal/drawer ativo ao pressionar Esc
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key !== 'Escape') return
      if (etapaAcao) {
        setEtapaAcao(null)
      } else if (etapaAlocar) {
        setEtapaAlocar(null)
      } else if (novoRecursoAberto) {
        setNovoRecursoAberto(false)
      } else if (recursoSelecionadoId !== null) {
        setRecursoSelecionadoId(null)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [etapaAcao, etapaAlocar, novoRecursoAberto, recursoSelecionadoId])

  const etapasPorId = useMemo(() => {
    const map = new Map<number, EtapaPCP>()
    for (const et of dados.etapas) map.set(et.etapa_id, et)
    return map
  }, [dados.etapas])

  const recursoSelecionado: RecursoPCP | null = useMemo(() => {
    if (!recursoSelecionadoId) return null
    for (const s of dados.setores) {
      const found = s.recursos.find((r) => r.id === recursoSelecionadoId)
      if (found) return found
    }
    return null
  }, [dados.setores, recursoSelecionadoId])

  function notificar(tipo: 'ok' | 'erro', texto: string) {
    setMensagem({ tipo, texto })
    window.setTimeout(() => {
      setMensagem((atual) => (atual?.texto === texto ? null : atual))
    }, 4500)
  }

  async function handleAtualizar() {
    setAtualizando(true)
    try {
      const novo = await carregarPainelPcp(dados.urls.api_painel)
      setDados(novo)
      setAgoraMs(Date.now())
    } catch (err) {
      notificar('erro', err instanceof Error ? err.message : 'Falha ao atualizar painel.')
    } finally {
      setAtualizando(false)
    }
  }

  async function handleSalvarProgramacao(etapaId: number, payload: Record<string, unknown>) {
    setSalvando(true)
    try {
      const novo = await programarEtapaPcp(etapaId, payload)
      setDados(novo)
      notificar('ok', 'Programação da etapa atualizada no PCP.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleConfirmarIniciar(
    etapaId: number,
    payload: {
      recurso_id?: number | null
      funcionario_id?: number | null
      quantidade_meta_execucao?: number | null
      tipo_evento?: string
      observacao?: string
    }
  ) {
    setSalvando(true)
    try {
      const novo = await iniciarExecucaoPcp(etapaId, payload)
      setDados(novo)
      setAgoraMs(Date.now())
      notificar('ok', 'Execução iniciada e sincronizada com a OS.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleConfirmarPausar(
    etapaId: number,
    payload: {
      motivo?: string
      bloquear?: boolean
      quantidade_produzida?: number | null
      quantidade_refugo?: number | null
    }
  ) {
    setSalvando(true)
    try {
      const novo = await pausarExecucaoPcp(etapaId, payload)
      setDados(novo)
      notificar('ok', payload.bloquear ? 'Etapa marcada como bloqueada.' : 'Execução pausada.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleConfirmarConcluir(
    etapaId: number,
    payload: {
      observacao?: string
      quantidade_produzida?: number | null
      quantidade_refugo?: number | null
    }
  ) {
    setSalvando(true)
    try {
      const novo = await concluirExecucaoPcp(etapaId, payload)
      setDados(novo)
      notificar('ok', 'Etapa concluída e sincronizada com a OS.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleReabrirEtapa(etapa: EtapaPCP) {
    setSalvando(true)
    try {
      const novo = await reabrirExecucaoPcp(etapa.etapa_id)
      setDados(novo)
      notificar('ok', `Etapa #${etapa.ordem} ${etapa.nome} reaberta.`)
    } catch (err) {
      notificar('erro', err instanceof Error ? err.message : 'Erro ao reabrir etapa.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleAlternarManutencao(recurso: RecursoPCP) {
    const proximoStatus = recurso.status_operacional === 'manutencao' ? 'disponivel' : 'manutencao'
    setSalvando(true)
    try {
      const novo = await alterarStatusRecursoPcp(recurso.id, { status_operacional: proximoStatus })
      setDados(novo)
      notificar(
        'ok',
        proximoStatus === 'manutencao'
          ? `${recurso.nome} colocado em manutenção.`
          : `${recurso.nome} liberado para operação.`
      )
    } catch (err) {
      notificar('erro', err instanceof Error ? err.message : 'Erro ao alterar status do recurso.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleCriarRecurso(payload: Record<string, unknown>) {
    setSalvando(true)
    try {
      const novo = await criarRecursoPcp(dados.urls.api_criar_recurso, payload)
      setDados(novo)
      notificar('ok', 'Nova máquina/posto cadastrado com sucesso.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleCriarFuncionario(payload: Record<string, unknown>) {
    setSalvando(true)
    try {
      const novo = await criarFuncionarioPcp(dados.urls.api_criar_funcionario, payload)
      setDados(novo)
      notificar('ok', 'Funcionário cadastrado com sucesso.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleAtualizarFuncionario(
    funcionarioId: number,
    payload: Record<string, unknown>
  ) {
    setSalvando(true)
    try {
      const novo = await atualizarFuncionarioPcp(funcionarioId, payload)
      setDados(novo)
      notificar('ok', 'Cadastro do funcionário atualizado.')
    } finally {
      setSalvando(false)
    }
  }

  const { resumo } = dados

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho */}
      <header className="bg-gradient-to-br from-slate-900 via-slate-800 to-orange-950 text-white">
        <div className="mx-auto max-w-7xl px-4 pb-16 pt-6 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 flex items-center gap-2 text-xs text-slate-300">
                <a
                  href={dados.urls.portal}
                  className="inline-flex items-center gap-1 rounded-lg bg-white/10 px-2.5 py-1 font-semibold text-white hover:bg-white/20"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  Portal
                </a>
                <span>•</span>
                <a href={dados.urls.organizador} className="hover:text-white">
                  Organizador (GED)
                </a>
              </div>
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-orange-500/20 text-orange-300 ring-1 ring-orange-400/30">
                  <Gauge className="h-6 w-6" />
                </div>
                <div>
                  <h1 className="text-2xl font-bold tracking-tight">
                    PCP — Planejamento e Controle da Produção
                  </h1>
                  <p className="text-xs text-slate-300 sm:text-sm">
                    Ocupação de setores e máquinas, carteira global de processos e controle de
                    execução em tempo real.
                  </p>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleAtualizar}
                disabled={atualizando}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white hover:bg-white/20 disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${atualizando ? 'animate-spin' : ''}`} />
                Atualizar
              </button>

              {dados.permissoes.pode_gerenciar_recursos && (
                <>
                  <button
                    type="button"
                    onClick={() => setNovoRecursoAberto(true)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-orange-500 px-3.5 py-2 text-xs font-semibold text-white hover:bg-orange-600"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Nova Máquina / Posto
                  </button>
                  <a
                    href={dados.urls.admin_pcp}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-xs font-semibold text-white hover:bg-white/20"
                  >
                    <Settings className="h-3.5 w-3.5" />
                    Admin PCP
                  </a>
                </>
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Conteúdo principal */}
      <main className="mx-auto -mt-10 max-w-7xl px-4 pb-16 sm:px-6">
        {/* Toast de feedback */}
        {mensagem && (
          <div
            className={`mb-4 rounded-xl border px-4 py-3 text-xs font-semibold shadow-sm ${
              mensagem.tipo === 'ok'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : 'border-rose-200 bg-rose-50 text-rose-800'
            }`}
          >
            {mensagem.texto}
          </div>
        )}

        {/* Faixa de KPIs */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Máquinas Rodando
            </span>
            <div className="mt-1.5 flex items-baseline gap-1.5">
              <span className="text-2xl font-extrabold text-blue-700">
                {resumo.recursos_em_execucao}
              </span>
              <span className="text-xs text-slate-400">
                / {resumo.recursos_em_execucao + resumo.recursos_livres} disp.
              </span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Em Execução
            </span>
            <div className="mt-1.5 flex items-center gap-1.5">
              <Activity className="h-4 w-4 text-blue-600" />
              <span className="text-2xl font-extrabold text-slate-900">{resumo.em_execucao}</span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Sem Alocação
            </span>
            <div className="mt-1.5 text-2xl font-extrabold text-amber-600">
              {resumo.sem_alocacao}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Pausadas / Bloq.
            </span>
            <div className="mt-1.5 flex items-center gap-1.5">
              {resumo.pausadas_ou_bloqueadas > 0 && (
                <AlertTriangle className="h-4 w-4 text-rose-500" />
              )}
              <span className="text-2xl font-extrabold text-rose-600">
                {resumo.pausadas_ou_bloqueadas}
              </span>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Carga Pendente
            </span>
            <div className="mt-1.5 text-2xl font-extrabold text-slate-900">
              {formatarHorasDecimais(resumo.tempo_previsto_pendente_min)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
              Realizado Total
            </span>
            <div className="mt-1.5 text-2xl font-extrabold text-emerald-700">
              {formatarHorasDecimais(resumo.tempo_realizado_total_min)}
            </div>
          </div>
        </section>

        {/* Abas de Navegação do PCP */}
        <div className="mb-5 flex flex-wrap items-center gap-2 border-b border-slate-200 pb-3">
          <button
            type="button"
            onClick={() => setAba('ocupacao')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
              aba === 'ocupacao'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            <Factory className="h-4 w-4" />
            Painel de Ocupação (Setores e Máquinas)
          </button>

          <button
            type="button"
            onClick={() => setAba('carteira')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
              aba === 'carteira'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            <ClipboardList className="h-4 w-4" />
            Carteira Global de Processos ({resumo.total_etapas - resumo.concluidas} abertas)
          </button>

          <button
            type="button"
            onClick={() => setAba('terceiros')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
              aba === 'terceiros'
                ? 'bg-purple-700 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            <Truck className="h-4 w-4" />
            Serviços em Terceiros ({resumo.em_terceiros})
          </button>

          <button
            type="button"
            onClick={() => setAba('funcionarios')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold transition ${
              aba === 'funcionarios'
                ? 'bg-blue-700 text-white shadow-xs'
                : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
            }`}
          >
            <Users className="h-4 w-4" />
            Funcionários ({resumo.funcionarios_ativos})
          </button>
        </div>

        {/* Conteúdo da aba ativa */}
        {aba === 'ocupacao' && (
          <PainelOcupacaoView
            setores={dados.setores}
            resumo={dados.resumo}
            etapasPorId={etapasPorId}
            agoraMs={agoraMs}
            podeApontar={dados.permissoes.pode_apontar}
            podeGerenciarRecursos={dados.permissoes.pode_gerenciar_recursos}
            onSelecionarRecurso={(rec) => setRecursoSelecionadoId(rec.id)}
            onPausarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'pausar' })}
            onConcluirEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'concluir' })}
            onAlternarManutencao={handleAlternarManutencao}
          />
        )}

        {aba === 'carteira' && (
          <CarteiraProcessosView
            dados={dados}
            agoraMs={agoraMs}
            onAlocarEtapa={(etapa) => setEtapaAlocar(etapa)}
            onIniciarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'iniciar' })}
            onPausarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'pausar' })}
            onConcluirEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'concluir' })}
            onReabrirEtapa={handleReabrirEtapa}
          />
        )}

        {aba === 'terceiros' && (
          <CarteiraProcessosView
            dados={dados}
            agoraMs={agoraMs}
            somenteTerceiros
            onAlocarEtapa={(etapa) => setEtapaAlocar(etapa)}
            onIniciarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'iniciar' })}
            onPausarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'pausar' })}
            onConcluirEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'concluir' })}
            onReabrirEtapa={handleReabrirEtapa}
          />
        )}

        {aba === 'funcionarios' && (
          <FuncionariosView
            funcionarios={dados.funcionarios}
            setores={dados.setores}
            podeGerenciar={dados.permissoes.pode_planejar}
            salvando={salvando}
            onCriar={handleCriarFuncionario}
            onAtualizar={handleAtualizarFuncionario}
          />
        )}
      </main>

      {/* Drawer de Fila da Máquina */}
      <FilaRecursoDrawer
        recurso={recursoSelecionado}
        etapasPorId={etapasPorId}
        agoraMs={agoraMs}
        podePlanejar={dados.permissoes.pode_planejar}
        podeApontar={dados.permissoes.pode_apontar}
        onClose={() => setRecursoSelecionadoId(null)}
        onAlocarEtapa={(etapa) => setEtapaAlocar(etapa)}
        onIniciarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'iniciar' })}
        onPausarEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'pausar' })}
        onConcluirEtapa={(etapa) => setEtapaAcao({ etapa, modo: 'concluir' })}
      />

      {/* Modal Alocar / Programar */}
      <AlocarEtapaModal
        etapa={etapaAlocar}
        dados={dados}
        salvando={salvando}
        onClose={() => setEtapaAlocar(null)}
        onSalvar={handleSalvarProgramacao}
      />

      {/* Modal Iniciar / Pausar / Concluir */}
      <ApontamentoAcaoModal
        etapa={etapaAcao?.etapa || null}
        modo={etapaAcao?.modo || 'iniciar'}
        dados={dados}
        salvando={salvando}
        onClose={() => setEtapaAcao(null)}
        onConfirmarIniciar={handleConfirmarIniciar}
        onConfirmarPausar={handleConfirmarPausar}
        onConfirmarConcluir={handleConfirmarConcluir}
      />

      {/* Modal Nova Máquina */}
      <NovoRecursoModal
        aberto={novoRecursoAberto}
        dados={dados}
        salvando={salvando}
        onClose={() => setNovoRecursoAberto(false)}
        onCriar={handleCriarRecurso}
      />
    </div>
  )
}
