import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, ChevronUp, Factory, Layers, RotateCcw, Sliders } from 'lucide-react'
import { SeletorMaterial } from '../../components/selecionarMaterial/SeletorMaterial'
import type { CriterioMedidaProjeto } from '../../components/selecionarMaterial/types'
import type {
  CalculosPayload,
  CalculosResultado,
  ImpregnacaoPolitica,
  OpcaoMaterial,
  SelecaoLegadaCalculo,
  SimulacaoState,
} from './types'

interface Props {
  simulacao: SimulacaoState
  opcoes: CalculosPayload['opcoes']
  calculos?: CalculosResultado | null
  impregnacao?: ImpregnacaoPolitica | null
  apiSelecaoUrl?: string
  isMultiespira: boolean
  carregando: boolean
  onEdicaoPendenteChange?: (editando: boolean) => void
  onSimular: (alteracoes: Record<string, string>) => Promise<void>
  onResetar: () => Promise<void>
}

type AbaSimulacao = 'parametros' | 'fabricacao' | 'bobinagem'

function idStr(val: number | null | undefined, vazio = ''): string {
  return val !== null && val !== undefined ? String(val) : vazio
}

function numStr(val: number | null | undefined, fallback: string): string {
  return val !== null && val !== undefined ? String(val) : fallback
}

function montarValoresIniciais(sim: SimulacaoState): Record<string, string> {
  return {
    processo_impregnacao: sim.processo_impregnacao || '',
    condutor_fundo_id: idStr(sim.condutor_fundo_id),
    condutor_topo_id: idStr(sim.condutor_topo_id),
    iso_condutores_id: idStr(sim.iso_condutores_id, '-1'),
    iso_panqueca_id: idStr(sim.iso_panqueca_id, '-1'),
    iso_espiras_id: idStr(sim.iso_espiras_id, '-1'),
    iso_principal_id: idStr(sim.iso_principal_id),
    protecao_forma_sem_adesivo_id: idStr(sim.protecao_forma_sem_adesivo_id, '-1'),
    armalon_adesivado_id: idStr(sim.armalon_adesivado_id, '-1'),
    fita_condutiva_id: idStr(sim.fita_condutiva_id, '-1'),
    fita_semicondutiva_id: idStr(sim.fita_semicondutiva_id, '-1'),
    fita_fibra_vidro_id: idStr(sim.fita_fibra_vidro_id, '-1'),
    verniz_condutivo_id: idStr(sim.verniz_condutivo_id, '-1'),
    consolidacao_condutores_id: idStr(sim.consolidacao_condutores_id, '-1'),
    resina_f_id: idStr(sim.resina_f_id, '-1'),
    tinta_acabamento_id: idStr(sim.tinta_acabamento_id, '-1'),
    silfoscoper_id: idStr(sim.silfoscoper_id, '-1'),
    resina_cy_id: idStr(sim.resina_cy_id, '-1'),
    massa_condutiva_id: idStr(sim.massa_condutiva_id, '-1'),
    termoretratil_id: idStr(sim.termoretratil_id, '-1'),
    coeficiente_seguranca: numStr(sim.coeficiente_seguranca, '1.1'),
    folga_ranhura_mm: numStr(sim.folga_ranhura_mm, '0'),
    sobreposicao_iso_principal_pct: numStr(sim.sobreposicao_iso_principal_pct, '50'),
    sobreposicao_iso_panqueca_pct: numStr(sim.sobreposicao_iso_panqueca_pct, '50'),
    sobreposicao_semicondutiva_pct: numStr(sim.sobreposicao_semicondutiva_pct, '50'),
    comprimento_semicondutiva_cabeceira_mm: numStr(sim.comprimento_semicondutiva_cabeceira_mm, '200'),
    sobreposicao_fibra_vidro_pct: numStr(sim.sobreposicao_fibra_vidro_pct, '30'),
  }
}

const inputBase =
  'w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 transition focus:border-amber-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20'

