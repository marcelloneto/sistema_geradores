import { useMemo, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Filter,
  Pause,
  Play,
  RotateCcw,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import type { EtapaPCP, PcpInitialData, RecursoPCP } from '../types'
import {
  badgePrioridadeClasses,
  badgeSituacaoClasses,
  calcularMinutosDecorridos,
  formatarDiasUteis,
  formatarHorasDecimais,
  formatarMinutos,
} from '../utils'

interface Props {
  dados: PcpInitialData
  agoraMs: number
  somenteTerceiros?: boolean
  onAlocarEtapa: (etapa: EtapaPCP) => void
  onIniciarEtapa: (etapa: EtapaPCP) => void
  onPausarEtapa: (etapa: EtapaPCP) => void
  onConcluirEtapa: (etapa: EtapaPCP) => void
  onReabrirEtapa: (etapa: EtapaPCP) => void
}

export function CarteiraProcessosView({
  dados,
  agoraMs,
  somenteTerceiros = false,
  onAlocarEtapa,
  onIniciarEtapa,
  onPausarEtapa,
  onConcluirEtapa,
  onReabrirEtapa,
}: Props) {
  const [busca, setBusca] = useState('')
  const [filtroOsId, setFiltroOsId] = useState('')
  const [filtroSetorId, setFiltroSetorId] = useState('')
  const [filtroRecursoId, setFiltroRecursoId] = useState('')
  const [filtroProcessoId, setFiltroProcessoId] = useState('')
  const [filtroTipoExecucao, setFiltroTipoExecucao] = useState(somenteTerceiros ? 'terceiros' : '')
  const [filtroSituacao, setFiltroSituacao] = useState('')
  const [filtroPrioridade, setFiltroPrioridade] = useState('')
  const [mostrarConcluidas, setMostrarConcluidas] = useState(false)

  const todosRecursos: RecursoPCP[] = useMemo(
    () => dados.setores.flatMap((s) => s.recursos),
    [dados.setores]
  )

  const recursosFiltradosDropdown = useMemo(() => {
    if (!filtroSetorId) return todosRecursos
    return todosRecursos.filter((r) => String(r.setor_id) === filtroSetorId)
  }, [todosRecursos, filtroSetorId])

  const etapasFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    return dados.etapas.filter((et) => {
      if (somenteTerceiros && et.tipo_execucao !== 'terceiros') return false
      if (!mostrarConcluidas && filtroSituacao !== 'concluida' && et.situacao_execucao === 'concluida') {
        return false
      }
      if (filtroOsId && String(et.os_id) !== filtroOsId) return false
      if (filtroSetorId === 'sem_alocacao') {
        if (et.setor_id !== null) return false
      } else if (filtroSetorId && String(et.setor_id) !== filtroSetorId) {
        return false
      }
      if (filtroRecursoId === 'sem_recurso') {
        if (et.recurso_id !== null) return false
      } else if (filtroRecursoId && String(et.recurso_id) !== filtroRecursoId) {
        return false
      }
      if (filtroProcessoId && String(et.processo_catalogo_id) !== filtroProcessoId) return false
      if (!somenteTerceiros && filtroTipoExecucao && et.tipo_execucao !== filtroTipoExecucao) return false
      if (filtroSituacao && et.situacao_execucao !== filtroSituacao) return false
      if (filtroPrioridade && et.prioridade !== filtroPrioridade) return false
      if (termo) {
        const alvo = `${et.os_numero} ${et.os_nome} ${et.os_cliente} ${et.alvo_caminho} ${et.nome} ${et.processo_catalogo_nome} ${et.setor_nome} ${et.recurso_nome} ${et.fornecedor_terceiro_nome}`.toLowerCase()
        if (!alvo.includes(termo)) return false
      }
      return true
    })
  }, [
    dados.etapas,
    somenteTerceiros,
    mostrarConcluidas,
    busca,
    filtroOsId,
    filtroSetorId,
    filtroRecursoId,
    filtroProcessoId,
    filtroTipoExecucao,
    filtroSituacao,
    filtroPrioridade,
  ])

  const totaisFiltrados = useMemo(() => {
    let previstoMin = 0
    let realizadoMin = 0
    let semMaquina = 0
    let bloqueadas = 0
    for (const et of etapasFiltradas) {
      previstoMin += et.tempo_previsto_total_min
      realizadoMin += et.tempo_realizado_min
      if (!et.recurso_id && et.situacao_execucao !== 'concluida') semMaquina += 1
      if (et.situacao_execucao === 'bloqueada' || et.situacao_execucao === 'pausada') bloqueadas += 1
    }
    return { previstoMin, realizadoMin, semMaquina, bloqueadas }
  }, [etapasFiltradas])

  const temFiltroAtivo = Boolean(
    busca ||
      filtroOsId ||
      filtroSetorId ||
      filtroRecursoId ||
      filtroProcessoId ||
      (!somenteTerceiros && filtroTipoExecucao) ||
      filtroSituacao ||
      filtroPrioridade
  )

  function limparFiltros() {
    setBusca('')
    setFiltroOsId('')
    setFiltroSetorId('')
    setFiltroRecursoId('')
    setFiltroProcessoId('')
    if (!somenteTerceiros) setFiltroTipoExecucao('')
    setFiltroSituacao('')
    setFiltroPrioridade('')
  }

  return (
    <div className="space-y-4">
      {/* Barra de filtros cruzados */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
            <Filter className="h-4 w-4 text-blue-600" />
            {somenteTerceiros
              ? 'Filtros — Serviços em Terceiros'
              : 'Filtros Cruzados — Carteira Global de Processos'}
          </div>
          <div className="flex items-center gap-3">
            <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-600">
              <input
                type="checkbox"
                checked={mostrarConcluidas}
                onChange={(e) => setMostrarConcluidas(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-blue-600"
              />
              Exibir concluídas
            </label>
            {temFiltroAtivo && (
              <button
                type="button"
                onClick={limparFiltros}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-50"
              >
                <X className="h-3.5 w-3.5" />
                Limpar filtros
              </button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Buscar OS, item, etapa, cliente..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 py-2 pl-9 pr-3 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
            />
          </div>

          <select
            value={filtroOsId}
            onChange={(e) => setFiltroOsId(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todas as OS ({dados.opcoes.ordens_servico.length})</option>
            {dados.opcoes.ordens_servico.map((os) => (
              <option key={os.id} value={os.id}>
                {os.numero} — {os.nome}
              </option>
            ))}
          </select>

          <select
            value={filtroSetorId}
            onChange={(e) => {
              setFiltroSetorId(e.target.value)
              setFiltroRecursoId('')
            }}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todos os setores</option>
            <option value="sem_alocacao">Sem setor alocado</option>
            {dados.setores.map((s) => (
              <option key={s.id} value={s.id}>
                {s.nome}
              </option>
            ))}
          </select>

          <select
            value={filtroRecursoId}
            onChange={(e) => setFiltroRecursoId(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todas as máquinas / postos</option>
            <option value="sem_recurso">Sem máquina definida</option>
            {recursosFiltradosDropdown.map((r) => (
              <option key={r.id} value={r.id}>
                {r.nome} ({r.setor_nome})
              </option>
            ))}
          </select>

          <select
            value={filtroProcessoId}
            onChange={(e) => setFiltroProcessoId(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todos os processos</option>
            {dados.opcoes.processos_catalogo.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}
              </option>
            ))}
          </select>

          {!somenteTerceiros && (
            <select
              value={filtroTipoExecucao}
              onChange={(e) => setFiltroTipoExecucao(e.target.value)}
              className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
            >
              <option value="">Interna + Terceiros</option>
              <option value="interna">Somente Interna</option>
              <option value="terceiros">Somente Terceiros</option>
            </select>
          )}

          <select
            value={filtroSituacao}
            onChange={(e) => setFiltroSituacao(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todas as situações</option>
            {dados.opcoes.situacoes.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>

          <select
            value={filtroPrioridade}
            onChange={(e) => setFiltroPrioridade(e.target.value)}
            className="rounded-xl border border-slate-200 bg-slate-50/70 px-3 py-2 text-xs text-slate-800 focus:border-blue-500 focus:bg-white focus:outline-none"
          >
            <option value="">Todas as prioridades</option>
            {dados.opcoes.prioridades.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>

        {/* Totalizador dinâmico do filtro */}
        <div className="mt-3 flex flex-wrap items-center gap-4 border-t border-slate-100 pt-3 text-xs text-slate-600">
          <span>
            <strong className="text-slate-900">{etapasFiltradas.length}</strong> etapa
            {etapasFiltradas.length === 1 ? '' : 's'} filtrada
            {etapasFiltradas.length === 1 ? '' : 's'}
          </span>
          <span>
            Previsto:{' '}
            <strong className="text-slate-900">
              {formatarHorasDecimais(totaisFiltrados.previstoMin)}
            </strong>{' '}
            ({formatarMinutos(totaisFiltrados.previstoMin)})
          </span>
          <span>
            Realizado:{' '}
            <strong className="text-blue-700">
              {formatarHorasDecimais(totaisFiltrados.realizadoMin)}
            </strong>
          </span>
          <span>
            Sem máquina:{' '}
            <strong className="text-amber-700">{totaisFiltrados.semMaquina}</strong>
          </span>
          {totaisFiltrados.bloqueadas > 0 && (
            <span>
              Pausadas/Bloqueadas:{' '}
              <strong className="text-rose-700">{totaisFiltrados.bloqueadas}</strong>
            </span>
          )}
        </div>
      </div>

      {/* Tabela da Carteira */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xs">
        {etapasFiltradas.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm font-semibold text-slate-700">
              Nenhuma etapa de processo encontrada com os filtros atuais.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Cadastre rotas de processos nos itens do Organizador (GED) ou ajuste os filtros acima.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">OS / Item do Projeto</th>
                  <th className="px-4 py-3">Etapa / Processo</th>
                  <th className="px-4 py-3">Setor / Máquina / Operador</th>
                  <th className="px-4 py-3">Progresso (Peças)</th>
                  <th className="px-4 py-3">Situação</th>
                  <th className="px-4 py-3">Prioridade</th>
                  <th className="px-4 py-3 text-right">Previsto × Real</th>
                  <th className="px-4 py-3 text-right">Ações</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {etapasFiltradas.map((et) => {
                  const emExecucao = et.situacao_execucao === 'em_execucao'
                  const concluida = et.situacao_execucao === 'concluida'
                  const decorridosAtivo = et.apontamento_ativo
                    ? calcularMinutosDecorridos(et.apontamento_ativo.inicio_em, agoraMs)
                    : 0

                  return (
                    <tr
                      key={et.etapa_id}
                      className={`transition hover:bg-slate-50/80 ${
                        emExecucao ? 'bg-blue-50/30' : ''
                      }`}
                    >
                      {/* OS / Item */}
                      <td className="px-4 py-3 align-top">
                        <div className="flex items-center gap-1.5">
                          <a
                            href={et.os_url}
                            className="inline-flex items-center gap-1 font-bold text-slate-900 hover:text-blue-700"
                            title="Abrir árvore documental da OS"
                          >
                            {et.os_numero}
                            <ExternalLink className="h-3 w-3 text-slate-400" />
                          </a>
                          {et.os_cliente && (
                            <span className="truncate text-[11px] text-slate-500">
                              • {et.os_cliente}
                            </span>
                          )}
                        </div>
                        <div
                          className="mt-0.5 max-w-xs truncate font-medium text-slate-700"
                          title={et.alvo_caminho}
                        >
                          {et.alvo_caminho}
                        </div>
                        {et.quantidade_referencia > 1 && (
                          <span className="mt-0.5 inline-block text-[10px] font-semibold text-slate-500">
                            Qtd. ref.: {et.quantidade_referencia} un.
                          </span>
                        )}
                      </td>

                      {/* Etapa */}
                      <td className="px-4 py-3 align-top">
                        <div className="flex items-center gap-1.5">
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                            #{et.ordem}
                          </span>
                          <span className="font-bold text-slate-900">{et.nome}</span>
                          {et.tipo_execucao === 'terceiros' && (
                            <span className="rounded-full bg-purple-100 px-2 py-0.5 text-[10px] font-bold text-purple-700">
                              Terceiros
                            </span>
                          )}
                        </div>
                        {et.etapa_anterior_pendente && !concluida && (
                          <div
                            className="mt-1 inline-flex items-center gap-1 rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800"
                            title={`Etapas anteriores pendentes: ${et.etapas_anteriores_pendentes.join(', ')}`}
                          >
                            <AlertTriangle className="h-3 w-3 shrink-0" />
                            Aguarda etapa anterior ({et.etapas_anteriores_pendentes[0]})
                          </div>
                        )}
                        {et.fornecedor_terceiro_nome && (
                          <div className="mt-1 text-[11px] text-purple-700">
                            Fornecedor: <strong>{et.fornecedor_terceiro_nome}</strong>
                          </div>
                        )}
                      </td>

                      {/* Setor / Máquina */}
                      <td className="px-4 py-3 align-top">
                        {et.recurso_nome ? (
                          <div>
                            <div className="font-semibold text-slate-900">{et.recurso_nome}</div>
                            <div className="text-[11px] text-slate-500">{et.setor_nome}</div>
                          </div>
                        ) : et.setor_nome ? (
                          <div>
                            <div className="font-semibold text-slate-700">{et.setor_nome}</div>
                            <div className="text-[11px] text-amber-600">Sem máquina definida</div>
                          </div>
                        ) : (
                          <span className="inline-flex items-center rounded-md border border-dashed border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                            Sem alocação
                          </span>
                        )}
                        {et.data_inicio_prevista && (
                          <div className="mt-0.5 text-[10px] text-slate-500">
                            Prev.: {et.data_inicio_prevista}
                            {et.data_fim_prevista ? ` → ${et.data_fim_prevista}` : ''}
                          </div>
                        )}
                        {et.funcionario_responsavel_nome && (
                          <div className="mt-1 text-[11px] font-semibold text-slate-700">
                            {et.funcionario_responsavel_nome}
                            {et.funcionario_responsavel_cargo && (
                              <span className="font-normal text-slate-500">
                                {' '}
                                ({et.funcionario_responsavel_cargo})
                              </span>
                            )}
                          </div>
                        )}
                      </td>

                      {/* Progresso de Peças */}
                      <td className="px-4 py-3 align-top">
                        <div className="flex items-center justify-between gap-2 font-mono text-[11px]">
                          <span className="font-bold text-slate-900">
                            {et.quantidade_produzida_total}/{et.quantidade_planejada} un.
                          </span>
                          <span className="text-[10px] text-slate-500">
                            {et.percentual_quantidade}%
                          </span>
                        </div>
                        <div className="mt-1 h-1.5 w-24 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full ${
                              et.percentual_quantidade >= 100 ? 'bg-emerald-500' : 'bg-blue-500'
                            }`}
                            style={{ width: `${Math.min(100, et.percentual_quantidade)}%` }}
                          />
                        </div>
                        <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[10px] text-slate-500">
                          {et.quantidade_restante > 0 && !concluida && (
                            <span>Faltam {et.quantidade_restante}</span>
                          )}
                          {et.quantidade_refugo_total > 0 && (
                            <span className="font-bold text-rose-600">
                              Refugo: {et.quantidade_refugo_total}
                            </span>
                          )}
                        </div>
                      </td>

                      {/* Situação */}
                      <td className="px-4 py-3 align-top">
                        <span
                          className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-bold ${badgeSituacaoClasses(
                            et.situacao_execucao
                          )}`}
                        >
                          {et.situacao_execucao_display}
                        </span>
                        {et.apontamento_ativo && (
                          <div className="mt-1 font-mono text-[10px] font-bold text-blue-700">
                            Rodando há {formatarMinutos(decorridosAtivo)}
                            {et.apontamento_ativo.operador_nome
                              ? ` (${et.apontamento_ativo.operador_nome})`
                              : ''}
                          </div>
                        )}
                        {et.motivo_bloqueio_ou_pausa && (
                          <div className="mt-1 max-w-[180px] text-[11px] text-rose-700">
                            {et.motivo_bloqueio_ou_pausa}
                          </div>
                        )}
                      </td>

                      {/* Prioridade */}
                      <td className="px-4 py-3 align-top">
                        <span
                          className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-bold ${badgePrioridadeClasses(
                            et.prioridade
                          )}`}
                        >
                          {et.prioridade_display}
                        </span>
                      </td>

                      {/* Previsto x Real */}
                      <td className="px-4 py-3 text-right align-top font-mono">
                        {et.tipo_execucao === 'terceiros' ? (
                          <>
                            <div className="font-bold text-purple-800">
                              {formatarDiasUteis(et.prazo_estimado_dias)}
                            </div>
                            <div className="font-sans text-[10px] text-slate-500">
                              Prazo externo
                            </div>
                          </>
                        ) : (
                          <>
                            <div className="font-bold text-slate-900">
                              {formatarMinutos(et.tempo_previsto_total_min)}
                            </div>
                            <div
                              className={`text-[11px] ${
                                et.tempo_realizado_min > et.tempo_previsto_total_min
                                  ? 'font-bold text-rose-600'
                                  : 'text-slate-500'
                              }`}
                            >
                              Real: {formatarMinutos(et.tempo_realizado_min)}
                            </div>
                          </>
                        )}
                      </td>

                      {/* Ações */}
                      <td className="px-4 py-3 text-right align-top">
                        <div className="inline-flex flex-wrap items-center justify-end gap-1">
                          {dados.permissoes.pode_planejar && !concluida && (
                            <button
                              type="button"
                              onClick={() => onAlocarEtapa(et)}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                              title="Alocar setor, máquina, prioridade e datas"
                            >
                              <SlidersHorizontal className="h-3 w-3" />
                              Alocar
                            </button>
                          )}

                          {dados.permissoes.pode_apontar && !concluida && !emExecucao && (
                            <button
                              type="button"
                              onClick={() => onIniciarEtapa(et)}
                              className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-blue-700"
                              title="Iniciar ou retomar execução"
                            >
                              <Play className="h-3 w-3" />
                              {et.situacao_execucao === 'pausada' ? 'Retomar' : 'Iniciar'}
                            </button>
                          )}

                          {dados.permissoes.pode_apontar && emExecucao && (
                            <>
                              <button
                                type="button"
                                onClick={() => onPausarEtapa(et)}
                                className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100"
                              >
                                <Pause className="h-3 w-3" />
                                Pausar
                              </button>
                              <button
                                type="button"
                                onClick={() => onConcluirEtapa(et)}
                                className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
                              >
                                <CheckCircle2 className="h-3 w-3" />
                                Concluir
                              </button>
                            </>
                          )}

                          {dados.permissoes.pode_apontar &&
                            !concluida &&
                            !emExecucao &&
                            et.situacao_execucao !== 'aguardando_fila' && (
                              <button
                                type="button"
                                onClick={() => onConcluirEtapa(et)}
                                className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                                title="Marcar etapa como concluída"
                              >
                                <CheckCircle2 className="h-3 w-3" />
                              </button>
                            )}

                          {dados.permissoes.pode_planejar && concluida && (
                            <button
                              type="button"
                              onClick={() => onReabrirEtapa(et)}
                              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-100"
                              title="Reabrir etapa"
                            >
                              <RotateCcw className="h-3 w-3" />
                              Reabrir
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
