export type CategoriaLm =
  | 'submontagem'
  | 'peca'
  | 'fixador'
  | 'transmissao'
  | 'estrutural'
  | 'materia_prima'

export interface SelectOption {
  value: string
  label: string
}

export interface ArquivoAdicionalInfo {
  id: number
  finalidade: string
  finalidade_display: string
  nome_arquivo: string
  descricao: string
  pasta_finalidade_nome: string
  existe_no_disco: boolean
  url_baixar: string
  url_remover: string
}

export interface HistoricoDocumentoInfo {
  id: number
  usuario: string
  criado_em: string
  acao: string
}

export interface DadosSugeridosCatalogo {
  tipo?: string
  nome?: string
  codigo_material?: string
  liga_metalica?: string
  tipo_fixador?: string
  norma?: string
  rosca_bitola?: string
  comprimento_mm?: string
  subtipo?: string
  codigo_referencia?: string
  fabricante_marca?: string
  espessura_mm?: string
  largura_mm?: string
  aba_a_mm?: string
  formato?: string
  bitola_comercial?: string
  acabamento?: string
  densidade_kg_m3?: string
  peso_especifico_kg_m2?: string
  especificacao_tecnica?: string
  dimensoes_especificacao?: string
}

export interface ItemLm {
  uid?: string
  id?: number
  categoria_item: CategoriaLm
  pos: string
  qtd: string
  descricao: string
  descricao_exibicao?: string
  numero_peca: string
  documento_referencia_id?: number | null
  documento_referencia_codigo: string
  documento_referencia_url?: string
  documento_referencia_pdf_url?: string
  ref_lm_count?: number
  material_catalogo_id: number | null
  material_catalogo_nome?: string
  material_catalogo_tipo?: string
  material_catalogo_tipo_display?: string
  url_catalogo?: string
  codigo_interno: string
  bitola_identificada?: string
  dimensoes_mm: string
  area_unitaria_m2: string
  area_total_m2?: string
  comprimento_unitario_m: string
  material: string
  peso_kg: string
  precisa_cadastro_catalogo: boolean
  familia_sugerida: string
  familia_sugerida_label: string
  codigo_sugerido: string
  dados_sugeridos: DadosSugeridosCatalogo
  url_cadastro_catalogo: string
}

export interface SugestaoCatalogoAutocomplete {
  id: number
  codigo_material: string
  nome: string
  tipo_material?: string
  tipo_display: string
  categoria_label?: string
  resumo_curto?: string
  categoria_lm_sugerida?: CategoriaLm | ''
  liga_metalica?: string
  norma?: string
  placeholder_dimensoes?: string
}

export interface MaterialRapidoCriado {
  id: number
  codigo_material: string
  nome: string
  tipo_material: string
  tipo_material_display?: string
  liga_metalica: string
  norma: string
  categoria_item: CategoriaLm
}

export interface OrigemItemConsolidado {
  documento_id: number
  codigo_completo: string
  eh_direto: boolean
  multiplicador: string
  qtd_contribuida: string
  url_gerenciar: string
}

export interface ItemLmConsolidado {
  chave: string
  categoria_item: CategoriaLm
  descricao: string
  descricao_exibicao: string
  numero_peca: string
  documento_referencia_id?: number | null
  documento_referencia_codigo: string
  documento_referencia_url?: string
  documento_referencia_pdf_url?: string
  material_catalogo_id: number | null
  material_catalogo_nome?: string
  material_catalogo_tipo?: string
  material_catalogo_tipo_display?: string
  url_catalogo?: string
  codigo_interno: string
  bitola_identificada?: string
  dimensoes_mm: string
  material: string
  qtd: string
  area_total_m2: string
  comprimento_total_m: string
  peso_kg: string
  origens: OrigemItemConsolidado[]
}

export interface SubmontagemArvoreItem {
  documento_id: number
  codigo_completo: string
  descricao: string
  categoria_item: CategoriaLm
  nivel: number
  pai_codigo: string
  qtd_no_pai: string
  multiplicador_acumulado: string
  qtd_itens_lm: number
  tem_lm: boolean
  ciclo_detectado: boolean
  url_gerenciar: string
  url_pdf: string
}

export interface ResumoExplosaoLm {
  total_diretos: number
  total_consolidados: number
  total_submontagens: number
  submontagens_pendentes: number
  peso_total_consolidado_kg: string
}

