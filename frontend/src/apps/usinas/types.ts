export interface ChoiceOption {
  value: string
  label: string
}

export interface ClienteOption {
  id: number
  nome: string
}

export interface UsinaResumo {
  id: number
  nome: string
  codigo_ceg: string
  tipo: string
  tipo_display: string
  localizacao: string
  estado: string
  operadora_id: number | null
  operadora_nome: string
  n_maquinas: number | null
  total_ugs_cadastradas: number
  total_maquinas_cadastradas: number
  potencia_total: number | null
  capacidade_ponte_rolante_t: number | null
  observacoes: string
  data_registro: string
}

export interface UnidadeGeradoraItem {
  id: number
  nome: string
  potencia_kva: number | null
  tensao_kv: number | null
  fabricante: string
  tipo_turbina: string
  tipo_turbina_display: string
  ano_operacao: number | null
  status: 'operacao' | 'manutencao' | 'parada' | 'desativada' | string
  status_display: string
  observacoes: string
  maquina_id: number | null
  maquina_serie: string
  maquina_url: string | null
}

export interface MaquinaVinculadaItem {
  id: number
  numero_serie: string
  unidade_geradora: string
  potencia_kva: number | null
  tensao_v: number | null
  rotacao_rpm: number | null
  numero_polos: number | null
  url: string
}

export interface UsinaDetalhe extends UsinaResumo {
  unidades: UnidadeGeradoraItem[]
  maquinas: MaquinaVinculadaItem[]
}

export interface UsinasInitialData {
  usinas: UsinaResumo[]
  clientes: ClienteOption[]
  choices: {
    tipos: ChoiceOption[]
    turbinas: ChoiceOption[]
    status_ug: ChoiceOption[]
  }
  filtros_iniciais: {
    tipo: string
    estado: string
    operadora: string
    q: string
  }
  urls: {
    portal_home: string
    api_criar: string
    api_detalhe_base: string
    api_editar_base: string
    api_ug_criar_base: string
    api_ug_remover_base: string
    api_cliente_criar: string
  }
  csrf_token: string
}

export type FormErrors = Record<string, string[]>
