export interface ChoiceItem {
  value: string
  label: string
}

export interface LigaItem {
  id: number
  codigo: string
  nome: string
  sigla_codigo: string
  densidade_kg_m3: number
  aliases: string
  ordem: number
  ativo: boolean
}

export interface BitolaItem {
  id: number
  tipo_material: string
  rotulo: string
  formato: string
  tipo_abas: string
  espessura_mm: number | null
  largura_mm: number | null
  aba_b_mm: number | null
  altura_mm: number | null
  diametro_externo_mm: number | null
  tolerancia_mm: number
  ativo: boolean
}

export interface NormaItem {
  id: number
  codigo: string
  orgao: string
  categoria_lm: string
  tipo_fixador_padrao: string
  prefixo_codigo: string
  sufixo_codigo: string
  palavras_chave: string
  descricao: string
  ativo: boolean
}

export interface OpcaoItem {
  id: number
  grupo: string
  codigo: string
  nome: string
  ordem: number
  ativo: boolean
}

export interface RegraItem {
  id: number
  tipo_material: string
  subtipo: string
  categoria_lm: string
  prefixo: string
  sufixo: string
  palavras_chave: string
  prioridade: number
  descricao: string
  ativo: boolean
}

export interface ConfigChoices {
  formatos_tubo: ChoiceItem[]
  tipos_abas: ChoiceItem[]
  orgaos_norma: ChoiceItem[]
  categorias_lm_norma: ChoiceItem[]
  categorias_lm_regra: ChoiceItem[]
  grupos_opcoes: ChoiceItem[]
  tipos_material: ChoiceItem[]
  subtipos_por_tipo?: Record<string, ChoiceItem[]>
}

export interface ConfigPayload {
  pode_editar: boolean
  ligas: LigaItem[]
  bitolas: BitolaItem[]
  normas: NormaItem[]
  opcoes: OpcaoItem[]
  regras: RegraItem[]
  choices: ConfigChoices
}

export type AbaId =
  | 'bitola_chapa'
  | 'bitola_barra_chata'
  | 'bitola_cantoneira'
  | 'bitola_tubo_perfil'
  | 'ligas'
  | 'normas'
  | 'opcoes'
  | 'regras'

export type EntidadeConfig = 'bitola' | 'liga' | 'norma' | 'opcao' | 'regra'

export type FormState = Record<string, string | boolean>

export function fmtNum(v: number | null | undefined, maxCasas = 3): string {
  if (v === null || v === undefined) return '—'
  return v.toLocaleString('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: maxCasas })
}
