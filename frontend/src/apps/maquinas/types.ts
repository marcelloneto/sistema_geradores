export interface ClienteOption {
  id: number
  nome: string
}

export interface ChoiceOption {
  value: string
  label: string
}

export interface UsinaOption {
  id: number
  nome: string
}

export interface MaquinaItem {
  id: number
  numero_serie: string
  cliente_id: number | null
  cliente_nome: string
  tipo_planta: string
  tipo_planta_display: string
  usina_nome: string
  unidade_geradora: string
  unidade_fabril: string
  tag_equipamento: string
  local_instalacao: string
  tipo_acionamento: string
  tipo_acionamento_display: string
  tipo: string
  tipo_display: string
  potencia_kva: number | null
  potencia_kw?: number | null
  tensao_v: number | null
  numero_polos: number | null
  rotacao_rpm: number | null
  total_os: number
  prontuario_url: string
  os_url: string
  delete_url: string
}

export interface MaquinasInitialData {
  maquinas: MaquinaItem[]
  clientes: ClienteOption[]
  usinas: UsinaOption[]
  tipos_planta: ChoiceOption[]
  tipos_acionamento: ChoiceOption[]
  tipos_maquina: ChoiceOption[]
  tipos_usina: ChoiceOption[]
  urls: {
    portal_home: string
    api_criar: string
    api_cliente_criar: string
    api_usina_criar: string
  }
  csrf_token: string
}
