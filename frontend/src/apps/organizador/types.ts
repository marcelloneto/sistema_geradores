import type { ResumoProcessoArvore } from './processos/types'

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

export interface ArquivoAdicionalNode {
  id: number
  finalidade: string
  finalidade_display: string
  nome_arquivo: string
  descricao: string
  baixar_url: string
}

export interface DocumentoItemNode {
  id: number
  codigo_completo: string
  nome_completo_formatado: string
  tipo_documento: string
  tipo_documento_display: string
  disciplina?: string
  disciplina_display?: string
  revisao: string
  status: string
  responsavel: string
  criado_por?: string
  esconder_titulo_2?: boolean
  esconder_titulo_3?: boolean
  titulo_2_custom?: string
  titulo_3_custom?: string
  data_emissao_inicial_br: string
  data_emissao_inicial_iso?: string
  data_emissao_final_br: string
  data_emissao_final_iso: string
  alerta_prazo: 'green' | 'yellow' | 'red' | null
  tem_pdf: boolean
  tem_editavel: boolean
  eh_desenho_tecnico?: boolean
  tem_modelo_3d?: boolean
  modelo_3d_nome?: string
  modelo_3d_caminho?: string
  tem_detalhamento_2d?: boolean
  detalhamento_2d_nome?: string
  detalhamento_2d_caminho?: string
  abrir_modelo_3d_url?: string
  atalho_modelo_3d_url?: string
  abrir_detalhamento_2d_url?: string
  atalho_detalhamento_2d_url?: string
  tem_adicional: boolean
  adicionais?: ArquivoAdicionalNode[]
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
  criado_por?: string
  subconjunto_id?: number
  documentos: DocumentoItemNode[]
  processos_url?: string
  processos_resumo?: ResumoProcessoArvore | null
  novo_documento_url: string
  editar_url: string
  excluir_url: string
}

export interface SubconjuntoNode {
  id: number
  acronimo_uu: string
  titulo_2: string
  criado_por?: string
  itens: ItemNode[]
  processos_url?: string
  processos_resumo?: ResumoProcessoArvore | null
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
  criado_por?: string
  subconjuntos: SubconjuntoNode[]
  processos_url?: string
  processos_resumo?: ResumoProcessoArvore | null
  novo_subconjunto_url: string
  novo_item_url?: string
  editar_url: string
  excluir_url: string
}

export type ModoVisualizacaoEstrutura = 'hierarquia' | 'lista'
export type CampoOrdenacaoLista = 'codigo' | 'titulo' | 'responsavel' | 'data'
export type DirecaoOrdenacaoLista = 'asc' | 'desc'

export interface PreferenciasVisualizacao {
  modo: ModoVisualizacaoEstrutura
  ordenar_por: CampoOrdenacaoLista
  direcao: DirecaoOrdenacaoLista
}

export interface OrganizadorDetalheInitialData {
  os: {
    id: number
    numero_os: string
    numero_doc?: string
    nome_os?: string
    titulo_documentos?: string
    descricao: string
    cliente: string
    usina_pasta?: string
    caminho_projetos?: string
    usinas: string[]
    maquinas: string[]
    tipos_servico: string[]
    componentes: string[]
    criado_por: string
    modelo_codigo?: 'modelo_1' | 'modelo_2'
    modelo_codigo_display?: string
    fotos_url?: string
    total_fotos?: number
  }
  conjuntos: ConjuntoNode[]
  opcoes: {
    status: string[]
    tipos_documento: { codigo: string; nome: string }[]
    disciplinas?: { value: string; label: string }[]
    revisoes?: string[]
    responsaveis: string[]
    componentes_sugeridos?: string[]
  }
  usuario_atual_id?: number | null
  usuario_atual_nome: string
  cookie_visualizacao_nome?: string
  preferencias_visualizacao?: PreferenciasVisualizacao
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
    novo_subconjunto: string
    novo_item: string
    novo_documento: string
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