function SelectMaterial({
  etapa,
  label,
  campo,
  valor,
  opcoes,
  contexto,
  apiSelecaoUrl,
  suportaBuscaMedidas = false,
  criteriosProjeto,
  tipoFitaIsolante,
  vazioValor = '-1',
  vazioLabel = 'Nenhum',
  legado,
  onChange,
}: {
  etapa?: string
  label: string
  campo: string
  valor: string
  opcoes: OpcaoMaterial[]
  contexto: string
  apiSelecaoUrl?: string
  suportaBuscaMedidas?: boolean
  criteriosProjeto?: CriterioMedidaProjeto[]
  tipoFitaIsolante?: string
  vazioValor?: string
  vazioLabel?: string
  legado?: SelecaoLegadaCalculo
  onChange: (campo: string, valor: string) => void
}) {
  return (
    <div>
      <label className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
        {etapa && (
          <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
            {etapa}
          </span>
        )}
        <span className="truncate">{label}</span>
      </label>
      <SeletorMaterial
        valor={valor}
        valorVazio={vazioValor}
        aplicacaoLabel={label}
        placeholder={vazioLabel === 'Nenhum' ? 'Buscar ou deixar vazio...' : vazioLabel}
        opcoes={opcoes}
        contexto={contexto}
        apiSelecaoUrl={apiSelecaoUrl}
        suportaBuscaMedidas={suportaBuscaMedidas}
        criteriosProjeto={criteriosProjeto}
        tipoFitaIsolante={tipoFitaIsolante}
        compact
        onChange={(novoValor) => onChange(campo, novoValor)}
      />
      {legado && (
        <p className="mt-1 text-[11px] font-medium text-amber-700">
          {legado.mensagem || `Cadastro legado (${legado.nome}): selecione um material compatível.`}
        </p>
      )}
    </div>
  )
}

