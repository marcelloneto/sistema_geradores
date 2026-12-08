import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  BookCopy,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  ExternalLink,
  Factory,
  Loader2,
  PackageCheck,
  Pencil,
  Plus,
  Save,
  Trash2,
  Wrench,
} from 'lucide-react'
import {
  aplicarModeloRota,
  atualizarEtapaRota,
  carregarProcessosItem,
  criarEtapaRota,
  criarModeloRota,
  criarProcessoCatalogo,
  removerEtapaRota,
  reordenarEtapasRota,
  salvarConfigRota,
} from './api'
import { EtapaRotaFormModal } from './EtapaRotaFormModal'
import { ModelosRotaDrawer } from './ModelosRotaDrawer'
import { NovoProcessoCatalogoModal } from './NovoProcessoCatalogoModal'
import type {
  ContextoProcessosItem,
  EntidadeProcessoInfo,
  EtapaRotaItem,
  ModoFornecimento,
  PayloadEtapaRota,
  PayloadNovoModeloRota,
  PayloadNovoProcessoCatalogo,
  ResumoProcessoArvore,
  StatusEtapa,
  TipoItemProjeto,
} from './types'

interface Props {
  obterUrl: string
  csrfToken: string
  ativo: boolean
  onToast: (msg: string) => void
  onResumoAtualizado?: (entidade: EntidadeProcessoInfo, resumo: ResumoProcessoArvore) => void
}

const STATUS_BADGE_CLASS: Record<StatusEtapa, string> = {
  prevista: 'border-slate-200 bg-slate-100 text-slate-700',
  em_andamento: 'border-blue-200 bg-blue-50 text-blue-700',
  concluida: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  dispensada: 'border-amber-200 bg-amber-50 text-amber-800',
}

