import { useMemo, useState } from 'react'
import { ChevronDown, ChevronUp, ClipboardList, Factory, Layers, SlidersHorizontal, Wrench } from 'lucide-react'
import {
  CardDimensoesBarra,
  fmt2,
  fmtMetrosTransposicao,
  fmtRolosTransposicao,
  MetricBox,
  rotuloRoloExibicao,
} from './CardDimensoesBarra'
import { FormulaInfoTooltip } from './FormulaInfoTooltip'
import type {
  CalculosResultado,
  FerramentasFabricacaoResumo,
  FitaConsolidadoDetalhe,
  InsumosCorteCondutores,
  IsoEntreColunasConsolidado,
  IsoTransposicaoConsolidado,
  MemoriaCalculo,
  ResultadoVariacaoCavalete,
} from './types'

interface Props {
  calculos: CalculosResultado
  isMultiespira: boolean
  coeficienteSeguranca: number
  ferramentas: FerramentasFabricacaoResumo | null
  materiaisReferencia?: Record<string, string | null>
}

interface SubComponenteResumo {
  nome: string
  calculado: string
  recomendado: string
}

interface LinhaConsolidada {
  key: string
  grupo: 'fabricacao' | 'ferramentas' | 'bobinagem'
  etapaNumero?: number
  etapaNome: string
  item: string
  material: string
  calculado: string
  recomendado: string
  detalheFita?: string | null
  aviso?: string | null
  memoria?: MemoriaCalculo | null
  componentes?: SubComponenteResumo[]
}

function num(v: unknown): number {
  const n = Number(v)
  return Number.isFinite(n) ? n : 0
}

function nomeMaterialLados(
  calculos: CalculosResultado,
  materialKey: string,
  resultadoKey: string,
): { nome: string; resultadoBase: CalculosResultado | null; temCalculo: boolean; aviso?: string | null } {
  const fundo = calculos?.fundo
  const topo = calculos?.topo
  const lados = [
    fundo ? { rotulo: 'Fundo', dados: fundo } : null,
    topo ? { rotulo: 'Topo', dados: topo } : null,
  ].filter(Boolean) as { rotulo: string; dados: CalculosResultado }[]

  const nomesDistintos: string[] = []
  let resultadoBase: CalculosResultado | null = null
  let temCalculo = false
  let aviso: string | null = null

  for (const lado of lados) {
    const res = lado.dados?.[resultadoKey]
    const mat = lado.dados?.[materialKey] || res?.material
    if (res?.calculavel) {
      temCalculo = true
      if (!resultadoBase) resultadoBase = res
      if (!aviso && res.aviso) aviso = String(res.aviso)
    }
    const nome = mat?.nome ? String(mat.nome).trim() : ''
    if (nome && !nomesDistintos.includes(nome)) {
      nomesDistintos.push(nome)
    }
  }

  return {
    nome: nomesDistintos.join(' / '),
    resultadoBase,
    temCalculo,
    aviso,
  }
}

function formatarRolosSufixo(rolos: number, aviso?: string | null): string {
  if (rolos > 0) return ` (${Math.round(rolos)} ${Math.round(rolos) === 1 ? 'rolo' : 'rolos'})`
  if (aviso) return ''
  return ''
}

function formatarComponentes(lista: unknown): SubComponenteResumo[] {
  if (!Array.isArray(lista) || !lista.length) return []
  return lista.map((comp: CalculosResultado) => {
    const embMargem = num(comp.embalagens_total_margem)
    const embKg = num(comp.embalagem_kg)
    const sufixoEmb =
      embMargem > 0 && embKg > 0 ? ` (${Math.round(embMargem)} un. × ${fmt2(embKg)} kg)` : ''
    return {
      nome: String(comp.nome || comp.papel || 'Componente'),
      calculado: `${fmt2(comp.kg_total)} kg`,
      recomendado: `${fmt2(comp.kg_total_margem)} kg${sufixoEmb}`,
    }
  })
}