export function SimulacaoPanel({
  simulacao,
  opcoes,
  calculos,
  impregnacao,
  apiSelecaoUrl,
  isMultiespira,
  carregando,
  onEdicaoPendenteChange,
  onSimular,
  onResetar,
}: Props) {
  const [aberto, setAberto] = useState(false)
  const [aba, setAba] = useState<AbaSimulacao>('parametros')
  const [valores, setValores] = useState<Record<string, string>>(() =>
    montarValoresIniciais(simulacao),
  )
  const [alterados, setAlterados] = useState<Set<string>>(() => new Set())

  useEffect(() => {
    setValores(montarValoresIniciais(simulacao))
    setAlterados(new Set())
  }, [simulacao])

  const barrasIguais = Boolean(simulacao.barras_iguais_estator ?? true)
  const legadas = simulacao.selecoes_legadas || {}

  const processoEfetivoLocal = impregnacao?.obrigatorio
    ? impregnacao.processo_efetivo
    : valores.processo_impregnacao || impregnacao?.processo_efetivo || ''
  const tipoFitaExigidoLocal =
    processoEfetivoLocal === 'resin_rich'
      ? 'prepreg'
      : processoEfetivoLocal === 'vpi' || processoEfetivoLocal === 'manual'
        ? 'mica_seca'
        : undefined

  const criteriosProjetoTransposicao = useMemo<CriterioMedidaProjeto[] | undefined>(() => {
    const compTransp =
      calculos?.fundo?.comprimento_transposicao_mm ??
      calculos?.topo?.comprimento_transposicao_mm ??
      null
    if (typeof compTransp !== 'number' || !Number.isFinite(compTransp) || compTransp <= 0) {
      return undefined
    }
    const valorBr = String(Number(compTransp.toFixed(2))).replace('.', ',')
    return [
      {
        campo: 'largura_mm',
        operador: 'min',
        valor: valorBr,
        explicacao: `Largura mínima útil do rolo para cortar 1 peça da transposição (${valorBr} mm).`,
      },
    ]
  }, [calculos])

  function handleChange(campo: string, valor: string) {
    setValores((prev) => ({ ...prev, [campo]: valor }))
    setAlterados((prev) => {
      const next = new Set(prev)
      next.add(campo)
      return next
    })
  }

  function handleCondutorUnificado(valor: string) {
    setValores((prev) => ({
      ...prev,
      condutor_fundo_id: valor,
      condutor_topo_id: valor,
    }))
    setAlterados((prev) => {
      const next = new Set(prev)
      next.add('condutor_fundo_id')
      next.add('condutor_topo_id')
      return next
    })
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const payload: Record<string, string> = {}
    if (alterados.size === 0) {
      // Se clicou sem alterar nada, reenvia apenas parâmetros básicos
      payload.coeficiente_seguranca = valores.coeficiente_seguranca
      payload.folga_ranhura_mm = valores.folga_ranhura_mm
      payload.sobreposicao_iso_principal_pct = valores.sobreposicao_iso_principal_pct
    } else {
      alterados.forEach((campo) => {
        payload[campo] = valores[campo]
      })
    }
    await onSimular(payload)
  }

  const temAlteracaoPendente = alterados.size > 0
  useEffect(() => {
    onEdicaoPendenteChange?.(temAlteracaoPendente)
  }, [onEdicaoPendenteChange, temAlteracaoPendente])
  const temSimulacaoAtiva = Boolean(simulacao.tem_simulacao_ativa)

  return (
    <section className="rounded-2xl border border-amber-200/80 bg-white shadow-sm">
      {/* Cabeçalho compacto (sempre visível) */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
        <button
          type="button"
          onClick={() => setAberto((v) => !v)}
          className="flex flex-1 items-center gap-2 text-left"
        >
          <Sliders className="h-4 w-4 shrink-0 text-amber-600" />
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-amber-900">
                Simulação Temporária
              </span>
              <span className="text-[11px] font-medium text-slate-500">
                (não altera o cadastro da máquina)
              </span>
              {temSimulacaoAtiva && (
                <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                  Simulação ativa
                </span>
              )}
              {temAlteracaoPendente && (
                <span className="rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-bold text-blue-800">
                  {alterados.size} {alterados.size === 1 ? 'ajuste pendente' : 'ajustes pendentes'}
                </span>
              )}
            </div>
          </div>
        </button>

        <div className="flex items-center gap-2">
          {temSimulacaoAtiva && (
            <button
              type="button"
              disabled={carregando}
              onClick={onResetar}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Restaurar Padrão
            </button>
          )}
          <button
            type="button"
            onClick={() => setAberto((v) => !v)}
            className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
          >
            {aberto ? 'Ocultar' : 'Simular'}
            {aberto ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      {/* Corpo expansível organizado por Parâmetros | Fabricação | Bobinagem */}
      {aberto && (
        <form onSubmit={handleSubmit} className="space-y-4 border-t border-amber-100 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1">
              {(
                [
                  ['parametros', 'Parâmetros', Sliders],
                  ['fabricacao', 'Fabricação', Factory],
                  ['bobinagem', 'Bobinagem', Layers],
                ] as const
              ).map(([idAba, labelAba, IconComp]) => (
                <button
                  key={idAba}
                  type="button"
                  onClick={() => setAba(idAba)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    aba === idAba
                      ? 'bg-slate-900 text-white shadow-xs'
                      : 'text-slate-600 hover:bg-white'
                  }`}
                >
                  <IconComp className="h-3.5 w-3.5" />
                  {labelAba}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={carregando}
                onClick={onResetar}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Restaurar Padrão
              </button>
              <button
                type="submit"
                disabled={carregando}
                className="rounded-xl bg-amber-500 px-4 py-1.5 text-xs font-bold text-slate-950 shadow-xs transition hover:bg-amber-400 disabled:opacity-60"
              >
                {carregando ? 'Calculando...' : 'Aplicar Simulação'}
              </button>
            </div>
          </div>

          {aba === 'parametros' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Coeficiente de Segurança
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  value={valores.coeficiente_seguranca}
                  onChange={(e) => handleChange('coeficiente_seguranca', e.target.value)}
                  className={inputBase}
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Folga de Ranhura (mm)
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={valores.folga_ranhura_mm}
                  onChange={(e) => handleChange('folga_ranhura_mm', e.target.value)}
                  className={inputBase}
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Sobreposição Isolação Principal (%)
                </label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="95"
                  value={valores.sobreposicao_iso_principal_pct}
                  onChange={(e) => handleChange('sobreposicao_iso_principal_pct', e.target.value)}
                  className={inputBase}
                />
              </div>

              {isMultiespira && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Sobreposição Panqueca (%)
                  </label>
                  <input
                    type="number"
                    step="1"
                    min="0"
                    max="95"
                    value={valores.sobreposicao_iso_panqueca_pct}
                    onChange={(e) => handleChange('sobreposicao_iso_panqueca_pct', e.target.value)}
                    className={inputBase}
                  />
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Sobreposição Semicondutiva (%)
                </label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="95"
                  value={valores.sobreposicao_semicondutiva_pct}
                  onChange={(e) => handleChange('sobreposicao_semicondutiva_pct', e.target.value)}
                  className={inputBase}
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Comp. Semicondutiva Cabeceira (mm)
                </label>
                <input
                  type="number"
                  step="10"
                  min="0"
                  value={valores.comprimento_semicondutiva_cabeceira_mm}
                  onChange={(e) =>
                    handleChange('comprimento_semicondutiva_cabeceira_mm', e.target.value)
                  }
                  className={inputBase}
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Sobreposição Fibra de Vidro (%)
                </label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="95"
                  value={valores.sobreposicao_fibra_vidro_pct}
                  onChange={(e) => handleChange('sobreposicao_fibra_vidro_pct', e.target.value)}
                  className={inputBase}
                />
              </div>
            </div>
          )}

          {aba === 'fabricacao' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {/* Etapa 1: Condutor */}
              {isMultiespira || barrasIguais ? (
                <div>
                  <label className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                    <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                      Etapa 1
                    </span>
                    <span>{isMultiespira ? 'Condutor da Bobina' : 'Condutor (Topo e Fundo)'}</span>
                  </label>
                  <SeletorMaterial
                    valor={valores.condutor_fundo_id}
                    valorVazio=""
                    aplicacaoLabel={isMultiespira ? 'Condutor da Bobina' : 'Condutor (Topo e Fundo)'}
                    placeholder="Buscar condutor por nome, código ou medidas..."
                    opcoes={opcoes.condutores}
                    contexto="condutor"
                    apiSelecaoUrl={apiSelecaoUrl}
                    suportaBuscaMedidas
                    compact
                    onChange={(novoValor) => handleCondutorUnificado(novoValor)}
                  />
                </div>
              ) : (
                <>
                  <SelectMaterial
                    etapa="Etapa 1"
                    label="Condutor (Barra de Fundo)"
                    campo="condutor_fundo_id"
                    valor={valores.condutor_fundo_id}
                    opcoes={opcoes.condutores}
                    contexto="condutor"
                    apiSelecaoUrl={apiSelecaoUrl}
                    suportaBuscaMedidas
                    vazioValor=""
                    vazioLabel="Selecione..."
                    onChange={handleChange}
                  />
                  <SelectMaterial
                    etapa="Etapa 1"
                    label="Condutor (Barra de Topo)"
                    campo="condutor_topo_id"
                    valor={valores.condutor_topo_id}
                    opcoes={opcoes.condutores}
                    contexto="condutor"
                    apiSelecaoUrl={apiSelecaoUrl}
                    suportaBuscaMedidas
                    vazioValor=""
                    vazioLabel="Mesmo da Barra de Fundo"
                    onChange={handleChange}
                  />
                </>
              )}

              {/* Etapa 2: Montagem de barras */}
              {isMultiespira ? (
                <>
                  <SelectMaterial
                    etapa="Etapa 2"
                    label="Isolação da Panqueca"
                    campo="iso_panqueca_id"
                    valor={valores.iso_panqueca_id}
                    opcoes={opcoes.isolacoes_secundaria}
                    contexto="isolacao"
                    apiSelecaoUrl={apiSelecaoUrl}
                    suportaBuscaMedidas
                    legado={legadas.iso_panqueca_id}
                    onChange={handleChange}
                  />
                  <SelectMaterial
                    etapa="Etapa 2"
                    label="Isolação Entre Espiras"
                    campo="iso_espiras_id"
                    valor={valores.iso_espiras_id}
                    opcoes={opcoes.isolacoes_espiras || opcoes.isolacoes_secundaria}
                    contexto="isolacao"
                    apiSelecaoUrl={apiSelecaoUrl}
                    suportaBuscaMedidas
                    legado={legadas.iso_espiras_id}
                    onChange={handleChange}
                  />
                </>
              ) : (
                <SelectMaterial
                  etapa="Etapa 2"
                  label="Isolação da Transposição"
                  campo="iso_condutores_id"
                  valor={valores.iso_condutores_id}
                  opcoes={opcoes.isolacoes_secundaria}
                  contexto="isolacao"
                  apiSelecaoUrl={apiSelecaoUrl}
                  suportaBuscaMedidas
                  criteriosProjeto={criteriosProjetoTransposicao}
                  legado={legadas.iso_condutores_id}
                  onChange={handleChange}
                />
              )}

              {/* Etapa 4: Cura dos condutores */}
              <SelectMaterial
                etapa="Etapa 4"
                label="Resina para consolidação"
                campo="consolidacao_condutores_id"
                valor={valores.consolidacao_condutores_id}
                opcoes={opcoes.quimicos || []}
                contexto="resina_verniz"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 4"
                label="Armalon sem adesivo"
                campo="protecao_forma_sem_adesivo_id"
                valor={valores.protecao_forma_sem_adesivo_id}
                opcoes={opcoes.armalon_sem_adesivo || []}
                contexto="isolacao_sem_adesivo"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                legado={legadas.protecao_forma_sem_adesivo_id}
                onChange={handleChange}
              />

              {/* Etapa 7: Processo de impregnação + Isolação das barras */}
              <div>
                <label className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                  <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                    Etapa 7
                  </span>
                  <span className="truncate">Processo de impregnação</span>
                </label>
                {impregnacao?.obrigatorio ? (
                  <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-950">
                    <span className="font-bold">{impregnacao.processo_efetivo_label || 'Resin Rich'}</span>
                    <span className="ml-1.5 text-[11px] text-amber-800">
                      (obrigatório para {impregnacao.tensao_formatada} • compactação 65%)
                    </span>
                  </div>
                ) : impregnacao && impregnacao.opcoes?.length > 0 ? (
                  <select
                    value={valores.processo_impregnacao}
                    onChange={(e) => handleChange('processo_impregnacao', e.target.value)}
                    className={inputBase}
                  >
                    <option value="">Usar processo cadastrado / não definido</option>
                    {impregnacao.opcoes.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
                    {impregnacao?.pendencia || 'Tensão nominal sem regra automática de impregnação.'}
                  </div>
                )}
              </div>

              <SelectMaterial
                etapa="Etapa 7"
                label="Isolação principal"
                campo="iso_principal_id"
                valor={valores.iso_principal_id}
                opcoes={opcoes.isolacoes_principal}
                contexto="isolacao"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                tipoFitaIsolante={tipoFitaExigidoLocal}
                vazioValor=""
                vazioLabel="Selecione..."
                legado={legadas.iso_principal_id}
                onChange={handleChange}
              />

              {/* Etapa 10: Cura da isolação */}
              <SelectMaterial
                etapa="Etapa 10"
                label="Armalon adesivado"
                campo="armalon_adesivado_id"
                valor={valores.armalon_adesivado_id}
                opcoes={opcoes.armalon_adesivado || []}
                contexto="isolacao"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                legado={legadas.armalon_adesivado_id}
                onChange={handleChange}
              />

              {/* Etapa 14: Supressão de corona */}
              <SelectMaterial
                etapa="Etapa 14"
                label="Verniz condutivo"
                campo="verniz_condutivo_id"
                valor={valores.verniz_condutivo_id}
                opcoes={opcoes.quimicos || []}
                contexto="resina_verniz"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 14"
                label="Fita condutiva"
                campo="fita_condutiva_id"
                valor={valores.fita_condutiva_id}
                opcoes={opcoes.fitas_condutiva || []}
                contexto="fita"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 14"
                label="Fita semicondutiva"
                campo="fita_semicondutiva_id"
                valor={valores.fita_semicondutiva_id}
                opcoes={opcoes.fitas_semicondutiva || []}
                contexto="fita"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 14"
                label="Cadarço / Fita de acabamento"
                campo="fita_fibra_vidro_id"
                valor={valores.fita_fibra_vidro_id}
                opcoes={opcoes.fitas_fibra_vidro || []}
                contexto="fita"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 14"
                label="Resina de acabamento"
                campo="resina_f_id"
                valor={valores.resina_f_id}
                opcoes={opcoes.quimicos || []}
                contexto="resina_verniz"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />
              <SelectMaterial
                etapa="Etapa 14"
                label="Tinta"
                campo="tinta_acabamento_id"
                valor={valores.tinta_acabamento_id}
                opcoes={opcoes.quimicos || []}
                contexto="resina_verniz"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />

              {/* Etapa 16: Acabamento */}
              <SelectMaterial
                etapa="Etapa 16"
                label="Vareta Silfoscoper"
                campo="silfoscoper_id"
                valor={valores.silfoscoper_id}
                opcoes={opcoes.soldas || []}
                contexto="solda"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />
            </div>
          )}

          {aba === 'bobinagem' && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <SelectMaterial
                  label="Resina de impregnação (CY)"
                  campo="resina_cy_id"
                  valor={valores.resina_cy_id}
                  opcoes={opcoes.quimicos || []}
                  contexto="resina_verniz"
                  apiSelecaoUrl={apiSelecaoUrl}
                  onChange={handleChange}
                />
                {processoEfetivoLocal === 'resin_rich' && (
                  <p className="mt-1 text-[11px] text-slate-500">
                    Omitida no processo Resin Rich (resina já incorporada na fita prepreg).
                  </p>
                )}
              </div>
              <SelectMaterial
                label="Massa condutiva"
                campo="massa_condutiva_id"
                valor={valores.massa_condutiva_id}
                opcoes={opcoes.quimicos || []}
                contexto="resina_verniz"
                apiSelecaoUrl={apiSelecaoUrl}
                onChange={handleChange}
              />
              <SelectMaterial
                label="Tubo termorretrátil"
                campo="termoretratil_id"
                valor={valores.termoretratil_id}
                opcoes={opcoes.termoretrateis || []}
                contexto="termorretratil"
                apiSelecaoUrl={apiSelecaoUrl}
                suportaBuscaMedidas
                onChange={handleChange}
              />
            </div>
          )}
        </form>
      )}
    </section>
  )
}
