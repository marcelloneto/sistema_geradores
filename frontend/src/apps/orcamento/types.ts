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
  }
}
