import { useMemo, useState } from 'react'
import { AlertCircle, ChevronDown, ChevronUp, Filter, PackageCheck, Ruler } from 'lucide-react'
import {
  fmt2,
  fmtMetrosTransposicao,
  fmtRolosTransposicao,
  rotuloRoloExibicao,
} from './CardDimensoesBarra'
import { FormulaInfoTooltip } from './FormulaInfoTooltip'
import type {
  CalculosResultado,
  FitaConsolidadoDetalhe,
  IsoEntreColunasConsolidado,
  IsoEntreColunasCorte,
  IsoEntreColunasMaterial,
  IsoTransposicaoConsolidado,
  IsoTransposicaoCorte,
  IsoTransposicaoMaterial,
  MemoriaCalculo,
  ResultadoVariacaoCavalete,
} from './types'

export type GrupoMaterial = 'condutor' | 'isolacao' | 'quimicos' | 'bobinagem'

interface Props {
  calculos: CalculosResultado
  grupo: GrupoMaterial
  isMultiespira: boolean
}

export interface DadoMaterial {
  label: string
  value: string
  raw?: number | null
  unidade?: string
  inteiro?: boolean
  somavel?: boolean
}

export interface UsoMaterial {
  configId: string
  designacao: string
  lado: string
  ladoChave: 'fundo' | 'topo'
  resultado: CalculosResultado
  dadosBase: CalculosResultado
  bases: DadoMaterial[]
  saidas: DadoMaterial[]
  memoria?: MemoriaCalculo | null
  memoriaConsolidada?: MemoriaCalculo | null
  detalheFitaConsolidado?: FitaConsolidadoDetalhe | null
  aviso?: string | null
  erro?: string
  variacoes?: ResultadoVariacaoCavalete[]
  consolidado?: CalculosResultado
}

export interface CardMaterial {
  key: string
  designacoes: string[]
  nome: string
  usos: UsoMaterial[]
}

export interface ConfiguracaoMaterial {
  id: string
  grupo: GrupoMaterial
  designacao: string
  familia: string
  materialKey: string
  resultadoKey: string
}

