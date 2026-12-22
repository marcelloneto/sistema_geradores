import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Calculator,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Factory,
  FileSpreadsheet,
  FolderOpen,
  LayoutGrid,
  Layers,
  Loader2,
} from 'lucide-react'
import { BobinagemCalculosView } from './BobinagemCalculosView'
import { fmt2 } from './CardDimensoesBarra'
import { FabricacaoEtapasView } from './FabricacaoEtapasView'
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

  const [osNumero, setOsNumero] = useState(initialData.ordem_selecionada?.numero || '')

  const csrfToken = getCookie('csrftoken') || payload.csrf_token

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 3500)
    return () => window.clearTimeout(t)
  }, [toast])

  async function selecionarProjeto(novoNumeroOs: string) {
    setOsNumero(novoNumeroOs)
    setCarregando(true)
    try {
      const url = novoNumeroOs
        ? `${payload.urls.api_compilar}?os=${encodeURIComponent(novoNumeroOs)}`
        : payload.urls.api_compilar
      const resp = await fetch(url, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      setPayload(data)
      setOsNumero(data.ordem_selecionada?.numero || '')
      setLoteErrosCampos({})
      setLoteEditando(false)

      // Mantém URL sincronizada sem recarregar a página
      const nextUrl = new URL(window.location.href)
      if (novoNumeroOs) nextUrl.searchParams.set('os', novoNumeroOs)
      else nextUrl.searchParams.delete('os')
      window.history.replaceState({}, '', nextUrl.toString())
    } catch {
      setToast('Erro ao carregar cálculos da OS selecionada.')
    } finally {
      setCarregando(false)
    }
  }

  async function aplicarSimulacao(alteracoes: Record<string, string>) {
    if (!osNumero) return
    setCarregando(true)
    try {
      const resp = await fetch(payload.urls.api_compilar, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          os: osNumero,
          ...alteracoes,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast(data?.erro || 'Não foi possível aplicar a simulação.')
        return
      }
      setPayload(data as CalculosPayload)
      setOsNumero((data as CalculosPayload).ordem_selecionada?.numero || '')
      setLoteErrosCampos({})
      setToast('Simulação recalculada em tempo real.')
    } catch {
      setToast('Não foi possível aplicar a simulação.')
    } finally {
      setCarregando(false)
    }
  }

  async function aplicarLote(lotePayload: LotePayloadRequest) {
    if (!osNumero) return
    setCarregando(true)
    setLoteErrosCampos({})
    try {
      const resp = await fetch(payload.urls.api_compilar, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          os: osNumero,
          lote: lotePayload,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        if (data?.erros_campos && typeof data.erros_campos === 'object') {
          setLoteErrosCampos(data.erros_campos)
        }
        setToast(data?.erro || 'Não foi possível aplicar a quantidade informada.')
        return
      }
      setPayload(data as CalculosPayload)
      setOsNumero((data as CalculosPayload).ordem_selecionada?.numero || '')
      setLoteErrosCampos({})
      setLoteEditando(false)
      setToast(
        lotePayload === null
          ? 'Quantidade restaurada para o padrão cadastrado na máquina.'
          : 'Quantidade do lote aplicada e cálculos atualizados.',
      )
    } catch {
      setToast('Não foi possível aplicar a quantidade informada.')
    } finally {
      setCarregando(false)
    }
  }

  async function restaurarLoteMaquina() {
    await aplicarLote(null)
  }

  async function resetarSimulacao() {
    if (!osNumero) return
    setCarregando(true)
    try {
      const resp = await fetch(payload.urls.api_compilar, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({ os: osNumero, reset: true }),
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      setPayload(data)
      setOsNumero(data.ordem_selecionada?.numero || '')
      setLoteErrosCampos({})
      setLoteEditando(false)
      setToast('Parâmetros restaurados para o cadastro original da máquina.')
    } catch {
      setToast('Não foi possível restaurar os parâmetros.')
    } finally {
      setCarregando(false)
    }
  }

  const { ordem_selecionada, maquina, calculos, opcoes, simulacao } = payload
  const lote = payload.lote ?? calculos?.lote ?? null
  const calcOk = Boolean(calculos && calculos.status === 'ok')
  const exportarBloqueado = carregando || Boolean(lote?.invalido) || loteEditando
  const motivoExportarBloqueado = carregando
    ? 'Aguarde o recálculo terminar antes de exportar.'
    : lote?.invalido
      ? 'Aplique uma nova quantidade ou volte ao padrão da máquina antes de exportar.'
      : loteEditando
        ? 'Aplique a quantidade em edição antes de exportar para manter a planilha alinhada à tela.'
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
              {maquina && (
                <a
                  href={maquina.prontuario_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-sm transition hover:bg-amber-400"
                >
                  <ExternalLink className="h-4 w-4" />
                  Prontuário ({maquina.numero_serie})
                </a>
              )}
              {ordem_selecionada && calcOk && (
                <a
                  href={`${payload.urls.exportar_materiais}?os=${encodeURIComponent(osNumero || ordem_selecionada.numero)}`}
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
                  <FileSpreadsheet className="h-4 w-4" />
                  Exportar materiais
                </a>
              )}
              <a
                href={payload.urls.portal_home}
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
      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-14 sm:px-6 lg:px-8">
        {/* Seletor de Projeto / OS */}
        <section className="mb-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
          <div className="flex flex-wrap items-end justify-between gap-3">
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
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Sidebar */}
          <aside className="lg:col-span-3 xl:col-span-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm lg:sticky lg:top-4">
              <div className="mb-2.5 px-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Seções de Cálculo
              </div>
              <nav className="flex flex-row gap-1.5 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
                {menuSecoes.map((item) => {
                  const IconComp = item.Icon
                  const ativo = secao === item.id
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setSecao(item.id)}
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
                {/* Alerta recolhível de Pendências */}
                {calculos?.tem_pendencias && pendencias.length > 0 && (
                  <div className="overflow-hidden rounded-2xl border border-rose-200 bg-rose-50 shadow-xs">
                    <button
                      type="button"
                      onClick={() => setPendenciasAbertas((v) => !v)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-xs font-bold text-rose-800"
                    >
                      <span className="flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-rose-600" />
                        {pendencias.length} pendência(s) identificada(s) nos dados ou cadastro de materiais
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-rose-600 px-2.5 py-0.5 text-[11px] font-bold text-white">
                        {pendenciasAbertas ? 'Ocultar' : 'Ver detalhes'}
                        {pendenciasAbertas ? (
                          <ChevronUp className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronDown className="h-3.5 w-3.5" />
                        )}
                      </span>
                    </button>
                    {pendenciasAbertas && (
                      <div className="border-t border-rose-200 bg-white px-5 py-3 text-xs text-slate-700">
                        <ul className="list-disc space-y-1 pl-4">
                          {pendencias.map((p, idx) => (
                            <li key={idx}>
                              <strong>
                                [{p.lado} — {p.item}]:
                              </strong>{' '}
                              {p.motivo}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}

                {/* Painel recolhível de Simulação Temporária (alinhado ao app atual) */}
                <SimulacaoPanel
                  simulacao={simulacao}
                  opcoes={opcoes}
                  isMultiespira={isMultiespira}
                  carregando={carregando}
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

      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div className="flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-3 text-xs font-semibold text-white shadow-lg">
            <CheckCircle2 className="h-4 w-4 text-amber-400" />
            <span>{toast}</span>
          </div>
        </div>
      )}
    </div>
  )
}