export const AbaProcessosItem: React.FC<Props> = ({
  obterUrl,
  csrfToken,
  ativo,
  onToast,
  onResumoAtualizado,
}) => {
  const [ctx, setCtx] = useState<ContextoProcessosItem | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  // Campos de configuração da rota
  const [modoFornecimento, setModoFornecimento] = useState<ModoFornecimento>('com_processos')
  const [tipoItemProjeto, setTipoItemProjeto] = useState<TipoItemProjeto>('peca')
  const [quantidadeRef, setQuantidadeRef] = useState('1')
  const [observacoes, setObservacoes] = useState('')

  // Modais auxiliares
  const [etapaModalAberto, setEtapaModalAberto] = useState(false)
  const [etapaEditando, setEtapaEditando] = useState<EtapaRotaItem | null>(null)
  const [modelosAberto, setModelosAberto] = useState(false)
  const [novoCatalogoAberto, setNovoCatalogoAberto] = useState(false)

  const onResumoAtualizadoRef = useRef(onResumoAtualizado)
  useEffect(() => {
    onResumoAtualizadoRef.current = onResumoAtualizado
  }, [onResumoAtualizado])

  const aplicarContexto = useCallback((novoCtx: ContextoProcessosItem) => {
    setCtx(novoCtx)
    setModoFornecimento(novoCtx.rota.modo_fornecimento)
    setTipoItemProjeto(novoCtx.rota.tipo_item_projeto)
    setQuantidadeRef(String(novoCtx.rota.quantidade_referencia || 1))
    setObservacoes(novoCtx.rota.observacoes || '')
    if (onResumoAtualizadoRef.current && novoCtx.rota.tem_rota_salva) {
      onResumoAtualizadoRef.current(novoCtx.entidade, {
        tem_rota: true,
        modo_fornecimento: novoCtx.rota.resumo.modo_fornecimento,
        total_etapas: novoCtx.rota.resumo.total_etapas,
        etapas_ativas: novoCtx.rota.resumo.etapas_ativas,
        tempo_total_estimado_min: novoCtx.rota.resumo.tempo_total_estimado_min,
        tempo_total_formatado: novoCtx.rota.resumo.tempo_total_formatado,
        estado_rota: novoCtx.rota.resumo.estado_rota,
        pendente: novoCtx.rota.resumo.pendente,
      })
    }
  }, [])

  const recarregar = useCallback(async () => {
    setCarregando(true)
    setErro(null)
    try {
      const dados = await carregarProcessosItem(obterUrl)
      aplicarContexto(dados)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao carregar processos.')
    } finally {
      setCarregando(false)
    }
  }, [obterUrl, aplicarContexto])

  useEffect(() => {
    if (ativo) {
      recarregar()
    }
  }, [ativo, recarregar])

  if (carregando && !ctx) {
    return (
      <div className="flex items-center justify-center gap-2 py-16 text-xs text-slate-500">
        <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
        Carregando previsão de processos do item...
      </div>
    )
  }

  if (!ctx) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
        {erro || 'Não foi possível carregar os processos deste item.'}
      </div>
    )
  }

  const { entidade, urls, rota, catalogo_processos, modelos_rota, opcoes, permissoes } = ctx
  const { resumo, etapas } = rota
  const ehCompradoPronto = modoFornecimento === 'comprado_pronto'
  const configAlterada =
    modoFornecimento !== rota.modo_fornecimento ||
    tipoItemProjeto !== rota.tipo_item_projeto ||
    String(rota.quantidade_referencia) !== quantidadeRef.trim() ||
    observacoes.trim() !== (rota.observacoes || '').trim()

  async function handleSalvarConfig(
    overrides?: Partial<{
      modo_fornecimento: ModoFornecimento
      tipo_item_projeto: TipoItemProjeto
      quantidade_referencia: number
      observacoes: string
    }>,
  ) {
    setErro(null)
    const qtdFinal = overrides?.quantidade_referencia ?? parseInt(quantidadeRef, 10)
    if (!Number.isFinite(qtdFinal) || qtdFinal < 1) {
      setErro('A quantidade de referência deve ser um inteiro maior ou igual a 1.')
      return
    }
    setSalvando(true)
    try {
      const res = await salvarConfigRota(urls, csrfToken, {
        modo_fornecimento: overrides?.modo_fornecimento ?? modoFornecimento,
        tipo_item_projeto: overrides?.tipo_item_projeto ?? tipoItemProjeto,
        quantidade_referencia: qtdFinal,
        observacoes: overrides?.observacoes ?? observacoes.trim(),
        ordem_servico_id: entidade.os_id,
      })
      aplicarContexto(res.data)
      onToast(res.mensagem)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao salvar configuração.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleSalvarEtapa(payload: PayloadEtapaRota) {
    setSalvando(true)
    setErro(null)
    try {
      const res = etapaEditando
        ? await atualizarEtapaRota(urls, csrfToken, etapaEditando.id, payload)
        : await criarEtapaRota(urls, csrfToken, payload)
      aplicarContexto(res.data)
      setEtapaModalAberto(false)
      setEtapaEditando(null)
      onToast(res.mensagem)
    } finally {
      setSalvando(false)
    }
  }

  async function handleMudarStatusEtapa(etapa: EtapaRotaItem, novoStatus: StatusEtapa) {
    if (novoStatus === etapa.status) return
    setSalvando(true)
    setErro(null)
    try {
      const res = await atualizarEtapaRota(urls, csrfToken, etapa.id, { status: novoStatus })
      aplicarContexto(res.data)
      onToast(`Status da etapa #${etapa.ordem} atualizado.`)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Transição de status inválida.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleRemoverEtapa(etapa: EtapaRotaItem) {
    const ok = window.confirm(`Remover a etapa #${etapa.ordem} ("${etapa.nome}") desta rota?`)
    if (!ok) return
    setSalvando(true)
    setErro(null)
    try {
      const res = await removerEtapaRota(urls, csrfToken, etapa.id)
      aplicarContexto(res.data)
      onToast(res.mensagem)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao remover etapa.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleMoverEtapa(index: number, direcao: -1 | 1) {
    const destino = index + direcao
    if (destino < 0 || destino >= etapas.length) return
    const novaOrdem = [...etapas]
    const [movida] = novaOrdem.splice(index, 1)
    novaOrdem.splice(destino, 0, movida)
    setSalvando(true)
    setErro(null)
    try {
      const res = await reordenarEtapasRota(
        urls,
        csrfToken,
        novaOrdem.map((e) => e.id),
      )
      aplicarContexto(res.data)
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao reordenar etapas.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleAplicarModelo(modeloId: number, substituir: boolean) {
    setSalvando(true)
    setErro(null)
    try {
      const res = await aplicarModeloRota(urls, csrfToken, modeloId, substituir)
      aplicarContexto(res.data)
      setModelosAberto(false)
      onToast(res.mensagem)
    } finally {
      setSalvando(false)
    }
  }

  async function handleCriarModelo(payload: PayloadNovoModeloRota) {
    setSalvando(true)
    setErro(null)
    try {
      const res = await criarModeloRota(urls, csrfToken, payload)
      await recarregar()
      onToast(res.mensagem)
    } finally {
      setSalvando(false)
    }
  }

  async function handleCriarProcessoCatalogo(payload: PayloadNovoProcessoCatalogo) {
    setSalvando(true)
    setErro(null)
    try {
      const res = await criarProcessoCatalogo(urls, csrfToken, payload)
      await recarregar()
      setNovoCatalogoAberto(false)
      onToast(res.mensagem)
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div className="space-y-4">
      {erro && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-semibold text-rose-700">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{erro}</span>
        </div>
      )}

      {/* Cabeçalho do vínculo com a entidade da estrutura do projeto */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 px-4 py-3 text-xs">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5 font-bold text-indigo-950">
            <Wrench className="h-4 w-4 shrink-0 text-indigo-600" />
            <span>{entidade.alvo_tipo_display}:</span>
            <span className="rounded bg-white px-2 py-0.5 font-mono text-indigo-700 ring-1 ring-indigo-200">
              {entidade.rotulo_completo}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-indigo-800/80">
            {entidade.caminho_hierarquia.join(' › ')} • Rota independente vinculada à estrutura do projeto.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {rota.modelo_origem_nome && (
            <span className="rounded-lg border border-indigo-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-indigo-700">
              Baseado no modelo: <strong>{rota.modelo_origem_nome}</strong> (cópia independente)
            </span>
          )}
        </div>
      </div>

      {/* Configuração: Modo de fornecimento, Natureza (Peça/Montagem) e Quantidade de referência */}
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="md:col-span-5">
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600">
              Modo de Fornecimento
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={salvando}
                onClick={() => {
                  setModoFornecimento('com_processos')
                  handleSalvarConfig({ modo_fornecimento: 'com_processos' })
                }}
                className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
                  modoFornecimento === 'com_processos'
                    ? 'border-indigo-600 bg-indigo-600 text-white shadow-xs'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                <Factory className="h-3.5 w-3.5" />
                Com processos
              </button>
              <button
                type="button"
                disabled={salvando}
                onClick={() => {
                  setModoFornecimento('comprado_pronto')
                  handleSalvarConfig({ modo_fornecimento: 'comprado_pronto' })
                }}
                className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
                  modoFornecimento === 'comprado_pronto'
                    ? 'border-emerald-600 bg-emerald-600 text-white shadow-xs'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                <PackageCheck className="h-3.5 w-3.5" />
                Comprado pronto
              </button>
            </div>
          </div>

          <div className="md:col-span-3">
            <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600">
              Natureza do Item
            </label>
            <select
              value={tipoItemProjeto}
              onChange={(e) => setTipoItemProjeto(e.target.value as TipoItemProjeto)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
            >
              {opcoes.tipos_item_projeto.map((op) => (
                <option key={op.value} value={op.value}>
                  {op.label}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label
              className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600"
              title="Quantidade usada para totalizar etapas por unidade versus etapas por lote"
            >
              Qtd. Ref.
            </label>
            <div className="flex items-center overflow-hidden rounded-xl border border-slate-300 bg-white focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/20">
              <button
                type="button"
                disabled={salvando || (parseInt(quantidadeRef, 10) || 1) <= 1}
                onClick={() => {
                  const atual = parseInt(quantidadeRef, 10) || 1
                  setQuantidadeRef(String(Math.max(1, atual - 1)))
                }}
                className="px-2.5 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100 disabled:opacity-35"
                title="Diminuir quantidade"
              >
                −
              </button>
              <input
                type="number"
                min={1}
                step={1}
                value={quantidadeRef}
                onChange={(e) => setQuantidadeRef(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && configAlterada && !salvando) {
                    e.preventDefault()
                    handleSalvarConfig()
                  }
                }}
                className="w-full min-w-0 border-x border-slate-200 bg-white px-1.5 py-2 text-center font-mono text-xs font-bold text-slate-800 focus:outline-none [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none"
              />
              <button
                type="button"
                disabled={salvando}
                onClick={() => {
                  const atual = parseInt(quantidadeRef, 10) || 0
                  setQuantidadeRef(String(Math.max(1, atual + 1)))
                }}
                className="px-2.5 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100 disabled:opacity-35"
                title="Aumentar quantidade"
              >
                +
              </button>
            </div>
          </div>

          <div className="flex items-end md:col-span-2">
            <button
              type="button"
              disabled={salvando || !configAlterada}
              onClick={() => handleSalvarConfig()}
              className={`inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold text-white transition disabled:opacity-40 ${
                configAlterada
                  ? 'bg-indigo-600 shadow-xs hover:bg-indigo-700'
                  : 'bg-slate-900 hover:bg-slate-800'
              }`}
            >
              {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              Salvar
            </button>
          </div>

          <div className="md:col-span-12">
            <input
              type="text"
              value={observacoes}
              onChange={(e) => setObservacoes(e.target.value)}
              placeholder="Observações gerais da rota de fabricação deste item (opcional)..."
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-700"
            />
          </div>
        </div>
      </div>

      {/* Estado: Comprado pronto */}
      {ehCompradoPronto ? (
        <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950">
          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
          <div>
            <div className="font-bold">Item definido como “Comprado pronto”</div>
            <p className="mt-1 text-emerald-800">
              Este item não requer etapas de fabricação cadastradas e não é contabilizado como pendente. Caso passe a exigir usinagem, adaptação, acabamento ou montagem, altere acima para <strong>Com processos</strong>.
            </p>
          </div>
        </div>
      ) : (
        <>
          {/* Resumo de tempos previstos */}
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-3">
              <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
                <Clock className="h-3.5 w-3.5 text-indigo-600" />
                Total Estimado ({resumo.quantidade_referencia} un.)
              </div>
              <div className="mt-1 font-mono text-sm font-extrabold text-slate-900">
                {resumo.tempo_total_formatado}
              </div>
              <div className="mt-0.5 text-[10.5px] text-slate-500">
                {resumo.tempo_unitario_base_min} min/un + {resumo.tempo_lote_fixo_min} min/lote
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-3">
              <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
                <Factory className="h-3.5 w-3.5 text-sky-600" />
                Execução Interna
              </div>
              <div className="mt-1 font-mono text-sm font-extrabold text-sky-800">
                {resumo.tempo_interno_formatado}
              </div>
              <div className="mt-0.5 text-[10.5px] text-slate-500">
                {resumo.etapas_ativas} etapa(s) ativa(s)
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-3">
              <div className="flex items-center gap-1 text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
                <Building2 className="h-3.5 w-3.5 text-amber-600" />
                Execução Terceiros
              </div>
              <div className="mt-1 font-mono text-sm font-extrabold text-amber-800">
                {resumo.prazo_terceiros_formatado || resumo.tempo_terceiros_formatado}
              </div>
              <div className="mt-0.5 text-[10.5px] text-slate-500">
                Prazo externo em dias úteis
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-3">
              <div className="text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
                Situação da Rota
              </div>
              <div className="mt-1 text-sm font-extrabold text-slate-900">
                {resumo.estado_rota_label}
              </div>
              <div className="mt-0.5 text-[10.5px] text-slate-500">
                {resumo.etapas_concluidas}/{resumo.etapas_ativas} concluída(s)
                {resumo.etapas_dispensadas > 0 ? ` • ${resumo.etapas_dispensadas} dispensada(s)` : ''}
              </div>
            </div>
          </div>

          {/* Barra de ações */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Sequência de Etapas ({etapas.length})
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {permissoes.pode_gerenciar_catalogo && (
                <>
                  <button
                    type="button"
                    onClick={() => setNovoCatalogoAberto(true)}
                    className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Novo no Catálogo
                  </button>
                  {permissoes.url_admin_catalogo && (
                    <a
                      href={permissoes.url_admin_catalogo}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100"
                      title="Gerenciar catálogo de processos no Admin"
                    >
                      <ExternalLink className="h-3 w-3" />
                      Admin Catálogo
                    </a>
                  )}
                </>
              )}
              <button
                type="button"
                onClick={() => setModelosAberto(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
              >
                <BookCopy className="h-3.5 w-3.5" />
                Modelos de Rota ({modelos_rota.length})
              </button>
              <button
                type="button"
                onClick={() => {
                  setEtapaEditando(null)
                  setEtapaModalAberto(true)
                }}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-indigo-700"
              >
                <Plus className="h-3.5 w-3.5" />
                Adicionar Etapa
              </button>
            </div>
          </div>

          {/* Lista ordenada de etapas */}
          {etapas.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-10 text-center">
              <Wrench className="mx-auto h-7 w-7 text-slate-400" />
              <p className="mt-2 text-xs font-semibold text-slate-700">
                Nenhuma etapa cadastrada para este item ainda.
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                Crie a rota manualmente adicionando etapas ou aplique um modelo reutilizável como ponto de partida.
              </p>
              <div className="mt-3 flex flex-wrap justify-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setEtapaEditando(null)
                    setEtapaModalAberto(true)
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-700"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Adicionar Primeira Etapa
                </button>
                <button
                  type="button"
                  onClick={() => setModelosAberto(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-3.5 py-2 text-xs font-bold text-indigo-700 hover:bg-indigo-50"
                >
                  <BookCopy className="h-3.5 w-3.5" />
                  Usar / Criar Modelo
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-2">
              {etapas.map((etapa, idx) => {
                const dispensada = etapa.status === 'dispensada'
                return (
                  <div
                    key={etapa.id}
                    className={`rounded-xl border px-3.5 py-3 transition ${
                      dispensada
                        ? 'border-amber-200 bg-amber-50/40 opacity-80'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex min-w-0 flex-1 items-start gap-2.5">
                        {/* Controles de ordem */}
                        <div className="flex flex-col items-center gap-0.5 pt-0.5">
                          <button
                            type="button"
                            disabled={salvando || idx === 0}
                            onClick={() => handleMoverEtapa(idx, -1)}
                            className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-25"
                            title="Mover para cima"
                          >
                            <ArrowUp className="h-3.5 w-3.5" />
                          </button>
                          <span className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                            #{etapa.ordem}
                          </span>
                          <button
                            type="button"
                            disabled={salvando || idx === etapas.length - 1}
                            onClick={() => handleMoverEtapa(idx, 1)}
                            className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 disabled:opacity-25"
                            title="Mover para baixo"
                          >
                            <ArrowDown className="h-3.5 w-3.5" />
                          </button>
                        </div>

                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <strong
                              className={`text-xs font-bold ${
                                dispensada ? 'text-slate-500 line-through' : 'text-slate-900'
                              }`}
                            >
                              {etapa.nome}
                            </strong>
                            {etapa.processo_catalogo_categoria && (
                              <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                                {etapa.processo_catalogo_categoria}
                              </span>
                            )}
                            <span
                              className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                                etapa.tipo_execucao === 'terceiros'
                                  ? 'bg-amber-100 text-amber-800'
                                  : 'bg-sky-100 text-sky-800'
                              }`}
                            >
                              {etapa.tipo_execucao_display}
                            </span>
                            {etapa.opcional && (
                              <span className="rounded border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700">
                                Opcional
                              </span>
                            )}
                          </div>

                          {etapa.descricao && (
                            <p className="mt-1 whitespace-pre-line text-[11.5px] leading-relaxed text-slate-600">
                              {etapa.descricao}
                            </p>
                          )}

                          <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                            {etapa.tipo_execucao === 'terceiros' ? (
                              <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono font-semibold text-amber-900">
                                <Calendar className="h-3 w-3 text-amber-600" />
                                {etapa.prazo_estimado_formatado || `${etapa.prazo_estimado_dias ?? 0} dias úteis`}
                                <span className="font-sans text-[10px] font-medium text-amber-700">
                                  (Prazo externo / envio)
                                </span>
                              </span>
                            ) : (
                              <>
                                <span className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono font-semibold text-slate-800">
                                  <Clock className="h-3 w-3 text-slate-500" />
                                  {etapa.tempo_estimado_formatado}
                                  <span className="font-sans text-[10px] font-medium text-slate-500">
                                    ({etapa.base_tempo_display})
                                  </span>
                                </span>
                                {!dispensada && resumo.quantidade_referencia > 1 && (
                                  <span className="font-mono text-[11px] font-bold text-indigo-700">
                                    Total ({resumo.quantidade_referencia} un.): {etapa.tempo_total_calculado_formatado}
                                  </span>
                                )}
                              </>
                            )}
                            {dispensada && (
                              <span className="text-[10.5px] italic text-amber-800">
                                Dispensada — não entra no total da rota
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* Status e ações */}
                      <div className="flex shrink-0 items-center gap-1.5">
                        <select
                          disabled={salvando}
                          value={etapa.status}
                          onChange={(e) =>
                            handleMudarStatusEtapa(etapa, e.target.value as StatusEtapa)
                          }
                          className={`rounded-lg border px-2 py-1 text-[11px] font-bold ${
                            STATUS_BADGE_CLASS[etapa.status]
                          }`}
                        >
                          {etapa.transicoes_permitidas.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          disabled={salvando}
                          onClick={() => {
                            setEtapaEditando(etapa)
                            setEtapaModalAberto(true)
                          }}
                          className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-100"
                          title="Editar etapa"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          disabled={salvando}
                          onClick={() => handleRemoverEtapa(etapa)}
                          className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                          title="Remover etapa"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </>
      )}

      {/* Modais internos */}
      <EtapaRotaFormModal
        aberto={etapaModalAberto}
        etapaEditando={etapaEditando}
        catalogo={catalogo_processos}
        opcoesExecucao={opcoes.tipos_execucao}
        opcoesBaseTempo={opcoes.bases_tempo}
        salvando={salvando}
        onSalvar={handleSalvarEtapa}
        onFechar={() => {
          setEtapaModalAberto(false)
          setEtapaEditando(null)
        }}
      />

      <ModelosRotaDrawer
        aberto={modelosAberto}
        modelos={modelos_rota}
        catalogo={catalogo_processos}
        opcoesAplicacao={opcoes.tipos_aplicacao_modelo}
        opcoesExecucao={opcoes.tipos_execucao}
        opcoesBaseTempo={opcoes.bases_tempo}
        alvoTipo={entidade.alvo_tipo}
        alvoId={entidade.alvo_id}
        itemAtualTemEtapas={etapas.length > 0}
        salvando={salvando}
        onAplicarModelo={handleAplicarModelo}
        onCriarModelo={handleCriarModelo}
        onFechar={() => setModelosAberto(false)}
      />

      <NovoProcessoCatalogoModal
        aberto={novoCatalogoAberto}
        opcoesCategorias={opcoes.categorias_processo}
        opcoesExecucao={opcoes.tipos_execucao}
        opcoesBaseTempo={opcoes.bases_tempo}
        salvando={salvando}
        onCriar={handleCriarProcessoCatalogo}
        onFechar={() => setNovoCatalogoAberto(false)}
      />
    </div>
  )
}
