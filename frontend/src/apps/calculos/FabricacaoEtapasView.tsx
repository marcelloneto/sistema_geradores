import { useMemo, useState } from 'react'
import { Factory, Filter, Info, Wrench } from 'lucide-react'
import { MetricBox } from './CardDimensoesBarra'
import { FormulaInfoTooltip } from './FormulaInfoTooltip'
import { InsumosCorteCondutores } from './InsumosCorteCondutores'
import { MaterialCardView, montarCardsPorIds } from './MaterialCalculationCards'
import type {
  CalculosResultado,
  FerramentasFabricacaoResumo,
  InsumosCorteCondutores as InsumosCorteCondutoresData,
} from './types'

interface Props {
  calculos: CalculosResultado
  isMultiespira: boolean
  ferramentas: FerramentasFabricacaoResumo | null
  materiaisReferencia?: Record<string, string | null>
}

interface EtapaFabricacaoCalculo {
  numero: number
  id: string
  titulo: string
  idsCalculo: string[]
  referenciasSemCalculo?: { chave: string; rotulo: string; soRoebel?: boolean }[]
  placeholders?: string[]
  somenteFerramentas?: boolean
  emBranco?: boolean
}

const ETAPAS_FABRICACAO_CALCULO: EtapaFabricacaoCalculo[] = [
  {
    numero: 1,
    id: 'corte_condutores',
    titulo: 'Corte de condutores + Limpeza de pontas',
    idsCalculo: ['condutor'],
    placeholders: ['Fita poliéster'],
  },
  {
    numero: 2,
    id: 'montagem_barras',
    titulo: 'Montagem de barras',
    idsCalculo: ['iso_panqueca', 'iso_espiras', 'iso_transposicao', 'iso_entre_colunas'],
  },
  {
    numero: 3,
    id: 'identificacao',
    titulo: 'Identificação',
    idsCalculo: [],
    somenteFerramentas: true,
  },
  {
    numero: 4,
    id: 'cura_condutores',
    titulo: 'Cura dos condutores',
    idsCalculo: ['resina_consolidacao', 'protecao_forma_sem_adesivo'],
  },
  {
    numero: 5,
    id: 'acabamento_condutores',
    titulo: 'Acabamento dos condutores pós-cura',
    idsCalculo: [],
    somenteFerramentas: true,
  },
  {
    numero: 6,
    id: 'conferencia_cura_condutores',
    titulo: 'Conferência dos dimensionais após a cura dos condutores',
    idsCalculo: [],
    somenteFerramentas: true,
  },
  {
    numero: 7,
    id: 'isolacao_barras',
    titulo: 'Isolação das barras',
    idsCalculo: ['iso_principal', 'iso_principal_cabeceira'],
  },
  {
    numero: 8,
    id: 'conferencia_pre_cura',
    titulo: 'Conferência dos dimensionais antes da cura',
    idsCalculo: [],
    emBranco: true,
  },
  {
    numero: 9,
    id: 'preparacao_cura',
    titulo: 'Preparação para cura',
    idsCalculo: [],
    emBranco: true,
  },
  {
    numero: 10,
    id: 'cura_isolacao',
    titulo: 'Cura da isolação',
    idsCalculo: ['armalon'],
    placeholders: ['Desmoldante'],
  },
  {
    numero: 11,
    id: 'conferencia_cura_isolacao',
    titulo: 'Conferência de dimensionais após a cura da isolação',
    idsCalculo: [],
    somenteFerramentas: true,
  },
  {
    numero: 12,
    id: 'acabamento_pos_cura',
    titulo: 'Acabamento pós-cura',
    idsCalculo: [],
    somenteFerramentas: true,
  },
  {
    numero: 13,
    id: 'conferencia_dimensional',
    titulo: 'Conferência dos dimensionais',
    idsCalculo: [],
    emBranco: true,
  },
  {
    numero: 14,
    id: 'supressao_corona',
    titulo: 'Supressão de corona — Condutiva e Semicondutiva',
    idsCalculo: [
      'verniz_condutivo',
      'fita_condutiva',
      'fita_semicondutiva',
      'fita_fibra_vidro',
      'resina_f',
      'tinta_acabamento',
    ],
    referenciasSemCalculo: [
      { chave: 'verniz_semicondutivo', rotulo: 'Verniz semicondutivo' },
    ],
  },
  {
    numero: 15,
    id: 'ensaios',
    titulo: 'Ensaios',
    idsCalculo: [],
    emBranco: true,
  },
  {
    numero: 16,
    id: 'acabamento_final',
    titulo: 'Acabamento',
    idsCalculo: ['silfoscoper'],
    referenciasSemCalculo: [
      { chave: 'lamina_solda', rotulo: 'Lâmina Silfoscoper' },
    ],
  },
]

