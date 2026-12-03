export interface UsinaOption {
  id: number
  nome: string
  estado: string
}

export interface MaquinaOption {
  numero_serie: string
  tipo: string
  usina: string
  unidade_geradora: string
  potencia_kva: number | null
  tensao_v: number | null
  numero_polos: number | null
}

export interface OsCadastroOption {
  id: string
  label: string
  numero?: string
  nome?: string
  cliente?: string
  localizacao?: string
  tipo_planta?: string
  unidade_fabril?: string
  tag_equipamento?: string
  tipo_acionamento_display?: string
  usinas?: UsinaOption[]
  maquinas?: MaquinaOption[]
  potencia_total_kva?: number | null
  tipos_servico?: string[]
  componentes?: string[]
  operacao_url?: string
}

export interface ChoiceOption {
  value: string
  label: string
}

export interface TipoDocumentoOption {
  codigo: string
  nome: string
}

export interface ItemNode {
  uid: string
  acronimo_tt: string
  titulo_3: string
  tipos_doc: string[]
}

export interface SubconjuntoNode {
  uid: string
  acronimo_uu: string
  titulo_2: string
  itens: ItemNode[]
}

export interface ConjuntoNode {
  uid: string
  acronimo_vv: string
  titulo_1: string
  subconjuntos: SubconjuntoNode[]
  itens: ItemNode[]
}

export interface DocPrevisto {
  docKey: string
  codigoPrevisto: string
  tipoCodigo: string
  tipoNome: string
  contexto: string
  conjuntoKey: string
  conjuntoLabel: string
  subconjuntoKey?: string
  subconjuntoLabel?: string
}

export interface FormOsInitialData {
  csrf_token: string
  post_url: string
  voltar_url: string
  titulo: string
  subtitulo: string
  os_cadastros: OsCadastroOption[]
  modelos: ChoiceOption[]
  disciplinas: ChoiceOption[]
  usuarios: ChoiceOption[]
  tipos_documento: TipoDocumentoOption[]
  status_opcoes: string[]
  revisao_opcoes: string[]
  valores_iniciais: {
    ordem_cadastros: string
    usina: string
    modelo_codigo: 'modelo_1' | 'modelo_2' | string
    descricao: string
    criado_por: string
    documentos_iniciais: string[]
    hierarquia: Array<{
      acronimo_vv?: string
      titulo_1?: string
      disciplina?: string
      subconjuntos?: Array<{
        acronimo_uu?: string
        titulo_2?: string
        itens?: Array<{ acronimo_tt?: string; titulo_3?: string; tipos_doc?: string[] }>
      }>
      itens?: Array<{ acronimo_tt?: string; titulo_3?: string; tipos_doc?: string[] }>
    }>
    responsaveis_docs: Record<string, string>
    disciplinas_docs?: Record<string, string>
  }
  erros: string[]
}
