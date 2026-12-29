export type OperadorMedida = 'igual' | 'min' | 'max'

export interface DivergenciaMedida {
  campo: string
  rotulo: string
  unidade: string
  valor_atual: string | null
  motivo: string
}

export interface OpcaoMaterialSelecao {
  id: number
  codigo?: string
  nome: string
  label?: string
  tipo_material?: string
  tipo_display?: string
  categoria_codigo?: string
  categoria_label?: string
  tipo_fita_isolante?: string
  tipo_fita_isolante_label?: string
  ativo?: boolean
  resumo_curto?: string
  referencia?: string
  forma?: string
  adesivado?: boolean | null
  medidas?: Record<string, string | null>
  propriedades?: Record<string, string>
  familia_id?: number | null
  familia_nome?: string
  aptidao_status?: 'apto' | 'inapto' | 'pendente'
  aptidao_motivo?: string
  aptidao_revisao_ficha?: string
  preco_fmt?: string
  unidade?: string
  divergencias?: DivergenciaMedida[]
}

export interface PoliticaContextoSelecao {
  aplicacao: string
  processo: string
  filtro_estrito_ativo: boolean
  modo_transicao: boolean
  sem_candidatos_aprovados: boolean
  motivo_contexto: string
}

export interface CategoriaFisicaOpcao {
  codigo: string
  label: string
}

export interface MedidaDisponivelSpec {
  campo: string
  rotulo: string
  unidade: string
  casas_decimais: number
}

export interface FamiliaDisponivelOpcao {
  id: number
  nome: string
  identificador: string
  quantidade: number
}

export interface CriterioMedidaProjeto {
  campo: string
  operador: OperadorMedida
  valor: string
  explicacao: string
}

export interface CriterioMedidaState {
  operador: OperadorMedida
  valor: string
}

export interface RespostaSelecaoApi {
  contexto: string
  rotulo_contexto: string
  suporta_busca_medidas: boolean
  suporta_filtro_adesivo: boolean
  sem_adesivo_obrigatorio: boolean
  categorias: CategoriaFisicaOpcao[]
  medidas_disponiveis: MedidaDisponivelSpec[]
  familias_disponiveis: FamiliaDisponivelOpcao[]
  tem_sem_modelo: boolean
  tem_criterios_medida: boolean
  modo: 'catalogo' | 'sugestoes' | 'outras'
  itens: OpcaoMaterialSelecao[]
  total: number
  total_sugestoes: number
  total_outras_opcoes: number
  page: number
  page_size: number
  has_more: boolean
  valor_atual: OpcaoMaterialSelecao | null
  politica_contexto?: PoliticaContextoSelecao
}
