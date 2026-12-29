import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertCircle,
  ArrowLeft,
  Check,
  ChevronRight,
  Layers,
  Loader2,
  RotateCcw,
  Ruler,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { formatarMedidaBr } from './buscaMaterial'
import { useSelecaoMaterial } from './useSelecaoMaterial'
import type {
  CriterioMedidaProjeto,
  CriterioMedidaState,
  OpcaoMaterialSelecao,
  OperadorMedida,
} from './types'

export interface SelecionarMaterialModalProps {
  aberto: boolean
  embutido?: boolean
  apiUrl: string
  contexto: string
  aplicacao?: string
  processo?: string
  aplicacaoLabel: string
  ladoLabel?: string
  atualId?: number | string | null
  valorAtualLocal?: OpcaoMaterialSelecao | null
  tipoFitaIsolante?: string
  criteriosProjeto?: CriterioMedidaProjeto[]
  onConfirmar: (opcao: OpcaoMaterialSelecao) => void
  onFechar: () => void
}

const REGEX_DECIMAL_CAMPO = /^\s*\d+(?:[.,]\d+)?\s*$/

function obterFocaveis(container: HTMLElement | null): HTMLElement[] {
  if (!container) return []
  return Array.from(
    container.querySelectorAll<HTMLElement>(
      'button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => el.offsetParent !== null)
}

export function SelecionarMaterialModal({
  aberto,
  embutido = false,
  apiUrl,
  contexto,
  aplicacao,
  processo,
  aplicacaoLabel,
  ladoLabel,
  atualId,
  valorAtualLocal,
  tipoFitaIsolante,
  criteriosProjeto,
  onConfirmar,
  onFechar,
}: SelecionarMaterialModalProps) {
  const [q, setQ] = useState('')
  const [categoria, setCategoria] = useState('')
  const [adesivado, setAdesivado] = useState('')
  const [familiaId, setFamiliaId] = useState('')
  const [criteriosMedidas, setCriteriosMedidas] = useState<Record<string, CriterioMedidaState>>({})
  const [modo, setModo] = useState<'sugestoes' | 'outras'>('sugestoes')
  const [explicacaoProjeto, setExplicacaoProjeto] = useState<string | null>(null)
  const [errosLocais, setErrosLocais] = useState<Record<string, string>>({})

  const dialogRef = useRef<HTMLDivElement | null>(null)
  const buscaInputRef = useRef<HTMLInputElement | null>(null)

  useEffect(() => {
    if (!aberto) return
    setQ('')
    setCategoria('')
    setAdesivado('')
    setFamiliaId('')
    setCriteriosMedidas({})
    setModo('sugestoes')
    setExplicacaoProjeto(null)
    setErrosLocais({})
    const id = window.requestAnimationFrame(() => buscaInputRef.current?.focus())
    return () => window.cancelAnimationFrame(id)
  }, [aberto, contexto, aplicacaoLabel])

  // Valida localmente antes de mandar medida inválida ao servidor
  const criteriosParaConsulta = useMemo(() => {
    const limpos: Record<string, CriterioMedidaState> = {}
    Object.entries(criteriosMedidas).forEach(([campo, crit]) => {
      const txt = (crit.valor || '').trim()
      if (!txt) return
      if (REGEX_DECIMAL_CAMPO.test(txt) && Number(txt.replace(',', '.')) > 0) {
        limpos[campo] = crit
      }
    })
    return limpos
  }, [criteriosMedidas])

  const {
    dados,
    itens,
    carregando,
    carregandoMais,
    erro,
    errosCampos,
    carregarMais,
  } = useSelecaoMaterial({
    ativo: aberto,
    apiUrl,
    contexto,
    atualId,
    q,
    categoria,
    adesivado,
    tipoFitaIsolante,
    aplicacao,
    processo,
    familiaId,
    criteriosMedidas: criteriosParaConsulta,
    modo,
  })

  useEffect(() => {
    if (!aberto || embutido) return
    function onKeyDown(ev: KeyboardEvent) {
      if (ev.key === 'Escape') {
        ev.preventDefault()
        onFechar()
        return
      }
      if (ev.key === 'Tab') {
        const focaveis = obterFocaveis(dialogRef.current)
        if (focaveis.length === 0) return
        const primeiro = focaveis[0]
        const ultimo = focaveis[focaveis.length - 1]
        const ativo = document.activeElement as HTMLElement | null
        if (ev.shiftKey) {
          if (!ativo || ativo === primeiro || !dialogRef.current?.contains(ativo)) {
            ev.preventDefault()
            ultimo.focus()
          }
        } else if (!ativo || ativo === ultimo || !dialogRef.current?.contains(ativo)) {
          ev.preventDefault()
          primeiro.focus()
        }
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [aberto, embutido, onFechar])

  if (!aberto) return null

  const valorAtual = dados?.valor_atual || valorAtualLocal || null
  const categorias = dados?.categorias || []
  const medidasDisponiveis = dados?.medidas_disponiveis || []
  const familiasDisponiveis = dados?.familias_disponiveis || []
  const temSemModelo = Boolean(dados?.tem_sem_modelo)
  const temCriteriosMedida = Boolean(dados?.tem_criterios_medida)
  const todosErrosCampos = { ...errosCampos, ...errosLocais }

  function atualizarMedidaValor(campo: string, valor: string) {
    setExplicacaoProjeto(null)
    setModo('sugestoes')
    setCriteriosMedidas((prev) => ({
      ...prev,
      [campo]: {
        operador: prev[campo]?.operador || 'igual',
        valor,
      },
    }))
    const txt = valor.trim()
    if (!txt) {
      setErrosLocais((prev) => {
        const copia = { ...prev }
        delete copia[campo]
        return copia
      })
    } else if (!REGEX_DECIMAL_CAMPO.test(txt) || Number(txt.replace(',', '.')) <= 0) {
      setErrosLocais((prev) => ({
        ...prev,
        [campo]: 'Informe um número decimal positivo (vírgula ou ponto, sem separador de milhar).',
      }))
    } else {
      setErrosLocais((prev) => {
        const copia = { ...prev }
        delete copia[campo]
        return copia
      })
    }
  }

  function atualizarMedidaOperador(campo: string, operador: OperadorMedida) {
    setModo('sugestoes')
    setCriteriosMedidas((prev) => ({
      ...prev,
      [campo]: {
        operador,
        valor: prev[campo]?.valor || '',
      },
    }))
  }

  function aplicarMedidasDoProjeto() {
    if (!criteriosProjeto || criteriosProjeto.length === 0) return
    const next: Record<string, CriterioMedidaState> = {}
    const explicacoes: string[] = []
    criteriosProjeto.forEach((c) => {
      next[c.campo] = { operador: c.operador, valor: c.valor }
      if (c.explicacao) explicacoes.push(c.explicacao)
    })
    setCriteriosMedidas(next)
    setErrosLocais({})
    setModo('sugestoes')
    setExplicacaoProjeto(explicacoes.join(' · '))
  }

  function limparCriterios() {
    setQ('')
    setCategoria('')
    setAdesivado('')
    setFamiliaId('')
    setCriteriosMedidas({})
    setErrosLocais({})
    setModo('sugestoes')
    setExplicacaoProjeto(null)
    buscaInputRef.current?.focus()
  }

  // Facetas de espessura/largura para navegação hierárquica quando um modelo está selecionado
  const espessurasDoModelo = useMemo(() => {
    if (!familiaId || !itens.length) return []
    const set = new Set<string>()
    itens.forEach((it) => {
      const e = it.medidas?.espessura_mm
      if (e) set.add(e)
    })
    return Array.from(set).sort((a, b) => Number(a) - Number(b))
  }, [familiaId, itens])

  const largurasDoModelo = useMemo(() => {
    if (!familiaId || !itens.length) return []
    const set = new Set<string>()
    itens.forEach((it) => {
      const l = it.medidas?.largura_mm
      if (l) set.add(l)
    })
    return Array.from(set).sort((a, b) => Number(a) - Number(b))
  }, [familiaId, itens])

  const conteudo = (
    <div
      ref={dialogRef}
      role={embutido ? undefined : 'dialog'}
      aria-modal={embutido ? undefined : true}
      aria-labelledby="modal-selecionar-material-titulo"
      className={
        embutido
          ? 'flex h-full flex-col bg-white'
          : 'flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl'
      }
    >
      {/* Cabeçalho */}
      <div className="flex items-start justify-between gap-3 border-b border-slate-200 bg-slate-50 px-5 py-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            {embutido && (
              <button
                type="button"
                onClick={onFechar}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Voltar
              </button>
            )}
            <h2
              id="modal-selecionar-material-titulo"
              className="flex items-center gap-2 text-base font-bold text-slate-900"
            >
              <Ruler className="h-4 w-4 text-amber-600" />
              Selecionar material
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-600">
            <strong className="text-slate-800">{aplicacaoLabel}</strong>
            {ladoLabel ? ` · ${ladoLabel}` : ''}
            {dados?.sem_adesivo_obrigatorio ? ' · Somente materiais sem adesivo' : ''}
          </p>
        </div>
        {!embutido && (
          <button
            type="button"
            onClick={onFechar}
            aria-label="Fechar seletor de material"
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-200 hover:text-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Corpo rolável */}
      <div className="flex-1 space-y-4 overflow-y-auto px-5 py-4">
        {/* Material atual */}
        {valorAtual && (
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-semibold uppercase tracking-wide text-[10px] text-slate-500">
                  Material atual:{' '}
                </span>
                <span className="font-bold text-slate-900">{valorAtual.nome}</span>
                {valorAtual.codigo && (
                  <span className="ml-1.5 font-mono text-[11px] text-slate-600">
                    [{valorAtual.codigo}]
                  </span>
                )}
              </div>
              {valorAtual.ativo === false && (
                <span className="rounded-full border border-amber-300 bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                  Inativo — seleção atual
                </span>
              )}
            </div>
            {valorAtual.resumo_curto && (
              <p className="mt-0.5 text-[11px] text-slate-600">{valorAtual.resumo_curto}</p>
            )}
          </div>
        )}

        {/* Categoria física (primeiro filtro) + Busca + Adesivo */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className={dados?.suporta_filtro_adesivo ? 'md:col-span-4' : 'md:col-span-5'}>
            <label
              htmlFor="seletor-modal-categoria"
              className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500"
            >
              Categoria física
            </label>
            <select
              id="seletor-modal-categoria"
              value={categoria}
              onChange={(e) => {
                setCategoria(e.target.value)
                setModo('sugestoes')
              }}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20"
            >
              <option value="">Todas as categorias disponíveis</option>
              {categorias.map((cat) => (
                <option key={cat.codigo} value={cat.codigo}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>

          <div className={dados?.suporta_filtro_adesivo ? 'md:col-span-6' : 'md:col-span-7'}>
            <label
              htmlFor="seletor-modal-busca"
              className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500"
            >
              Buscar por nome, código, referência ou medidas
            </label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                ref={buscaInputRef}
                id="seletor-modal-busca"
                type="text"
                value={q}
                onChange={(e) => {
                  setQ(e.target.value)
                  setModo('sugestoes')
                }}
                placeholder="Ex.: mica 1230g 0,12 x 25"
                className="w-full rounded-xl border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20"
              />
            </div>
          </div>

          {dados?.suporta_filtro_adesivo && (
            <div className="md:col-span-2">
              <label
                htmlFor="seletor-modal-adesivo"
                className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-slate-500"
              >
                Adesivo
              </label>
              <select
                id="seletor-modal-adesivo"
                value={adesivado}
                onChange={(e) => {
                  setAdesivado(e.target.value)
                  setModo('sugestoes')
                }}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20"
              >
                <option value="">Todos</option>
                <option value="false">Sem adesivo</option>
                <option value="true">Com adesivo</option>
              </select>
            </div>
          )}
        </div>

        {/* Navegação hierárquica opcional: Categoria -> Modelo -> Espessura -> Largura */}
        {familiasDisponiveis.length > 0 && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <div className="mb-2 flex flex-wrap items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-600">
              <Layers className="h-3.5 w-3.5 text-amber-600" />
              <span>Navegar por modelo</span>
              {categoria && (
                <>
                  <ChevronRight className="h-3 w-3 text-slate-400" />
                  <span className="text-slate-800">
                    {categorias.find((c) => c.codigo === categoria)?.label}
                  </span>
                </>
              )}
              {familiaId && (
                <>
                  <ChevronRight className="h-3 w-3 text-slate-400" />
                  <span className="text-amber-800">
                    {familiaId === 'sem_modelo'
                      ? 'Sem modelo agrupado'
                      : familiasDisponiveis.find((f) => String(f.id) === familiaId)?.nome}
                  </span>
                </>
              )}
            </div>
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => {
                  setFamiliaId('')
                  setModo('sugestoes')
                }}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                  familiaId === ''
                    ? 'bg-slate-900 text-white'
                    : 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
              >
                Todos os modelos
              </button>
              {familiasDisponiveis.map((fam) => (
                <button
                  key={fam.id}
                  type="button"
                  onClick={() => {
                    setFamiliaId(String(fam.id))
                    setModo('sugestoes')
                  }}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    familiaId === String(fam.id)
                      ? 'bg-amber-500 text-slate-950'
                      : 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  {fam.nome} ({fam.quantidade})
                </button>
              ))}
              {temSemModelo && (
                <button
                  type="button"
                  onClick={() => {
                    setFamiliaId('sem_modelo')
                    setModo('sugestoes')
                  }}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    familiaId === 'sem_modelo'
                      ? 'bg-slate-700 text-white'
                      : 'border border-slate-300 bg-white text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  Sem modelo agrupado
                </button>
              )}
            </div>

            {familiaId && familiaId !== 'sem_modelo' && (espessurasDoModelo.length > 0 || largurasDoModelo.length > 0) && (
              <div className="mt-2.5 flex flex-wrap items-center gap-3 border-t border-slate-200 pt-2 text-[11px]">
                {espessurasDoModelo.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1">
                    <span className="font-semibold text-slate-500">Espessura:</span>
                    {espessurasDoModelo.map((esp) => (
                      <button
                        key={esp}
                        type="button"
                        onClick={() => atualizarMedidaValor('espessura_mm', formatarMedidaBr(esp))}
                        className="rounded border border-slate-300 bg-white px-2 py-0.5 font-mono text-[11px] text-slate-800 hover:border-amber-500 hover:bg-amber-50"
                      >
                        {formatarMedidaBr(esp, 'mm')}
                      </button>
                    ))}
                  </div>
                )}
                {largurasDoModelo.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1">
                    <span className="font-semibold text-slate-500">Largura:</span>
                    {largurasDoModelo.map((larg) => (
                      <button
                        key={larg}
                        type="button"
                        onClick={() => atualizarMedidaValor('largura_mm', formatarMedidaBr(larg))}
                        className="rounded border border-slate-300 bg-white px-2 py-0.5 font-mono text-[11px] text-slate-800 hover:border-amber-500 hover:bg-amber-50"
                      >
                        {formatarMedidaBr(larg, 'mm')}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Parâmetros de pesquisa por medidas */}
        {medidasDisponiveis.length > 0 && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
                <SlidersHorizontal className="h-3.5 w-3.5 text-amber-600" />
                Critérios de medidas (opcional — deixe em branco para não restringir)
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {criteriosProjeto && criteriosProjeto.length > 0 && (
                  <button
                    type="button"
                    onClick={aplicarMedidasDoProjeto}
                    className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-1 text-[11px] font-semibold text-blue-800 transition hover:bg-blue-100"
                  >
                    <Ruler className="h-3 w-3" />
                    Usar medida do projeto
                  </button>
                )}
                <button
                  type="button"
                  onClick={limparCriterios}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 transition hover:bg-slate-100"
                >
                  <RotateCcw className="h-3 w-3" />
                  Limpar critérios
                </button>
              </div>
            </div>

            {explicacaoProjeto && (
              <p className="mb-2.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-[11px] text-blue-900">
                {explicacaoProjeto}
              </p>
            )}

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {medidasDisponiveis.map((m) => {
                const crit = criteriosMedidas[m.campo] || { operador: 'igual' as OperadorMedida, valor: '' }
                const erroCampo = todosErrosCampos[m.campo]
                return (
                  <div key={m.campo} className="rounded-lg border border-slate-200 bg-white p-2.5">
                    <label
                      htmlFor={`filtro-medida-${m.campo}`}
                      className="mb-1 flex items-center justify-between text-[11px] font-semibold text-slate-700"
                    >
                      <span>{m.rotulo}</span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                        {m.unidade}
                      </span>
                    </label>
                    <div className="flex gap-1.5">
                      <select
                        aria-label={`Comparação de ${m.rotulo}`}
                        value={crit.operador}
                        onChange={(e) => atualizarMedidaOperador(m.campo, e.target.value as OperadorMedida)}
                        className="w-28 shrink-0 rounded-lg border border-slate-300 bg-slate-50 px-2 py-1.5 text-xs text-slate-800 focus:border-amber-500 focus:outline-none"
                      >
                        <option value="igual">Igual</option>
                        <option value="min">No mínimo</option>
                        <option value="max">No máximo</option>
                      </select>
                      <input
                        id={`filtro-medida-${m.campo}`}
                        type="text"
                        inputMode="decimal"
                        autoComplete="off"
                        value={crit.valor}
                        onChange={(e) => atualizarMedidaValor(m.campo, e.target.value)}
                        placeholder={`Ex.: ${m.unidade === 'm' ? '50' : '0,12'}`}
                        className={`min-w-0 flex-1 rounded-lg border px-2.5 py-1.5 text-xs text-slate-900 focus:outline-none focus:ring-2 ${
                          erroCampo
                            ? 'border-rose-400 bg-rose-50/40 focus:border-rose-500 focus:ring-rose-500/20'
                            : 'border-slate-300 bg-white focus:border-amber-500 focus:ring-amber-500/20'
                        }`}
                      />
                    </div>
                    {erroCampo && (
                      <p className="mt-1 text-[10px] font-medium text-rose-700">{erroCampo}</p>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Alerta explícito quando não há candidatos aprovados para o contexto */}
        {dados?.politica_contexto?.sem_candidatos_aprovados && (
          <div
            role="status"
            className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <span>{dados.politica_contexto.motivo_contexto}</span>
          </div>
        )}

        {/* Erro de consulta */}
        {erro && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{erro}</span>
          </div>
        )}

        {/* Cabeçalho dos resultados + separação Sugestões vs Outras opções */}
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-bold text-slate-800">
              {temCriteriosMedida ? (
                modo === 'sugestoes' ? (
                  <span>Sugestões ({dados?.total_sugestoes ?? 0})</span>
                ) : (
                  <span>Outras opções do catálogo ({dados?.total_outras_opcoes ?? 0})</span>
                )
              ) : (
                <span>Resultados do catálogo ({dados?.total ?? itens.length})</span>
              )}
            </div>

            {temCriteriosMedida && (
              <div className="flex items-center gap-2">
                {modo === 'sugestoes' && (dados?.total_outras_opcoes ?? 0) > 0 && (
                  <button
                    type="button"
                    onClick={() => setModo('outras')}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 transition hover:bg-slate-100"
                  >
                    Ver outras opções ({dados?.total_outras_opcoes})
                  </button>
                )}
                {modo === 'outras' && (
                  <button
                    type="button"
                    onClick={() => setModo('sugestoes')}
                    className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-900 transition hover:bg-amber-100"
                  >
                    Voltar para sugestões ({dados?.total_sugestoes ?? 0})
                  </button>
                )}
              </div>
            )}
          </div>

          {carregando ? (
            <div className="flex items-center justify-center gap-2 py-10 text-xs font-semibold text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-amber-600" />
              Consultando catálogo...
            </div>
          ) : itens.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center">
              <p className="text-xs font-semibold text-slate-700">
                {temCriteriosMedida && modo === 'sugestoes'
                  ? 'Nenhum material ativo atende a todos os critérios de medida informados.'
                  : 'Nenhum material ativo encontrado para os filtros informados.'}
              </p>
              <div className="mt-3 flex flex-wrap justify-center gap-2">
                {temCriteriosMedida && modo === 'sugestoes' && (dados?.total_outras_opcoes ?? 0) > 0 && (
                  <button
                    type="button"
                    onClick={() => setModo('outras')}
                    className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
                  >
                    Ver outras opções ({dados?.total_outras_opcoes})
                  </button>
                )}
                <button
                  type="button"
                  onClick={limparCriterios}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                >
                  Limpar critérios
                </button>
                <button
                  type="button"
                  onClick={onFechar}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                >
                  Voltar à busca direta
                </button>
              </div>
            </div>
          ) : (
            <ul className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white">
              {itens.map((op) => {
                const selecionado = valorAtual?.id === op.id
                return (
                  <li
                    key={op.id}
                    className="flex flex-col gap-2 px-4 py-3 transition hover:bg-amber-50/40 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-sm font-bold text-slate-900">{op.nome}</span>
                        {op.codigo && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                            {op.codigo}
                          </span>
                        )}
                        {op.categoria_label && (
                          <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                            {op.categoria_label}
                          </span>
                        )}
                        {op.familia_nome && (
                          <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                            Modelo: {op.familia_nome}
                          </span>
                        )}
                        {selecionado && (
                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                            Atual
                          </span>
                        )}
                        {op.aptidao_status === 'apto' && (
                          <span
                            title={op.aptidao_motivo}
                            className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-800"
                          >
                            Apto
                          </span>
                        )}
                        {op.aptidao_status === 'inapto' && (
                          <span
                            title={op.aptidao_motivo}
                            className="rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-[10px] font-semibold text-rose-800"
                          >
                            Inapto
                          </span>
                        )}
                        {op.aptidao_status === 'pendente' && dados?.politica_contexto?.aplicacao && (
                          <span
                            title={op.aptidao_motivo}
                            className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800"
                          >
                            Aptidão pendente
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-slate-600">
                        {op.resumo_curto && <span>{op.resumo_curto}</span>}
                        {op.referencia && (
                          <span className="text-slate-500">Ref.: {op.referencia}</span>
                        )}
                      </div>

                      {op.propriedades && Object.keys(op.propriedades).length > 0 && (
                        <div className="flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-slate-500">
                          {op.propriedades.classe_termica && (
                            <span>Classe térmica: {op.propriedades.classe_termica}</span>
                          )}
                          {op.propriedades.tensao_maxima_kv && (
                            <span>Tensão máx.: {op.propriedades.tensao_maxima_kv}</span>
                          )}
                          {op.propriedades.propriedade_eletrica && (
                            <span>Prop. elétrica: {op.propriedades.propriedade_eletrica}</span>
                          )}
                        </div>
                      )}

                      {op.divergencias && op.divergencias.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 pt-0.5">
                          {op.divergencias.map((div) => (
                            <span
                              key={div.campo}
                              className="rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-900"
                            >
                              {div.rotulo}: {div.motivo}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <button
                      type="button"
                      onClick={() => onConfirmar(op)}
                      className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-amber-500 px-3.5 py-2 text-xs font-bold text-slate-950 shadow-xs transition hover:bg-amber-400"
                    >
                      <Check className="h-3.5 w-3.5" />
                      Selecionar
                    </button>
                  </li>
                )
              })}
            </ul>
          )}

          {dados?.has_more && (
            <div className="flex justify-center pt-1">
              <button
                type="button"
                disabled={carregandoMais}
                onClick={carregarMais}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-60"
              >
                {carregandoMais && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                Carregar mais resultados
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Rodapé */}
      <div className="flex items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3 text-[11px] text-slate-500">
        <span>
          A seleção usa as medidas reais cadastradas da variante; a escolha não certifica conformidade técnica.
        </span>
        <button
          type="button"
          onClick={onFechar}
          className="rounded-xl border border-slate-300 bg-white px-4 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
        >
          {embutido ? 'Voltar' : 'Cancelar'}
        </button>
      </div>
    </div>
  )

  if (embutido) {
    return conteudo
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onFechar()
        }
      }}
    >
      {conteudo}
    </div>
  )
}
