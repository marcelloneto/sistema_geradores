export interface FamiliaOption {
  codigo: string
  label: string
}

export interface FornecedorOption {
  id: number
  nome: string
}

export interface FlashMessage {
  tags: string
  text: string
}

export interface MaterialItem {
  id: number
  codigo_material: string
  ncm?: string
  grupo_material?: string
  grupo_material_display?: string
  familia_id?: number | null
  familia_nome?: string
  familia_identificador?: string
  codigo_fornecedor: string
  referencias_fornecedores?: string[]
  nome: string
  descricao: string
  tipo_material: string
  tipo_display: string
  resumo_tecnico: string
  fornecedor_id: number | null
  fornecedor_nome: string
  fornecedores_ids?: number[]
  fornecedores_nomes?: string[]
  total_fornecedores?: number
  total_cotacoes?: number
  preco: number | null
  unidade_preco: string
  data_cotacao?: string
  prioridade: number
  preferencial?: boolean
  ativo: boolean
  painel_url: string
  editar_painel_url: string
  remover_url: string
}

export interface MateriaisInitialData {
  materiais: MaterialItem[]
  fornecedores: FornecedorOption[]
  familias: FamiliaOption[]
  grupos_materiais?: FamiliaOption[]
  filtros_iniciais: {
    tipo: string
    fornecedor: string
    status: string
    q: string
  }
  urls: {
    portal_home: string
    novo_painel: string
    api_lista: string
    api_lote: string
    api_configuracoes?: string
  }
  mensagens: FlashMessage[]
  csrf_token: string
}
