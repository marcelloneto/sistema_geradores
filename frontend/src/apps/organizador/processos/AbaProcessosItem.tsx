import React, { useCallback, useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2, Wrench } from 'lucide-react'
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
import { ConfiguracaoRotaCard } from './ConfiguracaoRotaCard'
import { EtapaRotaFormModal } from './EtapaRotaFormModal'
import { ListaEtapasRota } from './ListaEtapasRota'
import { ModelosRotaDrawer } from './ModelosRotaDrawer'
import { NovoProcessoCatalogoModal } from './NovoProcessoCatalogoModal'
import { ResumoTemposRota } from './ResumoTemposRota'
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

  const [modoFornecimento, setModoFornecimento] = useState<ModoFornecimento>('com_processos')
  const [tipoItemProjeto, setTipoItemProjeto] = useState<TipoItemProjeto>('peca')
  const [quantidadeRef, setQuantidadeRef] = useState('1')
  const [observacoes, setObservacoes] = useState('')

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

      <ConfiguracaoRotaCard
        modoFornecimento={modoFornecimento}
        setModoFornecimento={setModoFornecimento}
        tipoItemProjeto={tipoItemProjeto}
        setTipoItemProjeto={setTipoItemProjeto}
        quantidadeRef={quantidadeRef}
        setQuantidadeRef={setQuantidadeRef}
        observacoes={observacoes}
        setObservacoes={setObservacoes}
        tiposItemOpcoes={opcoes.tipos_item_projeto}
        configAlterada={configAlterada}
        salvando={salvando}
        onSalvarConfig={handleSalvarConfig}
      />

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
          <ResumoTemposRota resumo={resumo} />

          <ListaEtapasRota
            etapas={etapas}
            quantidadeReferencia={resumo.quantidade_referencia}
            totalModelos={modelos_rota.length}
            podeGerenciarCatalogo={permissoes.pode_gerenciar_catalogo}
            urlAdminCatalogo={permissoes.url_admin_catalogo}
            salvando={salvando}
            onAbrirNovoCatalogo={() => setNovoCatalogoAberto(true)}
            onAbrirModelos={() => setModelosAberto(true)}
            onAdicionarEtapa={() => {
              setEtapaEditando(null)
              setEtapaModalAberto(true)
            }}
            onEditarEtapa={(etapa) => {
              setEtapaEditando(etapa)
              setEtapaModalAberto(true)
            }}
            onRemoverEtapa={handleRemoverEtapa}
            onMoverEtapa={handleMoverEtapa}
            onMudarStatusEtapa={handleMudarStatusEtapa}
          />
        </>
      )}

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
