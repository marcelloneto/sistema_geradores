export interface ClienteOption {
  id: number
  nome: string
}

export interface ChoiceOption {
  value: string
  label: string
}

export interface OrcamentoItem {
  id: number
  codigo: string
  cliente_id: number
  cliente_nome: string
  tipo_planta: string
  tipo_planta_display: string
  local_instalacao: string
  tag_equipamento: string
  tipo_acionamento_display: string
  tipo_bobina: string
  tipo_bobina_display: string
  tipo_bobinado: string
  tipo_bobinado_display: string
  quantidade_barras: number
  status: string
  status_display: string
  esta_vencido: boolean
  data_criacao_iso: string
  data_criacao_br: string
  data_validade_iso: string
  data_validade_br: string
  dias_restantes: number | null
  observacoes: string
  detalhe_url: string
  editar_url: string
}

export interface OrcamentosInitialData {
  orcamentos: OrcamentoItem[]
  clientes: ClienteOption[]
  tipos_planta: ChoiceOption[]
  tipos_bobina: ChoiceOption[]
  tipos_bobinado: ChoiceOption[]
  aba_inicial: 'ativos' | 'vencidos' | 'todos'
  filtros_iniciais: {
    cliente: string
    data: string
    tipo_bobina: string
    tipo_bobinado: string
  }
  urls: {
    portal_home: string
    novo_orcamento: string
    calculo_rapido_condutor: string
  }
}


export interface InstanciaCondutorInput {
  id: string
  identificacao: string
  quantidade_bobinas: string
  comprimento_condutor_m: string
  largura_mm: string
  espessura_mm: string
  condutores_por_bobina: string
  densidade_g_cm3: string
}

export interface InstanciaCondutorResultado {
  indice: number
  identificacao: string
  quantidade_bobinas: number
  comprimento_condutor_m: number
  largura_mm: number
  espessura_mm: number
  condutores_por_bobina: number
  densidade_g_cm3: number
  area_secao_mm2: number
  comprimento_por_bobina_m: number
  comprimento_total_m: number
  volume_total_cm3: number
  massa_total_kg: number
}

export interface RespostaCalculoCondutor {
  instancias: InstanciaCondutorResultado[]
  totais: {
    quantidade_instancias: number
    quantidade_bobinas: number
    comprimento_total_m: number
    volume_total_cm3: number
    massa_total_kg: number
  }
}
