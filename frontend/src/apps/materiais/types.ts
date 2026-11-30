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
  grupo_sankhya?: string
  grupo_sankhya_display?: string
  codigo_fornecedor: string
  nome: string
  descricao: string
  tipo_material: string
  tipo_display: string
  resumo_tecnico: string
  fornecedor_id: number | null
  fornecedor_nome: string
  preco: number | null
  unidade_preco: string
  prioridade: number
  ativo: boolean
  painel_url: string
  editar_painel_url: string
  remover_url: string
}

export interface MateriaisInitialData {
  materiais: MaterialItem[]
  fornecedores: FornecedorOption[]
  familias: FamiliaOption[]
  grupos_sankhya?: FamiliaOption[]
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
  }
  mensagens: FlashMessage[]
  csrf_token: string
}
