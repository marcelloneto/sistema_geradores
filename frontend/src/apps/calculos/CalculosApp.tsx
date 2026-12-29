import { useCallback, useEffect, useRef, useState } from 'react'
import { useAvisoSaida } from '../../utils/useAvisoSaida'
import {
  ArrowLeft,
  Calculator,
  CheckCircle2,
  ExternalLink,
  Factory,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  LayoutGrid,
  Layers,
  Loader2,
  RefreshCw,
} from 'lucide-react'
import { BobinagemCalculosView } from './BobinagemCalculosView'
import { fmt2 } from './CardDimensoesBarra'
import { EditarParametrosMaterialModal } from './EditarParametrosMaterialModal'
import { FabricacaoEtapasView } from './FabricacaoEtapasView'
import { PendenciasCalculo, calcularChavesPendencias } from './PendenciasCalculo'
import { QuantidadeLoteCalculo } from './QuantidadeLoteCalculo'
import { ResumoConsolidadoLista } from './ResumoConsolidadoLista'
import { SimulacaoPanel } from './SimulacaoPanel'
import type {
  CalculosPayload,
  LotePayloadRequest,
  PendenciaItem,
  SecaoCalculos,
} from './types'

function normalizarSecao(secao: SecaoCalculos | undefined): 'consolidado' | 'fabricacao' | 'bobinagem' {
  if (secao === 'bobinagem') return 'bobinagem'
  if (secao === 'fabricacao' || secao === 'condutor' || secao === 'isolacao' || secao === 'pintura') {
    return 'fabricacao'
  }
  return 'consolidado'
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

function preservarReferenciasEquivalentes(
  anterior: CalculosPayload,
  novo: CalculosPayload,
): CalculosPayload {
  const mesmaSimulacao =
    JSON.stringify(anterior.simulacao) === JSON.stringify(novo.simulacao)
  const loteAnterior = anterior.lote ?? anterior.calculos?.lote ?? null
  const loteNovo = novo.lote ?? novo.calculos?.lote ?? null
  const mesmoLote = JSON.stringify(loteAnterior) === JSON.stringify(loteNovo)
  if (!mesmaSimulacao && !mesmoLote) return novo
  return {
    ...novo,
    simulacao: mesmaSimulacao ? anterior.simulacao : novo.simulacao,
    lote: mesmoLote ? loteAnterior : novo.lote,
  }
}

interface PendenciaSelecionadaEdicao {
  pendencia: PendenciaItem
  chaveLinha: string
}

interface Props {
  initialData: CalculosPayload
}

export function CalculosApp({ initialData }: Props) {
  const [payload, setPayload] = useState<CalculosPayload>(initialData)
  const [secao, setSecao] = useState<'consolidado' | 'fabricacao' | 'bobinagem'>(
    normalizarSecao(initialData.secao_inicial),
  )
  const [pendenciasAbertas, setPendenciasAbertas] = useState(false)
  const [carregando, setCarregando] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const [loteErrosCampos, setLoteErrosCampos] = useState<Record<string, string>>({})
  const [loteEditando, setLoteEditando] = useState(false)
  const [simulacaoEditando, setSimulacaoEditando] = useState(false)
  useAvisoSaida(loteEditando || simulacaoEditando || carregando)
  const [pendenciaEmEdicao, setPendenciaEmEdicao] = useState<PendenciaSelecionadaEdicao | null>(null)
  const [recalculoPendente, setRecalculoPendente] = useState(false)
  const [erroRecalculo, setErroRecalculo] = useState<string | null>(null)

  const [osNumero, setOsNumero] = useState(initialData.ordem_selecionada?.numero || '')
  const osAtivaRef = useRef<string>(initialData.ordem_selecionada?.numero || '')
  const seqRequisicaoRef = useRef<number>(0)
  const togglePendenciasBtnRef = useRef<HTMLButtonElement | null>(null)
  const botoesLinhaRefs = useRef<Map<string, HTMLButtonElement>>(new Map())
  const tituloSecaoRef = useRef<HTMLHeadingElement | null>(null)
  const focoAposFecharRef = useRef<{
    chaveLinha: string
    lado: string
    item: string
    materialId: number
  } | null>(null)

  const csrfToken = getCookie('csrftoken') || payload.csrf_token

  const registrarBotaoLinhaRef = useCallback(
    (chave: string, el: HTMLButtonElement | null) => {
      if (el) botoesLinhaRefs.current.set(chave, el)
      else botoesLinhaRefs.current.delete(chave)
    },
    [],
  )

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 3500)
    return () => window.clearTimeout(t)
  }, [toast])

  useEffect(() => {
    if (pendenciaEmEdicao !== null || carregando || !focoAposFecharRef.current) return
    const alvo = focoAposFecharRef.current
    focoAposFecharRef.current = null

    const id = window.requestAnimationFrame(() => {
      const pendenciasAtuais: PendenciaItem[] = payload.calculos?.pendencias || []
      const chavesAtuais = calcularChavesPendencias(pendenciasAtuais)

      const botaoExato = botoesLinhaRefs.current.get(alvo.chaveLinha)
      if (botaoExato && document.contains(botaoExato)) {
        botaoExato.focus()
        return
      }

      const idxEquivalente = pendenciasAtuais.findIndex(
        (p) =>
          p.lado === alvo.lado &&
          p.item === alvo.item &&
          p.edicao_material?.material_id === alvo.materialId,
      )
      if (idxEquivalente >= 0) {
        const botaoEquiv = botoesLinhaRefs.current.get(chavesAtuais[idxEquivalente])
        if (botaoEquiv && document.contains(botaoEquiv)) {
          botaoEquiv.focus()
          return
        }
      }

      if (pendenciasAtuais.length > 0 && togglePendenciasBtnRef.current) {
        togglePendenciasBtnRef.current.focus()
        return
      }

      tituloSecaoRef.current?.focus()
    })

    return () => window.cancelAnimationFrame(id)
  }, [pendenciaEmEdicao, carregando, payload])

  function urlDaOperacao(url: string, parametros: Record<string, string>): string {
    const destino = new URL(url, window.location.origin)
    for (const [chave, valor] of Object.entries(parametros)) destino.searchParams.set(chave, valor)
    return destino.pathname + destino.search
  }

  function trocarSecao(novaSecao: typeof secao) {
    setSecao(novaSecao)
    if (payload.em_projeto) {
      const url = new URL(window.location.href)
      url.searchParams.set('secao', novaSecao)
      window.history.replaceState(window.history.state, '', url)
      for (const link of document.querySelectorAll<HTMLAnchorElement>('[data-projeto-maquina]')) {
        link.href = urlDaOperacao(link.href, { secao: novaSecao })
      }
    }
  }

  async function selecionarProjeto(novoNumeroOs: string) {
    if ((loteEditando || simulacaoEditando) && !window.confirm('Descartar alterações antes de trocar de OS?')) return
    const seq = ++seqRequisicaoRef.current
    osAtivaRef.current = novoNumeroOs
    setOsNumero(novoNumeroOs)
    setPendenciaEmEdicao(null)
    setRecalculoPendente(false)
    setErroRecalculo(null)
    setCarregando(true)
    try {
      const url = urlDaOperacao(payload.urls.api_compilar, { os: novoNumeroOs, secao })
      const resp = await fetch(url, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== novoNumeroOs) {
        return
      }
      setPayload(data)
      const osConfirmada = data.ordem_selecionada?.numero || ''
      osAtivaRef.current = osConfirmada
      setOsNumero(osConfirmada)
      setLoteErrosCampos({})
      setLoteEditando(false)

      // Mantém URL sincronizada sem recarregar a página
      const nextUrl = new URL(window.location.href)
      if (novoNumeroOs) nextUrl.searchParams.set('os', novoNumeroOs)
      else nextUrl.searchParams.delete('os')
      window.history.replaceState({}, '', nextUrl.toString())
    } catch {
      if (seq === seqRequisicaoRef.current) {
        const anterior = payload.ordem_selecionada?.numero || ''
        osAtivaRef.current = anterior
        setOsNumero(anterior)
        setToast('Erro ao carregar cálculos da OS selecionada.')
      }
    } finally {
      if (seq === seqRequisicaoRef.current) {
        setCarregando(false)
      }
    }
  }

  async function recalcularOsAtual(origem: 'pos_salvamento' | 'retentativa' | 'conflito' | 'manual') {
    const osAlvo = osAtivaRef.current || osNumero || payload.ordem_selecionada?.numero || ''
    if (!osAlvo) return
    const aguardaRecalculoMaterial = origem === 'pos_salvamento' || origem === 'retentativa' || recalculoPendente

    const seq = ++seqRequisicaoRef.current
    setCarregando(true)
    setErroRecalculo(null)
    try {
      const url = urlDaOperacao(payload.urls.api_compilar, { os: osAlvo, secao })
      const resp = await fetch(url, {
        method: 'GET',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: { Accept: 'application/json' },
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== osAlvo) {
        return
      }
      setPayload((anterior) => preservarReferenciasEquivalentes(anterior, data))
      setRecalculoPendente(false)
      setErroRecalculo(null)
      if (origem === 'manual') {
        setToast(data.calculos?.status === 'ok'
          ? 'Cálculos atualizados.'
          : 'Dados atualizados. Confira as pendências do cálculo.')
      } else if (aguardaRecalculoMaterial) {
        setToast('Material atualizado e cálculos recalculados.')
      } else {
        setToast('Lista de pendências atualizada com o cadastro atual.')
      }
    } catch (err) {
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== osAlvo) {
        return
      }
      const detalhe = err instanceof Error ? err.message : 'Falha de comunicação'
      if (aguardaRecalculoMaterial) {
        setRecalculoPendente(true)
        setErroRecalculo(detalhe)
      }
      if (origem === 'manual') {
        setToast('Não foi possível atualizar os cálculos. Os resultados anteriores foram mantidos.')
      } else if (!aguardaRecalculoMaterial) {
        setToast('Não foi possível atualizar a lista de pendências agora.')
      }
    } finally {
      if (seq === seqRequisicaoRef.current) {
        setCarregando(false)
      }
    }
  }

  function abrirEdicaoMaterial(pendencia: PendenciaItem, chaveLinha: string) {
    if (!pendencia.edicao_material) return
    focoAposFecharRef.current = {
      chaveLinha,
      lado: pendencia.lado,
      item: pendencia.item,
      materialId: pendencia.edicao_material.material_id,
    }
    setPendenciaEmEdicao({ pendencia, chaveLinha })
  }

  function fecharEdicaoMaterial() {
    setPendenciaEmEdicao(null)
  }

  async function concluirEdicaoMaterialSalvo() {
    setCarregando(true)
    setPendenciaEmEdicao(null)
    await recalcularOsAtual('pos_salvamento')
  }

  async function atualizarPendenciasAposConflito() {
    setCarregando(true)
    setPendenciaEmEdicao(null)
    await recalcularOsAtual('conflito')
  }

  async function aplicarSimulacao(alteracoes: Record<string, string>) {
    if (!osNumero) return
    const osAlvo = osNumero
    const seq = ++seqRequisicaoRef.current
    setCarregando(true)
    try {
      const resp = await fetch(urlDaOperacao(payload.urls.api_compilar, { secao }), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          os: osAlvo,
          ...alteracoes,
        }),
      })
      const data = await resp.json()
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== osAlvo) return
      if (!resp.ok) {
        setToast(data?.erro || 'Não foi possível aplicar a simulação.')
        return
      }
      const novoPayload = data as CalculosPayload
      setPayload(novoPayload)
      const osConfirmada = novoPayload.ordem_selecionada?.numero || ''
      osAtivaRef.current = osConfirmada
      setOsNumero(osConfirmada)
      setLoteErrosCampos({})
      setRecalculoPendente(false)
      setErroRecalculo(null)
      setToast('Simulação recalculada em tempo real.')
    } catch {
      if (seq === seqRequisicaoRef.current) {
        setToast('Não foi possível aplicar a simulação.')
      }
    } finally {
      if (seq === seqRequisicaoRef.current) {
        setCarregando(false)
      }
    }
  }

  async function aplicarLote(lotePayload: LotePayloadRequest) {
    if (!osNumero) return
    const osAlvo = osNumero
    const seq = ++seqRequisicaoRef.current
    setCarregando(true)
    setLoteErrosCampos({})
    try {
      const resp = await fetch(urlDaOperacao(payload.urls.api_compilar, { secao }), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          os: osAlvo,
          lote: lotePayload,
        }),
      })
      const data = await resp.json()
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== osAlvo) return
      if (!resp.ok) {
        if (data?.erros_campos && typeof data.erros_campos === 'object') {
          setLoteErrosCampos(data.erros_campos)
        }
        setToast(data?.erro || 'Não foi possível aplicar a quantidade informada.')
        return
      }
      const novoPayload = data as CalculosPayload
      setPayload(novoPayload)
      const osConfirmada = novoPayload.ordem_selecionada?.numero || ''
      osAtivaRef.current = osConfirmada
      setOsNumero(osConfirmada)
      setLoteErrosCampos({})
      setLoteEditando(false)
      setRecalculoPendente(false)
      setErroRecalculo(null)
      setToast(
        lotePayload === null
          ? 'Quantidade restaurada para o padrão cadastrado na máquina.'
          : 'Quantidade do lote aplicada e cálculos atualizados.',
      )
    } catch {
      if (seq === seqRequisicaoRef.current) {
        setToast('Não foi possível aplicar a quantidade informada.')
      }
    } finally {
      if (seq === seqRequisicaoRef.current) {
        setCarregando(false)
      }
    }
  }

  async function restaurarLoteMaquina() {
    await aplicarLote(null)
  }

  async function resetarSimulacao() {
    if (!osNumero) return
    const osAlvo = osNumero
    const seq = ++seqRequisicaoRef.current
    setCarregando(true)
    try {
      const resp = await fetch(urlDaOperacao(payload.urls.api_compilar, { secao }), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({ os: osAlvo, reset: true }),
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      if (seq !== seqRequisicaoRef.current || osAtivaRef.current !== osAlvo) return
      setPayload(data)
      const osConfirmada = data.ordem_selecionada?.numero || ''
      osAtivaRef.current = osConfirmada
      setOsNumero(osConfirmada)
      setLoteErrosCampos({})
      setLoteEditando(false)
      setRecalculoPendente(false)
      setErroRecalculo(null)
      setToast('Parâmetros restaurados para o cadastro original da máquina.')
    } catch {
      if (seq === seqRequisicaoRef.current) {
        setToast('Não foi possível restaurar os parâmetros.')
      }
    } finally {
      if (seq === seqRequisicaoRef.current) {
        setCarregando(false)
      }
    }
  }

  const { ordem_selecionada, maquina, calculos, opcoes, simulacao } = payload
  const lote = payload.lote ?? calculos?.lote ?? null
  const calcOk = Boolean(calculos && calculos.status === 'ok')
  const exportarBloqueado =
    carregando || recalculoPendente || Boolean(lote?.invalido) || loteEditando || simulacaoEditando
  const motivoExportarBloqueado = carregando
    ? 'Aguarde o recálculo terminar antes de exportar.'
    : recalculoPendente
      ? 'Recalcule a OS para atualizar os resultados após a alteração do material antes de exportar.'
      : lote?.invalido
        ? 'Aplique uma nova quantidade ou volte ao padrão da máquina antes de exportar.'
        : loteEditando
          ? 'Aplique a quantidade em edição antes de exportar para manter os arquivos alinhados à tela.'
          : simulacaoEditando
            ? 'Aplique os ajustes da simulação antes de exportar.'
            : undefined
  const pendencias: PendenciaItem[] = calculos?.pendencias || []
  const isMultiespira = Boolean(calculos?.is_multiespira)

  const inputBase =
    'w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 transition focus:border-amber-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20'

  const menuSecoes: { id: 'consolidado' | 'fabricacao' | 'bobinagem'; label: string; Icon: typeof LayoutGrid }[] = [
    { id: 'consolidado', label: 'Resumo Consolidado', Icon: LayoutGrid },
    { id: 'fabricacao', label: 'Fabricação (16 Etapas)', Icon: Factory },
    { id: 'bobinagem', label: 'Bobinagem', Icon: Layers },
  ]
  const tituloSecaoAtual =
    menuSecoes.find((item) => item.id === secao)?.label || 'Resumo Consolidado'

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-amber-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-amber-400/10" />
        <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-amber-400/30 bg-amber-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-amber-200">
                <span className="h-2 w-2 rounded-full bg-amber-400 shadow-[0_0_8px_#fbbf24]" />
                Motor de Engenharia • React + Compilador Python
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Calculator className="h-7 w-7 text-amber-400" />
                Cálculos Personalizados
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Simule condutores, isolações, folga de ranhura e coeficiente de segurança em tempo real.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              {ordem_selecionada && maquina && (
                <button
                  type="button"
                  disabled={carregando || loteEditando || simulacaoEditando}
                  onClick={() => void recalcularOsAtual('manual')}
                  title="Recalcular com os dados salvos da máquina e dos materiais"
                  className="inline-flex items-center gap-2 rounded-xl border border-amber-300/45 bg-amber-500/15 px-4 py-2.5 text-sm font-semibold text-amber-50 transition hover:bg-amber-500/25 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <RefreshCw aria-hidden="true" className="h-4 w-4" />
                  Atualizar cálculos
                </button>
              )}
              {maquina && !initialData.em_janela && (
                <a
                  href={maquina.prontuario_url}
                  target={payload.em_projeto ? undefined : '_blank'}
                  rel={payload.em_projeto ? undefined : 'noreferrer'}
                  className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400"
                >
                  <ExternalLink className="h-4 w-4" />
                  Prontuário ({maquina.numero_serie})
                </a>
              )}
              {ordem_selecionada && calcOk && [
                { url: payload.urls.exportar_materiais, Icon: FileSpreadsheet, label: 'Exportar Excel' },
                { url: payload.urls.exportar_resultados_pdf, Icon: FileText, label: 'Exportar PDF' },
              ].map(({ url, Icon, label }) => (
                <a
                  key={url}
                  href={urlDaOperacao(url, { os: ordem_selecionada.numero })}
                  aria-disabled={exportarBloqueado}
                  title={motivoExportarBloqueado}
                  onClick={(event) => {
                    if (exportarBloqueado) {
                      event.preventDefault()
                      if (motivoExportarBloqueado) setToast(motivoExportarBloqueado)
                    }
                  }}
                  className={`inline-flex items-center gap-2 rounded-xl border border-emerald-300/30 bg-emerald-400/15 px-4 py-2.5 text-sm font-semibold text-emerald-100 transition ${exportarBloqueado ? 'cursor-not-allowed opacity-50' : 'hover:bg-emerald-400/25'}`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </a>
              ))}
              {!payload.em_projeto && <a
                href={payload.urls.portal_home}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/15"
              >
                <ArrowLeft className="h-4 w-4" />
                Voltar ao Portal
              </a>}
            </div>
          </div>
        </div>
      </header>

      {/* Conteúdo Principal */}
      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-14 sm:px-6 lg:px-8">
        {/* Seletor de Projeto / OS */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="flex flex-wrap items-end justify-between gap-3">
            {!payload.em_projeto && (
              <div className="min-w-[260px] flex-1">
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Projeto / Ordem de Serviço
                </label>
                <select
                  value={osNumero}
                  disabled={carregando}
                  onChange={(e) => selecionarProjeto(e.target.value)}
                  className={inputBase}
                >
                  <option value="">Selecione um projeto / OS...</option>
                  {payload.ordens.map((o) => (
                    <option key={o.id} value={o.numero}>
                      {o.numero}
                      {o.nome ? ` - ${o.nome}` : ''} — {o.cliente}
                      {o.maquina_serie ? ` — ${o.maquina_serie}` : ''}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {carregando && (
              <div className="inline-flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800">
                <Loader2 className="h-4 w-4 animate-spin" />
                Compilando cálculos...
              </div>
            )}

            {maquina && !carregando && (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-lg bg-slate-100 px-3 py-2 font-semibold text-slate-700">
                  {calculos?.tipo || 'Configuração da Máquina'}
                </span>
                {calculos?.quantidade_barras_considerada && (
                  <span className="rounded-lg bg-blue-50 px-3 py-2 font-mono font-bold text-blue-700">
                    {calculos.quantidade_barras_considerada}{' '}
                    {isMultiespira ? 'bobinas' : 'barras'}
                    {lote?.modo === 'simulado' ? ' (lote simulado)' : ''}
                  </span>
                )}
                <span className="rounded-lg bg-amber-50 px-3 py-2 font-mono font-bold text-amber-800">
                  Coef. Seg.: {fmt2(simulacao.coeficiente_seguranca)}×
                </span>
              </div>
            )}
          </div>

          {ordem_selecionada && maquina && calcOk && lote && (
            <QuantidadeLoteCalculo
              lote={lote}
              osNumero={osNumero || ordem_selecionada.numero}
              carregando={carregando}
              errosServidor={loteErrosCampos}
              onAplicar={aplicarLote}
              onUsarPadraoMaquina={restaurarLoteMaquina}
              onEdicaoPendenteChange={setLoteEditando}
            />
          )}
        </section>

        {/* Layout Sidebar de Seções + Painel de Cálculos */}
        <div className={payload.em_projeto ? 'space-y-3' : 'grid grid-cols-1 gap-5 lg:grid-cols-12'}>
          {/* Sidebar */}
          <aside className={payload.em_projeto ? undefined : 'lg:col-span-3 xl:col-span-2'}>
            <div className={`rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm ${payload.em_projeto ? '' : 'lg:sticky lg:top-4'}`}>
              <div className="mb-2.5 px-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Seções de Cálculo
              </div>
              <nav aria-label="Seções de Cálculo" className={`flex gap-1.5 overflow-x-auto pb-1 ${payload.em_projeto ? '' : 'lg:flex-col lg:overflow-visible lg:pb-0'}`}>
                {menuSecoes.map((item) => {
                  const IconComp = item.Icon
                  const ativo = secao === item.id
                  return (
                    <button
                      key={item.id}
                      type="button"
                      aria-pressed={ativo}
                      onClick={() => trocarSecao(item.id)}
                      className={`flex shrink-0 items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-xs font-semibold transition ${
                        ativo
                          ? 'bg-amber-500 text-slate-950 shadow-xs'
                          : 'text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      <IconComp className="h-4 w-4 shrink-0" />
                      <span>{item.label}</span>
                    </button>
                  )
                })}
              </nav>
            </div>
          </aside>

          {/* Área de Resultados */}
          <div className="space-y-5 lg:col-span-9 xl:col-span-10">
            {!ordem_selecionada ? (
              <div className="rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm">
                <FolderOpen className="mx-auto h-10 w-10 text-amber-500" />
                <h2 className="mt-3 text-base font-bold text-slate-900">
                  Nenhum projeto selecionado
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Selecione uma Ordem de Serviço acima para carregar os cálculos da máquina.
                </p>
              </div>
            ) : !maquina ? (
              <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm font-medium text-amber-900">
                A Ordem de Serviço <strong>{ordem_selecionada.numero}</strong> não possui máquina vinculada.
              </div>
            ) : (
              <>
                <h2
                  ref={tituloSecaoRef}
                  tabIndex={-1}
                  className="sr-only focus:not-sr-only focus:inline-block focus:rounded-lg focus:bg-white focus:px-3 py-1.5 focus:text-sm focus:font-bold focus:text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
                >
                  {tituloSecaoAtual}
                </h2>

                {/* Alerta recolhível de Pendências */}
                <PendenciasCalculo
                  pendencias={pendencias}
                  abertas={pendenciasAbertas}
                  onToggle={() => setPendenciasAbertas((v) => !v)}
                  onEditarMaterial={abrirEdicaoMaterial}
                  recalculoPendente={recalculoPendente}
                  recalculando={carregando}
                  erroRecalculo={erroRecalculo}
                  onTentarRecalcular={() => recalcularOsAtual('retentativa')}
                  toggleButtonRef={togglePendenciasBtnRef}
                  registrarBotaoLinhaRef={registrarBotaoLinhaRef}
                />

                {/* Painel recolhível de Simulação Temporária (alinhado ao app atual) */}
                <SimulacaoPanel
                  simulacao={simulacao}
                  opcoes={opcoes}
                  calculos={calculos}
                  impregnacao={payload.impregnacao ?? calculos?.impregnacao ?? null}
                  apiSelecaoUrl={payload.urls.api_selecao_material}
                  isMultiespira={isMultiespira}
                  carregando={carregando}
                  onEdicaoPendenteChange={setSimulacaoEditando}
                  onSimular={aplicarSimulacao}
                  onResetar={resetarSimulacao}
                />

                {!calcOk ? (
                  <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm font-medium text-amber-900">
                    {calculos?.mensagem ||
                      'Não foi possível compilar os cálculos para esta máquina. Verifique os dados do estator, geometria e materiais.'}
                  </div>
                ) : (
                  <>
                    {/* ==================== SEÇÃO 1: RESUMO CONSOLIDADO ==================== */}
                    {secao === 'consolidado' && (
                      <ResumoConsolidadoLista
                        calculos={calculos || {}}
                        isMultiespira={isMultiespira}
                        coeficienteSeguranca={simulacao.coeficiente_seguranca}
                        ferramentas={payload.ferramentas_fabricacao}
                        materiaisReferencia={payload.materiais_referencia}
                      />
                    )}

                    {/* ==================== SEÇÃO 2: FABRICAÇÃO (16 ETAPAS + FERRAMENTAS) ==================== */}
                    {secao === 'fabricacao' && (
                      <FabricacaoEtapasView
                        calculos={calculos || {}}
                        isMultiespira={isMultiespira}
                        ferramentas={payload.ferramentas_fabricacao}
                        materiaisReferencia={payload.materiais_referencia}
                      />
                    )}

                    {/* ==================== SEÇÃO 3: BOBINAGEM (MATERIAIS RESTANTES) ==================== */}
                    {secao === 'bobinagem' && (
                      <BobinagemCalculosView
                        calculos={calculos || {}}
                        isMultiespira={isMultiespira}
                        materiaisReferencia={payload.materiais_referencia}
                      />
                    )}
                  </>
                )}
              </>
            )}
          </div>
        </div>
      </main>

      {pendenciaEmEdicao && pendenciaEmEdicao.pendencia.edicao_material && (
        <EditarParametrosMaterialModal
          pendencia={pendenciaEmEdicao.pendencia}
          csrfToken={csrfToken}
          onFechar={fecharEdicaoMaterial}
          onSalvoComSucesso={concluirEdicaoMaterialSalvo}
          onAtualizarPendencias={atualizarPendenciasAposConflito}
        />
      )}

      {toast && (
        <div role="status" className="fixed bottom-5 right-5 z-50">
          <div className="flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-xs font-semibold text-white shadow-lg">
            <CheckCircle2 className="h-4 w-4 text-amber-400" />
            <span>{toast}</span>
          </div>
        </div>
      )}
    </div>
  )
}