export interface GerenciarDocumentoInitialData {
  consulta_global?: boolean
  doc: {
    id: number
    item_id?: number
    item_codigo?: string
    item_titulo?: string
    item_rotulo?: string
    os_id?: number
    codigo_completo: string
    nome_arquivo_padrao: string
    tipo_documento: string
    tipo_documento_display: string
    eh_desenho_tecnico: boolean
    caminho_pasta: string
    nome_pasta_tipo_documento: string
    nome_arquivo_pdf_atual: string
    nome_arquivo_editavel_atual: string
    nome_arquivo_adicional_atual: string
    caminho_modelo_3d: string
    nome_modelo_3d_atual: string
    caminho_detalhamento_2d: string
    nome_detalhamento_2d_atual: string
    status: string
    responsavel: string
    revisao: string
    os_numero: string
  }
  opcoes_form: {
    status: SelectOption[]
    responsavel: SelectOption[]
    revisao: SelectOption[]
    finalidades: SelectOption[]
    pasta_por_finalidade: Record<string, string>
    extensoes_editaveis: string[]
    ligas_metalicas: SelectOption[]
    tipos_fixador: SelectOption[]
    subtipos_transmissao: SelectOption[]
  }
  arquivos_adicionais: ArquivoAdicionalInfo[]
  lm_salva: {
    formato: string
    tipo_desenho: string
    tipo_display: string
    itens: ItemLm[]
    itens_diretos?: ItemLm[]
    itens_consolidados?: ItemLmConsolidado[]
    submontagens_arvore?: SubmontagemArvoreItem[]
    resumo_explosao?: ResumoExplosaoLm
  }
  historico: HistoricoDocumentoInfo[]
  erro_validacao: string
  urls: {
    voltar_os: string
    visualizar_pdf: string
    baixar_pdf: string
    desanexar_pdf?: string
    baixar_editavel: string
    desanexar_editavel?: string
    baixar_adicional: string
    abrir_modelo_3d: string
    abrir_detalhamento_2d: string
    selecionar_modelo_3d: string
    selecionar_detalhamento_2d: string
    baixar_instalador_solidworks: string
    explorar_pasta_cad: string
    extrair_lm_pdf: string
    salvar_lm_pdf: string
    buscar_materiais_catalogo: string
    criar_material_rapido: string
    self_post: string
  }
  csrf_token: string
}

export const CATEGORIAS_LM_CONFIG: Array<{
  codigo: CategoriaLm
  titulo: string
  tituloCurto: string
  badgeClass: string
  dotClass: string
  borderClass: string
  usaCatalogo: boolean
}> = [
  {
    codigo: 'submontagem',
    titulo: 'Submontagens',
    tituloCurto: 'Submont.',
    badgeClass: 'bg-blue-600 text-white',
    dotClass: 'bg-blue-600',
    borderClass: 'border-l-blue-600',
    usaCatalogo: false,
  },
  {
    codigo: 'peca',
    titulo: 'Peças (Desenhos)',
    tituloCurto: 'Peça',
    badgeClass: 'bg-cyan-600 text-white',
    dotClass: 'bg-cyan-600',
    borderClass: 'border-l-cyan-600',
    usaCatalogo: false,
  },
  {
    codigo: 'fixador',
    titulo: 'Fixadores',
    tituloCurto: 'Fixador',
    badgeClass: 'bg-slate-600 text-white',
    dotClass: 'bg-slate-500',
    borderClass: 'border-l-slate-500',
    usaCatalogo: true,
  },
  {
    codigo: 'transmissao',
    titulo: 'Transmissão e Movimentação',
    tituloCurto: 'Transm.',
    badgeClass: 'bg-amber-500 text-slate-950',
    dotClass: 'bg-amber-500',
    borderClass: 'border-l-amber-500',
    usaCatalogo: true,
  },
  {
    codigo: 'estrutural',
    titulo: 'Estruturais (Chapas / Barras / Perfis)',
    tituloCurto: 'Estrut.',
    badgeClass: 'bg-emerald-600 text-white',
    dotClass: 'bg-emerald-600',
    borderClass: 'border-l-emerald-600',
    usaCatalogo: true,
  },
  {
    codigo: 'materia_prima',
    titulo: 'Matérias-primas',
    tituloCurto: 'Mat.-prima',
    badgeClass: 'bg-violet-600 text-white',
    dotClass: 'bg-violet-600',
    borderClass: 'border-l-violet-600',
    usaCatalogo: true,
  },
]