function valorQtd(valor: number | null | undefined): string {
  if (valor === null || valor === undefined) return 'Não informado'
  return `${valor} un.`
}

export function FabricacaoEtapasView({
  calculos,
  isMultiespira,
  ferramentas,
  materiaisReferencia = {},
}: Props) {
  const [subAba, setSubAba] = useState<'fabricacao' | 'ferramentas'>('fabricacao')
  const [etapaFiltro, setEtapaFiltro] = useState<string>('todas')
  const [mostrarVazias, setMostrarVazias] = useState<boolean>(true)

  const insumosCorte = (calculos?.insumos_corte_condutores ?? null) as InsumosCorteCondutoresData | null
  const temInsumosCorte = Boolean(insumosCorte?.fita_crepe || insumosCorte?.escova_rotativa)

  const etapasPreparadas = useMemo(() => {
    return ETAPAS_FABRICACAO_CALCULO.map((etapa) => {
      const idsFiltrados = etapa.idsCalculo.filter((id) => {
        if (isMultiespira && (id === 'iso_transposicao' || id === 'iso_entre_colunas')) return false
        if (!isMultiespira && (id === 'iso_panqueca' || id === 'iso_espiras')) return false
        return true
      })
      const cards = idsFiltrados.length
        ? montarCardsPorIds(calculos || {}, idsFiltrados, isMultiespira)
        : []
      const refs = (etapa.referenciasSemCalculo || [])
        .filter((ref) => !(ref.soRoebel && isMultiespira))
        .map((ref) => ({
          rotulo: ref.rotulo,
          nome: materiaisReferencia[ref.chave] || null,
        }))
        .filter((ref) => Boolean(ref.nome))
      return { etapa, cards, refs }
    })
  }, [calculos, isMultiespira, materiaisReferencia])

  const etapasVisiveis = useMemo(() => {
    return etapasPreparadas.filter(({ etapa, cards, refs }) => {
      if (etapaFiltro !== 'todas') return etapa.id === etapaFiltro
      if (mostrarVazias) return true
      return cards.length > 0 || refs.length > 0
    })
  }, [etapasPreparadas, etapaFiltro, mostrarVazias])

  const totalEtapasComCalculo = etapasPreparadas.filter(
    ({ cards, refs }) => cards.length > 0 || refs.length > 0,
  ).length

  const camposFerr = ferramentas?.campos || {}
  const fixacoes = ferramentas?.fixacoes_cura_isolacao || []

  return (
    <section className="space-y-4">
      {/* Cabeçalho com seletor Fabricação | Ferramentas */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Factory className="h-4 w-4 text-amber-600" />
            Fabricação — Estrutura por Etapas
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Mesma organização das 16 etapas do Prontuário de Máquinas, separando insumos de fabricação e ferramentas.
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1">
          <button
            type="button"
            onClick={() => setSubAba('fabricacao')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              subAba === 'fabricacao'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'text-slate-600 hover:bg-white'
            }`}
          >
            <Factory className="h-3.5 w-3.5" />
            Fabricação
            <span
              className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                subAba === 'fabricacao' ? 'bg-white/20 text-white' : 'bg-slate-200 text-slate-700'
              }`}
            >
              {totalEtapasComCalculo}/16
            </span>
          </button>
          <button
            type="button"
            onClick={() => setSubAba('ferramentas')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-semibold transition ${
              subAba === 'ferramentas'
                ? 'bg-slate-900 text-white shadow-xs'
                : 'text-slate-600 hover:bg-white'
            }`}
          >
            <Wrench className="h-3.5 w-3.5" />
            Ferramentas
          </button>
        </div>
      </div>

      {/* ==================== SUB-ABA FABRICAÇÃO (16 ETAPAS) ==================== */}
      {subAba === 'fabricacao' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-xs">
            <label className="flex min-w-64 items-center gap-2">
              <Filter className="h-4 w-4 shrink-0 text-slate-400" />
              <span className="sr-only">Filtrar por etapa</span>
              <select
                value={etapaFiltro}
                onChange={(event) => setEtapaFiltro(event.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20"
              >
                <option value="todas">Todas as 16 etapas</option>
                {ETAPAS_FABRICACAO_CALCULO.map((etapa) => (
                  <option key={etapa.id} value={etapa.id}>
                    Etapa {etapa.numero} — {etapa.titulo}
                  </option>
                ))}
              </select>
            </label>

            {etapaFiltro === 'todas' && (
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-600">
                <input
                  type="checkbox"
                  checked={mostrarVazias}
                  onChange={(event) => setMostrarVazias(event.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-amber-500 focus:ring-amber-500"
                />
                Mostrar etapas sem cálculo (em branco / ferramentas)
              </label>
            )}
          </div>

          {etapasVisiveis.map(({ etapa, cards, refs }) => {
            const temConteudo = cards.length > 0 || refs.length > 0
            return (
              <div
                key={etapa.id}
                className="rounded-2xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-slate-100 bg-slate-50/90 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-amber-500 px-2 text-xs font-bold text-slate-950">
                      {etapa.numero}
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">{etapa.titulo}</h3>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5">
                    {etapa.somenteFerramentas && (
                      <button
                        type="button"
                        onClick={() => setSubAba('ferramentas')}
                        className="rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 hover:bg-indigo-100"
                      >
                        Etapa de ferramentas — abrir sub-aba
                      </button>
                    )}
                    {etapa.emBranco && (
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-500">
                        Em branco por enquanto
                      </span>
                    )}
                    {cards.length > 0 && (
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                        {cards.length} {cards.length === 1 ? 'material calculado' : 'materiais calculados'}
                      </span>
                    )}
                  </div>
                </div>

                {temConteudo ? (
                  <div className="space-y-4 p-4">
                    {etapa.id === 'isolacao_barras' && calculos?.impregnacao && (
                      <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/50 px-3.5 py-2.5 text-xs text-slate-700">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-indigo-950">
                            Processo de impregnação:{' '}
                            {calculos.impregnacao.processo_efetivo_label || 'Pendente de definição'}
                          </span>
                          {calculos.impregnacao.tensao_formatada && (
                            <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-600 ring-1 ring-slate-200">
                              Tensão: {calculos.impregnacao.tensao_formatada}
                            </span>
                          )}
                          {calculos.impregnacao.compactacao_texto && (
                            <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-indigo-800 ring-1 ring-indigo-200">
                              Compactação: {calculos.impregnacao.compactacao_texto}
                            </span>
                          )}
                        </div>
                        {calculos.impregnacao.roteiro?.roteiro && (
                          <p className="mt-1 text-[11px] text-slate-600">
                            {calculos.impregnacao.roteiro.roteiro}
                          </p>
                        )}
                        {!calculos.impregnacao.roteiro && calculos.impregnacao.pendencia && (
                          <p className="mt-1 text-[11px] font-medium text-amber-800">
                            {calculos.impregnacao.pendencia}
                          </p>
                        )}
                      </div>
                    )}
                    {cards.length > 0 && (
                      <div className="grid grid-cols-1 gap-4 2xl:grid-cols-2">
                        {cards.map((card) => (
                          <MaterialCardView key={`${etapa.id}:${card.key}`} card={card} />
                        ))}
                      </div>
                    )}

                    {refs.length > 0 && (
                      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                        {refs.map((ref) => (
                          <div
                            key={ref.rotulo}
                            className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                          >
                            <div>
                              <span className="inline-flex rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-700">
                                {ref.rotulo}
                              </span>
                              <p className="mt-1 text-sm font-bold text-slate-900">{ref.nome}</p>
                            </div>
                            <span className="shrink-0 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-slate-500">
                              Sem cálculo automático
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {etapa.placeholders && etapa.placeholders.length > 0 && (
                      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-dashed border-slate-200 bg-slate-50/60 px-3 py-2 text-[11px] text-slate-500">
                        <Info className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                        <span>Itens previstos para inclusão futura:</span>
                        {etapa.placeholders.map((item) => (
                          <span
                            key={item}
                            className="rounded-md bg-white px-2 py-0.5 font-semibold text-slate-600 ring-1 ring-slate-200"
                          >
                            {item}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="px-4 py-3 text-xs text-slate-500">
                    {etapa.somenteFerramentas
                      ? 'Esta etapa utiliza apenas itens da sub-aba Ferramentas.'
                      : etapa.emBranco
                        ? 'Nenhum material definido para esta etapa por enquanto.'
                        : 'Nenhum material cadastrado no prontuário para cálculo nesta etapa.'}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      {/* ==================== SUB-ABA FERRAMENTAS ==================== */}
      {subAba === 'ferramentas' && (
        <div className="space-y-4">
          {!ferramentas && !temInsumosCorte ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center text-sm text-slate-500">
              Nenhuma ferramenta disponível para esta máquina.
            </div>
          ) : (
            <>
              {/* Etapa 1 — Corte de condutores + Limpeza de pontas */}
              {temInsumosCorte && (
                <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
                  <div className="flex items-center gap-2.5 rounded-t-2xl border-b border-slate-100 bg-slate-50 px-4 py-3">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                      1
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">
                      Corte de condutores + Limpeza de pontas
                    </h3>
                  </div>
                  <div className="grid grid-cols-1 gap-4 p-4 lg:grid-cols-2">
                    <InsumosCorteCondutores insumos={insumosCorte} />
                  </div>
                </div>
              )}

              {ferramentas && (
              <>
              {/* Etapa 3 — Identificação */}
              <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center justify-between gap-2.5 rounded-t-2xl border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                      3
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">Identificação</h3>
                  </div>
                  <FormulaInfoTooltip memoria={ferramentas.memorias?.etiquetas} label="Ver fórmula de etiquetas" />
                </div>
                <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
                  <MetricBox
                    label="Etiquetas (em uso)"
                    value={`${ferramentas.etiquetas.efetivo} un.`}
                    sub={
                      ferramentas.etiquetas.manual !== null
                        ? `Ajuste manual (${ferramentas.etiquetas.manual} un.) • Automático: ${ferramentas.etiquetas.automatico} un.`
                        : `Automático: 1 por peça (${ferramentas.quantidade_pecas} ${ferramentas.unidade})`
                    }
                    highlight
                  />
                </div>
              </div>

              {/* Etapa 4 — Cura dos condutores */}
              <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2.5 rounded-t-2xl border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                      4
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">Cura dos condutores</h3>
                  </div>
                  {!isMultiespira && (ferramentas.memorias?.cura_cond_barra_roscada_1 || ferramentas.memorias?.cura_cond_porca_1) && (
                    <div className="flex flex-wrap items-center gap-2">
                      {ferramentas.memorias?.cura_cond_barra_roscada_1 && (
                        <FormulaInfoTooltip
                          memoria={ferramentas.memorias.cura_cond_barra_roscada_1}
                          label='Ver fórmula de Barra roscada 1"'
                        />
                      )}
                      {ferramentas.memorias?.cura_cond_porca_1 && (
                        <FormulaInfoTooltip
                          memoria={ferramentas.memorias.cura_cond_porca_1}
                          label='Ver fórmula de Porca 1"'
                        />
                      )}
                    </div>
                  )}
                </div>
                <div className="space-y-3 p-4">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <MetricBox label="Pote plástico" value={valorQtd(camposFerr.cura_cond_pote_plastico_qtd)} />
                    {!isMultiespira && ferramentas.cura_cond_barra_roscada_1?.automatico != null ? (
                      <MetricBox
                        label='Barra roscada 1" (em uso)'
                        value={`${ferramentas.cura_cond_barra_roscada_1.efetivo ?? ferramentas.cura_cond_barra_roscada_1.automatico} un.`}
                        sub={
                          ferramentas.cura_cond_barra_roscada_1.manual !== null
                            ? `Ajuste manual (${ferramentas.cura_cond_barra_roscada_1.manual} un.) • Automático: ${ferramentas.cura_cond_barra_roscada_1.automatico} un.`
                            : `Automático: 6 un./lote × ${ferramentas.cura_cond_barra_roscada_1.lotes ?? 0} lote(s) de ${ferramentas.cura_cond_barra_roscada_1.tamanho_lote} barras`
                        }
                        highlight
                      />
                    ) : (
                      <MetricBox label="Barra roscada" value={valorQtd(camposFerr.cura_cond_barra_roscada_qtd)} />
                    )}
                    {!isMultiespira && ferramentas.cura_cond_porca_1?.automatico != null ? (
                      <MetricBox
                        label='Porca 1" (em uso)'
                        value={`${ferramentas.cura_cond_porca_1.efetivo ?? ferramentas.cura_cond_porca_1.automatico} un.`}
                        sub={
                          ferramentas.cura_cond_porca_1.manual !== null
                            ? `Ajuste manual (${ferramentas.cura_cond_porca_1.manual} un.) • Automático: ${ferramentas.cura_cond_porca_1.automatico} un.`
                            : `Automático: 96 un./lote × ${ferramentas.cura_cond_porca_1.lotes ?? 0} lote(s) de ${ferramentas.cura_cond_porca_1.tamanho_lote} barras`
                        }
                        highlight
                      />
                    ) : (
                      <MetricBox label="Porca" value={valorQtd(camposFerr.cura_cond_porca_qtd)} />
                    )}
                    <MetricBox label="Formas" value={valorQtd(camposFerr.cura_cond_formas_qtd)} />
                  </div>
                  {camposFerr.cura_cond_observacoes && (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-700">
                      <span className="font-bold text-slate-600">Observações: </span>
                      {camposFerr.cura_cond_observacoes}
                    </div>
                  )}
                </div>
              </div>

              {/* Etapa 5 — Acabamento dos condutores pós-cura */}
              <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center justify-between gap-2.5 rounded-t-2xl border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <div className="flex items-center gap-2.5">
                    <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                      5
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">Acabamento dos condutores pós-cura</h3>
                  </div>
                  <FormulaInfoTooltip memoria={ferramentas.memorias?.lixas} label="Ver fórmula de lixas" />
                </div>
                <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
                  <MetricBox label="Gabarito" value={valorQtd(camposFerr.acab_cond_gabarito_qtd)} />
                  <MetricBox
                    label="Lixas (em uso)"
                    value={`${ferramentas.lixas.efetivo} un.`}
                    sub={
                      ferramentas.lixas.manual !== null
                        ? `Ajuste manual (${ferramentas.lixas.manual} un.) • Automático: ${ferramentas.lixas.automatico} un.`
                        : `Automático: ${isMultiespira ? '2 por bobina' : '1 por barra'} (${ferramentas.quantidade_pecas} ${ferramentas.unidade})`
                    }
                    highlight
                  />
                </div>
              </div>

              {/* Etapa 6 — Conferência dos dimensionais após a cura */}
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center gap-2.5 border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                    6
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">Conferência dos dimensionais após a cura</h3>
                </div>
                <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
                  <MetricBox label="Gabarito" value={valorQtd(camposFerr.conf_cura_cond_gabarito_qtd)} />
                </div>
              </div>

              {/* Etapa 10 — Cura da isolação (Fixações multi-tamanho) */}
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center gap-2.5 border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                    10
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">Cura da isolação — Barra roscada e Porca</h3>
                </div>
                <div className="p-4">
                  {fixacoes.length > 0 ? (
                    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                      {fixacoes.map((item, index) => (
                        <div
                          key={item.id ?? index}
                          className="flex items-center justify-between gap-3 rounded-xl border border-indigo-100 bg-indigo-50/40 px-3.5 py-2.5 text-xs"
                        >
                          <div>
                            <span className="font-bold text-slate-900">
                              {item.tipo === 'porca' ? 'Porca' : 'Barra roscada'} — {item.tamanho}
                            </span>
                            {item.comprimento_mm && (
                              <span className="ml-2 text-slate-500">
                                Comprimento: {item.comprimento_mm} mm
                              </span>
                            )}
                          </div>
                          <span className="rounded-lg bg-white px-2.5 py-1 font-mono font-bold text-slate-900 ring-1 ring-indigo-100">
                            {item.quantidade} un.
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500">
                      Nenhuma barra roscada ou porca cadastrada para a cura da isolação no prontuário.
                    </p>
                  )}
                </div>
              </div>

              {/* Etapa 11 — Conferência de dimensionais após a cura */}
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center gap-2.5 border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                    11
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">Conferência de dimensionais após a cura</h3>
                </div>
                <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
                  <MetricBox label="Gabarito" value={valorQtd(camposFerr.conf_cura_iso_gabarito_qtd)} />
                </div>
              </div>

              {/* Etapa 12 — Acabamento pós-cura */}
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center gap-2.5 border-b border-slate-100 bg-slate-50 px-4 py-3">
                  <span className="inline-flex h-6 min-w-6 items-center justify-center rounded-lg bg-slate-900 px-2 text-xs font-bold text-white">
                    12
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">Acabamento pós-cura</h3>
                </div>
                <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2">
                  <MetricBox label="Lixa" value={valorQtd(camposFerr.acab_iso_lixa_qtd)} />
                </div>
              </div>
              </>
              )}
            </>
          )}
        </div>
      )}
    </section>
  )
}