export const CONFIGURACOES: ConfiguracaoMaterial[] = [
  { id: 'condutor', grupo: 'condutor', familia: 'condutor', designacao: 'Condutor', materialKey: 'condutor', resultadoKey: 'resultado_cobre' },
  { id: 'iso_espiras', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação entre espiras', materialKey: 'iso_espiras', resultadoKey: 'resultado_iso_espiras' },
  { id: 'iso_panqueca', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação da panqueca', materialKey: 'iso_panqueca', resultadoKey: 'resultado_iso_panqueca' },
  { id: 'iso_transposicao', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação da transposição', materialKey: 'iso_condutores', resultadoKey: 'resultado_iso_transposicao' },
  { id: 'iso_entre_colunas', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação entre colunas', materialKey: 'iso_entre_colunas', resultadoKey: 'resultado_iso_entre_colunas' },
  { id: 'iso_principal', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação principal', materialKey: 'iso_principal', resultadoKey: 'resultado_iso_principal' },
  { id: 'iso_principal_cabeceira', grupo: 'isolacao', familia: 'isolacao', designacao: 'Isolação principal — Cabeceiras', materialKey: 'iso_principal_cabeceira', resultadoKey: 'resultado_iso_principal_cabeceira' },
  { id: 'fita_condutiva', grupo: 'isolacao', familia: 'fita', designacao: 'Fita condutiva', materialKey: 'fita_condutiva', resultadoKey: 'resultado_fita_condutiva' },
  { id: 'fita_semicondutiva', grupo: 'isolacao', familia: 'fita', designacao: 'Fita semicondutiva', materialKey: 'fita_semicondutiva', resultadoKey: 'resultado_fita_semicondutiva' },
  { id: 'fita_fibra_vidro', grupo: 'isolacao', familia: 'fita', designacao: 'Cadarço de fibra de vidro / Fita de acabamento', materialKey: 'fita_fibra_vidro', resultadoKey: 'resultado_fita_fibra_vidro' },
  { id: 'armalon', grupo: 'isolacao', familia: 'isolacao', designacao: 'Armalon adesivado', materialKey: 'armalon_adesivado', resultadoKey: 'resultado_armalon' },
  { id: 'protecao_forma_sem_adesivo', grupo: 'isolacao', familia: 'isolacao', designacao: 'Armalon sem adesivo', materialKey: 'protecao_forma_sem_adesivo', resultadoKey: 'resultado_protecao_forma_sem_adesivo' },
  { id: 'termoretratil', grupo: 'bobinagem', familia: 'termorretratil', designacao: 'Tubo termorretrátil', materialKey: 'termoretratil', resultadoKey: 'resultado_termoretratil' },
  { id: 'verniz_condutivo', grupo: 'quimicos', familia: 'resina', designacao: 'Verniz condutivo', materialKey: 'verniz_condutivo', resultadoKey: 'resultado_verniz_condutivo' },
  { id: 'resina_consolidacao', grupo: 'quimicos', familia: 'resina', designacao: 'Resina para consolidação', materialKey: 'consolidacao_condutores', resultadoKey: 'resultado_resina_consolidacao' },
  { id: 'resina_cy', grupo: 'bobinagem', familia: 'resina', designacao: 'Resina de impregnação (CY)', materialKey: 'resina_cy', resultadoKey: 'resultado_resina_cy' },
  { id: 'resina_f', grupo: 'quimicos', familia: 'resina', designacao: 'Resina de acabamento', materialKey: 'resina_f', resultadoKey: 'resultado_resina_f' },
  { id: 'tinta_acabamento', grupo: 'quimicos', familia: 'resina', designacao: 'Tinta', materialKey: 'tinta_acabamento', resultadoKey: 'resultado_tinta' },
  { id: 'massa_condutiva', grupo: 'bobinagem', familia: 'resina', designacao: 'Massa condutiva', materialKey: 'massa_condutiva', resultadoKey: 'resultado_massa_condutiva' },
  { id: 'silfoscoper', grupo: 'quimicos', familia: 'solda', designacao: 'Vareta Silfoscoper', materialKey: 'silfoscoper', resultadoKey: 'resultado_silfoscoper' },
]

const TITULOS: Record<GrupoMaterial, string> = {
  condutor: 'Condutor e geometria',
  isolacao: 'Isolamento e proteções',
  quimicos: 'Resinas, tintas e solda',
  bobinagem: 'Materiais de Bobinagem',
}

const DESCRICOES: Record<GrupoMaterial, string> = {
  condutor: 'Dimensões selecionadas, área de cobre, quantidade e massa calculada.',
  isolacao: 'Materiais isolantes e fitas com as medidas que alimentam cada estimativa.',
  quimicos: 'Consumíveis e misturas com dosagem, quantidade e massa prevista.',
  bobinagem: 'Materiais restantes da aba Bobinagem com cálculos ativos.',
}

function numero(valor: unknown): number | null {
  if (valor === null || valor === undefined || valor === '') return null
  const n = Number(valor)
  return Number.isFinite(n) ? n : null
}

function usaMassaIsolacao(resultado: CalculosResultado | null | undefined): boolean {
  return Boolean(
    resultado &&
      resultado.unidade_principal === 'kg' &&
      numero(resultado.kg_total) !== null,
  )
}

function anexarBasesMassaIsolacao(
  bases: DadoMaterial[],
  resultado: CalculosResultado,
  ehTransposicao = false,
) {
  if (!usaMassaIsolacao(resultado)) return
  adicionar(bases, 'Rendimento linear', resultado.metros_por_kg, 'm/kg')
  const mCalc = numero(resultado.metros_total)
  const mRec = numero(resultado.metros_total_margem)
  if (mCalc !== null) {
    bases.push({
      label: 'Consumo linear calculado',
      value: `${ehTransposicao ? fmtMetrosTransposicao(mCalc) : fmt2(mCalc)} m`,
      raw: mCalc,
      unidade: 'm',
    })
  }
  if (mRec !== null) {
    bases.push({
      label: 'Consumo linear recomendado',
      value: `${ehTransposicao ? fmtMetrosTransposicao(mRec) : fmt2(mRec)} m`,
      raw: mRec,
      unidade: 'm',
    })
  }
}

function formatarValor(n: number, unidade: string, inteiro = false): string {
  const formatado = inteiro
    ? new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(n)
    : fmt2(n)
  return unidade ? `${formatado} ${unidade}` : formatado
}

function adicionarTexto(lista: DadoMaterial[], label: string, valor: unknown) {
  if (typeof valor === 'string' && valor.trim()) lista.push({ label, value: valor })
}

function adicionar(
  lista: DadoMaterial[],
  label: string,
  valor: unknown,
  unidade = '',
  inteiro = false,
  somavel = false,
) {
  const n = numero(valor)
  if (n === null) return
  lista.push({
    label,
    value: formatarValor(n, unidade, inteiro),
    raw: n,
    unidade,
    inteiro,
    somavel,
  })
}

function dimensao(largura: unknown, altura: unknown): string | null {
  const l = numero(largura)
  const a = numero(altura)
  if (l === null || a === null) return null
  return `${fmt2(l)} × ${fmt2(a)} mm`
}

function adicionarDimensao(
  lista: DadoMaterial[],
  label: string,
  largura: unknown,
  altura: unknown,
) {
  const value = dimensao(largura, altura)
  if (value) lista.push({ label, value })
}

function obterBases(id: string, lado: CalculosResultado, resultado: CalculosResultado): DadoMaterial[] {
  const bases: DadoMaterial[] = []
  const base = resultado.base_calculo || {}

  if (id === 'condutor') {
    const condutor = lado.condutor || {}
    const forma = String(condutor.forma_display || '').toLowerCase()
    adicionarTexto(bases, 'Forma do condutor', condutor.forma_display)
    adicionarTexto(bases, 'Metal', condutor.material_display)
    if (forma.includes('redond')) {
      adicionar(bases, 'Diâmetro de cobre nu', condutor.diametro_mm, 'mm')
    } else if (forma.includes('quadrad')) {
      adicionar(bases, 'Lado de cobre nu', condutor.lado_mm, 'mm')
    } else {
      adicionarDimensao(bases, 'Largura × altura de cobre nu', condutor.largura_mm, condutor.altura_mm)
    }
    adicionarDimensao(bases, 'Largura × altura com isolação', condutor.largura_isolacao_mm, condutor.altura_isolacao_mm)
    adicionar(bases, 'Condutores por barra/espira', lado.n_condutores ?? lado.n_condutores_espira, '', true)
    adicionar(bases, 'Espiras por bobina', lado.n_espiras_bobina, '', true)
    adicionar(bases, 'Área de um condutor', resultado.area_condutor_mm2 ?? lado.area_condutor_mm2, 'mm²')
    adicionar(bases, 'Área do feixe de cobre', resultado.area_total_barra_mm2 ?? resultado.area_espira_mm2 ?? lado.area_total_cobre_barra_mm2, 'mm²')
    adicionar(bases, 'Comprimento de cobre por peça', lado.comprimento_total_cobre_mm, 'mm')
    adicionarDimensao(bases, 'Largura × altura da barra isolada', lado.largura_barra_isolada_mm, lado.altura_barra_isolada_reta_mm)
    return bases
  }

  if (id === 'iso_espiras') {
    adicionar(bases, 'Espiras por bobina', base.espiras_por_bobina, '', true)
    adicionar(bases, 'Interfaces entre espiras', base.interfaces_entre_espiras, '', true)
    adicionar(bases, 'Comprimento médio de uma espira', base.comprimento_espira_media_mm, 'mm')
    adicionar(bases, 'Espessura do material', base.espessura_isolacao_mm, 'mm')
    adicionar(bases, 'Quantidade de bobinas', base.n_bobinas, '', true, true)
    const compRolo = numero(resultado.comprimento_rolo_m ?? base.comprimento_rolo_m)
    if (compRolo !== null && compRolo > 0) {
      adicionar(bases, 'Comprimento nominal do rolo', compRolo, 'm')
    }
    if (resultado.politica_rolos === 'perda_fixa_2m' && !usaMassaIsolacao(resultado)) {
      adicionar(bases, 'Perda fixa por bobina', resultado.perda_por_peca_m ?? 2, 'm')
    }
    anexarBasesMassaIsolacao(bases, resultado)
    return bases
  }

  if (id === 'iso_transposicao') {
    adicionar(bases, 'Comprimento da transposição', resultado.comprimento_transposicao_mm, 'mm')
    adicionar(bases, 'Transposições por barra', resultado.n_transposicao, '', true)
    adicionar(bases, 'Quantidade de barras', resultado.n_barras ?? lado.n_barras, '', true, true)
    adicionar(bases, 'Largura do rolo', resultado.largura_rolo_mm, 'mm')
    adicionar(bases, 'Largura da tira', resultado.largura_tira_mm ?? 16, 'mm')
    adicionar(bases, 'Peças por tira', resultado.pecas_por_tira, '', true)
    adicionar(bases, 'Peças necessárias', resultado.pecas_necessarias, '', true)
    adicionar(bases, 'Tiras necessárias', resultado.tiras_necessarias, '', true)
    adicionar(bases, 'Peças excedentes', resultado.pecas_excedentes, '', true)
    adicionar(bases, 'Sobra transversal', resultado.sobra_transversal_mm, 'mm')
    const compRolo = numero(resultado.comprimento_rolo_m)
    if (compRolo !== null && compRolo > 0) {
      adicionar(bases, 'Comprimento do rolo', compRolo, 'm')
    } else if (!usaMassaIsolacao(resultado)) {
      adicionarTexto(bases, 'Comprimento do rolo', 'Não cadastrado')
    }
    anexarBasesMassaIsolacao(bases, resultado, true)
    return bases
  }

  if (id === 'iso_entre_colunas') {
    adicionar(bases, 'Altura do feixe na parte reta', resultado.altura_feixe_reta_mm, 'mm')
    if (resultado.fonte_altura === 'feixe_manual_orcamento') {
      adicionarTexto(bases, 'Origem da altura do feixe', 'Altura manual do orçamento (sem condutor)')
    }
    adicionar(bases, 'Largura reservada para corte (+5%)', resultado.largura_corte_mm, 'mm')
    adicionar(bases, 'Comprimento da tira (parte reta + excedentes)', resultado.comprimento_tira_mm, 'mm')
    adicionar(bases, 'Largura útil do rolo', resultado.largura_rolo_mm, 'mm')
    adicionar(bases, 'Quantidade de barras', resultado.n_barras ?? lado.n_barras, '', true, true)
    adicionar(bases, 'Tiras por comprimento', resultado.tiras_por_comprimento, '', true)
    adicionar(bases, 'Tiras necessárias', resultado.tiras_necessarias, '', true)
    adicionar(bases, 'Comprimentos de corte', resultado.comprimentos_de_corte, '', true)
    adicionar(bases, 'Tiras obtidas', resultado.tiras_obtidas, '', true)
    adicionar(bases, 'Tiras sobrantes', resultado.tiras_sobrantes, '', true)
    const compRolo = numero(resultado.comprimento_rolo_m)
    if (compRolo !== null && compRolo > 0) {
      adicionar(bases, 'Comprimento cadastrado do rolo', compRolo, 'm')
    }
    return bases
  }

  if (id === 'armalon' || id === 'protecao_forma_sem_adesivo') {
    adicionarDimensao(bases, 'Largura × altura das tiras', resultado.largura_tira_mm, resultado.altura_tira_mm)
    adicionar(bases, 'Comprimento de cada tira', resultado.comprimento_tira_mm, 'mm')
    adicionar(bases, 'Tiras por peça / lado', resultado.tiras_por_peca_cada_lado, '', true)
    adicionar(bases, 'Pares de rolinhos por rolo', resultado.pares_rolinhos_por_rolo, '', true)
    adicionar(bases, 'Tiras por rolinho', resultado.tiras_por_rolinho, '', true)
    anexarBasesMassaIsolacao(bases, resultado)
    return bases
  }

  if (id === 'termoretratil') {
    adicionar(bases, 'Consumo previsto por unidade', base.metros_por_bobina ?? base.metros_por_barra ?? resultado.metros_barra, 'm')
    adicionar(bases, 'Quantidade de bobinas/barras', base.n_bobinas ?? base.n_barras ?? lado.n_bobinas ?? lado.n_barras, '', true, true)
    const compRolo = numero(base.comprimento_rolo_m)
    if (compRolo !== null && compRolo > 0) {
      adicionar(bases, 'Comprimento do rolo', compRolo, 'm')
    }
    return bases
  }

  if (
    id === 'iso_panqueca' ||
    ehIsolacaoPrincipal(id) ||
    id === 'fita_condutiva' ||
    id === 'fita_semicondutiva' ||
    id === 'fita_fibra_vidro'
  ) {
    if (ehIsolacaoPrincipal(id)) {
      adicionarTexto(bases, 'Processo de impregnação', base.processo_impregnacao_label || resultado.processo_impregnacao_label)
      adicionarTexto(bases, 'Classificação da fita', base.tipo_fita_isolante_label || resultado.tipo_fita_isolante_label)
      adicionarTexto(bases, 'Compactação da isolação principal', base.compactacao_texto || resultado.compactacao_texto)
    }
    adicionar(bases, 'Largura da fita', base.largura_fita_mm, 'mm')
    adicionar(bases, ehIsolacaoPrincipal(id) ? 'Espessura nominal da fita' : 'Espessura da fita', base.espessura_fita_mm, 'mm')
    const compRolo = numero(resultado.comprimento_rolo_m ?? base.comprimento_rolo_m)
    if (compRolo !== null && compRolo > 0) {
      adicionar(bases, 'Comprimento nominal do rolo', compRolo, 'm')
    }
    adicionar(bases, 'Quantidade de bobinas/barras', base.n_bobinas ?? base.n_barras ?? lado.n_bobinas ?? lado.n_barras, '', true, true)
    if (resultado.politica_rolos === 'perda_fixa_2m' && !usaMassaIsolacao(resultado)) {
      adicionar(bases, 'Perda fixa por peça', resultado.perda_por_peca_m ?? 2, 'm')
    }
    adicionar(bases, 'Sobreposição', base.sobreposicao_pct, '%')
    if (ehIsolacaoPrincipal(id)) {
      adicionar(bases, 'Espessura por camada', base.espessura_por_camada_mm ?? resultado.espessura_por_camada_mm, 'mm')
      adicionar(bases, 'Parede de projeto', base.espessura_parede_mm, 'mm')
      if (numero(base.fator_compactacao ?? resultado.fator_compactacao) !== null) {
        adicionar(bases, 'Meta nominal antes da compactação', base.meta_nominal_mm ?? resultado.meta_nominal_mm, 'mm')
      }
      adicionar(bases, 'Camadas', base.camadas ?? resultado.n_camadas ?? resultado.camadas, '', true)
      adicionar(bases, 'Total nominal aplicado', base.espessura_nominal_aplicada_mm ?? resultado.espessura_nominal_aplicada_mm, 'mm')
      adicionar(bases, 'Parede final estimada', base.espessura_final_estimada_mm ?? resultado.espessura_final_estimada_mm, 'mm')
      adicionar(bases, 'Excedente de parede', base.excedente_parede_mm ?? resultado.excedente_parede_mm, 'mm')
    } else {
      adicionar(bases, 'Avanço efetivo por volta', base.passo_fita_mm, 'mm')
      adicionar(bases, 'Camadas', base.camadas, '', true)
      adicionar(bases, 'Parede isolante usada no cálculo', base.espessura_parede_mm, 'mm')
    }
    if (ehIsolacaoPrincipal(id)) {
      adicionar(bases, 'Avanço efetivo por volta', base.passo_fita_mm, 'mm')
    }
    const trechos = Array.isArray(base.trechos) ? base.trechos : []
    trechos.forEach((trecho: CalculosResultado, index: number) => {
      adicionarDimensao(
        bases,
        `Trecho ${index + 1}: comprimento × perímetro`,
        trecho.comprimento_mm,
        trecho.perimetro_mm,
      )
    })
    anexarBasesMassaIsolacao(bases, resultado)
    return bases
  }

  if (
    id === 'verniz_condutivo' ||
    id === 'resina_consolidacao' ||
    id === 'resina_cy' ||
    id === 'resina_f' ||
    id === 'tinta_acabamento'
  ) {
    adicionar(bases, 'Dosagem por barra/bobina', resultado.gramas_barra, 'g')
    adicionar(bases, 'Quantidade de barras/bobinas', lado.n_barras ?? lado.n_bobinas, '', true, true)
    adicionar(bases, 'Tamanho da embalagem', resultado.embalagem_kg, 'kg')
    const componentes = Array.isArray(resultado.componentes) ? resultado.componentes : []
    componentes.forEach((comp: CalculosResultado) => {
      const rotulo = comp.nome || comp.papel || 'Componente'
      const pct = numero(comp.percentual)
      const partes = numero(comp.partes_peso ?? comp.proporcao)
      if (pct !== null) {
        adicionarTexto(
          bases,
          `Mistura — ${rotulo}`,
          partes !== null ? `${fmt2(partes)} partes (${fmt2(pct)}%)` : `${fmt2(pct)}%`,
        )
      }
    })
    return bases
  }

  if (id === 'massa_condutiva') {
    adicionar(bases, 'Conjuntos considerados', resultado.conjuntos_10_barras, '', true)
    const componentes = Array.isArray(resultado.componentes) ? resultado.componentes : []
    if (componentes.length) {
      componentes.forEach((comp: CalculosResultado) => {
        const rotulo = comp.nome || comp.papel || 'Componente'
        const pct = numero(comp.percentual)
        const partes = numero(comp.partes_peso ?? comp.proporcao)
        if (pct !== null) {
          adicionarTexto(
            bases,
            `Mistura — ${rotulo}`,
            partes !== null ? `${fmt2(partes)} partes (${fmt2(pct)}%)` : `${fmt2(pct)}%`,
          )
        }
      })
    } else {
      adicionar(bases, 'Componente A', resultado.comp_a_kg_total, 'kg')
      adicionar(bases, 'Componente B', resultado.comp_b_kg_total, 'kg')
    }
    return bases
  }

  if (id === 'silfoscoper') {
    adicionar(bases, 'Varetas por barra/bobina', resultado.varetas_barra, '', true)
    adicionar(bases, 'Peso de cada vareta', resultado.peso_vareta_g, 'g')
    adicionar(bases, 'Quantidade de barras/bobinas', lado.n_barras ?? lado.n_bobinas, '', true, true)
    return bases
  }

  return bases
}

function adicionarComponentesResultado(lista: DadoMaterial[], res: CalculosResultado) {
  const componentes = Array.isArray(res.componentes) ? res.componentes : []
  componentes.forEach((componente: CalculosResultado) => {
    const nomeComp = componente.nome || componente.papel || 'Componente'
    adicionar(lista, `${nomeComp} — calculado`, componente.kg_total, 'kg', false, true)
    adicionar(lista, `${nomeComp} — com margem`, componente.kg_total_margem, 'kg', false, true)
    const embKg = numero(componente.embalagem_kg)
    const embMargem = numero(componente.embalagens_total_margem)
    if (embKg !== null && embKg > 0 && embMargem !== null) {
      adicionarTexto(
        lista,
        `${nomeComp} — embalagens`,
        `${Math.round(embMargem)} un. (${fmt2(embKg)} kg)`,
      )
    }
  })
}

function obterResultados(id: string, resultado: CalculosResultado): DadoMaterial[] {
  const saidas: DadoMaterial[] = []

  if (id === 'condutor') {
    adicionar(saidas, 'Área de cobre por peça', resultado.area_total_barra_mm2 ?? resultado.area_espira_mm2, 'mm²')
    adicionar(saidas, 'Peso de cobre por peça', resultado.peso_barra_kg, 'kg')
    adicionar(saidas, 'Peso total calculado', resultado.peso_total_kg, 'kg', false, true)
    adicionar(saidas, 'Peso recomendado com margem', resultado.peso_total_margem_kg, 'kg', false, true)
    return saidas
  }

  if (id === 'massa_condutiva') {
    const componentes = Array.isArray(resultado.componentes) ? resultado.componentes : []
    if (componentes.length) {
      adicionarComponentesResultado(saidas, resultado)
    } else {
      adicionar(saidas, 'Componente A calculado', resultado.comp_a_kg_total, 'kg', false, true)
      adicionar(saidas, 'Componente B calculado', resultado.comp_b_kg_total, 'kg', false, true)
    }
    adicionar(saidas, 'Massa total calculada', resultado.total_kg, 'kg', false, true)
    adicionar(saidas, 'Massa recomendada', resultado.total_kg_margem, 'kg', false, true)
    return saidas
  }

  if (id === 'silfoscoper') {
    adicionar(saidas, 'Varetas calculadas', resultado.varetas_total, 'un.', true, true)
    adicionar(saidas, 'Varetas recomendadas', resultado.varetas_total_margem, 'un.', true, true)
    adicionar(saidas, 'Peso calculado', resultado.kg_total, 'kg', false, true)
    adicionar(saidas, 'Peso recomendado', resultado.kg_total_margem, 'kg', false, true)
    return saidas
  }

  if (id === 'resina_consolidacao' || id === 'tinta_acabamento') {
    adicionar(saidas, 'Peso calculado', resultado.kg_total, 'kg', false, true)
    adicionar(saidas, 'Peso recomendado', resultado.kg_total_margem, 'kg', false, true)
    if (numero(resultado.embalagens_total) !== null && numero(resultado.embalagem_kg) && numero(resultado.embalagem_kg)! > 0) {
      adicionar(saidas, 'Embalagens calculadas', resultado.embalagens_total, 'un.', true, true)
      adicionar(saidas, 'Embalagens recomendadas', resultado.embalagens_total_margem, 'un.', true, true)
    }
    adicionarComponentesResultado(saidas, resultado)
    return saidas
  }

  if (id === 'verniz_condutivo' || id === 'resina_cy' || id === 'resina_f') {
    if (resultado.calculavel === false) return saidas
    adicionar(saidas, 'Consumo por barra/bobina', resultado.gramas_barra, 'g')
    adicionar(saidas, 'Peso total calculado', resultado.kg_total, 'kg', false, true)
    adicionar(saidas, 'Peso recomendado com margem', resultado.kg_total_margem, 'kg', false, true)
    adicionarComponentesResultado(saidas, resultado)
    return saidas
  }

  if (id === 'iso_transposicao') {
    if (resultado.calculavel === false) return saidas
    if (usaMassaIsolacao(resultado)) {
      adicionar(saidas, 'Massa total calculada', resultado.kg_total, 'kg', false, true)
      adicionar(saidas, 'Massa total recomendada', resultado.kg_total_margem ?? resultado.kg_total, 'kg', false, true)
      return saidas
    }
    const mCalc = numero(resultado.metros_total)
    const mRec = numero(resultado.metros_total_margem)
    if (mCalc !== null) {
      saidas.push({
        label: 'Metros necessários (calculado)',
        value: `${fmtMetrosTransposicao(mCalc)} m`,
        raw: mCalc,
        unidade: 'm',
      })
    }
    if (mRec !== null) {
      saidas.push({
        label: 'Metros necessários (com margem)',
        value: `${fmtMetrosTransposicao(mRec)} m`,
        raw: mRec,
        unidade: 'm',
      })
    }
    const rolosCalc = numero(resultado.rolos_equivalentes)
    const rolosRec = numero(resultado.rolos_equivalentes_margem)
    if (resultado.rolos_disponiveis && rolosCalc !== null && rolosRec !== null) {
      saidas.push({
        label: 'Rolos equivalentes (calculado)',
        value: `${fmtRolosTransposicao(rolosCalc)} ${rotuloRoloExibicao(rolosCalc)}`,
        raw: rolosCalc,
      })
      saidas.push({
        label: 'Rolos equivalentes (com margem)',
        value: `${fmtRolosTransposicao(rolosRec)} ${rotuloRoloExibicao(rolosRec)}`,
        raw: rolosRec,
      })
    } else {
      adicionarTexto(saidas, 'Rolos equivalentes', 'Comprimento do rolo não cadastrado')
    }
    return saidas
  }

  if (id === 'iso_entre_colunas') {
    if (resultado.calculavel === false) return saidas
    const mCalc = numero(resultado.metros_total)
    const mRec = numero(resultado.metros_total_margem)
    if (mCalc !== null) {
      saidas.push({
        label: 'Metros necessários (calculado)',
        value: `${fmtMetrosTransposicao(mCalc)} m`,
        raw: mCalc,
        unidade: 'm',
      })
    }
    if (mRec !== null) {
      saidas.push({
        label: 'Metros necessários (com margem)',
        value: `${fmtMetrosTransposicao(mRec)} m`,
        raw: mRec,
        unidade: 'm',
      })
    }
    adicionar(saidas, 'Comprimentos de corte (calculado)', resultado.comprimentos_de_corte, '', true)
    if (
      numero(resultado.comprimentos_de_corte_margem) !== null &&
      numero(resultado.comprimentos_de_corte_margem) !== numero(resultado.comprimentos_de_corte)
    ) {
      adicionar(saidas, 'Comprimentos de corte (com margem)', resultado.comprimentos_de_corte_margem, '', true)
    }
    return saidas
  }

  if (ehIsolacaoPrincipal(id) && resultado.calculavel === false) {
    return saidas
  }

  if (usaMassaIsolacao(resultado)) {
    adicionar(saidas, 'Massa total calculada', resultado.kg_total, 'kg', false, true)
    adicionar(saidas, 'Massa total recomendada', resultado.kg_total_margem ?? resultado.kg_total, 'kg', false, true)
    if (
      ehIsolacaoPrincipal(id) ||
      id === 'iso_panqueca'
    ) {
      adicionar(saidas, 'Voltas por unidade', resultado.voltas_barra, '', true)
    }
    return saidas
  }

  adicionar(saidas, 'Consumo por barra/bobina', resultado.metros_barra, 'm')
  adicionar(saidas, 'Consumo total calculado', resultado.metros_total, 'm', false, true)
  adicionar(saidas, 'Consumo total recomendado', resultado.metros_total_margem, 'm', false, true)

  const metrosRec = numero(resultado.metros_total_margem)
  if (resultado.politica_rolos === 'perda_fixa_2m') {
    adicionar(saidas, 'Perda estimada do lote (2 m/peça)', resultado.perda_metros, 'm', false, true)
    if (resultado.rolos_disponiveis) {
      if (numero(resultado.rolos_extras_perda) !== null) {
        adicionar(saidas, 'Rolos extras por perda', resultado.rolos_extras_perda, 'un.', true, false)
      }
      adicionar(saidas, 'Rolos para compra (sem margem)', resultado.rolos_total, 'un.', true, false)
      adicionar(saidas, 'Rolos recomendados (com margem)', resultado.rolos_total_margem, 'un.', true, false)
    } else if (metrosRec !== null && metrosRec > 0) {
      adicionarTexto(saidas, 'Rolos recomendados', 'Comprimento do rolo não cadastrado')
    }
  } else {
    const rolos = numero(resultado.rolos_total_margem ?? resultado.rolos_total)
    if (rolos !== null && rolos > 0) {
      adicionar(saidas, 'Rolos recomendados', rolos, 'un.', true, true)
    } else if (metrosRec !== null && metrosRec > 0) {
      adicionarTexto(saidas, 'Rolos recomendados', 'Não calculado (sem comp. do rolo)')
    }
  }

  if (id === 'armalon' || id === 'protecao_forma_sem_adesivo') {
    const pecasRolo = numero(resultado.pecas_por_rolo)
    if (pecasRolo !== null && pecasRolo > 0) {
      adicionar(saidas, 'Peças atendidas por rolo', pecasRolo, 'un.', true)
    }
  }
  if (
    id === 'fita_condutiva' ||
    ehIsolacaoPrincipal(id) ||
    id === 'iso_panqueca' ||
    id === 'fita_semicondutiva' ||
    id === 'fita_fibra_vidro'
  ) {
    adicionar(saidas, 'Voltas por unidade', resultado.voltas_barra, '', true)
  }
  return saidas
}

function ehIsolacaoPrincipal(id: string) {
  return id === 'iso_principal' || id === 'iso_principal_cabeceira'
}

export function montarCardsPorConfigs(
  calculos: CalculosResultado,
  configs: ConfiguracaoMaterial[],
  isMultiespira: boolean,
): CardMaterial[] {
  const lados = [
    calculos?.fundo && {
      chave: 'fundo' as const,
      rotulo: isMultiespira ? 'Bobina' : 'Barra de fundo',
      dados: calculos.fundo,
    },
    calculos?.topo && {
      chave: 'topo' as const,
      rotulo: 'Barra de topo',
      dados: calculos.topo,
    },
  ].filter(Boolean) as { chave: 'fundo' | 'topo'; rotulo: string; dados: CalculosResultado }[]
  const cardsPorMaterial = new Map<string, CardMaterial>()

  for (const config of configs) {
    if (isMultiespira && (config.id === 'iso_transposicao' || config.id === 'iso_entre_colunas')) continue
    if (!isMultiespira && (config.id === 'iso_espiras' || config.id === 'iso_panqueca')) continue
    for (const lado of lados) {
      const resultado = (lado.dados?.[config.resultadoKey] || {}) as CalculosResultado
      if (config.id === 'resina_cy' && resultado.omitido_por_processo) continue
      const material = lado.dados?.[config.materialKey] || resultado.material
      const nome = material?.nome
      if (!nome) continue

      const idMaterial = material.id ?? material.pk ?? String(nome).trim().toLocaleLowerCase()
      const key = `${config.familia}:${idMaterial}`
      const designacao = config.id === 'iso_principal' && resultado.trecho_isolacao === 'Parte reta'
        ? 'Isolação principal — Parte reta'
        : config.designacao
      const uso: UsoMaterial = {
        configId: config.id,
        designacao,
        lado: lado.rotulo,
        ladoChave: lado.chave,
        resultado,
        dadosBase: lado.dados,
        bases: obterBases(config.id, lado.dados, resultado),
        saidas: obterResultados(config.id, resultado),
        memoria: resultado.memoria_calculo || null,
        memoriaConsolidada: calculos.consolidado?.memorias?.[config.id] || null,
        detalheFitaConsolidado: calculos.consolidado?.fitas?.[config.id] || null,
        aviso: resultado.aviso || null,
        erro: resultado.calculavel === false ? resultado.motivo_indisponivel : undefined,
        variacoes: calculos.resultados_por_variacao,
        consolidado: calculos.consolidado,
      }
      const card = cardsPorMaterial.get(key)
      if (card) {
        card.usos.push(uso)
        if (!card.designacoes.includes(designacao)) card.designacoes.push(designacao)
      } else {
        cardsPorMaterial.set(key, {
          key,
          designacoes: [designacao],
          nome,
          usos: [uso],
        })
      }
    }
  }

  return [...cardsPorMaterial.values()]
}

export function montarCardsPorIds(
  calculos: CalculosResultado,
  ids: string[],
  isMultiespira: boolean,
): CardMaterial[] {
  const idSet = new Set(ids)
  const configs = CONFIGURACOES.filter((item) => idSet.has(item.id))
  return montarCardsPorConfigs(calculos, configs, isMultiespira)
}

function montarCards(calculos: CalculosResultado, grupo: GrupoMaterial, isMultiespira: boolean): CardMaterial[] {
  return montarCardsPorConfigs(
    calculos,
    CONFIGURACOES.filter((item) => item.grupo === grupo),
    isMultiespira,
  )
}

function usosSaoIdenticos(a: UsoMaterial, b: UsoMaterial): boolean {
  if (a.erro !== b.erro || a.aviso !== b.aviso) return false
  if (a.bases.length !== b.bases.length || a.saidas.length !== b.saidas.length) return false
  const mesmoBases = a.bases.every((item, i) => item.label === b.bases[i].label && item.value === b.bases[i].value)
  const mesmoSaidas = a.saidas.every((item, i) => item.label === b.saidas[i].label && item.value === b.saidas[i].value)
  return mesmoBases && mesmoSaidas
}

function saidasConsolidadasFita(
  detalhe: FitaConsolidadoDetalhe,
  consumoPorPeca?: DadoMaterial | null,
): DadoMaterial[] {
  const lista: DadoMaterial[] = []
  if (detalhe.unidade_principal === 'kg' && numero(detalhe.kg_total) !== null) {
    adicionar(lista, 'Massa total calculada', detalhe.kg_total, 'kg')
    adicionar(lista, 'Massa total recomendada', detalhe.kg_total_margem ?? detalhe.kg_total, 'kg')
    return lista
  }
  if (consumoPorPeca) {
    lista.push(consumoPorPeca)
  }
  adicionar(lista, 'Consumo total calculado', detalhe.metros_total, 'm')
  adicionar(lista, 'Consumo total recomendado', detalhe.metros_total_margem, 'm')
  adicionar(lista, 'Perda estimada do lote (2 m/peça)', detalhe.perda_metros, 'm')
  if (detalhe.rolos_disponiveis) {
    if (numero(detalhe.rolos_extras_perda) !== null) {
      adicionar(lista, 'Rolos extras por perda', detalhe.rolos_extras_perda, 'un.', true)
    }
    adicionar(lista, 'Rolos para compra (sem margem)', detalhe.rolos_total, 'un.', true)
    adicionar(lista, 'Rolos recomendados (com margem)', detalhe.rolos_total_margem, 'un.', true)
  } else if (detalhe.parcial) {
    if (numero(detalhe.rolos_extras_perda) !== null) {
      adicionar(lista, 'Rolos extras por perda (parcial)', detalhe.rolos_extras_perda, 'un.', true)
    }
    adicionar(lista, 'Rolos recomendados (parcial)', detalhe.rolos_total_margem, 'un.', true)
    if (detalhe.materiais_pendentes?.length) {
      adicionarTexto(lista, 'Sem comp. de rolo', detalhe.materiais_pendentes.join(', '))
    }
  } else if (detalhe.metros_total_margem > 0) {
    adicionarTexto(lista, 'Rolos recomendados', 'Comprimento do rolo não cadastrado')
  }
  return lista
}

function encontrarMaterialTransposicao(
  uso: UsoMaterial,
): { consIso: IsoTransposicaoConsolidado; matItem: IsoTransposicaoMaterial } | null {
  const consIso = uso.consolidado?.iso_transposicao as IsoTransposicaoConsolidado | undefined
  if (!consIso?.calculavel || !consIso.materiais?.length) return null
  const matUso = uso.dadosBase?.iso_condutores || uso.resultado?.material
  const idUso = matUso?.id ?? matUso?.pk ?? null
  const nomeUso = String(matUso?.nome || '').trim().toLocaleLowerCase()
  const matItem =
    consIso.materiais.find((item) => {
      if (idUso !== null && item.material?.id === idUso) return true
      const nomeItem = String(item.material_nome || item.material?.nome || '').trim().toLocaleLowerCase()
      return Boolean(nomeUso && nomeItem === nomeUso)
    }) || (consIso.materiais.length === 1 ? consIso.materiais[0] : null)
  if (!matItem) return null
  return { consIso, matItem }
}

function saidasConsolidadasTransposicao(matItem: IsoTransposicaoMaterial): DadoMaterial[] {
  if (matItem.unidade_principal === 'kg' && numero(matItem.kg_total) !== null) {
    const listaKg: DadoMaterial[] = []
    adicionar(listaKg, 'Massa total calculada', matItem.kg_total, 'kg')
    adicionar(listaKg, 'Massa total recomendada', matItem.kg_total_margem ?? matItem.kg_total, 'kg')
    return listaKg
  }
  const lista: DadoMaterial[] = [
    {
      label: 'Metros necessários (calculado)',
      value: `${fmtMetrosTransposicao(matItem.metros_total)} m`,
      raw: matItem.metros_total,
      unidade: 'm',
    },
    {
      label: 'Metros necessários (com margem)',
      value: `${fmtMetrosTransposicao(matItem.metros_total_margem)} m`,
      raw: matItem.metros_total_margem,
      unidade: 'm',
    },
  ]
  if (
    matItem.rolos_disponiveis &&
    matItem.rolos_equivalentes !== null &&
    matItem.rolos_equivalentes !== undefined &&
    matItem.rolos_equivalentes_margem !== null &&
    matItem.rolos_equivalentes_margem !== undefined
  ) {
    lista.push({
      label: 'Rolos equivalentes (calculado)',
      value: `${fmtRolosTransposicao(matItem.rolos_equivalentes)} ${rotuloRoloExibicao(matItem.rolos_equivalentes)}`,
      raw: matItem.rolos_equivalentes,
    })
    lista.push({
      label: 'Rolos equivalentes (com margem)',
      value: `${fmtRolosTransposicao(matItem.rolos_equivalentes_margem)} ${rotuloRoloExibicao(matItem.rolos_equivalentes_margem)}`,
      raw: matItem.rolos_equivalentes_margem,
    })
  } else {
    adicionarTexto(lista, 'Rolos equivalentes', 'Comprimento do rolo não cadastrado')
  }
  return lista
}

function basesCorteTransposicao(
  corte: IsoTransposicaoCorte,
  matItem?: IsoTransposicaoMaterial,
): DadoMaterial[] {
  const dados: DadoMaterial[] = []
  const usaKg = Boolean(matItem && matItem.unidade_principal === 'kg' && numero(matItem.kg_total) !== null)
  adicionar(dados, 'Comprimento da transposição', corte.comprimento_transposicao_mm, 'mm')
  const transpsDistintas = [...new Set((corte.lados || []).map((l) => l.n_transposicao).filter((v) => v !== null))]
  if (transpsDistintas.length === 1) {
    adicionar(dados, 'Transposições por barra', transpsDistintas[0], '', true)
  } else if (corte.lados?.length) {
    adicionarTexto(
      dados,
      'Transposições por barra',
      corte.lados.map((l) => `${l.lado}: ${l.n_transposicao ?? '—'}`).join(' • '),
    )
  }
  if (corte.lados?.length > 1) {
    adicionarTexto(
      dados,
      'Quantidade de barras',
      `${corte.n_barras_total} (${corte.lados.map((l) => `${l.lado}: ${l.n_barras}`).join(' + ')})`,
    )
  } else {
    adicionar(dados, 'Quantidade de barras', corte.n_barras_total, '', true)
  }
  adicionar(dados, 'Largura do rolo', corte.largura_rolo_mm, 'mm')
  adicionar(dados, 'Largura da tira', corte.largura_tira_mm ?? 16, 'mm')
  adicionar(dados, 'Peças por tira', corte.pecas_por_tira, '', true)
  adicionar(dados, 'Peças necessárias', corte.pecas_necessarias, '', true)
  adicionar(dados, 'Tiras necessárias', corte.tiras_necessarias, '', true)
  adicionar(dados, 'Peças excedentes', corte.pecas_excedentes, '', true)
  adicionar(dados, 'Sobra transversal', corte.sobra_transversal_mm, 'mm')
  if (corte.comprimento_rolo_m !== null && corte.comprimento_rolo_m > 0) {
    adicionar(dados, 'Comprimento do rolo', corte.comprimento_rolo_m, 'm')
  } else if (!usaKg) {
    adicionarTexto(dados, 'Comprimento do rolo', 'Não cadastrado')
  }
  if (usaKg && matItem) {
    adicionar(dados, 'Rendimento linear', matItem.metros_por_kg, 'm/kg')
    dados.push({
      label: 'Consumo linear calculado',
      value: `${fmtMetrosTransposicao(corte.metros_total)} m`,
      raw: corte.metros_total,
      unidade: 'm',
    })
    dados.push({
      label: 'Consumo linear recomendado',
      value: `${fmtMetrosTransposicao(corte.metros_total_margem)} m`,
      raw: corte.metros_total_margem,
      unidade: 'm',
    })
  }
  return dados
}

function encontrarMaterialEntreColunas(
  uso: UsoMaterial,
): { consCol: IsoEntreColunasConsolidado; matItem: IsoEntreColunasMaterial } | null {
  const consCol = uso.consolidado?.iso_entre_colunas as IsoEntreColunasConsolidado | undefined
  if (!consCol?.materiais?.length) return null
  const matUso = uso.dadosBase?.iso_entre_colunas || uso.resultado?.material
  const idUso = matUso?.id ?? matUso?.pk ?? null
  const nomeUso = String(matUso?.nome || '').trim().toLocaleLowerCase()
  const matItem =
    consCol.materiais.find((item) => {
      if (idUso !== null && item.material?.id === idUso) return true
      const nomeItem = String(item.material_nome || item.material?.nome || '').trim().toLocaleLowerCase()
      return Boolean(nomeUso && nomeItem === nomeUso)
    }) || (consCol.materiais.length === 1 ? consCol.materiais[0] : null)
  if (!matItem) return null
  return { consCol, matItem }
}

function saidasConsolidadasEntreColunas(matItem: IsoEntreColunasMaterial): DadoMaterial[] {
  if (!matItem.calculavel) return []
  const lista: DadoMaterial[] = [
    {
      label: 'Metros necessários (calculado)',
      value: `${fmtMetrosTransposicao(matItem.metros_total)} m`,
      raw: matItem.metros_total,
      unidade: 'm',
    },
    {
      label: 'Metros necessários (com margem)',
      value: `${fmtMetrosTransposicao(matItem.metros_total_margem)} m`,
      raw: matItem.metros_total_margem,
      unidade: 'm',
    },
  ]
  adicionar(lista, 'Comprimentos de corte (calculado)', matItem.comprimentos_de_corte, '', true)
  if (matItem.comprimentos_de_corte_margem !== matItem.comprimentos_de_corte) {
    adicionar(lista, 'Comprimentos de corte (com margem)', matItem.comprimentos_de_corte_margem, '', true)
  }
  return lista
}

function basesCorteEntreColunas(corte: IsoEntreColunasCorte): DadoMaterial[] {
  const dados: DadoMaterial[] = []
  adicionar(dados, 'Altura do feixe na parte reta', corte.altura_feixe_reta_mm, 'mm')
  if (corte.fonte_altura === 'feixe_manual_orcamento') {
    adicionarTexto(dados, 'Origem da altura do feixe', 'Altura manual do orçamento (sem condutor)')
  }
  adicionar(dados, 'Largura reservada para corte (+5%)', corte.largura_corte_mm, 'mm')
  adicionar(dados, 'Comprimento da tira (parte reta + excedentes)', corte.comprimento_tira_mm, 'mm')
  adicionar(dados, 'Largura útil do rolo', corte.largura_rolo_mm, 'mm')
  if (corte.lados?.length > 1) {
    adicionarTexto(
      dados,
      'Quantidade de barras',
      `${corte.n_barras_total} (${corte.lados.map((l) => `${l.lado}: ${l.n_barras}`).join(' + ')})`,
    )
  } else {
    adicionar(dados, 'Quantidade de barras', corte.n_barras_total, '', true)
  }
  adicionar(dados, 'Tiras por comprimento', corte.tiras_por_comprimento, '', true)
  adicionar(dados, 'Tiras necessárias', corte.tiras_necessarias, '', true)
  adicionar(dados, 'Comprimentos de corte', corte.comprimentos_de_corte, '', true)
  adicionar(dados, 'Tiras obtidas', corte.tiras_obtidas, '', true)
  adicionar(dados, 'Tiras sobrantes', corte.tiras_sobrantes, '', true)
  if (corte.comprimento_rolo_m !== null && corte.comprimento_rolo_m > 0) {
    adicionar(dados, 'Comprimento cadastrado do rolo', corte.comprimento_rolo_m, 'm')
  }
  return dados
}

function combinarSaidasTotal(fundo: UsoMaterial, topo: UsoMaterial): DadoMaterial[] {
  if (fundo.configId === 'iso_transposicao') {
    const match = encontrarMaterialTransposicao(fundo)
    if (match) return saidasConsolidadasTransposicao(match.matItem)
  }
  if (fundo.configId === 'iso_entre_colunas') {
    const match = encontrarMaterialEntreColunas(fundo)
    if (match) return saidasConsolidadasEntreColunas(match.matItem)
  }
  if (fundo.detalheFitaConsolidado && fundo.detalheFitaConsolidado.politica_rolos === 'perda_fixa_2m') {
    const fCons = fundo.saidas.find((s) => s.label === 'Consumo por barra/bobina')
    const tCons = topo.saidas.find((s) => s.label === 'Consumo por barra/bobina')
    const consumoPorPeca = fCons
      ? tCons && fCons.value === tCons.value
        ? { label: fCons.label, value: fCons.value }
        : { label: fCons.label, value: `${fCons.value} / ${tCons?.value ?? '—'}` }
      : null
    return saidasConsolidadasFita(fundo.detalheFitaConsolidado, consumoPorPeca)
  }

  const mapaTopo = new Map(topo.saidas.map((item) => [item.label, item]))
  const combinadas: DadoMaterial[] = []

  for (const itemF of fundo.saidas) {
    const itemT = mapaTopo.get(itemF.label)
    if (itemF.somavel && itemF.raw !== undefined && itemF.raw !== null && itemT?.raw !== undefined && itemT.raw !== null) {
      const soma = itemF.raw + itemT.raw
      combinadas.push({
        label: `${itemF.label} (Fundo + Topo)`,
        value: formatarValor(soma, itemF.unidade || '', itemF.inteiro),
        raw: soma,
        unidade: itemF.unidade,
        inteiro: itemF.inteiro,
        somavel: true,
      })
    } else if (itemT && itemF.value === itemT.value) {
      combinadas.push({ label: itemF.label, value: itemF.value })
    } else {
      combinadas.push({
        label: itemF.label,
        value: `${itemF.value} / ${itemT?.value ?? '—'}`,
      })
    }
  }
  return combinadas
}

function combinarBasesIguais(fundo: UsoMaterial, topo: UsoMaterial): DadoMaterial[] {
  const mapaTopo = new Map(topo.bases.map((item) => [item.label, item]))
  return fundo.bases.map((itemF) => {
    const itemT = mapaTopo.get(itemF.label)
    if (itemF.somavel && itemF.raw !== undefined && itemF.raw !== null && itemT?.raw !== undefined && itemT.raw !== null) {
      const total = itemF.raw + itemT.raw
      return {
        label: `${itemF.label} (total)`,
        value: `${formatarValor(total, itemF.unidade || '', itemF.inteiro)} (${itemF.value} + ${itemT.value})`,
      }
    }
    return itemF
  })
}

function GradeMedidas({ dados }: { dados: DadoMaterial[] }) {
  return (
    <dl className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,10rem),1fr))] gap-x-4 gap-y-3">
      {dados.map((item) => (
        <div key={item.label} className="min-w-0 text-xs">
          <dt className="text-slate-500 [overflow-wrap:anywhere]">{item.label}</dt>
          <dd className="mt-0.5 font-semibold tabular-nums text-slate-900 [overflow-wrap:anywhere]">{item.value}</dd>
        </div>
      ))}
    </dl>
  )
}

function ListaMedidas({
  titulo,
  dados,
  vazio,
  destaque = false,
}: {
  titulo: string
  dados: DadoMaterial[]
  vazio: string
  destaque?: boolean
}) {
  return (
    <div
      className={`rounded-xl border p-3 ${
        destaque ? 'border-amber-200/80 bg-amber-50/40' : 'border-slate-200 bg-slate-50/70'
      }`}
    >
      <h4 className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">{titulo}</h4>
      {dados.length ? (
        <dl className="space-y-1.5">
          {dados.map((item) => (
            <div key={item.label} className="flex items-start justify-between gap-3 text-xs">
              <dt className="min-w-0 text-slate-600 [overflow-wrap:anywhere]">{item.label}</dt>
              <dd className="min-w-0 max-w-[50%] text-right font-semibold tabular-nums text-slate-900 [overflow-wrap:anywhere]">{item.value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-xs text-slate-400">{vazio}</p>
      )}
    </div>
  )
}

function BlocoBasesRecolhivel({
  titulo = 'Valores intermediários (bases utilizadas)',
  dados,
}: {
  titulo?: string
  dados: DadoMaterial[]
}) {
  const [aberto, setAberto] = useState(false)
  if (!dados.length) return null
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/60">
      <button
        type="button"
        onClick={() => setAberto((v) => !v)}
        className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-[11px] font-bold uppercase tracking-wide text-slate-600 transition hover:bg-slate-100/70 rounded-xl"
      >
        <span>
          {titulo} ({dados.length})
        </span>
        <span className="inline-flex items-center gap-1 text-[11px] font-semibold normal-case text-slate-500">
          {aberto ? 'Ocultar' : 'Mostrar'}
          {aberto ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </span>
      </button>
      {aberto && (
        <div className="border-t border-slate-200 bg-white/80 px-3 py-2.5 rounded-b-xl">
          <GradeMedidas dados={dados} />
        </div>
      )}
    </div>
  )
}

const TOTAIS_MATERIAIS: Record<string, [string, string, string?]> = {
  condutor: ['peso_cobre_total_kg', 'peso_cobre_total_margem_kg'],
  iso_espiras: ['iso_espiras_metros_total', 'iso_espiras_metros_margem', 'iso_espiras_rolos_total'],
  iso_panqueca: ['iso_panqueca_metros_total', 'iso_panqueca_metros_margem', 'iso_panqueca_rolos_total'],
  iso_principal: ['iso_principal_metros_total', 'iso_principal_metros_margem', 'iso_principal_rolos_total'],
  iso_principal_cabeceira: ['iso_principal_cabeceira_metros_total', 'iso_principal_cabeceira_metros_margem', 'iso_principal_cabeceira_rolos_total'],
  fita_condutiva: ['fita_condutiva_metros_total', 'fita_condutiva_metros_margem', 'fita_condutiva_rolos_total'],
  fita_semicondutiva: ['semicondutiva_metros_total', 'semicondutiva_metros_margem', 'semicondutiva_rolos_total'],
  fita_fibra_vidro: ['fibra_vidro_metros_total', 'fibra_vidro_metros_margem', 'fibra_vidro_rolos_total'],
  armalon: ['armalon_metros_total', 'armalon_metros_margem', 'armalon_rolos_margem'],
  protecao_forma_sem_adesivo: ['protecao_forma_sem_adesivo_metros_total', 'protecao_forma_sem_adesivo_metros_margem', 'protecao_forma_sem_adesivo_rolos_margem'],
  termoretratil: ['termoretratil_metros_total', 'termoretratil_metros_margem', 'termoretratil_rolos_total'],
  verniz_condutivo: ['verniz_condutivo_kg_total', 'verniz_condutivo_kg_margem'],
  resina_consolidacao: ['resina_consolidacao_kg_total', 'resina_consolidacao_kg_margem', 'resina_consolidacao_embalagens_margem'],
  resina_cy: ['resina_cy_kg_total', 'resina_cy_kg_margem'],
  resina_f: ['resina_f_kg_total', 'resina_f_kg_margem'],
  tinta_acabamento: ['tinta_kg_total', 'tinta_kg_margem', 'tinta_embalagens_margem'],
  massa_condutiva: ['massa_condutiva_total_kg', 'massa_condutiva_total_margem'],
  silfoscoper: ['silfoscoper_varetas_total', 'silfoscoper_varetas_margem'],
}

function ResultadosCavalete({ uso, mostrarTitulo }: { uso: UsoMaterial; mostrarTitulo: boolean }) {
  const config = CONFIGURACOES.find((item) => item.id === uso.configId)
  if (!config) return null

  const grupos = (uso.variacoes || []).map((variacao) => ({
    variacao,
    resultado: variacao.dados[config.resultadoKey] || {},
  }))
  const totais: DadoMaterial[] = []
  const usaMassaKg =
    grupos.some(({ resultado }) => resultado.calculavel) &&
    grupos
      .filter(({ resultado }) => resultado.calculavel)
      .every(({ resultado }) => usaMassaIsolacao(resultado))
  const unidade = usaMassaKg
    ? 'kg'
    : config.familia === 'solda'
      ? 'un.'
      : ['condutor', 'resina'].includes(config.familia)
        ? 'kg'
        : 'm'
  const chaves = TOTAIS_MATERIAIS[uso.configId]
  const detalheFita = uso.detalheFitaConsolidado
  if (usaMassaKg && uso.consolidado) {
    const kgCalc = uso.consolidado[`${uso.configId}_kg_total`] ?? detalheFita?.kg_total
    const kgRec = uso.consolidado[`${uso.configId}_kg_margem`] ?? detalheFita?.kg_total_margem
    adicionar(totais, 'Massa total calculada', kgCalc, 'kg')
    adicionar(totais, 'Massa total recomendada', kgRec, 'kg')
  } else if (detalheFita && detalheFita.politica_rolos === 'perda_fixa_2m' && grupos.some(({ resultado }) => resultado.calculavel)) {
    totais.push(...saidasConsolidadasFita(detalheFita))
  } else if (chaves && uso.consolidado && grupos.some(({ resultado }) => resultado.calculavel)) {
    const [calculado, margem, embalagem] = chaves
    adicionar(totais, 'Total calculado', uso.consolidado[calculado], unidade, unidade === 'un.')
    adicionar(totais, 'Total recomendado', uso.consolidado[margem], unidade, unidade === 'un.')
    if (embalagem && Number(uso.consolidado[embalagem]) > 0) {
      adicionar(totais, unidade === 'm' ? 'Rolos recomendados' : 'Embalagens recomendadas', uso.consolidado[embalagem], 'un.', true)
    }
  }

  function totaisGrupo(resultado: CalculosResultado) {
    if (uso.configId === 'condutor') return [resultado.peso_total_kg, resultado.peso_total_margem_kg]
    if (uso.configId === 'massa_condutiva') return [resultado.total_kg, resultado.total_kg_margem]
    if (unidade === 'un.') return [resultado.varetas_total, resultado.varetas_total_margem]
    if (unidade === 'kg') return [resultado.kg_total, resultado.kg_total_margem]
    return [resultado.metros_total, resultado.metros_total_margem]
  }

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
          <Ruler className="h-3.5 w-3.5 text-slate-400" />
          {mostrarTitulo ? uso.designacao : 'Tamanhos de bobina'}
        </h4>
        <FormulaInfoTooltip
          memoria={uso.memoriaConsolidada || uso.memoria}
          label={`Ver memória consolidada de ${uso.designacao}`}
        />
      </div>
      {totais.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/50 px-4 py-3">
          <h5 className="mb-2 text-xs font-bold text-slate-800">Total de todos os tamanhos</h5>
          <GradeMedidas dados={totais} />
        </div>
      )}
      <div className="divide-y divide-slate-200 rounded-xl border border-slate-200">
        {grupos.map(({ variacao, resultado }) => {
          const bases = obterBases(uso.configId, { ...uso.dadosBase, ...variacao.dados }, resultado)
          if (uso.configId === 'condutor') {
            adicionar(bases, 'Parte reta por lado', variacao.parte_reta_mm, 'mm')
            adicionar(bases, 'Comprimento de uma cabeceira', variacao.cabeceira_a_mm, 'mm')
            adicionar(bases, 'Comprimento de uma espira', variacao.comprimento_espira_media_mm, 'mm')
          }

          const [calculado, recomendado] = totaisGrupo(resultado)
          const resumo: DadoMaterial[] = []
          if (resultado.calculavel) {
            adicionar(resumo, 'Calculado', calculado, unidade, unidade === 'un.')
            adicionar(resumo, 'Com margem', recomendado, unidade, unidade === 'un.')
            if (resultado.politica_rolos === 'perda_fixa_2m' && !usaMassaIsolacao(resultado)) {
              adicionar(resumo, 'Perda', resultado.perda_metros, 'm')
            }
          }
          const saidas = resultado.calculavel ? obterResultados(uso.configId, resultado) : []
          return (
            <details key={variacao.id ?? variacao.ordem} className="group/variacao">
              <summary className="flex cursor-pointer list-none items-start gap-3 rounded-lg px-4 py-3 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-amber-500 [&::-webkit-details-marker]:hidden">
                <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-5 gap-y-2">
                  <div className="min-w-0 grow basis-36 text-xs">
                    <span className="block font-bold text-slate-900">Passo {variacao.passo} <span className="font-medium text-slate-500">{variacao.nome}</span></span>
                    <span className="mt-0.5 block text-slate-600">
                      {variacao.quantidade} {variacao.quantidade === 1 ? 'bobina' : 'bobinas'}
                      {variacao.quantidade_sobressalentes > 0 && <> + {variacao.quantidade_sobressalentes} {variacao.quantidade_sobressalentes === 1 ? 'sobressalente' : 'sobressalentes'}</>}
                    </span>
                  </div>
                  {resumo.length > 0 ? (
                    <div className="flex flex-wrap gap-x-5 gap-y-2">
                      {resumo.map((item) => (
                        <span key={item.label} className="block text-xs">
                          <span className="block text-slate-500">{item.label}</span>
                          <strong className="block tabular-nums text-slate-900">{item.value}</strong>
                        </span>
                      ))}
                    </div>
                  ) : <span className="text-xs font-medium text-rose-700">Cálculo indisponível</span>}
                </div>
                <ChevronDown aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-slate-500 group-open/variacao:rotate-180" />
              </summary>
              <div className="space-y-4 border-t border-slate-200 bg-slate-50/70 px-4 py-3">
                {!resultado.calculavel && resultado.motivo_indisponivel && (
                  <p className="text-xs text-rose-700">{resultado.motivo_indisponivel}</p>
                )}
                {resultado.aviso && <p className="text-xs text-amber-800">{resultado.aviso}</p>}
                {saidas.length > 0 && (
                  <div>
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <h5 className="text-xs font-bold text-slate-800">Resultado do grupo</h5>
                      <FormulaInfoTooltip
                        memoria={resultado.memoria_calculo || null}
                        label={`Ver fórmula de ${variacao.nome} (Passo ${variacao.passo})`}
                      />
                    </div>
                    <GradeMedidas dados={saidas} />
                  </div>
                )}
                {bases.length > 0 && (
                  <div className={saidas.length > 0 ? 'border-t border-slate-200 pt-3' : undefined}>
                    <h5 className="mb-2 text-xs font-bold text-slate-800">Medidas e bases usadas</h5>
                    <GradeMedidas dados={bases} />
                  </div>
                )}
              </div>
            </details>
          )
        })}
      </div>
    </section>
  )
}

function BlocoDesignacao({
  designacao,
  usos,
  mostrarTitulo,
}: {
  designacao: string
  usos: UsoMaterial[]
  mostrarTitulo: boolean
}) {
  const [modo, setModo] = useState<'total' | 'fundo' | 'topo' | 'comparar'>('total')

  const fundo = usos.find((u) => u.ladoChave === 'fundo')
  const topo = usos.find((u) => u.ladoChave === 'topo')
  const temDoisLados = Boolean(fundo && topo)
  const ehTransposicao = usos[0]?.configId === 'iso_transposicao'
  const ehEntreColunas = usos[0]?.configId === 'iso_entre_colunas'
  const iguais = Boolean(!ehTransposicao && !ehEntreColunas && fundo && topo && usosSaoIdenticos(fundo, topo))

  if (usos[0].variacoes?.length) {
    return <ResultadosCavalete uso={usos[0]} mostrarTitulo={mostrarTitulo} />
  }

  // Caso 1: Lado único (Bobina Multiespira ou apenas um lado)
  if (!temDoisLados) {
    const uso = usos[0]
    return (
      <section className="space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
            <Ruler className="h-3.5 w-3.5 text-slate-400" />
            {mostrarTitulo ? `${designacao} — ${uso.lado}` : uso.lado}
          </h4>
          <FormulaInfoTooltip memoria={uso.memoria} label={`Ver fórmula de ${designacao}`} />
        </div>

        {uso.erro && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {uso.erro}
          </div>
        )}
        {uso.aviso && (
          <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{uso.aviso}</span>
          </div>
        )}

        <ListaMedidas
          titulo="Resultado"
          dados={uso.saidas}
          vazio={uso.resultado.calculavel ? 'Sem métricas de consumo.' : 'Cálculo indisponível.'}
          destaque
        />
        <BlocoBasesRecolhivel dados={uso.bases} />
      </section>
    )
  }

  // Caso 2: Fundo e Topo idênticos -> mesclagem automática limpa
  if (iguais && fundo && topo) {
    const saidasTotais = combinarSaidasTotal(fundo, topo)
    const basesCombinadas = combinarBasesIguais(fundo, topo)
    const saidasPorLado = fundo.saidas.filter((s) => s.somavel)

    return (
      <section className="space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            {mostrarTitulo && (
              <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
                <Ruler className="h-3.5 w-3.5 text-slate-400" />
                {designacao}
              </h4>
            )}
            <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
              Fundo + Topo idênticos
            </span>
          </div>
          <FormulaInfoTooltip
            memoria={fundo.memoriaConsolidada || fundo.memoria}
            label={`Ver memória consolidada de ${designacao}`}
          />
        </div>

        {fundo.erro && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {fundo.erro}
          </div>
        )}
        {fundo.aviso && (
          <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{fundo.aviso}</span>
          </div>
        )}

        <ListaMedidas
          titulo="Resultado Total (Fundo + Topo)"
          dados={saidasTotais}
          vazio={fundo.resultado.calculavel ? 'Sem métricas de consumo.' : 'Cálculo indisponível.'}
          destaque
        />

        {saidasPorLado.length > 0 && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 px-3 py-2 text-[11px] text-slate-600">
            <span className="font-bold text-slate-700">Por lado (cada barra): </span>
            {saidasPorLado.map((item, idx) => (
              <span key={item.label}>
                {idx > 0 ? ' • ' : ''}
                {item.label}: <strong className="font-mono text-slate-800">{item.value}</strong>
              </span>
            ))}
          </div>
        )}

        <BlocoBasesRecolhivel dados={basesCombinadas} />
      </section>
    )
  }

  // Caso 3: Fundo e Topo diferentes (ou Isolação da Transposição / Entre Colunas com corte consolidado) -> Total | Fundo | Topo | Comparar
  const f = fundo!
  const t = topo!
  const matchTransp = ehTransposicao ? encontrarMaterialTransposicao(f) : null
  const matchEntreColunas = ehEntreColunas ? encontrarMaterialEntreColunas(f) : null
  const saidasTotais = combinarSaidasTotal(f, t)
  const avisoCombinado =
    (ehTransposicao && matchTransp ? matchTransp.matItem.aviso || matchTransp.consIso.aviso : null) ||
    (ehEntreColunas && matchEntreColunas
      ? matchEntreColunas.matItem.calculavel
        ? matchEntreColunas.matItem.aviso || matchEntreColunas.consCol.aviso
        : null
      : null) ||
    f.aviso ||
    t.aviso
  const erroCombinadoTotal =
    ehEntreColunas && matchEntreColunas && !matchEntreColunas.matItem.calculavel
      ? matchEntreColunas.matItem.motivo_indisponivel || matchEntreColunas.consCol.motivo_indisponivel || null
      : null

  return (
    <section className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {mostrarTitulo && (
            <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
              <Ruler className="h-3.5 w-3.5 text-slate-400" />
              {designacao}
            </h4>
          )}
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-semibold">
            {(
              [
                ['total', 'Total'],
                ['fundo', 'Fundo'],
                ['topo', 'Topo'],
                ['comparar', 'Comparar'],
              ] as const
            ).map(([idModo, labelModo]) => (
              <button
                key={idModo}
                type="button"
                onClick={() => setModo(idModo)}
                className={`rounded-md px-2.5 py-1 transition ${
                  modo === idModo
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-white'
                }`}
              >
                {labelModo}
              </button>
            ))}
          </div>
        </div>
        <FormulaInfoTooltip
          memoria={
            modo === 'topo'
              ? t.memoria
              : modo === 'fundo'
                ? f.memoria
                : f.memoriaConsolidada || f.memoria
          }
          label={`Ver fórmula de ${designacao}`}
        />
      </div>

      {avisoCombinado && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{avisoCombinado}</span>
        </div>
      )}

      {modo === 'total' && (
        <>
          {erroCombinadoTotal && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {erroCombinadoTotal}
            </div>
          )}
          <ListaMedidas
            titulo="Resultado Total (Fundo + Topo)"
            dados={saidasTotais}
            vazio={erroCombinadoTotal ? 'Cálculo indisponível.' : 'Sem métricas de consumo.'}
            destaque
          />
          {ehTransposicao && matchTransp?.matItem.cortes?.length ? (
            matchTransp.matItem.cortes.length === 1 ? (
              <BlocoBasesRecolhivel
                titulo={`Bases intermediárias — ${matchTransp.matItem.cortes[0].lados_labels.join(' + ')}`}
                dados={basesCorteTransposicao(matchTransp.matItem.cortes[0], matchTransp.matItem)}
              />
            ) : (
              matchTransp.matItem.cortes.map((corte, idx) => (
                <BlocoBasesRecolhivel
                  key={`corte-${idx}-${corte.comprimento_transposicao_mm}`}
                  titulo={`Bases intermediárias — Corte ${idx + 1} (${corte.lados_labels.join(' + ')})`}
                  dados={basesCorteTransposicao(corte, matchTransp.matItem)}
                />
              ))
            )
          ) : ehEntreColunas && matchEntreColunas?.matItem.cortes?.length ? (
            matchEntreColunas.matItem.cortes.length === 1 ? (
              <BlocoBasesRecolhivel
                titulo={`Bases intermediárias — ${matchEntreColunas.matItem.cortes[0].lados_labels.join(' + ')}`}
                dados={basesCorteEntreColunas(matchEntreColunas.matItem.cortes[0])}
              />
            ) : (
              matchEntreColunas.matItem.cortes.map((corte, idx) => (
                <BlocoBasesRecolhivel
                  key={`corte-col-${idx}-${corte.altura_feixe_reta_mm}-${corte.comprimento_tira_mm}`}
                  titulo={`Bases intermediárias — Corte ${idx + 1} (${corte.lados_labels.join(' + ')})`}
                  dados={basesCorteEntreColunas(corte)}
                />
              ))
            )
          ) : (
            <>
              <BlocoBasesRecolhivel titulo="Bases intermediárias — Barra de fundo" dados={f.bases} />
              <BlocoBasesRecolhivel titulo="Bases intermediárias — Barra de topo" dados={t.bases} />
            </>
          )}
        </>
      )}

      {modo === 'fundo' && (
        <>
          {f.erro && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {f.erro}
            </div>
          )}
          <ListaMedidas
            titulo="Resultado — Barra de fundo"
            dados={f.saidas}
            vazio="Cálculo indisponível."
            destaque
          />
          <BlocoBasesRecolhivel titulo="Bases intermediárias — Barra de fundo" dados={f.bases} />
        </>
      )}

      {modo === 'topo' && (
        <>
          {t.erro && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {t.erro}
            </div>
          )}
          <ListaMedidas
            titulo="Resultado — Barra de topo"
            dados={t.saidas}
            vazio="Cálculo indisponível."
            destaque
          />
          <BlocoBasesRecolhivel titulo="Bases intermediárias — Barra de topo" dados={t.bases} />
        </>
      )}

      {modo === 'comparar' && (
        <div className="overflow-x-auto rounded-xl border border-slate-200">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-bold uppercase text-slate-500">
                <th className="px-3 py-2">Métrica</th>
                <th className="px-3 py-2 text-right">Fundo</th>
                <th className="px-3 py-2 text-right">Topo</th>
                <th className="px-3 py-2 text-right">Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {(f.saidas.length ? f.saidas : t.saidas).map((itemRef) => {
                const itemF = f.saidas.find((s) => s.label === itemRef.label)
                const itemT = t.saidas.find((s) => s.label === itemRef.label)
                const consolidadoMap =
                  ehTransposicao && matchTransp
                    ? new Map(saidasConsolidadasTransposicao(matchTransp.matItem).map((d) => [d.label, d.value]))
                    : ehEntreColunas && matchEntreColunas?.matItem.calculavel
                      ? new Map(saidasConsolidadasEntreColunas(matchEntreColunas.matItem).map((d) => [d.label, d.value]))
                      : f.detalheFitaConsolidado?.politica_rolos === 'perda_fixa_2m'
                        ? new Map(saidasConsolidadasFita(f.detalheFitaConsolidado).map((d) => [d.label, d.value]))
                        : null
                const soma =
                  consolidadoMap?.get(itemRef.label) ??
                  (itemF?.somavel &&
                  itemF.raw !== undefined &&
                  itemF.raw !== null &&
                  itemT?.raw !== undefined &&
                  itemT.raw !== null
                    ? formatarValor(itemF.raw + itemT.raw, itemF.unidade || '', itemF.inteiro)
                    : '—')
                return (
                  <tr key={itemRef.label}>
                    <td className="px-3 py-2 text-slate-600">{itemRef.label}</td>
                    <td className="px-3 py-2 text-right font-mono text-slate-800">{itemF?.value ?? '—'}</td>
                    <td className="px-3 py-2 text-right font-mono text-slate-800">{itemT?.value ?? '—'}</td>
                    <td className="px-3 py-2 text-right font-mono font-bold text-slate-900">{soma}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export function MaterialCardView({
  card,
  usosVisiveis,
}: {
  card: CardMaterial
  usosVisiveis?: UsoMaterial[]
}) {
  const usos = usosVisiveis ?? card.usos

  // Agrupa usos por designação para mesclar ou comparar Fundo + Topo dentro da mesma aplicação
  const porDesignacao = useMemo(() => {
    const mapa = new Map<string, UsoMaterial[]>()
    for (const uso of usos) {
      const lista = mapa.get(uso.designacao)
      if (lista) lista.push(uso)
      else mapa.set(uso.designacao, [uso])
    }
    return [...mapa.entries()]
  }, [usos])

  return (
    <article className={`min-w-0 self-start rounded-2xl border border-slate-200 bg-white shadow-sm ${usos.some((uso) => uso.variacoes?.length) ? 'col-span-full' : ''}`}>
      <header className="flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-slate-200 bg-slate-50 px-4 py-3">
        <div className="min-w-0">
          <div className="flex flex-wrap gap-1">
            {card.designacoes.map((designacao) => (
              <span
                key={designacao}
                className="inline-flex rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-800"
              >
                {designacao}
              </span>
            ))}
            {usos.some((u) => ehIsolacaoPrincipal(u.configId) && u.resultado?.provisorio) && (
              <span className="inline-flex rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-900 ring-1 ring-amber-300">
                Cálculo provisório
              </span>
            )}
            {usos[0]?.configId === 'iso_principal' && usos[0]?.resultado?.processo_impregnacao_label && (
              <span className="inline-flex rounded-full bg-slate-200/80 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                {usos[0].resultado.processo_impregnacao_label}
                {usos[0].resultado.compactacao_texto ? ` • Compactação: ${usos[0].resultado.compactacao_texto}` : ''}
              </span>
            )}
          </div>
          <h3 className="mt-1 truncate text-sm font-bold text-slate-900">{card.nome}</h3>
        </div>
        <span className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-slate-500">
          {usos[0]?.variacoes?.length
            ? `${usos[0].variacoes.length} tamanhos`
            : porDesignacao.length === 1 && usos.length === 2
            ? 'Fundo + Topo'
            : usos.length === 1
              ? usos[0].lado
              : `${porDesignacao.length} aplicações`}
        </span>
      </header>

      <div className="space-y-4 p-4">
        {porDesignacao.map(([designacao, usosDaDesignacao]) => (
          <BlocoDesignacao
            key={designacao}
            designacao={designacao}
            usos={usosDaDesignacao}
            mostrarTitulo={porDesignacao.length > 1}
          />
        ))}
      </div>
    </article>
  )
}

export function MaterialCalculationCards({ calculos, grupo, isMultiespira }: Props) {
  const [designacaoSelecionada, setDesignacaoSelecionada] = useState('todas')
  const cards = useMemo(() => montarCards(calculos || {}, grupo, isMultiespira), [calculos, grupo, isMultiespira])
  const designacoes = [...new Set(cards.flatMap((card) => card.designacoes))]
  const filtroAtual = designacoes.includes(designacaoSelecionada) ? designacaoSelecionada : 'todas'
  const cardsFiltrados =
    filtroAtual === 'todas'
      ? cards
      : cards.filter((card) => card.designacoes.includes(filtroAtual))

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <PackageCheck className="h-4 w-4 text-amber-600" />
            {TITULOS[grupo]}
          </h2>
          <p className="mt-1 text-xs text-slate-500">{DESCRICOES[grupo]}</p>
        </div>

        <label className="flex min-w-56 items-center gap-2">
          <Filter className="h-4 w-4 shrink-0 text-slate-400" />
          <span className="sr-only">Filtrar por designação</span>
          <select
            value={filtroAtual}
            onChange={(event) => setDesignacaoSelecionada(event.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20"
          >
            <option value="todas">Todas as designações ({cards.length})</option>
            {designacoes.map((designacao) => (
              <option key={designacao} value={designacao}>
                {designacao} ({cards.filter((card) => card.designacoes.includes(designacao)).length})
              </option>
            ))}
          </select>
        </label>
      </div>

      {cardsFiltrados.length ? (
        <div className="grid grid-cols-1 gap-4 2xl:grid-cols-2">
          {cardsFiltrados.map((card) => {
            const usosVisiveis =
              filtroAtual === 'todas'
                ? card.usos
                : card.usos.filter((uso) => uso.designacao === filtroAtual)

            return <MaterialCardView key={card.key} card={card} usosVisiveis={usosVisiveis} />
          })}
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
          <PackageCheck className="mx-auto h-8 w-8 text-slate-300" />
          <p className="mt-3 text-sm font-semibold text-slate-700">Nenhum material calculável neste grupo.</p>
          <p className="mt-1 text-xs text-slate-500">
            Selecione materiais compatíveis e confira as pendências do cálculo.
          </p>
        </div>
      )}
    </section>
  )
}
