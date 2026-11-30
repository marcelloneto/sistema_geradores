export interface OrdemServicoItem {
  id: number
  numero: string
  nome: string
  cliente: string
  tipo_servico: string
  tipos_servico?: string[]
  componentes?: string[]
  localizacao: string
  data_registro: string | null
  maquina_id: number | null
  maquina_serie: string
  maquinas?: { id: number; numero_serie: string; url: string }[]
  usina: string
  usinas?: string[]
  potencia_kva: number | null
  numero_polos: number | null
  rotacao_rpm: number | null
  abrir_url: string
  maquina_url: string | null
  delete_url: string
}

export interface ListagemInitialData {
  ordens: OrdemServicoItem[]
  clientes: string[]
  tipos_servico: string[]
  urls: {
    portal_home: string
    nova_os: string
    operacao_home: string
  }
  csrf_token: string
}
