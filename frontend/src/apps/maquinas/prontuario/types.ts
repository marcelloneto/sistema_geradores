import type { BobinagemVisualizacao } from "../../../components/BobinagemSecaoSvg";
export interface FieldOption {
  value: string
  label: string
}

export interface ProntuarioField {
  name: string
  label: string
  type: 'text' | 'number' | 'select' | 'textarea' | 'checkbox' | 'date'
  value: string | boolean
  display: string
  required: boolean
  step: string | null
  options: FieldOption[] | null
  divergente?: boolean
  divergencia_msg?: string
  selecao_legada?: {
    id: number
    value: string
    label: string
    codigo: string
    nome: string
    finalidades: string[]
    mensagem: string
  } | null
}

export interface BarraPair {
  fundo: string
  topo: string
  label_igual: string
  label_fundo: string
  label_topo: string
}

export interface BarrasToggleConfig {
  field: string
  value: boolean
  readonly_toggle?: boolean
  group_title?: string
  pairs: BarraPair[]
}

export type CableGroupKey = 'barra_terminal' | 'fora_carcaca'

export interface PerifericoCable {
  numero: number | null
  descricao: string
  comprimento: string
  quantidade: string
}

export interface ProntuarioSection {
  id: string
  title: string
  subtitle?: string
  image_url?: string
  image_alt?: string
  image_selector_field?: string
  image_map?: Record<string, string>
  fields: ProntuarioField[]
  cable_groups?: Record<CableGroupKey, PerifericoCable[]>
  barras_toggle?: BarrasToggleConfig
}

export interface BobinagemPositionData {
  posicao: 'unica' | 'topo' | 'fundo' | 'compartilhada'
  title: string
  sections: ProntuarioSection[]
  copiar_topo_campos: Record<string, boolean>
}

export interface ProntuarioTab {
  id: string
  title: string
  url: string
  barras_topo_fundo_iguais?: boolean
  bobinagem_mode?: 'unica' | 'iguais' | 'separadas'
  bobinagem_positions?: BobinagemPositionData[]
  sections: ProntuarioSection[]
}

export interface BobinagemMetrica {
  label: string
  valor: string
}

export interface BobinagemCampoResultado {
  calculavel: boolean
  metricas: BobinagemMetrica[]
  aviso?: string | null
}

export interface BobinagemCalculos {
  ok: boolean
  erro?: string | null
  tipo?: string
  quantidade_barras?: number
  rotulo_unidade?: string
  campos: Record<string, BobinagemCampoResultado>
  visualizacao?: BobinagemVisualizacao | null
}

export interface ProntuarioInitialData {
  maquina: {
    id: number
    numero_serie: string
    cliente_nome: string
    usina_nome: string
    potencia_kva: number | null
    tensao_v: number | null
  }
  active_tab: string
  tabs: ProntuarioTab[]
  bobinagem_calculos: BobinagemCalculos
  urls: {
    lista_maquinas: string
    lista_os: string
    ir_calculos: string
    api_salvar_secao: string
    api_calcular_bobinagem: string
  }
  csrf_token: string
}