export function ResumoConsolidadoLista({
  calculos,
  isMultiespira,
  coeficienteSeguranca,
  ferramentas,
  materiaisReferencia = {},
}: Props) {
  const [intermediariosAbertos, setIntermediariosAbertos] = useState(false)
  const cons: CalculosResultado = calculos?.consolidado || {}
  const fitasCons: Record<string, FitaConsolidadoDetalhe> = cons.fitas || {}
  const memoriasCons: Record<string, MemoriaCalculo> = cons.memorias || {}
  const lote = calculos?.lote || null
  const base: CalculosResultado | null = calculos?.fundo || calculos?.topo || null
  const variacoes: ResultadoVariacaoCavalete[] = calculos.resultados_por_variacao || []

  const linhas = useMemo<LinhaConsolidada[]>(() => {
    const itens: LinhaConsolidada[] = []

    const addMetros = (cfg: {
      key: string
      grupo: 'fabricacao' | 'bobinagem'
      etapaNumero?: number
      etapaNome: string
      item: string
      materialKey: string
      resultadoKey: string
      calcVal: unknown
      margVal: unknown
      rolosVal?: unknown
      kgCalcVal?: unknown
      kgMargVal?: unknown
      metrosPorKgVal?: unknown
      unidadePrincipal?: unknown
    }) => {
      const info = nomeMaterialLados(calculos, cfg.materialKey, cfg.resultadoKey)
      if (!info.temCalculo || !info.nome) return
      const usaKg =
        cfg.unidadePrincipal === 'kg' &&
        cfg.kgCalcVal !== null &&
        cfg.kgCalcVal !== undefined
      if (usaKg) {
        const mKg = num(cfg.metrosPorKgVal)
        const baseLinear =
          mKg > 0
            ? `Base linear: ${fmt2(cfg.margVal)} m ÷ ${fmt2(mKg)} m/kg`
            : `Base linear: ${fmt2(cfg.margVal)} m`
        itens.push({
          key: cfg.key,
          grupo: cfg.grupo,
          etapaNumero: cfg.etapaNumero,
          etapaNome: cfg.etapaNome,
          item: cfg.item,
          material: info.nome,
          calculado: `${fmt2(cfg.kgCalcVal)} kg`,
          recomendado: `${fmt2(cfg.kgMargVal ?? cfg.kgCalcVal)} kg`,
          detalheFita: baseLinear,
          aviso: null,
          memoria: memoriasCons[cfg.key] || info.resultadoBase?.memoria_calculo || null,
        })
        return
      }
      const detalheFita = fitasCons[cfg.key]
      const rolos = detalheFita ? num(detalheFita.rolos_total_margem) : num(cfg.rolosVal)
      const metrosRec = num(cfg.margVal)
      const compRoloRaw =
        detalheFita?.comprimento_rolo_m ??
        info.resultadoBase?.comprimento_rolo_m ??
        info.resultadoBase?.base_calculo?.comprimento_rolo_m

      let textoDetalheFita: string | null = null
      let avisoLinha: string | null = null
      let recomendadoTxt = `${fmt2(cfg.margVal)} m${formatarRolosSufixo(rolos, info.aviso)}`

      if (detalheFita && detalheFita.politica_rolos === 'perda_fixa_2m') {
        const perdaM = num(detalheFita.perda_metros)
        const extras = detalheFita.rolos_extras_perda
        const compraSemMargem = num(detalheFita.rolos_total)
        const compraComMargem = num(detalheFita.rolos_total_margem)
        const pendentes = detalheFita.materiais_pendentes || []

        if (detalheFita.rolos_disponiveis && compraComMargem > 0) {
          const extrasTxt =
            extras !== null && extras !== undefined
              ? ` • +${Math.round(extras)} ${Math.round(extras) === 1 ? 'rolo extra' : 'rolos extras'}`
              : ''
          const semMargemTxt =
            compraSemMargem > 0 && compraSemMargem !== compraComMargem
              ? ` • Sem margem: ${Math.round(compraSemMargem)} ${Math.round(compraSemMargem) === 1 ? 'rolo' : 'rolos'}`
              : ''
          textoDetalheFita = `Perda: ${fmt2(perdaM)} m (2 m/peça)${extrasTxt}${semMargemTxt}`
          recomendadoTxt = `${fmt2(cfg.margVal)} m (${Math.round(compraComMargem)} ${Math.round(compraComMargem) === 1 ? 'rolo' : 'rolos'})`
        } else if (detalheFita.parcial && compraComMargem > 0) {
          textoDetalheFita = `Perda: ${fmt2(perdaM)} m (2 m/peça) • Subtotal parcial: ${Math.round(compraComMargem)} ${Math.round(compraComMargem) === 1 ? 'rolo' : 'rolos'}`
          avisoLinha = `Contagem parcial — falta comprimento do rolo para: ${pendentes.join(', ')}.`
          recomendadoTxt = `${fmt2(cfg.margVal)} m (${Math.round(compraComMargem)} parcial)`
        } else if (metrosRec > 0) {
          textoDetalheFita = `Perda: ${fmt2(perdaM)} m (2 m/peça)`
          avisoLinha = info.aviso || 'Comprimento do rolo não cadastrado — rolos indisponíveis.'
          recomendadoTxt = `${fmt2(cfg.margVal)} m`
        }
      } else {
        const semComprimentoRolo =
          metrosRec > 0 &&
          rolos <= 0 &&
          (Boolean(info.aviso) || (compRoloRaw !== undefined && compRoloRaw !== null && num(compRoloRaw) <= 0))
        if (semComprimentoRolo) {
          avisoLinha = info.aviso || 'Sem comprimento de rolo cadastrado'
        }
      }

      itens.push({
        key: cfg.key,
        grupo: cfg.grupo,
        etapaNumero: cfg.etapaNumero,
        etapaNome: cfg.etapaNome,
        item: cfg.item,
        material: info.nome,
        calculado: `${fmt2(cfg.calcVal)} m`,
        recomendado: recomendadoTxt,
        detalheFita: textoDetalheFita,
        aviso: avisoLinha,
        memoria: memoriasCons[cfg.key] || info.resultadoBase?.memoria_calculo || null,
      })
    }

    const addQuimico = (cfg: {
      key: string
      grupo: 'fabricacao' | 'bobinagem'
      etapaNumero?: number
      etapaNome: string
      item: string
      materialKey: string
      resultadoKey: string
      calcVal: unknown
      margVal: unknown
      embMargemVal?: unknown
      componentesVal?: unknown
    }) => {
      const info = nomeMaterialLados(calculos, cfg.materialKey, cfg.resultadoKey)
      if (!info.temCalculo || !info.nome) return
      const embs = num(cfg.embMargemVal)
      const sufixoEmb = embs > 0 ? ` (${Math.round(embs)} emb.)` : ''
      itens.push({
        key: cfg.key,
        grupo: cfg.grupo,
        etapaNumero: cfg.etapaNumero,
        etapaNome: cfg.etapaNome,
        item: cfg.item,
        material: info.nome,
        calculado: `${fmt2(cfg.calcVal)} kg`,
        recomendado: `${fmt2(cfg.margVal)} kg${sufixoEmb}`,
        memoria: memoriasCons[cfg.key] || info.resultadoBase?.memoria_calculo || null,
        componentes: formatarComponentes(cfg.componentesVal),
      })
    }

    // --- FABRICAÇÃO (ETAPAS 1 A 16) ---
    const cobreInfo = nomeMaterialLados(calculos, 'condutor', 'resultado_cobre')
    if (cobreInfo.temCalculo && cobreInfo.nome) {
      itens.push({
        key: 'condutor',
        grupo: 'fabricacao',
        etapaNumero: 1,
        etapaNome: 'Corte de condutores + Limpeza de pontas',
        item: 'Condutor (Cobre)',
        material: cobreInfo.nome,
        calculado: `${fmt2(cons.peso_cobre_total_kg)} kg`,
        recomendado: `${fmt2(cons.peso_cobre_total_margem_kg)} kg`,
        memoria: memoriasCons.condutor || cobreInfo.resultadoBase?.memoria_calculo || null,
      })
    }

    if (isMultiespira) {
      addMetros({
        key: 'iso_panqueca',
        grupo: 'fabricacao',
        etapaNumero: 2,
        etapaNome: 'Montagem de barras',
        item: 'Isolação da panqueca',
        materialKey: 'iso_panqueca',
        resultadoKey: 'resultado_iso_panqueca',
        calcVal: cons.iso_panqueca_metros_total,
        margVal: cons.iso_panqueca_metros_margem,
        rolosVal: cons.iso_panqueca_rolos_total,
        kgCalcVal: cons.iso_panqueca_kg_total,
        kgMargVal: cons.iso_panqueca_kg_margem,
        metrosPorKgVal: cons.iso_panqueca_metros_por_kg,
        unidadePrincipal: cons.iso_panqueca_unidade_principal,
      })
      addMetros({
        key: 'iso_espiras',
        grupo: 'fabricacao',
        etapaNumero: 2,
        etapaNome: 'Montagem de barras',
        item: 'Isolação entre espiras',
        materialKey: 'iso_espiras',
        resultadoKey: 'resultado_iso_espiras',
        calcVal: cons.iso_espiras_metros_total,
        margVal: cons.iso_espiras_metros_margem,
        rolosVal: cons.iso_espiras_rolos_total,
        kgCalcVal: cons.iso_espiras_kg_total,
        kgMargVal: cons.iso_espiras_kg_margem,
        metrosPorKgVal: cons.iso_espiras_metros_por_kg,
        unidadePrincipal: cons.iso_espiras_unidade_principal,
      })
    } else {
      const consIso = cons.iso_transposicao as IsoTransposicaoConsolidado | undefined
      if (consIso?.calculavel && consIso.materiais?.length) {
        const avisoParcial =
          consIso.parcial && consIso.lados_pendentes?.length
            ? `Resultado parcial — lado(s) pendente(s): ${consIso.lados_pendentes.map((p) => p.lado).join(', ')}.`
            : null

        consIso.materiais.forEach((matItem, idxMat) => {
          const nomeMat = matItem.material_nome || matItem.material?.nome || ''
          if (!nomeMat) return
          const mCalc = `${fmtMetrosTransposicao(matItem.metros_total)} m`
          const mRec = `${fmtMetrosTransposicao(matItem.metros_total_margem)} m`
          const usaKgTransp =
            matItem.unidade_principal === 'kg' &&
            matItem.kg_total !== null &&
            matItem.kg_total !== undefined
          const rotuloItem =
            consIso.materiais.length > 1 && matItem.lados_labels?.length
              ? `Isolação da transposição (${matItem.lados_labels.join(' + ')})`
              : 'Isolação da transposição'

          if (usaKgTransp) {
            const mKg = num(matItem.metros_por_kg)
            const baseLinear =
              mKg > 0 ? `Base linear: ${mRec} ÷ ${fmt2(mKg)} m/kg` : `Base linear: ${mRec}`
            itens.push({
              key: consIso.materiais.length > 1 ? `iso_transposicao_${idxMat}` : 'iso_transposicao',
              grupo: 'fabricacao',
              etapaNumero: 2,
              etapaNome: 'Montagem de barras',
              item: rotuloItem,
              material: nomeMat,
              calculado: `${fmt2(matItem.kg_total)} kg`,
              recomendado: `${fmt2(matItem.kg_total_margem ?? matItem.kg_total)} kg`,
              detalheFita: baseLinear,
              aviso: avisoParcial || null,
              memoria:
                memoriasCons.iso_transposicao ||
                calculos.fundo?.resultado_iso_transposicao?.memoria_calculo ||
                calculos.topo?.resultado_iso_transposicao?.memoria_calculo ||
                null,
            })
            return
          }

          const temRolosCalc =
            matItem.rolos_disponiveis &&
            matItem.rolos_equivalentes !== null &&
            matItem.rolos_equivalentes !== undefined
          const temRolosRec =
            matItem.rolos_disponiveis &&
            matItem.rolos_equivalentes_margem !== null &&
            matItem.rolos_equivalentes_margem !== undefined

          const sufixoCalc = temRolosCalc
            ? ` (${fmtRolosTransposicao(matItem.rolos_equivalentes)} ${rotuloRoloExibicao(matItem.rolos_equivalentes)} eq.)`
            : ''
          const sufixoRec = temRolosRec
            ? ` (${fmtRolosTransposicao(matItem.rolos_equivalentes_margem)} ${rotuloRoloExibicao(matItem.rolos_equivalentes_margem)} eq.)`
            : ''

          const avisosLinha = [matItem.aviso || null, avisoParcial].filter(Boolean).join(' ')

          itens.push({
            key: consIso.materiais.length > 1 ? `iso_transposicao_${idxMat}` : 'iso_transposicao',
            grupo: 'fabricacao',
            etapaNumero: 2,
            etapaNome: 'Montagem de barras',
            item: rotuloItem,
            material: nomeMat,
            calculado: `${mCalc}${sufixoCalc}`,
            recomendado: `${mRec}${sufixoRec}`,
            aviso: avisosLinha || null,
            memoria:
              memoriasCons.iso_transposicao ||
              calculos.fundo?.resultado_iso_transposicao?.memoria_calculo ||
              calculos.topo?.resultado_iso_transposicao?.memoria_calculo ||
              null,
          })
        })
      }
      const consCol = cons.iso_entre_colunas as IsoEntreColunasConsolidado | undefined
      if (consCol?.materiais?.length) {
        const avisoParcialCol =
          consCol.parcial && consCol.lados_pendentes?.length
            ? `Resultado parcial — lado(s) pendente(s): ${consCol.lados_pendentes.map((p) => p.lado).join(', ')}.`
            : null

        consCol.materiais.forEach((matItem, idxMat) => {
          const nomeMat = matItem.material_nome || matItem.material?.nome || ''
          if (!nomeMat) return
          const rotuloItem =
            consCol.materiais.length > 1 && matItem.lados_labels?.length
              ? `Isolação entre colunas (${matItem.lados_labels.join(' + ')})`
              : 'Isolação entre colunas'

          if (!matItem.calculavel) {
            itens.push({
              key: consCol.materiais.length > 1 ? `iso_entre_colunas_${idxMat}` : 'iso_entre_colunas',
              grupo: 'fabricacao',
              etapaNumero: 2,
              etapaNome: 'Montagem de barras',
              item: rotuloItem,
              material: nomeMat,
              calculado: '—',
              recomendado: 'Indisponível',
              aviso: matItem.motivo_indisponivel || consCol.motivo_indisponivel || 'Dados insuficientes para cálculo.',
              memoria: null,
            })
            return
          }

          const mCalc = `${fmtMetrosTransposicao(matItem.metros_total)} m`
          const mRec = `${fmtMetrosTransposicao(matItem.metros_total_margem)} m`
          let detalheCorte: string | null = null
          if (matItem.cortes?.length === 1) {
            const c = matItem.cortes[0]
            detalheCorte = `${c.tiras_por_comprimento} tiras/comp. • ${matItem.comprimentos_de_corte_margem} compr. de corte (+5% transversal)`
          } else if (matItem.cortes?.length > 1) {
            detalheCorte = `${matItem.cortes.length} cortes independentes • ${matItem.comprimentos_de_corte_margem} compr. de corte (+5% transversal)`
          }

          const avisosLinha = [matItem.aviso || null, matItem.status === 'parcial' ? null : avisoParcialCol]
            .filter(Boolean)
            .join(' ')

          itens.push({
            key: consCol.materiais.length > 1 ? `iso_entre_colunas_${idxMat}` : 'iso_entre_colunas',
            grupo: 'fabricacao',
            etapaNumero: 2,
            etapaNome: 'Montagem de barras',
            item: rotuloItem,
            material: nomeMat,
            calculado: mCalc,
            recomendado: mRec,
            detalheFita: detalheCorte,
            aviso: avisosLinha || null,
            memoria:
              memoriasCons.iso_entre_colunas ||
              calculos.fundo?.resultado_iso_entre_colunas?.memoria_calculo ||
              calculos.topo?.resultado_iso_entre_colunas?.memoria_calculo ||
              null,
          })
        })
      }
    }

    addQuimico({
      key: 'resina_consolidacao',
      grupo: 'fabricacao',
      etapaNumero: 4,
      etapaNome: 'Cura dos condutores',
      item: 'Resina para consolidação',
      materialKey: 'consolidacao_condutores',
      resultadoKey: 'resultado_resina_consolidacao',
      calcVal: cons.resina_consolidacao_kg_total,
      margVal: cons.resina_consolidacao_kg_margem,
      embMargemVal: cons.resina_consolidacao_embalagens_margem,
      componentesVal: cons.resina_consolidacao_componentes,
    })

    addMetros({
      key: 'protecao_forma_sem_adesivo',
      grupo: 'fabricacao',
      etapaNumero: 4,
      etapaNome: 'Cura dos condutores',
      item: 'Armalon sem adesivo',
      materialKey: 'protecao_forma_sem_adesivo',
      resultadoKey: 'resultado_protecao_forma_sem_adesivo',
      calcVal: cons.protecao_forma_sem_adesivo_metros_total,
      margVal: cons.protecao_forma_sem_adesivo_metros_margem,
      rolosVal: cons.protecao_forma_sem_adesivo_rolos_margem,
      kgCalcVal: cons.protecao_forma_sem_adesivo_kg_total,
      kgMargVal: cons.protecao_forma_sem_adesivo_kg_margem,
      metrosPorKgVal: cons.protecao_forma_sem_adesivo_metros_por_kg,
      unidadePrincipal: cons.protecao_forma_sem_adesivo_unidade_principal,
    })

    const isolacoesPrincipais = [
      { id: 'iso_principal', nome: 'Isolação principal' },
      { id: 'iso_principal_cabeceira', nome: 'Isolação principal — Cabeceiras' },
    ]
    for (const { id, nome } of isolacoesPrincipais) {
      const resultadoKey = `resultado_${id}`
      const isoPrincipalInfo = nomeMaterialLados(calculos, id, resultadoKey)
      const titulo = id === 'iso_principal' && isoPrincipalInfo.resultadoBase?.trecho_isolacao === 'Parte reta'
        ? 'Isolação principal — Parte reta'
        : nome
      if (isoPrincipalInfo.temCalculo && isoPrincipalInfo.nome) {
        const idxAntesIso = itens.length
        addMetros({
          key: id,
          grupo: 'fabricacao',
          etapaNumero: 7,
          etapaNome: 'Isolação das barras',
          item: titulo,
          materialKey: id,
          resultadoKey,
          calcVal: cons[`${id}_metros_total`],
          margVal: cons[`${id}_metros_margem`],
          rolosVal: cons[`${id}_rolos_total`],
          kgCalcVal: cons[`${id}_kg_total`],
          kgMargVal: cons[`${id}_kg_margem`],
          metrosPorKgVal: cons[`${id}_metros_por_kg`],
          unidadePrincipal: cons[`${id}_unidade_principal`],
        })
        const linhaIso = itens[idxAntesIso]
        if (!linhaIso) continue

        const resIso = isoPrincipalInfo.resultadoBase || {}
        const partesProc: string[] = []
        if (resIso.processo_impregnacao_label) {
          partesProc.push(String(resIso.processo_impregnacao_label))
        }
        if (resIso.compactacao_texto) {
          partesProc.push(`Compactação: ${resIso.compactacao_texto}`)
        }
        const nCamadasIso = resIso.n_camadas ?? resIso.camadas
        if (nCamadasIso) {
          partesProc.push(`${nCamadasIso} camadas`)
        }
        if (resIso.espessura_final_estimada_mm !== null && resIso.espessura_final_estimada_mm !== undefined) {
          partesProc.push(`Parede final est. ${fmt2(resIso.espessura_final_estimada_mm)} mm`)
        }
        if (partesProc.length) {
          linhaIso.detalheFita = linhaIso.detalheFita
            ? `${partesProc.join(' • ')} — ${linhaIso.detalheFita}`
            : partesProc.join(' • ')
        }
        if (resIso.provisorio || (id === 'iso_principal' && cons.iso_principal_provisorio)) {
          const avisoProv = resIso.aviso_provisorio || 'Cálculo provisório da isolação principal.'
          linhaIso.aviso = linhaIso.aviso ? `${avisoProv} ${linhaIso.aviso}` : avisoProv
        }
      } else if (isoPrincipalInfo.nome) {
        const resIsoPendente = calculos?.fundo?.[resultadoKey] || calculos?.topo?.[resultadoKey] || {}
        if (resIsoPendente.motivo_indisponivel) {
          itens.push({
            key: id,
            grupo: 'fabricacao',
            etapaNumero: 7,
            etapaNome: 'Isolação das barras',
            item: titulo,
            material: isoPrincipalInfo.nome,
            calculado: '—',
            recomendado: 'Indisponível',
            aviso: String(resIsoPendente.motivo_indisponivel),
          })
        }
      }
    }

    addMetros({
      key: 'armalon',
      grupo: 'fabricacao',
      etapaNumero: 10,
      etapaNome: 'Cura da isolação',
      item: 'Armalon adesivado',
      materialKey: 'armalon_adesivado',
      resultadoKey: 'resultado_armalon',
      calcVal: cons.armalon_metros_total,
      margVal: cons.armalon_metros_margem,
      rolosVal: cons.armalon_rolos_margem,
      kgCalcVal: cons.armalon_kg_total,
      kgMargVal: cons.armalon_kg_margem,
      metrosPorKgVal: cons.armalon_metros_por_kg,
      unidadePrincipal: cons.armalon_unidade_principal,
    })

    addQuimico({
      key: 'verniz_condutivo',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Verniz condutivo',
      materialKey: 'verniz_condutivo',
      resultadoKey: 'resultado_verniz_condutivo',
      calcVal: cons.verniz_condutivo_kg_total,
      margVal: cons.verniz_condutivo_kg_margem,
      componentesVal: cons.verniz_condutivo_componentes,
    })

    addMetros({
      key: 'fita_condutiva',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Fita condutiva',
      materialKey: 'fita_condutiva',
      resultadoKey: 'resultado_fita_condutiva',
      calcVal: cons.fita_condutiva_metros_total,
      margVal: cons.fita_condutiva_metros_margem,
      rolosVal: cons.fita_condutiva_rolos_total,
    })

    addMetros({
      key: 'fita_semicondutiva',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Fita semicondutiva',
      materialKey: 'fita_semicondutiva',
      resultadoKey: 'resultado_fita_semicondutiva',
      calcVal: cons.semicondutiva_metros_total,
      margVal: cons.semicondutiva_metros_margem,
      rolosVal: cons.semicondutiva_rolos_total,
    })

    if (materiaisReferencia.verniz_semicondutivo) {
      itens.push({
        key: 'verniz_semicondutivo',
        grupo: 'fabricacao',
        etapaNumero: 14,
        etapaNome: 'Supressão de corona',
        item: 'Verniz semicondutivo',
        material: materiaisReferencia.verniz_semicondutivo,
        calculado: '—',
        recomendado: 'Sem cálculo automático',
      })
    }

    addMetros({
      key: 'fita_fibra_vidro',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Cadarço de fibra de vidro / Fita de acabamento',
      materialKey: 'fita_fibra_vidro',
      resultadoKey: 'resultado_fita_fibra_vidro',
      calcVal: cons.fibra_vidro_metros_total,
      margVal: cons.fibra_vidro_metros_margem,
      rolosVal: cons.fibra_vidro_rolos_total,
    })

    addQuimico({
      key: 'resina_f',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Resina de acabamento',
      materialKey: 'resina_f',
      resultadoKey: 'resultado_resina_f',
      calcVal: cons.resina_f_kg_total,
      margVal: cons.resina_f_kg_margem,
      componentesVal: cons.resina_f_componentes,
    })

    addQuimico({
      key: 'tinta_acabamento',
      grupo: 'fabricacao',
      etapaNumero: 14,
      etapaNome: 'Supressão de corona',
      item: 'Tinta',
      materialKey: 'tinta_acabamento',
      resultadoKey: 'resultado_tinta',
      calcVal: cons.tinta_kg_total,
      margVal: cons.tinta_kg_margem,
      embMargemVal: cons.tinta_embalagens_margem,
      componentesVal: cons.tinta_componentes,
    })

    const soldaInfo = nomeMaterialLados(calculos, 'silfoscoper', 'resultado_silfoscoper')
    if (soldaInfo.temCalculo && soldaInfo.nome) {
      itens.push({
        key: 'silfoscoper',
        grupo: 'fabricacao',
        etapaNumero: 16,
        etapaNome: 'Acabamento',
        item: 'Vareta Silfoscoper',
        material: soldaInfo.nome,
        calculado: `${cons.silfoscoper_varetas_total ?? 0} un. (${fmt2(cons.silfoscoper_kg_total)} kg)`,
        recomendado: `${cons.silfoscoper_varetas_margem ?? 0} un. (${fmt2(cons.silfoscoper_kg_margem)} kg)`,
        memoria: memoriasCons.silfoscoper || soldaInfo.resultadoBase?.memoria_calculo || null,
      })
    }

    if (materiaisReferencia.lamina_solda) {
      itens.push({
        key: 'lamina_solda',
        grupo: 'fabricacao',
        etapaNumero: 16,
        etapaNome: 'Acabamento',
        item: 'Lâmina Silfoscoper',
        material: materiaisReferencia.lamina_solda,
        calculado: '—',
        recomendado: 'Sem cálculo automático',
      })
    }

    // --- FERRAMENTAS ---
    const insumosCorte = (calculos?.insumos_corte_condutores ?? null) as InsumosCorteCondutores | null
    const fmtInteiro = (valor: number) =>
      new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(valor)

    if (insumosCorte?.fita_crepe) {
      const fita = insumosCorte.fita_crepe
      const basePlur = fita.base_tipo === 'bobinas' ? 'bobinas' : 'barras'
      if (fita.calculavel && fita.quantidade !== null) {
        const qtdFmt = `${fmtInteiro(fita.quantidade)} ${fita.quantidade === 1 ? 'rolo' : 'rolos'}`
        itens.push({
          key: 'ferr_fita_crepe',
          grupo: 'ferramentas',
          etapaNumero: 1,
          etapaNome: 'Corte de condutores + Limpeza de pontas',
          item: 'Fita crepe',
          material:
            fita.quantidade_pecas !== null
              ? `Lote consolidado — ${fmtInteiro(fita.quantidade_pecas)} ${basePlur} (${fmtInteiro(fita.capacidade)} ${basePlur}/rolo)`
              : `Lote consolidado (${fmtInteiro(fita.capacidade)} ${basePlur}/rolo)`,
          calculado: qtdFmt,
          recomendado: qtdFmt,
          memoria: fita.memoria_calculo || null,
        })
      } else {
        itens.push({
          key: 'ferr_fita_crepe',
          grupo: 'ferramentas',
          etapaNumero: 1,
          etapaNome: 'Corte de condutores + Limpeza de pontas',
          item: 'Fita crepe',
          material: 'Corte de condutores (lote consolidado)',
          aviso: fita.motivo_indisponivel || 'Quantidade indisponível para o lote atual.',
          calculado: '—',
          recomendado: 'Indisponível',
          memoria: fita.memoria_calculo || null,
        })
      }
    }

    if (!isMultiespira && insumosCorte?.escova_rotativa) {
      const escova = insumosCorte.escova_rotativa
      if (escova.calculavel && escova.quantidade !== null) {
        const qtdFmt = `${fmtInteiro(escova.quantidade)} un.`
        const unPorPar = escova.unidades_por_par ?? 2
        const pares =
          escova.pares !== undefined && escova.pares !== null
            ? escova.pares
            : Math.round(escova.quantidade / unPorPar)
        itens.push({
          key: 'ferr_escova_rotativa',
          grupo: 'ferramentas',
          etapaNumero: 1,
          etapaNome: 'Corte de condutores + Limpeza de pontas',
          item: 'Escova rotativa',
          material:
            escova.total_condutores !== null
              ? `Lote consolidado — ${fmtInteiro(escova.total_condutores)} condutores (${fmtInteiro(pares)} ${pares === 1 ? 'par' : 'pares'} × ${unPorPar} un./par)`
              : `Lote consolidado (${fmtInteiro(escova.capacidade)} condutores/par)`,
          calculado: qtdFmt,
          recomendado: qtdFmt,
          memoria: escova.memoria_calculo || null,
        })
      } else {
        itens.push({
          key: 'ferr_escova_rotativa',
          grupo: 'ferramentas',
          etapaNumero: 1,
          etapaNome: 'Corte de condutores + Limpeza de pontas',
          item: 'Escova rotativa',
          material: 'Limpeza de pontas (Roebel)',
          aviso: escova.motivo_indisponivel || 'Dados insuficientes para o cálculo.',
          calculado: '—',
          recomendado: 'Indisponível',
          memoria: escova.memoria_calculo || null,
        })
      }
    }

    if (ferramentas) {
      itens.push({
        key: 'ferr_etiquetas',
        grupo: 'ferramentas',
        etapaNumero: 3,
        etapaNome: 'Identificação',
        item: 'Etiquetas',
        material: 'Identificação de barras/bobinas',
        calculado: `${ferramentas.etiquetas.automatico} un.`,
        recomendado: `${ferramentas.etiquetas.efetivo} un.`,
        memoria: ferramentas.memorias?.etiquetas || null,
      })

      const camposFerr = ferramentas.campos || {}
      const temFixacaoAutoRoebel =
        !isMultiespira &&
        ferramentas.cura_cond_barra_roscada_1?.automatico != null &&
        ferramentas.cura_cond_porca_1?.automatico != null

      const ferrManuais: [number, string, string, number | null | undefined][] = [
        [4, 'Cura dos condutores', 'Pote plástico', camposFerr.cura_cond_pote_plastico_qtd],
        ...(temFixacaoAutoRoebel
          ? []
          : ([
              [4, 'Cura dos condutores', 'Barra roscada', camposFerr.cura_cond_barra_roscada_qtd],
              [4, 'Cura dos condutores', 'Porca', camposFerr.cura_cond_porca_qtd],
            ] as [number, string, string, number | null | undefined][])),
        [4, 'Cura dos condutores', 'Formas', camposFerr.cura_cond_formas_qtd],
        [5, 'Acabamento dos condutores pós-cura', 'Gabarito', camposFerr.acab_cond_gabarito_qtd],
      ]
      ferrManuais.forEach(([numEt, nomeEt, nomeItem, qtd], i) => {
        if (qtd !== null && qtd !== undefined && qtd > 0) {
          itens.push({
            key: `ferr_m_${i}`,
            grupo: 'ferramentas',
            etapaNumero: numEt,
            etapaNome: nomeEt,
            item: nomeItem,
            material: 'Ferramenta de apoio',
            calculado: `${qtd} un.`,
            recomendado: `${qtd} un.`,
          })
        }
      })

      if (temFixacaoAutoRoebel && ferramentas.cura_cond_barra_roscada_1 && ferramentas.cura_cond_porca_1) {
        const br = ferramentas.cura_cond_barra_roscada_1
        const porca = ferramentas.cura_cond_porca_1
        const descLote = `Lote de ${br.tamanho_lote} barras (${br.lotes ?? 0} lote(s))`
        itens.push({
          key: 'ferr_cura_cond_barra_roscada_1',
          grupo: 'ferramentas',
          etapaNumero: 4,
          etapaNome: 'Cura dos condutores',
          item: 'Barra roscada 1"',
          material: descLote,
          calculado: `${br.automatico} un.`,
          recomendado: `${br.efetivo ?? br.automatico} un.`,
          memoria: ferramentas.memorias?.cura_cond_barra_roscada_1 || null,
        })
        itens.push({
          key: 'ferr_cura_cond_porca_1',
          grupo: 'ferramentas',
          etapaNumero: 4,
          etapaNome: 'Cura dos condutores',
          item: 'Porca 1"',
          material: descLote,
          calculado: `${porca.automatico} un.`,
          recomendado: `${porca.efetivo ?? porca.automatico} un.`,
          memoria: ferramentas.memorias?.cura_cond_porca_1 || null,
        })
      }

      itens.push({
        key: 'ferr_lixas',
        grupo: 'ferramentas',
        etapaNumero: 5,
        etapaNome: 'Acabamento dos condutores pós-cura',
        item: 'Lixas pós-cura',
        material: 'Acabamento de condutores',
        calculado: `${ferramentas.lixas.automatico} un.`,
        recomendado: `${ferramentas.lixas.efetivo} un.`,
        memoria: ferramentas.memorias?.lixas || null,
      })

      if (camposFerr.conf_cura_cond_gabarito_qtd) {
        itens.push({
          key: 'ferr_conf_cond',
          grupo: 'ferramentas',
          etapaNumero: 6,
          etapaNome: 'Conferência pós-cura condutores',
          item: 'Gabarito',
          material: 'Ferramenta de conferência',
          calculado: `${camposFerr.conf_cura_cond_gabarito_qtd} un.`,
          recomendado: `${camposFerr.conf_cura_cond_gabarito_qtd} un.`,
        })
      }

      ;(ferramentas.fixacoes_cura_isolacao || []).forEach((fix, idx) => {
        const tipo = fix.tipo === 'porca' ? 'Porca' : 'Barra roscada'
        const desc = fix.comprimento_mm ? `${fix.tamanho} × ${fix.comprimento_mm} mm` : fix.tamanho
        itens.push({
          key: `ferr_fix_${fix.id ?? idx}`,
          grupo: 'ferramentas',
          etapaNumero: 10,
          etapaNome: 'Cura da isolação',
          item: tipo,
          material: desc,
          calculado: `${fix.quantidade} un.`,
          recomendado: `${fix.quantidade} un.`,
        })
      })

      if (camposFerr.conf_cura_iso_gabarito_qtd) {
        itens.push({
          key: 'ferr_conf_iso',
          grupo: 'ferramentas',
          etapaNumero: 11,
          etapaNome: 'Conferência pós-cura isolação',
          item: 'Gabarito',
          material: 'Ferramenta de conferência',
          calculado: `${camposFerr.conf_cura_iso_gabarito_qtd} un.`,
          recomendado: `${camposFerr.conf_cura_iso_gabarito_qtd} un.`,
        })
      }

      if (camposFerr.acab_iso_lixa_qtd) {
        itens.push({
          key: 'ferr_acab_iso_lixa',
          grupo: 'ferramentas',
          etapaNumero: 12,
          etapaNome: 'Acabamento pós-cura',
          item: 'Lixa',
          material: 'Acabamento pós-cura',
          calculado: `${camposFerr.acab_iso_lixa_qtd} un.`,
          recomendado: `${camposFerr.acab_iso_lixa_qtd} un.`,
        })
      }
    }

    // --- BOBINAGEM ---
    const resCyBase = calculos?.fundo?.resultado_resina_cy || calculos?.topo?.resultado_resina_cy || {}
    if (!resCyBase.omitido_por_processo) {
      const cyInfo = nomeMaterialLados(calculos, 'resina_cy', 'resultado_resina_cy')
      if (cyInfo.temCalculo && cyInfo.nome) {
        addQuimico({
          key: 'resina_cy',
          grupo: 'bobinagem',
          etapaNome: 'Bobinagem',
          item: 'Resina de impregnação (CY)',
          materialKey: 'resina_cy',
          resultadoKey: 'resultado_resina_cy',
          calcVal: cons.resina_cy_kg_total,
          margVal: cons.resina_cy_kg_margem,
          componentesVal: cons.resina_cy_componentes,
        })
      } else if (cyInfo.nome && resCyBase.quantidade_pendente) {
        itens.push({
          key: 'resina_cy',
          grupo: 'bobinagem',
          etapaNome: 'Bobinagem',
          item: 'Resina de impregnação (CY)',
          material: cyInfo.nome,
          calculado: '—',
          recomendado: 'Quantitativo pendente',
          aviso: String(resCyBase.motivo_indisponivel || 'Dosagem para VPI / Impregnação manual pendente de definição.'),
        })
      }
    }

    const massaInfo = nomeMaterialLados(calculos, 'massa_condutiva', 'resultado_massa_condutiva')
    if (massaInfo.temCalculo && massaInfo.nome) {
      itens.push({
        key: 'massa_condutiva',
        grupo: 'bobinagem',
        etapaNome: 'Bobinagem',
        item: 'Massa condutiva',
        material: massaInfo.nome,
        calculado: `${fmt2(cons.massa_condutiva_total_kg)} kg`,
        recomendado: `${fmt2(cons.massa_condutiva_total_margem)} kg`,
        memoria: memoriasCons.massa_condutiva || massaInfo.resultadoBase?.memoria_calculo || null,
        componentes: formatarComponentes(cons.massa_condutiva_componentes),
      })
    }

    addMetros({
      key: 'termoretratil',
      grupo: 'bobinagem',
      etapaNome: 'Bobinagem',
      item: 'Tubo termorretrátil',
      materialKey: 'termoretratil',
      resultadoKey: 'resultado_termoretratil',
      calcVal: cons.termoretratil_metros_total,
      margVal: cons.termoretratil_metros_margem,
      rolosVal: cons.termoretratil_rolos_total,
    })

    const refsBobinagem: [string, string][] = [
      ['massa_enchimento', 'Massa de enchimento'],
      ['fita_sacrificio', 'Fita de sacrifício'],
      ['pavio_central', 'Pavio central'],
      ['aros_amarracao', 'Aros de amarração'],
      ['calcos_radiais', 'Calços radiais'],
      ['calcos_tangenciais', 'Calços tangenciais'],
      ['conexoes', 'Conexões'],
      ['barramentos_ligacao', 'Barramentos de ligação'],
      ['cunhagem', 'Cunhagem'],
      ['sensor', 'Sensor de temperatura'],
    ]
    refsBobinagem.forEach(([chave, rotulo]) => {
      if (isMultiespira && chave === 'pavio_central') return
      const nomeMat = materiaisReferencia[chave]
      if (nomeMat) {
        itens.push({
          key: `bob_ref_${chave}`,
          grupo: 'bobinagem',
          etapaNome: 'Bobinagem',
          item: rotulo,
          material: nomeMat,
          calculado: '—',
          recomendado: 'Sem cálculo automático',
        })
      }
    })

    return itens
  }, [calculos, cons, isMultiespira, ferramentas, materiaisReferencia])

  const grupos: {
    id: 'fabricacao' | 'ferramentas' | 'bobinagem'
    titulo: string
    Icon: typeof Factory
    itens: LinhaConsolidada[]
  }[] = [
    {
      id: 'fabricacao',
      titulo: 'Fabricação (Etapas 1 a 16)',
      Icon: Factory,
      itens: linhas.filter((l) => l.grupo === 'fabricacao'),
    },
    {
      id: 'ferramentas',
      titulo: 'Ferramentas de Fabricação',
      Icon: Wrench,
      itens: linhas.filter((l) => l.grupo === 'ferramentas'),
    },
    {
      id: 'bobinagem',
      titulo: 'Bobinagem (Materiais Restantes)',
      Icon: Layers,
      itens: linhas.filter((l) => l.grupo === 'bobinagem'),
    },
  ]

  return (
    <div className="space-y-5">
      {/* Cabeçalho do Resumo Consolidado */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <ClipboardList className="h-4 w-4 text-amber-600" />
            Resumo Consolidado — Quantidades Totais ({isMultiespira ? 'Bobinas' : 'Topo + Fundo'})
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Lista direta por etapa e item com material selecionado e consumo total. Passe o mouse no ícone de informação para ver a fórmula utilizada.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="rounded-lg bg-slate-100 px-3 py-1.5 font-mono font-bold text-slate-700">
            {calculos?.quantidade_barras_considerada ?? 0} {isMultiespira ? 'bobinas' : 'barras'}
          </span>
          {lote?.modo === 'simulado' && (
            <span className="rounded-lg bg-amber-100 px-2.5 py-1.5 font-semibold text-amber-900">
              Lote simulado
            </span>
          )}
          {calculos?.impregnacao?.processo_efetivo_label && (
            <span className="rounded-lg bg-indigo-50 px-3 py-1.5 font-semibold text-indigo-800">
              {calculos.impregnacao.processo_efetivo_label}
              {calculos.impregnacao.compactacao_texto
                ? ` • Compactação: ${calculos.impregnacao.compactacao_texto}`
                : ''}
            </span>
          )}
          <span className="rounded-lg bg-amber-50 px-3 py-1.5 font-mono font-bold text-amber-800">
            Coef. Seg.: {fmt2(coeficienteSeguranca)}×
          </span>
        </div>
      </div>

      {variacoes.length > 0 && (
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <h3 className="px-5 py-3.5 text-sm font-bold text-slate-900">
            {String(calculos?.tipo || '').toLowerCase().includes('cavalete')
              ? 'Condutor por tamanho de bobina Cavalete'
              : 'Condutor por tamanho de bobina'}
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-50 text-left text-slate-600">
                <tr>
                  {['Bobina', 'Passo', 'Quantidade usada', 'Parte reta', 'Cabeceira', 'Espira', 'Cobre por bobina', 'kg por bobina', 'kg do grupo', 'kg com margem'].map((titulo) => (
                    <th scope="col" key={titulo} className="whitespace-nowrap px-3 py-2 font-semibold">{titulo}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {variacoes.map((item) => (
                  <tr key={item.ordem}>
                    <th scope="row" className="whitespace-nowrap px-3 py-2 text-left font-semibold">{item.nome}</th>
                    <td className="px-3 py-2">{item.passo}</td>
                    <td className="whitespace-nowrap px-3 py-2">
                      {item.quantidade_total}{item.quantidade_sobressalentes > 0 && ` (${item.quantidade_sobressalentes} sobress.)`}
                    </td>
                    {[item.parte_reta_mm, item.cabeceira_a_mm, item.comprimento_espira_media_mm, item.comprimento_cobre_por_bobina_mm].map((medida, i) => (
                      <td key={i} className="whitespace-nowrap px-3 py-2">{fmt2(medida)} mm</td>
                    ))}
                    {[item.peso_cobre_por_bobina_kg, item.peso_cobre_total_kg, item.peso_cobre_total_margem_kg].map((peso, i) => (
                      <td key={i} className="whitespace-nowrap px-3 py-2">{item.dados.resultado_cobre?.calculavel ? fmt2(peso) : '—'}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
              {variacoes.some((item) => item.dados.resultado_cobre?.calculavel) && (
                <tfoot className="bg-amber-50 font-bold text-slate-900">
                  <tr>
                    <th scope="row" colSpan={2} className="px-3 py-2 text-left">Total</th>
                    <td className="px-3 py-2">{calculos.quantidade_barras_considerada}</td>
                    <td colSpan={5} />
                    <td className="px-3 py-2">{fmt2(cons.peso_cobre_total_kg)}</td>
                    <td className="px-3 py-2">{fmt2(cons.peso_cobre_total_margem_kg)}</td>
                  </tr>
                </tfoot>
              )}
            </table>
          </div>
        </section>
      )}

      {/* Bloco Recolhível de Valores Intermediários (Dimensões da barra & Elétrica) */}
      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <button
          type="button"
          onClick={() => setIntermediariosAbertos((v) => !v)}
          className="flex w-full flex-wrap items-center justify-between gap-3 px-5 py-3.5 text-left transition hover:bg-slate-50"
        >
          <div className="flex items-center gap-2.5">
            <SlidersHorizontal className="h-4 w-4 text-amber-600" />
            <div>
              <span className="block text-sm font-bold text-slate-900">
                Valores intermediários (Dimensões da barra e indicadores elétricos)
              </span>
              <span className="text-xs text-slate-500">
                Densidade: {fmt2(calculos?.eletrica?.densidade_corrente_a_mm2)} A/mm² • Campo elétrico:{' '}
                {fmt2(calculos?.eletrica?.campo_eletrico_kv_mm)} kV/mm
                {base?.geometria_valida
                  ? ` • Parede: ${fmt2(base.parede_isolacao_mm)} mm • Folga calço: ${fmt2(base.espaco_calco_ranhura_mm)} mm`
                  : ''}
              </span>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700">
            {intermediariosAbertos ? 'Ocultar' : 'Expandir'}
            {intermediariosAbertos ? (
              <ChevronUp className="h-3.5 w-3.5" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" />
            )}
          </span>
        </button>

        {intermediariosAbertos && (
          <div className="space-y-4 border-t border-slate-200 bg-slate-50/40 p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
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
                  value={`${fmt2(base.parede_isolacao_mm)} mm / ${fmt2(base.espaco_calco_ranhura_mm)} mm`}
                />
              )}
            </div>

            {calculos?.barras_iguais ? (
              <CardDimensoesBarra
                res={base}
                titulo="Dimensões Intermediárias da Barra (Fundo e Topo Idênticas)"
                escopo="geral"
              />
            ) : (
              <div className="space-y-4">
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
              </div>
            )}
          </div>
        )}
      </div>

      {/* Tabelas Consolidadas por Grupo */}
      {grupos.map(({ id, titulo, Icon, itens }) => {
        if (!itens.length) return null
        return (
          <section
            key={id}
            className="rounded-2xl border border-slate-200 bg-white shadow-sm"
          >
            <div className="flex items-center justify-between gap-2 rounded-t-2xl border-b border-slate-200 bg-slate-50 px-5 py-3">
              <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Icon className="h-4 w-4 text-amber-600" />
                {titulo}
              </h3>
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
                {itens.length} {itens.length === 1 ? 'item' : 'itens'}
              </span>
            </div>

            <div className="overflow-x-visible">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50/60 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-2.5">Etapa</th>
                    <th className="px-4 py-2.5">Item</th>
                    <th className="px-4 py-2.5">Material escolhido</th>
                    <th className="px-4 py-2.5 text-right">Qtd. calculada</th>
                    <th className="px-4 py-2.5 text-right">Qtd. recomendada</th>
                    <th className="w-10 px-3 py-2.5 text-center" title="Memória de cálculo">
                      Fórmula
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {itens.map((linha) => (
                    <tr key={linha.key} className="align-top transition hover:bg-amber-50/30">
                      <td className="px-4 py-3 text-slate-600">
                        <div className="flex items-center gap-2">
                          {linha.etapaNumero !== undefined && (
                            <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-md bg-amber-100 px-1.5 text-[10px] font-bold text-amber-900">
                              {linha.etapaNumero}
                            </span>
                          )}
                          <span className="font-medium text-slate-700">{linha.etapaNome}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 font-semibold text-slate-900">{linha.item}</td>
                      <td className="px-4 py-3 text-slate-700">
                        <div className="font-medium text-slate-800">{linha.material}</div>
                        {linha.componentes && linha.componentes.length > 0 && (
                          <div className="mt-1.5 space-y-1 border-l-2 border-amber-200 pl-2.5 text-[11px] text-slate-600">
                            {linha.componentes.map((comp) => (
                              <div key={comp.nome} className="flex flex-wrap items-center gap-1.5">
                                <span className="font-semibold text-slate-700">{comp.nome}:</span>
                                <span className="font-mono text-slate-500">
                                  calc. {comp.calculado}
                                </span>
                                <span className="text-slate-300">•</span>
                                <span className="font-mono font-semibold text-slate-800">
                                  rec. {comp.recomendado}
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                        {linha.detalheFita && (
                          <div className="mt-1 text-[11px] font-medium text-slate-600">
                            {linha.detalheFita}
                          </div>
                        )}
                        {linha.aviso && (
                          <div className="mt-1 text-[11px] font-medium text-amber-700">
                            {linha.aviso}
                          </div>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono text-slate-700">
                        {linha.calculado}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono font-bold text-slate-900">
                        {linha.recomendado}
                      </td>
                      <td className="px-3 py-3 text-center">
                        <FormulaInfoTooltip
                          memoria={linha.memoria}
                          alinhar="right"
                          label={`Ver fórmula de ${linha.item}`}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )
      })}
    </div>
  )
}
