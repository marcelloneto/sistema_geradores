export type AlvoTipoProcesso = 'conjunto' | 'subconjunto' | 'item'
export type ModoFornecimento = 'com_processos' | 'comprado_pronto'
export type TipoItemProjeto = 'peca' | 'montagem'
export type TipoAplicacaoModelo = 'peca' | 'montagem' | 'ambos'
export type BaseTempo = 'unidade' | 'lote'
export type TipoExecucao = 'interna' | 'terceiros'
export type StatusEtapa = 'prevista' | 'em_andamento' | 'concluida' | 'dispensada'

export interface OpcaoSelect {
  value: string
  label: string
}

export interface ProcessoCatalogo {
  id: number
  codigo: string
  nome: string
  categoria: string
  categoria_display: string
  descricao_padrao: string
  execucao_padrao: TipoExecucao
  execucao_padrao_display: string
  tempo_padrao_min: number | null
  prazo_padrao_dias: number | null
  base_tempo_padrao: BaseTempo
  base_tempo_padrao_display: string
  ordem: number
  ativo: boolean
}

export interface EtapaModeloRota {
  id: number
  ordem: number
  processo_catalogo_id: number | null
  processo_catalogo_nome: string
  nome: string
  descricao: string
  tempo_estimado_min: number | null
  tempo_estimado_formatado: string
  prazo_estimado_dias: number | null
  prazo_estimado_formatado: string
  base_tempo: BaseTempo
  base_tempo_display: string
  tipo_execucao: TipoExecucao
  tipo_execucao_display: string
  opcional: boolean
}

export interface ModeloRota {
  id: number
  nome: string
  descricao: string
  tipo_aplicacao: TipoAplicacaoModelo
  tipo_aplicacao_display: string
  total_etapas: number
  tempo_unitario_ref_min: number
  tempo_lote_ref_min: number
  tempo_total_ref_1un_min: number
  prazo_terceiros_dias?: number
  tempo_total_ref_1un_formatado: string
  etapas: EtapaModeloRota[]
}

export interface EtapaRotaItem {
  id: number
  ordem: number
  processo_catalogo_id: number | null
  processo_catalogo_nome: string
  processo_catalogo_categoria: string
  nome: string
  descricao: string
  tempo_estimado_min: number | null
  tempo_estimado_formatado: string
  prazo_estimado_dias: number | null
  prazo_estimado_formatado: string
  base_tempo: BaseTempo
  base_tempo_display: string
  tempo_total_calculado_min: number
  tempo_total_calculado_formatado: string
  tipo_execucao: TipoExecucao
  tipo_execucao_display: string
  opcional: boolean
  status: StatusEtapa
  status_display: string
  transicoes_permitidas: OpcaoSelect[]
}

export interface ResumoRotaProcessos {
  modo_fornecimento: ModoFornecimento
  modo_fornecimento_display: string
  quantidade_referencia: number
  total_etapas: number
  etapas_ativas: number
  etapas_obrigatorias: number
  etapas_opcionais: number
  etapas_concluidas: number
  etapas_dispensadas: number
  tempo_unitario_base_min: number
  tempo_lote_fixo_min: number
  tempo_total_obrigatorias_min: number
  tempo_total_opcionais_min: number
  tempo_total_estimado_min: number
  tempo_interno_min: number
  tempo_terceiros_min: number
  prazo_terceiros_dias?: number
  tempo_total_formatado: string
  tempo_interno_formatado: string
  tempo_terceiros_formatado: string
  prazo_terceiros_formatado?: string
  estado_rota: 'comprado_pronto' | 'sem_etapas' | 'prevista' | 'em_andamento' | 'concluida'
  estado_rota_label: string
  pendente: boolean
}

export interface ResumoProcessoArvore {
  tem_rota: boolean
  modo_fornecimento: ModoFornecimento
  total_etapas: number
  etapas_ativas: number
  tempo_total_estimado_min: number
  tempo_total_formatado: string
  estado_rota: string
  pendente: boolean
}

export interface EntidadeProcessoInfo {
  alvo_tipo: AlvoTipoProcesso
  alvo_tipo_display: string
  alvo_id: number
  codigo: string
  titulo: string
  rotulo_completo: string
  caminho_hierarquia: string[]
  conjunto_id: number
  conjunto_codigo: string
  conjunto_titulo: string
  subconjunto_id: number | null
  subconjunto_codigo: string
  subconjunto_titulo: string
  item_id: number | null
  item_codigo: string
  item_titulo: string
  os_id: number
  os_numero: string
  os_nome: string
}

export interface ContextoProcessosItem {
  entidade: EntidadeProcessoInfo
  urls: ProcessosUrls
  rota: {
    id: number | null
    tem_rota_salva: boolean
    tipo_item_projeto: TipoItemProjeto
    tipo_item_projeto_display: string
    modo_fornecimento: ModoFornecimento
    modo_fornecimento_display: string
    quantidade_referencia: number
    modelo_origem_id: number | null
    modelo_origem_nome: string
    observacoes: string
    etapas: EtapaRotaItem[]
    resumo: ResumoRotaProcessos
  }
  catalogo_processos: ProcessoCatalogo[]
  modelos_rota: ModeloRota[]
  opcoes: {
    categorias_processo: OpcaoSelect[]
    tipos_execucao: OpcaoSelect[]
    bases_tempo: OpcaoSelect[]
    tipos_item_projeto: OpcaoSelect[]
    tipos_aplicacao_modelo: OpcaoSelect[]
    modos_fornecimento: OpcaoSelect[]
    status_etapa: OpcaoSelect[]
  }
  permissoes: {
    pode_gerenciar_catalogo: boolean
    url_admin_catalogo: string
  }
}

export interface ProcessosUrls {
  obter: string
  config: string
  etapaCriar: string
  etapaBase: string
  reordenar: string
  aplicarModelo: string
  modeloCriar: string
  catalogoCriar: string
}

export interface PayloadEtapaRota {
  processo_catalogo_id: number | null
  nome: string
  descricao: string
  tempo_estimado_min: number | null
  prazo_estimado_dias: number | null
  base_tempo: BaseTempo
  tipo_execucao: TipoExecucao
  opcional: boolean
  status?: StatusEtapa
}

export interface PayloadNovoModeloRota {
  nome: string
  descricao: string
  tipo_aplicacao: TipoAplicacaoModelo
  origem_alvo_tipo?: AlvoTipoProcesso
  origem_alvo_id?: number
  origem_item_id?: number
  etapas?: Array<{
    processo_catalogo_id: number | null
    nome: string
    descricao: string
    tempo_estimado_min: number
    base_tempo: BaseTempo
    tipo_execucao: TipoExecucao
    opcional: boolean
  }>
}

export interface PayloadNovoProcessoCatalogo {
  nome: string
  categoria: string
  descricao_padrao: string
  execucao_padrao: TipoExecucao
  tempo_padrao_min: number | null
  prazo_padrao_dias?: number | null
  base_tempo_padrao: BaseTempo
}
