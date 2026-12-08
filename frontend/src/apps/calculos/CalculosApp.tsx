import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Calculator,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Droplets,
  ExternalLink,
  FolderOpen,
  LayoutGrid,
  Layers,
  Loader2,
  RotateCcw,
  Sliders,
  Zap,
} from 'lucide-react'
import { CardDimensoesBarra, fmt2, MetricBox } from './CardDimensoesBarra'
import type {
  CalculosPayload,
  CalculosResultado,
  CondutorDetalhe,
  PendenciaItem,
  SecaoCalculos,
} from './types'

type CamadaView = 'total' | 'fundo' | 'topo'

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

interface Props {
  initialData: CalculosPayload
}

export function CalculosApp({ initialData }: Props) {
  const [payload, setPayload] = useState<CalculosPayload>(initialData)
  const [secao, setSecao] = useState<SecaoCalculos>(initialData.secao_inicial || 'consolidado')
  const [camada, setCamada] = useState<CamadaView>('total')
  const [pendenciasAbertas, setPendenciasAbertas] = useState(false)
  const [carregando, setCarregando] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  // Estados locais do formulário de simulação
  const [osNumero, setOsNumero] = useState(initialData.ordem_selecionada?.numero || '')
  const [condFundoId, setCondFundoId] = useState(
    initialData.simulacao.condutor_fundo_id ? String(initialData.simulacao.condutor_fundo_id) : ''
  )
  const [condTopoId, setCondTopoId] = useState(
    initialData.simulacao.condutor_topo_id ? String(initialData.simulacao.condutor_topo_id) : ''
  )
  const isoSecundariaInicial = initialData.calculos?.is_multiespira
    ? initialData.simulacao.iso_panqueca_id
    : initialData.simulacao.iso_condutores_id
  const [isoCondId, setIsoCondId] = useState(
    isoSecundariaInicial ? String(isoSecundariaInicial) : '-1'
  )
  const [isoPrincId, setIsoPrincId] = useState(
    initialData.simulacao.iso_principal_id ? String(initialData.simulacao.iso_principal_id) : ''
  )
  const [folgaMm, setFolgaMm] = useState(String(initialData.simulacao.folga_ranhura_mm ?? 0))
  const [coefSeg, setCoefSeg] = useState(String(initialData.simulacao.coeficiente_seguranca ?? 1.1))
  const [sobrepPct, setSobrepPct] = useState(
    String(initialData.simulacao.sobreposicao_iso_principal_pct ?? 50)
  )

  const csrfToken = getCookie('csrftoken') || payload.csrf_token

  function sincronizarFormComPayload(novo: CalculosPayload) {
    setOsNumero(novo.ordem_selecionada?.numero || '')
    setCondFundoId(novo.simulacao.condutor_fundo_id ? String(novo.simulacao.condutor_fundo_id) : '')
    setCondTopoId(novo.simulacao.condutor_topo_id ? String(novo.simulacao.condutor_topo_id) : '')
    const isoSec = novo.calculos?.is_multiespira
      ? novo.simulacao.iso_panqueca_id
      : novo.simulacao.iso_condutores_id
    setIsoCondId(isoSec ? String(isoSec) : '-1')
    setIsoPrincId(novo.simulacao.iso_principal_id ? String(novo.simulacao.iso_principal_id) : '')
    setFolgaMm(String(novo.simulacao.folga_ranhura_mm ?? 0))
    setCoefSeg(String(novo.simulacao.coeficiente_seguranca ?? 1.1))
    setSobrepPct(String(novo.simulacao.sobreposicao_iso_principal_pct ?? 50))
  }

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 3500)
    return () => window.clearTimeout(t)
  }, [toast])

  async function selecionarProjeto(novoNumeroOs: string) {
    setOsNumero(novoNumeroOs)
    setCarregando(true)
    setCamada('total')
    try {
      const url = novoNumeroOs
        ? `${payload.urls.api_compilar}?os=${encodeURIComponent(novoNumeroOs)}`
        : payload.urls.api_compilar
      const resp = await fetch(url, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = (await resp.json()) as CalculosPayload
      setPayload(data)
      sincronizarFormComPayload(data)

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

  async function aplicarSimulacao(e: React.FormEvent) {
    e.preventDefault()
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
          condutor_fundo_id: condFundoId,
          condutor_topo_id: condTopoId,
          ...(payload.calculos?.is_multiespira
            ? { iso_panqueca_id: isoCondId }
            : { iso_condutores_id: isoCondId }),
          iso_principal_id: isoPrincId,
          folga_ranhura_mm: folgaMm,
          coeficiente_seguranca: coefSeg,
          sobreposicao_iso_principal_pct: sobrepPct,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast(data?.erro || 'Não foi possível aplicar a simulação.')
        return
      }
      setPayload(data as CalculosPayload)
      sincronizarFormComPayload(data as CalculosPayload)
      setToast('Simulação recalculada em tempo real.')
    } catch {
      setToast('Não foi possível aplicar a simulação.')
    } finally {
      setCarregando(false)
    }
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
      sincronizarFormComPayload(data)
      setToast('Parâmetros restaurados para o cadastro original da máquina.')
    } catch {
      setToast('Não foi possível restaurar os parâmetros.')
    } finally {
      setCarregando(false)
    }
  }

  const { ordem_selecionada, maquina, calculos, opcoes, simulacao } = payload
  const calcOk = Boolean(calculos && calculos.status === 'ok')
  const base: CalculosResultado | null = calculos?.fundo || calculos?.topo || null
  const cons: CalculosResultado = calculos?.consolidado || {}
  const pendencias: PendenciaItem[] = calculos?.pendencias || []
  const isMultiespira = Boolean(calculos?.is_multiespira)

  const inputBase =
    'w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 transition focus:border-amber-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20'

  const menuSecoes: { id: SecaoCalculos; label: string; Icon: typeof LayoutGrid }[] = [
    { id: 'consolidado', label: 'Resumo Consolidado', Icon: LayoutGrid },
    { id: 'condutor', label: 'Condutor & Geometria', Icon: Zap },
    { id: 'isolacao', label: 'Isolamento & Proteção', Icon: Layers },
    { id: 'pintura', label: 'Resinas, Tintas & Solda', Icon: Droplets },
  ]

  function renderDadosCondutor(cond: CondutorDetalhe | null | undefined) {
    if (!cond) return null
    return (
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
          Dados Técnicos do Condutor — {cond.nome}
        </div>
        <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
          <MetricBox label="Largura Cobre Nu" value={`${fmt2(cond.largura_mm)} mm`} />
          <MetricBox label="Altura Cobre Nu" value={`${fmt2(cond.altura_mm)} mm`} />
          <MetricBox label="Largura com Isolação" value={`${fmt2(cond.largura_isolacao_mm)} mm`} />
          <MetricBox label="Altura com Isolação" value={`${fmt2(cond.altura_isolacao_mm)} mm`} />
          <MetricBox label="Densidade" value={`${fmt2(cond.densidade_kg_m3)} kg/m³`} />
          <MetricBox
            label="Forma / Metal"
            value={`${cond.forma_display || '—'} • ${cond.material_display || '—'}`}
          />
        </div>
      </div>
    )
  }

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
                  </span>
                )}
                <span className="rounded-lg bg-amber-50 px-3 py-2 font-mono font-bold text-amber-800">
                  Coef. Seg.: {fmt2(simulacao.coeficiente_seguranca)}×
                </span>
              </div>
            )}
          </div>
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

                {/* Barra de Simulação (exibida em Condutor e Isolamento) */}
                {(secao === 'condutor' || secao === 'isolacao') && (
                  <form
                    onSubmit={aplicarSimulacao}
                    className="rounded-2xl border border-amber-200/80 bg-white p-4 shadow-sm"
                  >
                    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
                        <Sliders className="h-3.5 w-3.5" />
                        Simulação Temporária (não altera o cadastro da máquina)
                      </span>
                      <button
                        type="button"
                        disabled={carregando}
                        onClick={resetarSimulacao}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-100 disabled:opacity-50"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        Restaurar Padrão
                      </button>
                    </div>

                    {secao === 'condutor' ? (
                      <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
                        <div className={isMultiespira ? 'md:col-span-4' : 'md:col-span-3'}>
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            {isMultiespira ? 'Condutor da Bobina' : 'Condutor (Barra de Fundo)'}
                          </label>
                          <select
                            value={condFundoId}
                            onChange={(e) => setCondFundoId(e.target.value)}
                            className={inputBase}
                          >
                            <option value="">Selecione...</option>
                            {opcoes.condutores.map((c) => (
                              <option key={c.id} value={String(c.id)}>
                                {c.nome}
                              </option>
                            ))}
                          </select>
                        </div>

                        {!isMultiespira && (
                          <div className="md:col-span-3">
                            <label className="mb-1 block text-xs font-semibold text-slate-600">
                              Condutor (Barra de Topo)
                            </label>
                            <select
                              value={condTopoId}
                              onChange={(e) => setCondTopoId(e.target.value)}
                              className={inputBase}
                            >
                              <option value="">Mesmo da Barra de Fundo</option>
                              {opcoes.condutores.map((c) => (
                                <option key={c.id} value={String(c.id)}>
                                  {c.nome}
                                </option>
                              ))}
                            </select>
                          </div>
                        )}

                        <div className={isMultiespira ? 'md:col-span-3' : 'md:col-span-2'}>
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            {isMultiespira ? 'Isolação Entre Espiras' : 'Isolação Transposição'}
                          </label>
                          <select
                            value={isoCondId}
                            onChange={(e) => setIsoCondId(e.target.value)}
                            className={inputBase}
                          >
                            <option value="-1">Nenhum</option>
                            {opcoes.isolacoes_secundaria.map((iso) => (
                              <option key={iso.id} value={String(iso.id)}>
                                {iso.nome}
                              </option>
                            ))}
                          </select>
                          {(() => {
                            const chaveSec = isMultiespira ? 'iso_panqueca_id' : 'iso_condutores_id'
                            const leg = payload.simulacao.selecoes_legadas?.[chaveSec]
                            return leg ? (
                              <p className="mt-1 text-[11px] font-medium text-amber-700">
                                Seleção legada incompatível ({leg.nome}): selecione um material válido ou &ldquo;Nenhum&rdquo;.
                              </p>
                            ) : null
                          })()}
                        </div>

                        <div className="md:col-span-1">
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            Folga (mm)
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            min="0"
                            value={folgaMm}
                            onChange={(e) => setFolgaMm(e.target.value)}
                            className={inputBase}
                          />
                        </div>

                        <div className={isMultiespira ? 'md:col-span-2' : 'md:col-span-1'}>
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            Coef. Seg.
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            min="1"
                            value={coefSeg}
                            onChange={(e) => setCoefSeg(e.target.value)}
                            className={inputBase}
                          />
                        </div>

                        <div className="flex items-end md:col-span-2">
                          <button
                            type="submit"
                            disabled={carregando}
                            className="w-full rounded-xl bg-amber-500 px-4 py-2 text-sm font-bold text-slate-950 transition hover:bg-amber-400 disabled:opacity-60"
                          >
                            {carregando ? 'Calculando...' : 'Simular'}
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
                        <div className="md:col-span-5">
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            Isolação Principal (Prepreg)
                          </label>
                          <select
                            value={isoPrincId}
                            onChange={(e) => setIsoPrincId(e.target.value)}
                            className={inputBase}
                          >
                            <option value="">Selecione...</option>
                            {opcoes.isolacoes_principal.map((iso) => (
                              <option key={iso.id} value={String(iso.id)}>
                                {iso.nome}
                              </option>
                            ))}
                          </select>
                          {payload.simulacao.selecoes_legadas?.iso_principal_id && (
                            <p className="mt-1 text-[11px] font-medium text-amber-700">
                              Seleção legada incompatível (
                              {payload.simulacao.selecoes_legadas.iso_principal_id.nome}): substitua por um material válido.
                            </p>
                          )}
                        </div>

                        <div className="md:col-span-3">
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            Sobreposição Isolação Principal (%)
                          </label>
                          <input
                            type="number"
                            step="1"
                            min="0"
                            max="95"
                            value={sobrepPct}
                            onChange={(e) => setSobrepPct(e.target.value)}
                            className={inputBase}
                          />
                        </div>

                        <div className="md:col-span-2">
                          <label className="mb-1 block text-xs font-semibold text-slate-600">
                            Coef. Segurança
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            min="1"
                            value={coefSeg}
                            onChange={(e) => setCoefSeg(e.target.value)}
                            className={inputBase}
                          />
                        </div>

                        <div className="flex items-end md:col-span-2">
                          <button
                            type="submit"
                            disabled={carregando}
                            className="w-full rounded-xl bg-amber-500 px-4 py-2 text-sm font-bold text-slate-950 transition hover:bg-amber-400 disabled:opacity-60"
                          >
                            {carregando ? 'Calculando...' : 'Simular'}
                          </button>
                        </div>
                      </div>
                    )}
                  </form>
                )}

                {!calcOk ? (
                  <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm font-medium text-amber-900">
                    {calculos?.mensagem ||
                      'Não foi possível compilar os cálculos para esta máquina. Verifique os dados do estator, geometria e materiais.'}
                  </div>
                ) : (
                  <>
                    {/* ==================== SEÇÃO 1: RESUMO CONSOLIDADO ==================== */}
                    {secao === 'consolidado' && (
                      <div className="space-y-5">
                        {calculos?.barras_iguais ? (
                          <CardDimensoesBarra
                            res={base}
                            titulo="Dimensões Intermediárias da Barra (Fundo e Topo Idênticas)"
                            escopo="geral"
                          />
                        ) : (
                          <>
                            <CardDimensoesBarra
                              res={calculos?.fundo}
                              titulo="Dimensões Intermediárias — Barra de Fundo"
                              escopo="geral"
                            />
                            <CardDimensoesBarra
                              res={calculos?.topo}
                              titulo="Dimensões Intermediárias — Barra de Topo"
                              escopo="geral"
                            />
                          </>
                        )}

                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-3">
                            <h3 className="text-sm font-bold text-slate-900">Cobre e Condutores</h3>
                            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-mono text-xs font-bold text-blue-700">
                              Coef. Segurança: {fmt2(simulacao.coeficiente_seguranca)}×
                            </span>
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                            <MetricBox
                              label="Quantidade Total de Barras"
                              value={`${calculos?.quantidade_barras_considerada ?? 0} unidades`}
                            />
                            <MetricBox
                              label="Peso Total de Cobre (Calculado)"
                              value={`${fmt2(cons.peso_cobre_total_kg)} kg`}
                            />
                            <MetricBox
                              label="Peso Total de Cobre (Recomendado c/ Seg.)"
                              value={`${fmt2(cons.peso_cobre_total_margem_kg)} kg`}
                              highlight
                            />
                            <MetricBox
                              label="Densidade de Corrente"
                              value={`${fmt2(calculos?.eletrica?.densidade_corrente_a_mm2)} A/mm²`}
                            />
                            <MetricBox
                              label="Campo Elétrico"
                              value={`${fmt2(calculos?.eletrica?.campo_eletrico_kv_mm)} kV/mm`}
                            />
                            {base?.geometria_valida && (
                              <MetricBox
                                label="Parede de Isolação / Espaço Calço"
                                value={`${fmt2(base.parede_isolacao_mm)} mm / ${fmt2(
                                  base.espaco_calco_ranhura_mm
                                )} mm`}
                              />
                            )}
                          </div>
                        </div>

                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                            Isolação, Fitas, Armalon e Termorretrátil (Consolidado)
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                            <MetricBox
                              label="Isolação Principal — Calculado"
                              value={`${fmt2(cons.iso_principal_metros_total)} m`}
                            />
                            <MetricBox
                              label="Isolação Principal — Recomendado"
                              value={`${fmt2(cons.iso_principal_metros_margem)} m (${
                                cons.iso_principal_rolos_total ?? 0
                              } rolos)`}
                              highlight
                            />
                            <MetricBox
                              label="Fita Semicondutiva — Recomendado"
                              value={`${fmt2(cons.semicondutiva_metros_margem)} m (${
                                cons.semicondutiva_rolos_total ?? 0
                              } rolos)`}
                              sub={`Calculado: ${fmt2(cons.semicondutiva_metros_total)} m`}
                              highlight
                            />
                            <MetricBox
                              label="Fita / Cadarço Fibra de Vidro — Recomendado"
                              value={`${fmt2(cons.fibra_vidro_metros_margem)} m (${
                                cons.fibra_vidro_rolos_total ?? 0
                              } rolos)`}
                              sub={`Calculado: ${fmt2(cons.fibra_vidro_metros_total)} m`}
                              highlight
                            />
                            <MetricBox
                              label="Isolação Antiaderente (Armalon) — Recomendado"
                              value={`${fmt2(cons.armalon_metros_margem)} m`}
                              sub={`Calculado: ${fmt2(cons.armalon_metros_total)} m`}
                              highlight
                            />
                            <MetricBox
                              label="Tubo Termorretrátil — Recomendado"
                              value={`${fmt2(cons.termoretratil_metros_margem)} m`}
                              sub={`Calculado: ${fmt2(cons.termoretratil_metros_total)} m`}
                              highlight
                            />
                          </div>
                        </div>

                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                            Resinas, Tintas, Massas Condutivas e Solda (Consolidado)
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                            <MetricBox
                              label="Verniz Condutivo — Recomendado"
                              value={`${fmt2(cons.verniz_condutivo_kg_margem)} kg`}
                              sub={`Calculado: ${fmt2(cons.verniz_condutivo_kg_total)} kg`}
                              highlight
                            />
                            <MetricBox
                              label="Consolidação Condutores (Iso 3004 A/B) — Rec."
                              value={`${fmt2(cons.iso_3004_kg_margem)} kg (${
                                cons.iso_3004_embalagens_margem ?? 0
                              } emb.)`}
                              sub={`Calculado: ${fmt2(cons.iso_3004_kg_total)} kg (${
                                cons.iso_3004_embalagens_total ?? 0
                              } emb.)`}
                              highlight
                            />
                            <MetricBox
                              label="Resina de Impregnação (CY) — Recomendado"
                              value={`${fmt2(cons.resina_cy_kg_margem)} kg`}
                              sub={`Calculado: ${fmt2(cons.resina_cy_kg_total)} kg`}
                              highlight
                            />
                            <MetricBox
                              label="Resina / Tinta Acabamento (F) — Recomendado"
                              value={`${fmt2(cons.resina_f_kg_margem)} kg`}
                              sub={`Calculado: ${fmt2(cons.resina_f_kg_total)} kg`}
                              highlight
                            />
                            <MetricBox
                              label="Massa Condutiva (Total A + B) — Recomendado"
                              value={`${fmt2(cons.massa_condutiva_total_margem)} kg`}
                              sub={`Calc.: ${fmt2(cons.massa_condutiva_total_kg)} kg (A: ${fmt2(
                                cons.massa_condutiva_comp_a_kg
                              )} | B: ${fmt2(cons.massa_condutiva_comp_b_kg)})`}
                              highlight
                            />
                            <MetricBox
                              label="Vareta de Solda / Brasagem — Recomendado"
                              value={`${cons.silfoscoper_varetas_margem ?? 0} un. (${fmt2(
                                cons.silfoscoper_kg_margem
                              )} kg)`}
                              sub={`Calculado: ${cons.silfoscoper_varetas_total ?? 0} un. (${fmt2(
                                cons.silfoscoper_kg_total
                              )} kg)`}
                              highlight
                            />
                          </div>
                        </div>
                      </div>
                    )}

                    {/* ==================== SEÇÃO 2: CONDUTOR & GEOMETRIA ==================== */}
                    {secao === 'condutor' && (
                      <div className="space-y-5">
                        {!isMultiespira && (
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-2xs">
                              <button
                                type="button"
                                onClick={() => setCamada('total')}
                                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                  camada === 'total'
                                    ? 'bg-slate-900 text-white'
                                    : 'text-slate-600 hover:bg-slate-100'
                                }`}
                              >
                                Total Consolidado ({calculos?.quantidade_barras_considerada ?? 0})
                              </button>
                              {calculos?.fundo && (
                                <button
                                  type="button"
                                  onClick={() => setCamada('fundo')}
                                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                    camada === 'fundo'
                                      ? 'bg-slate-900 text-white'
                                      : 'text-slate-600 hover:bg-slate-100'
                                  }`}
                                >
                                  Barra de Fundo ({calculos.fundo.n_barras})
                                </button>
                              )}
                              {calculos?.topo && (
                                <button
                                  type="button"
                                  onClick={() => setCamada('topo')}
                                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                    camada === 'topo'
                                      ? 'bg-slate-900 text-white'
                                      : 'text-slate-600 hover:bg-slate-100'
                                  }`}
                                >
                                  Barra de Topo ({calculos.topo.n_barras})
                                </button>
                              )}
                            </div>

                            {calculos?.fundo && calculos?.topo && (
                              <span
                                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                                  calculos.barras_iguais
                                    ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                                    : 'bg-amber-50 text-amber-800 ring-1 ring-amber-200'
                                }`}
                              >
                                {calculos.barras_iguais
                                  ? 'Fundo e Topo com dimensões e condutor idênticos'
                                  : 'Fundo e Topo possuem cotas ou condutores distintos'}
                              </span>
                            )}
                          </div>
                        )}

                        {camada === 'total' || isMultiespira ? (
                          <>
                            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                              <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                Resultados Consolidados de Cobre e Elétrica — Máquina Completa
                              </div>
                              <div className="p-4">
                                {base?.resultado_cobre?.calculavel ? (
                                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                                    <MetricBox
                                      label={
                                        isMultiespira
                                          ? 'Quantidade Total de Bobinas'
                                          : 'Quantidade Total de Barras'
                                      }
                                      value={`${calculos?.quantidade_barras_considerada ?? 0} unidades`}
                                    />
                                    <MetricBox
                                      label="Peso Total de Cobre (Calculado)"
                                      value={`${fmt2(cons.peso_cobre_total_kg)} kg`}
                                    />
                                    <MetricBox
                                      label="Peso Total de Cobre (Recomendado c/ Seg.)"
                                      value={`${fmt2(cons.peso_cobre_total_margem_kg)} kg`}
                                      highlight
                                    />
                                    {isMultiespira ? (
                                      <>
                                        <MetricBox
                                          label="Peso de Cobre por Bobina"
                                          value={`${fmt2(base.peso_cobre_barra_kg)} kg`}
                                          sub={`Rec.: ${fmt2(base.peso_cobre_barra_margem_kg)} kg`}
                                        />
                                        <MetricBox
                                          label="Comp. Espira Média / Total Bobina"
                                          value={`${fmt2(base.comprimento_espira_media_mm)} / ${fmt2(
                                            base.comprimento_total_cobre_mm
                                          )} mm`}
                                        />
                                      </>
                                    ) : (
                                      <>
                                        <MetricBox
                                          label="Peso Cobre — Barra de Fundo"
                                          value={
                                            calculos?.fundo
                                              ? `${fmt2(calculos.fundo.peso_cobre_total_kg)} kg`
                                              : '—'
                                          }
                                          sub={
                                            calculos?.fundo
                                              ? `Rec.: ${fmt2(
                                                  calculos.fundo.peso_cobre_total_margem_kg
                                                )} kg`
                                              : undefined
                                          }
                                        />
                                        <MetricBox
                                          label="Peso Cobre — Barra de Topo"
                                          value={
                                            calculos?.topo
                                              ? `${fmt2(calculos.topo.peso_cobre_total_kg)} kg`
                                              : '—'
                                          }
                                          sub={
                                            calculos?.topo
                                              ? `Rec.: ${fmt2(
                                                  calculos.topo.peso_cobre_total_margem_kg
                                                )} kg`
                                              : undefined
                                          }
                                        />
                                      </>
                                    )}
                                    <MetricBox
                                      label="Largura da Ranhura"
                                      value={`${fmt2(base.ranhura_largura_mm)} mm`}
                                    />
                                    <MetricBox
                                      label="Densidade de Corrente"
                                      value={`${fmt2(
                                        calculos?.eletrica?.densidade_corrente_a_mm2
                                      )} A/mm²`}
                                    />
                                    <MetricBox
                                      label="Campo Elétrico"
                                      value={`${fmt2(
                                        calculos?.eletrica?.campo_eletrico_kv_mm
                                      )} kV/mm`}
                                    />
                                    <MetricBox
                                      label="Parede de Isolação / Espaço Calço"
                                      value={`${fmt2(base.parede_isolacao_mm)} mm / ${fmt2(
                                        base.espaco_calco_ranhura_mm
                                      )} mm`}
                                    />
                                  </div>
                                ) : (
                                  <div className="rounded-xl bg-rose-50 p-4 text-sm text-rose-700">
                                    {base?.resultado_cobre?.motivo_indisponivel ||
                                      'Dados insuficientes para calcular o cobre.'}
                                  </div>
                                )}
                              </div>
                            </div>

                            {calculos?.barras_iguais ? (
                              <CardDimensoesBarra
                                res={base}
                                titulo="Dimensões da Seção Consolidada e Comprimento do Condutor"
                                escopo="condutor"
                              />
                            ) : (
                              <>
                                <CardDimensoesBarra
                                  res={calculos?.fundo}
                                  titulo="Dimensões da Barra Consolidada e Condutor — Barra de Fundo"
                                  escopo="condutor"
                                />
                                <CardDimensoesBarra
                                  res={calculos?.topo}
                                  titulo="Dimensões da Barra Consolidada e Condutor — Barra de Topo"
                                  escopo="condutor"
                                />
                              </>
                            )}

                            {isMultiespira && renderDadosCondutor(base?.condutor)}
                          </>
                        ) : (
                          (() => {
                            const res = camada === 'fundo' ? calculos?.fundo : calculos?.topo
                            const rotulo = camada === 'fundo' ? 'Barra de Fundo' : 'Barra de Topo'
                            if (!res) return null
                            return (
                              <>
                                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                  <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                    Resultados Técnicos — {rotulo} (
                                    {res.condutor?.nome || 'Sem condutor'})
                                  </div>
                                  <div className="p-4">
                                    {res.resultado_cobre?.calculavel ? (
                                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                                        <MetricBox
                                          label="Área do Condutor"
                                          value={`${fmt2(res.area_condutor_mm2)} mm²`}
                                        />
                                        <MetricBox
                                          label="Condutores por Barra"
                                          value={`${res.n_condutores ?? 0}`}
                                        />
                                        <MetricBox
                                          label="Área Total de Cobre / Barra"
                                          value={`${fmt2(res.area_total_cobre_barra_mm2)} mm²`}
                                        />
                                        <MetricBox
                                          label="Parte Reta (L)"
                                          value={`${fmt2(res.comprimento_parte_reta_mm)} mm`}
                                        />
                                        <MetricBox
                                          label="Comprimento Isolado (L + A + B)"
                                          value={`${fmt2(res.comprimento_isolado_mm)} mm`}
                                        />
                                        <MetricBox
                                          label="Comprimento Total do Cobre"
                                          value={`${fmt2(res.comprimento_total_cobre_mm)} mm`}
                                        />
                                        <MetricBox
                                          label="Peso de Cobre por Barra"
                                          value={`${fmt2(res.peso_cobre_barra_kg)} kg`}
                                        />
                                        <MetricBox
                                          label={`Peso Cobre (${rotulo} — Calc.)`}
                                          value={`${fmt2(res.peso_cobre_total_kg)} kg`}
                                        />
                                        <MetricBox
                                          label={`Peso Cobre (${rotulo} — Rec.)`}
                                          value={`${fmt2(res.peso_cobre_total_margem_kg)} kg`}
                                          highlight
                                        />
                                        <MetricBox
                                          label="Largura Ranhura / Parede Isolação"
                                          value={`${fmt2(res.ranhura_largura_mm)} / ${fmt2(
                                            res.parede_isolacao_mm
                                          )} mm`}
                                        />
                                        <MetricBox
                                          label="Espaço para Calço na Ranhura"
                                          value={`${fmt2(res.espaco_calco_ranhura_mm)} mm`}
                                        />
                                        <MetricBox
                                          label="Densidade / Campo Elétrico"
                                          value={`${fmt2(
                                            calculos?.eletrica?.densidade_corrente_a_mm2
                                          )} A/mm² • ${fmt2(
                                            calculos?.eletrica?.campo_eletrico_kv_mm
                                          )} kV/mm`}
                                        />
                                      </div>
                                    ) : (
                                      <div className="rounded-xl bg-rose-50 p-4 text-sm text-rose-700">
                                        {res.resultado_cobre?.motivo_indisponivel}
                                      </div>
                                    )}
                                  </div>
                                </div>
                                <CardDimensoesBarra
                                  res={res}
                                  titulo={`Dimensões da Barra Consolidada — ${rotulo}`}
                                  escopo="condutor"
                                />
                                {renderDadosCondutor(res.condutor)}
                              </>
                            )
                          })()
                        )}
                      </div>
                    )}

                    {/* ==================== SEÇÃO 3: ISOLAMENTO & PROTEÇÃO ==================== */}
                    {secao === 'isolacao' && (
                      <div className="space-y-5">
                        {!isMultiespira && (
                          <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-2xs">
                            <button
                              type="button"
                              onClick={() => setCamada('total')}
                              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                camada === 'total'
                                  ? 'bg-slate-900 text-white'
                                  : 'text-slate-600 hover:bg-slate-100'
                              }`}
                            >
                              Total Consolidado ({calculos?.quantidade_barras_considerada ?? 0})
                            </button>
                            {calculos?.fundo && (
                              <button
                                type="button"
                                onClick={() => setCamada('fundo')}
                                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                  camada === 'fundo'
                                    ? 'bg-slate-900 text-white'
                                    : 'text-slate-600 hover:bg-slate-100'
                                }`}
                              >
                                Barra de Fundo ({calculos.fundo.n_barras})
                              </button>
                            )}
                            {calculos?.topo && (
                              <button
                                type="button"
                                onClick={() => setCamada('topo')}
                                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                                  camada === 'topo'
                                    ? 'bg-slate-900 text-white'
                                    : 'text-slate-600 hover:bg-slate-100'
                                }`}
                              >
                                Barra de Topo ({calculos.topo.n_barras})
                              </button>
                            )}
                          </div>
                        )}

                        {camada === 'total' || isMultiespira ? (
                          <>
                            {calculos?.barras_iguais ? (
                              <CardDimensoesBarra
                                res={base}
                                titulo="Dimensões de Isolação (Médias, Isolada e Comprimento)"
                                escopo="isolacao"
                              />
                            ) : (
                              <>
                                <CardDimensoesBarra
                                  res={calculos?.fundo}
                                  titulo="Dimensões de Isolação — Barra de Fundo"
                                  escopo="isolacao"
                                />
                                <CardDimensoesBarra
                                  res={calculos?.topo}
                                  titulo="Dimensões de Isolação — Barra de Topo"
                                  escopo="isolacao"
                                />
                              </>
                            )}

                            {isMultiespira && (
                              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                  <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                    Isolação Entre Espiras —{' '}
                                    {base?.resultado_iso_espiras?.material?.nome || 'Não selecionada'}
                                  </div>
                                  <div className="p-4">
                                    {base?.resultado_iso_espiras?.calculavel ? (
                                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                                        <MetricBox
                                          label="Por Bobina"
                                          value={`${fmt2(base.resultado_iso_espiras.metros_barra)} m`}
                                        />
                                        <MetricBox
                                          label="Total (Calc.)"
                                          value={`${fmt2(cons.iso_espiras_metros_total)} m`}
                                        />
                                        <MetricBox
                                          label="Recomendado"
                                          value={`${fmt2(cons.iso_espiras_metros_margem)} m (${
                                            cons.iso_espiras_rolos_total ?? 0
                                          } rl)`}
                                          highlight
                                        />
                                      </div>
                                    ) : (
                                      <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                        {base?.resultado_iso_espiras?.motivo_indisponivel ||
                                          'Isolação entre espiras não selecionada.'}
                                      </div>
                                    )}
                                  </div>
                                </div>

                                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                  <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                    Fita Condutiva —{' '}
                                    {base?.resultado_fita_condutiva?.material?.nome || 'Não selecionada'}
                                  </div>
                                  <div className="p-4">
                                    {base?.resultado_fita_condutiva?.calculavel ? (
                                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                                        <MetricBox
                                          label="Voltas / Bobina"
                                          value={`${base.resultado_fita_condutiva.voltas_barra ?? 0}`}
                                        />
                                        <MetricBox
                                          label="Total (Calc.)"
                                          value={`${fmt2(cons.fita_condutiva_metros_total)} m`}
                                        />
                                        <MetricBox
                                          label="Recomendado"
                                          value={`${fmt2(cons.fita_condutiva_metros_margem)} m (${
                                            cons.fita_condutiva_rolos_total ?? 0
                                          } rl)`}
                                          highlight
                                        />
                                      </div>
                                    ) : (
                                      <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                        {base?.resultado_fita_condutiva?.motivo_indisponivel ||
                                          'Fita condutiva não selecionada.'}
                                      </div>
                                    )}
                                  </div>
                                </div>
                              </div>
                            )}

                            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                              <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                Isolação Principal — {simulacao.iso_principal_nome || 'Não selecionada'}
                              </div>
                              <div className="p-4">
                                {base?.resultado_iso_principal?.calculavel ? (
                                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                                    <MetricBox
                                      label="Número de Camadas"
                                      value={`${base.resultado_iso_principal.camadas ?? 0}`}
                                    />
                                    <MetricBox
                                      label="Total Máquina (Calculado)"
                                      value={`${fmt2(cons.iso_principal_metros_total)} m`}
                                    />
                                    <MetricBox
                                      label="Total Máquina (Recomendado)"
                                      value={`${fmt2(cons.iso_principal_metros_margem)} m (${
                                        cons.iso_principal_rolos_total ?? 0
                                      } rolos)`}
                                      highlight
                                    />
                                  </div>
                                ) : (
                                  <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                    {base?.resultado_iso_principal?.motivo_indisponivel ||
                                      'Não foi possível calcular a isolação principal.'}
                                  </div>
                                )}
                              </div>
                            </div>

                            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                  Fita Semicondutiva —{' '}
                                  {simulacao.fita_semicondutiva_nome || 'Não selecionada'}
                                </div>
                                <div className="p-4">
                                  {base?.resultado_fita_semicondutiva?.calculavel ? (
                                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                                      <MetricBox
                                        label="Sobreposição"
                                        value={`${fmt2(
                                          base.resultado_fita_semicondutiva.sobreposicao_pct
                                        )}%`}
                                      />
                                      <MetricBox
                                        label="Calculado"
                                        value={`${fmt2(cons.semicondutiva_metros_total)} m`}
                                      />
                                      <MetricBox
                                        label="Recomendado"
                                        value={`${fmt2(cons.semicondutiva_metros_margem)} m (${
                                          cons.semicondutiva_rolos_total ?? 0
                                        } rl)`}
                                        highlight
                                      />
                                    </div>
                                  ) : (
                                    <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                      {base?.resultado_fita_semicondutiva?.motivo_indisponivel ||
                                        'Fita semicondutiva indisponível.'}
                                    </div>
                                  )}
                                </div>
                              </div>

                              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                  Fita / Cadarço Fibra de Vidro —{' '}
                                  {simulacao.fita_fibra_vidro_nome || 'Não selecionada'}
                                </div>
                                <div className="p-4">
                                  {base?.resultado_fita_fibra_vidro?.calculavel ? (
                                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                                      <MetricBox
                                        label="Sobreposição"
                                        value={`${fmt2(
                                          base.resultado_fita_fibra_vidro.sobreposicao_pct
                                        )}%`}
                                      />
                                      <MetricBox
                                        label="Calculado"
                                        value={`${fmt2(cons.fibra_vidro_metros_total)} m`}
                                      />
                                      <MetricBox
                                        label="Recomendado"
                                        value={`${fmt2(cons.fibra_vidro_metros_margem)} m (${
                                          cons.fibra_vidro_rolos_total ?? 0
                                        } rl)`}
                                        highlight
                                      />
                                    </div>
                                  ) : (
                                    <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                      {base?.resultado_fita_fibra_vidro?.motivo_indisponivel ||
                                        'Fita de fibra de vidro indisponível.'}
                                    </div>
                                  )}
                                </div>
                              </div>
                            </div>

                            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                              <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                Isolação Antiaderente (Armalon) e Tubo Termorretrátil
                              </div>
                              <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
                                {base?.resultado_armalon?.calculavel ? (
                                  <>
                                    <MetricBox
                                      label="Armalon — Faixas / Unidade"
                                      value={`${base.resultado_armalon.n_faixas_barra} faixa(s)`}
                                    />
                                    <MetricBox
                                      label="Armalon — Calculado"
                                      value={`${fmt2(cons.armalon_metros_total)} m`}
                                    />
                                    <MetricBox
                                      label="Armalon — Recomendado"
                                      value={`${fmt2(cons.armalon_metros_margem)} m`}
                                      highlight
                                    />
                                  </>
                                ) : (
                                  <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                    {base?.resultado_armalon?.motivo_indisponivel ||
                                      'Armalon não selecionado ou sem largura cadastrada.'}
                                  </div>
                                )}

                                {base?.resultado_termoretratil?.calculavel ? (
                                  <>
                                    <MetricBox
                                      label="Termorretrátil — Por Unidade"
                                      value={`${fmt2(base.resultado_termoretratil.metros_barra)} m`}
                                    />
                                    <MetricBox
                                      label="Termorretrátil — Calculado"
                                      value={`${fmt2(cons.termoretratil_metros_total)} m`}
                                    />
                                    <MetricBox
                                      label="Termorretrátil — Recomendado"
                                      value={`${fmt2(cons.termoretratil_metros_margem)} m`}
                                      highlight
                                    />
                                  </>
                                ) : (
                                  <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                    {base?.resultado_termoretratil?.motivo_indisponivel ||
                                      'Tubo termorretrátil não selecionado.'}
                                  </div>
                                )}
                              </div>
                            </div>
                          </>
                        ) : (
                          (() => {
                            const res = camada === 'fundo' ? calculos?.fundo : calculos?.topo
                            const rotulo = camada === 'fundo' ? 'Barra de Fundo' : 'Barra de Topo'
                            if (!res) return null
                            return (
                              <>
                                <CardDimensoesBarra
                                  res={res}
                                  titulo={`Dimensões de Isolação — ${rotulo}`}
                                  escopo="isolacao"
                                />
                                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                  <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                    Isolação Principal — {rotulo} ({res.n_barras} barras)
                                  </div>
                                  <div className="p-4">
                                    {res.resultado_iso_principal?.calculavel ? (
                                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                                        <MetricBox
                                          label="Perímetro Médio (Reta / Cabeceira)"
                                          value={`${fmt2(res.perimetro_med_reta_mm)} / ${fmt2(
                                            res.perimetro_med_cabeceira_mm
                                          )} mm`}
                                        />
                                        <MetricBox
                                          label="Camadas / Voltas por Barra"
                                          value={`${res.resultado_iso_principal.camadas} cam. • ${res.resultado_iso_principal.voltas_barra} voltas`}
                                        />
                                        <MetricBox
                                          label="Comprimento por Barra"
                                          value={`${fmt2(res.resultado_iso_principal.metros_barra)} m`}
                                        />
                                        <MetricBox
                                          label={`Total (${rotulo} — Calc.)`}
                                          value={`${fmt2(res.resultado_iso_principal.metros_total)} m (${res.resultado_iso_principal.rolos_total} rl)`}
                                        />
                                        <MetricBox
                                          label={`Total (${rotulo} — Rec.)`}
                                          value={`${fmt2(
                                            res.resultado_iso_principal.metros_total_margem
                                          )} m (${res.resultado_iso_principal.rolos_total_margem} rl)`}
                                          highlight
                                        />
                                      </div>
                                    ) : (
                                      <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                                        {res.resultado_iso_principal?.motivo_indisponivel}
                                      </div>
                                    )}
                                  </div>
                                </div>

                                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                                  <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                                    Fitas e Proteções — {rotulo}
                                  </div>
                                  <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
                                    {res.resultado_fita_semicondutiva?.calculavel && (
                                      <>
                                        <MetricBox
                                          label={`Semicondutiva — Por Barra (${res.resultado_fita_semicondutiva.voltas_barra ?? 0} voltas)`}
                                          value={`${fmt2(res.resultado_fita_semicondutiva.metros_barra)} m`}
                                        />
                                        <MetricBox
                                          label="Semicondutiva — Calculado"
                                          value={`${fmt2(res.resultado_fita_semicondutiva.metros_total)} m`}
                                        />
                                        <MetricBox
                                          label="Semicondutiva — Recomendado"
                                          value={`${fmt2(res.resultado_fita_semicondutiva.metros_total_margem)} m (${res.resultado_fita_semicondutiva.rolos_total_margem ?? 0} rl)`}
                                          highlight
                                        />
                                      </>
                                    )}

                                    {res.resultado_fita_fibra_vidro?.calculavel && (
                                      <>
                                        <MetricBox
                                          label={`Fibra de Vidro — Por Barra (${res.resultado_fita_fibra_vidro.voltas_barra ?? 0} voltas)`}
                                          value={`${fmt2(res.resultado_fita_fibra_vidro.metros_barra)} m`}
                                        />
                                        <MetricBox
                                          label="Fibra de Vidro — Calculado"
                                          value={`${fmt2(res.resultado_fita_fibra_vidro.metros_total)} m`}
                                        />
                                        <MetricBox
                                          label="Fibra de Vidro — Recomendado"
                                          value={`${fmt2(res.resultado_fita_fibra_vidro.metros_total_margem)} m (${res.resultado_fita_fibra_vidro.rolos_total_margem ?? 0} rl)`}
                                          highlight
                                        />
                                      </>
                                    )}

                                    {res.resultado_armalon?.calculavel && (
                                      <>
                                        <MetricBox
                                          label={`Armalon — Por Barra (${res.resultado_armalon.n_faixas_barra ?? 0} faixas)`}
                                          value={`${fmt2(res.resultado_armalon.metros_barra)} m`}
                                        />
                                        <MetricBox
                                          label="Armalon — Calculado"
                                          value={`${fmt2(res.resultado_armalon.metros_total)} m`}
                                        />
                                        <MetricBox
                                          label="Armalon — Recomendado"
                                          value={`${fmt2(res.resultado_armalon.metros_total_margem)} m`}
                                          highlight
                                        />
                                      </>
                                    )}
                                  </div>
                                </div>
                              </>
                            )
                          })()
                        )}
                      </div>
                    )}

                    {/* ==================== SEÇÃO 4: RESINAS, TINTAS & SOLDA ==================== */}
                    {secao === 'pintura' && (
                      <div className="space-y-5">
                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                            Verniz Condutivo e Consolidação de Condutores (Iso 3004 A/B)
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
                            {base?.resultado_verniz_condutivo?.calculavel ? (
                              <>
                                <MetricBox
                                  label="Verniz Condutivo — Consumo / Barra"
                                  value={`${fmt2(base.resultado_verniz_condutivo.gramas_barra)} g`}
                                />
                                <MetricBox
                                  label="Verniz Condutivo — Calculado"
                                  value={`${fmt2(cons.verniz_condutivo_kg_total)} kg`}
                                />
                                <MetricBox
                                  label="Verniz Condutivo — Recomendado"
                                  value={`${fmt2(cons.verniz_condutivo_kg_margem)} kg`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_verniz_condutivo?.motivo_indisponivel ||
                                  'Verniz condutivo não selecionado.'}
                              </div>
                            )}

                            {base?.resultado_iso_3004?.calculavel ? (
                              <>
                                <MetricBox
                                  label="Consolidação Iso 3004 — Embalagem"
                                  value={`${fmt2(base.resultado_iso_3004.embalagem_kg)} kg`}
                                />
                                <MetricBox
                                  label="Consolidação Iso 3004 — Calculado"
                                  value={`${fmt2(cons.iso_3004_kg_total)} kg (${
                                    cons.iso_3004_embalagens_total ?? 0
                                  } emb.)`}
                                />
                                <MetricBox
                                  label="Consolidação Iso 3004 — Recomendado"
                                  value={`${fmt2(cons.iso_3004_kg_margem)} kg (${
                                    cons.iso_3004_embalagens_margem ?? 0
                                  } emb.)`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_iso_3004?.motivo_indisponivel ||
                                  'Resina de consolidação não selecionada.'}
                              </div>
                            )}
                          </div>
                        </div>

                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                            Resina de Impregnação (CY) e Acabamento (F)
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
                            {base?.resultado_resina_cy?.calculavel ? (
                              <>
                                <MetricBox label="Resina CY — Regra" value="40,00 g / barra" />
                                <MetricBox
                                  label="Resina CY — Calculado"
                                  value={`${fmt2(cons.resina_cy_kg_total)} kg`}
                                />
                                <MetricBox
                                  label="Resina CY — Recomendado"
                                  value={`${fmt2(cons.resina_cy_kg_margem)} kg`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_resina_cy?.motivo_indisponivel ||
                                  'Resina CY não selecionada.'}
                              </div>
                            )}

                            {base?.resultado_resina_f?.calculavel ? (
                              <>
                                <MetricBox label="Resina / Tinta F — Regra" value="70,00 g / barra" />
                                <MetricBox
                                  label="Resina / Tinta F — Calculado"
                                  value={`${fmt2(cons.resina_f_kg_total)} kg`}
                                />
                                <MetricBox
                                  label="Resina / Tinta F — Recomendado"
                                  value={`${fmt2(cons.resina_f_kg_margem)} kg`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_resina_f?.motivo_indisponivel ||
                                  'Resina F não selecionada.'}
                              </div>
                            )}
                          </div>
                        </div>

                        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                          <div className="border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm font-bold text-slate-900">
                            Massa Condutiva (A/B) e Vareta de Solda / Brasagem
                          </div>
                          <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-3">
                            {base?.resultado_massa_condutiva?.calculavel ? (
                              <>
                                <MetricBox
                                  label="Massa Condutiva — Parte A (Calc.)"
                                  value={`${fmt2(cons.massa_condutiva_comp_a_kg)} kg`}
                                />
                                <MetricBox
                                  label="Massa Condutiva — Parte B (Calc.)"
                                  value={`${fmt2(cons.massa_condutiva_comp_b_kg)} kg`}
                                />
                                <MetricBox
                                  label="Massa Condutiva Total (Recomendado)"
                                  value={`${fmt2(cons.massa_condutiva_total_margem)} kg`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_massa_condutiva?.motivo_indisponivel ||
                                  'Massa condutiva não selecionada.'}
                              </div>
                            )}

                            {base?.resultado_silfoscoper?.calculavel ? (
                              <>
                                <MetricBox
                                  label="Solda — Regra"
                                  value="10 varetas/barra (19 g/un.)"
                                />
                                <MetricBox
                                  label="Solda — Calculado"
                                  value={`${cons.silfoscoper_varetas_total ?? 0} un. (${fmt2(
                                    cons.silfoscoper_kg_total
                                  )} kg)`}
                                />
                                <MetricBox
                                  label="Solda — Recomendado"
                                  value={`${cons.silfoscoper_varetas_margem ?? 0} un. (${fmt2(
                                    cons.silfoscoper_kg_margem
                                  )} kg)`}
                                  highlight
                                />
                              </>
                            ) : (
                              <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700 sm:col-span-3">
                                {base?.resultado_silfoscoper?.motivo_indisponivel ||
                                  'Vareta de solda não selecionada.'}
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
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
