export interface OrganizadorOsResumo {
  id: number
  numero_os: string
  nome_os?: string
  descricao: string
  cliente: string
  usina_pasta?: string
  caminho_projetos?: string
  usinas: string[]
  maquinas: string[]
  tipos_servico: string[]
  componentes: string[]
  criado_por: string
  criado_em_iso: string
  criado_em_br: string
  total_conjuntos: number
  total_documentos: number
  docs_criticos: number
  detalhe_url: string
  editar_url: string
  excluir_url: string
}

export interface OrganizadorListaInitialData {
  ordens: OrganizadorOsResumo[]
  urls: {
    portal_home: string
    nova_os: string
  }
}

export interface DocumentoItemNode {
  id: number
  codigo_completo: string
  nome_completo_formatado: string
  tipo_documento: string
  tipo_documento_display: string
  revisao: string
  status: string
  responsavel: string
  data_emissao_inicial_br: string
  data_emissao_final_br: string
  data_emissao_final_iso: string
  alerta_prazo: 'green' | 'yellow' | 'red' | null
  tem_pdf: boolean
  tem_editavel: boolean
  tem_adicional: boolean
  visualizar_pdf_url: string
  baixar_pdf_url: string
  baixar_editavel_url: string
  baixar_adicional_url: string
  gerenciar_url: string
  editar_url: string
  excluir_url: string
}

export interface ItemNode {
  id: number
  acronimo_tt: string
  titulo_3: string
  documentos: DocumentoItemNode[]
  novo_documento_url: string
  editar_url: string
  excluir_url: string
}

export interface SubconjuntoNode {
  id: number
  acronimo_uu: string
  titulo_2: string
  itens: ItemNode[]
  novo_item_url: string
  editar_url: string
  excluir_url: string
}

export interface ConjuntoNode {
  id: number
  modelo_codigo?: 'modelo_1' | 'modelo_2'
  modelo_codigo_display?: string
  acronimo_vv: string
  titulo_1: string
  disciplina: string
  subconjuntos: SubconjuntoNode[]
  novo_subconjunto_url: string
  novo_item_url?: string
  editar_url: string
  excluir_url: string
}

export interface OrganizadorDetalheInitialData {
  os: {
    id: number
    numero_os: string
    nome_os?: string
    descricao: string
    cliente: string
    usina_pasta?: string
    caminho_projetos?: string
    usinas: string[]
    maquinas: string[]
    tipos_servico: string[]
    componentes: string[]
    criado_por: string
  }
  conjuntos: ConjuntoNode[]
  opcoes: {
    status: string[]
    tipos_documento: { codigo: string; nome: string }[]
    responsaveis: string[]
  }
  usuario_atual_nome: string
  filtros_iniciais: {
    q: string
    conjuntos: string[]
    tipos: string[]
    responsaveis: string[]
    etapas: string[]
    data_entrega: string
  }
  urls: {
    lista_os: string
    portal_home: string
    novo_conjunto: string
    editar_os: string
    exportar_excel: string
    importar_excel?: string
    exportar_pdf: string
    upload_lote: string
    baixar_lote_zip: string
    atualizar_lote: string
  }
  csrf_token: string
}
