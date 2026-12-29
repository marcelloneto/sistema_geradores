export type SecaoCalculos =
  | 'consolidado'
  | 'fabricacao'
  | 'bobinagem'
  | 'condutor'
  | 'isolacao'
  | 'pintura'

export interface OrdemResumo {
  id: number
  numero: string
  nome?: string
  cliente: string
  maquina_serie: string
}

export interface OpcaoMaterial {
  id: number
  nome: string
  codigo?: string
  label?: string
  tipo_material?: string
  tipo_display?: string
  categoria_codigo?: string
  categoria_label?: string
  ativo?: boolean
  resumo_curto?: string
  referencia?: string
  forma?: string
  adesivado?: boolean | null
  tipo_fita_isolante?: string
  tipo_fita_isolante_label?: string
  medidas?: Record<string, string | null>
  propriedades?: Record<string, string>
  familia_id?: number | null
  familia_nome?: string
}

export interface SelecaoLegadaCalculo {
  id: number
  codigo: string
  nome: string
  finalidades: string[]
  mensagem: string
}

export interface ImpregnacaoOpcaoProcesso {
  value: string
  label: string
}

export interface ImpregnacaoRoteiro {
  codigo: string
  rotulo: string
  fita_exigida: string
  fita_exigida_label: string
  fator_compactacao: string | null
  compactacao_label: string
  usa_resina_impregnacao: boolean
  etapa_impregnacao: string | null
  roteiro: string
}

export interface ImpregnacaoPolitica {
  tensao_v: number | null
  tensao_formatada: string
  faixa: string
  obrigatorio: boolean
  opcoes_permitidas: string[]
  opcoes: ImpregnacaoOpcaoProcesso[]
  processo_salvo: string
  processo_salvo_label: string
  processo_efetivo: string
  processo_efetivo_label: string
  tipo_fita_exigido: string
  tipo_fita_exigido_label: string
  fator_compactacao: number | null
  compactacao_texto: string
  usa_resina_impregnacao: boolean | null
  processo_salvo_incompativel: boolean
  resolvido: boolean
  pendencia: string | null
  aviso_tensao: string | null
  roteiro?: ImpregnacaoRoteiro | null
}

export interface SimulacaoState {
  tem_simulacao_ativa?: boolean
  barras_iguais_estator?: boolean
  processo_impregnacao?: string
  condutor_fundo_id: number | null
  condutor_topo_id: number | null
  iso_condutores_id: number | null
  iso_panqueca_id: number | null
  iso_espiras_id?: number | null
  iso_principal_id: number | null
  armalon_adesivado_id?: number | null
  protecao_forma_sem_adesivo_id?: number | null
  fita_condutiva_id?: number | null
  fita_semicondutiva_id?: number | null
  fita_fibra_vidro_id?: number | null
  verniz_condutivo_id?: number | null
  consolidacao_condutores_id?: number | null
  resina_cy_id?: number | null
  resina_f_id?: number | null
  tinta_acabamento_id?: number | null
  massa_condutiva_id?: number | null
  termoretratil_id?: number | null
  silfoscoper_id?: number | null
  selecoes_legadas?: Record<string, SelecaoLegadaCalculo>
  fita_semicondutiva_nome: string
  fita_fibra_vidro_nome: string
  iso_principal_nome: string
  folga_ranhura_mm: number
  coeficiente_seguranca: number
  sobreposicao_iso_principal_pct: number
  sobreposicao_iso_panqueca_pct?: number
  sobreposicao_semicondutiva_pct?: number
  comprimento_semicondutiva_cabeceira_mm?: number
  sobreposicao_fibra_vidro_pct?: number
}

export interface EdicaoMaterialAcao {
  material_id: number
  nome: string
  codigo: string
  url: string
  campos: string[]
}

export interface ParametroMaterialCampo {
  nome: string
  rotulo: string
  unidade: string
  valor: string | null
  casas_decimais: number
}

export interface ParametroMaterialRespostaGet {
  material: {
    id: number
    nome: string
    codigo: string
  }
  campos: ParametroMaterialCampo[]
}

export interface PendenciaItem {
  lado: string
  item: string
  motivo: string
  tipo?: 'erro' | 'aviso' | string
  edicao_material?: EdicaoMaterialAcao | null
}

export interface CondutorDetalhe {
  id: number
  nome: string
  largura_mm: number | null
  altura_mm: number | null
  diametro_mm?: number | null
  lado_mm?: number | null
  largura_isolacao_mm: number | null
  altura_isolacao_mm: number | null
  densidade_kg_m3: number | null
  forma_display: string
  material_display: string
}

// Estrutura dinâmica retornada pelo CompiladorCalculos (campos opcionais conforme tipo de bobina)
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type CalculosResultado = Record<string, any>

export interface ResultadoVariacaoCavalete {
  id?: number
  ordem: number
  nome: string
  passo: string
  quantidade: number
  quantidade_sobressalentes: number
  quantidade_total: number
  parte_reta_mm: number
  cabeceira_a_mm: number
  comprimento_espira_media_mm: number
  comprimento_cobre_por_bobina_mm: number
  peso_cobre_por_bobina_kg: number | null
  peso_cobre_total_kg: number
  peso_cobre_total_margem_kg: number
  dados: CalculosResultado
}

export interface LoteLadoInfo {
  padrao_base: number
  sobressalentes_padrao: number
  padrao_total: number
  aplicada: number
}

export interface LoteGrupoInfo {
  id: number
  ordem: number
  nome: string
  passo: string
  padrao_base: number
  sobressalentes_padrao: number
  padrao_total: number
  aplicada: number
}

export interface LoteCalculoState {
  modo: 'maquina' | 'simulado'
  tipo: 'bobinas' | 'variacoes' | 'roebel'
  unidade_singular: string
  unidade_plural: string
  quantidade_padrao_base: number
  sobressalentes_padrao: number
  quantidade_padrao_total: number
  quantidade_aplicada: number
  descricao_padrao: string
  invalido?: boolean
  mensagem_invalido?: string | null
  lados?: {
    fundo: LoteLadoInfo
    topo: LoteLadoInfo
  }
  grupos?: LoteGrupoInfo[]
}

export type LotePayloadRequest =
  | { tipo: 'bobinas'; quantidade: number }
  | { tipo: 'roebel'; fundo: number; topo: number }
  | { tipo: 'variacoes'; grupos: { id: number; quantidade: number }[] }
  | null

export interface FitaConsolidadoDetalhe {
  politica_rolos: string
  perda_por_peca_m: number
  quantidade_pecas: number
  comprimento_rolo_m: number | null
  metros_total: number
  metros_total_margem: number
  perda_metros: number
  rolos_disponiveis: boolean
  parcial?: boolean
  materiais_pendentes?: string[]
  rolos_equivalentes_consumo: number | null
  rolos_equivalentes_consumo_margem: number | null
  rolos_extras_perda: number | null
  rolos_equivalentes_total: number | null
  rolos_equivalentes_total_margem: number | null
  rolos_total: number
  rolos_total_margem: number
  metros_por_kg?: number | null
  kg_total?: number | null
  kg_total_margem?: number | null
  unidade_principal?: 'kg' | 'm'
}

export interface IsoTransposicaoLado {
  lado: string
  n_barras: number
  n_transposicao: number | null
  pecas_necessarias: number
  fator_margem: number
  comprimento_transposicao_mm: number | null
  largura_rolo_mm: number | null
}

export interface IsoTransposicaoCorte {
  material_nome: string
  material_codigo?: string
  lados: IsoTransposicaoLado[]
  lados_labels: string[]
  n_barras_total: number
  largura_rolo_mm: number
  largura_tira_mm: number
  comprimento_transposicao_mm: number
  comprimento_rolo_m: number | null
  pecas_por_tira: number
  sobra_transversal_mm: number
  pecas_necessarias: number
  tiras_necessarias: number
  pecas_excedentes: number
  metros_total: number
  pecas_necessarias_margem: number
  tiras_necessarias_margem: number
  pecas_excedentes_margem: number
  metros_total_margem: number
}

export interface IsoTransposicaoMaterial {
  material?: { id?: number; nome?: string } | null
  material_nome: string
  material_codigo?: string
  lados: IsoTransposicaoLado[]
  lados_labels: string[]
  n_barras_total: number
  largura_rolo_mm: number | null
  comprimento_rolo_m: number | null
  cortes: IsoTransposicaoCorte[]
  pecas_necessarias: number
  pecas_necessarias_margem: number
  tiras_necessarias: number
  tiras_necessarias_margem: number
  pecas_excedentes: number
  pecas_excedentes_margem: number
  metros_total: number
  metros_total_margem: number
  rolos_disponiveis: boolean
  rolos_equivalentes: number | null
  rolos_equivalentes_margem: number | null
  aviso?: string | null
  metros_por_kg?: number | null
  kg_total?: number | null
  kg_total_margem?: number | null
  unidade_principal?: 'kg' | 'm'
}

export interface IsoTransposicaoConsolidado {
  calculavel: boolean
  parcial: boolean
  motivo_indisponivel?: string | null
  aviso?: string | null
  lados_pendentes: { lado: string; motivo: string }[]
  multiplos_materiais: boolean
  multiplos_cortes: boolean
  materiais: IsoTransposicaoMaterial[]
  cortes: IsoTransposicaoCorte[]
  pecas_necessarias: number
  pecas_necessarias_margem: number
  tiras_necessarias: number
  tiras_necessarias_margem: number
  pecas_excedentes: number
  pecas_excedentes_margem: number
  metros_total: number
  metros_total_margem: number
  rolos_disponiveis: boolean
  rolos_equivalentes: number | null
  rolos_equivalentes_margem: number | null
  comprimento_rolo_m: number | null
  largura_tira_mm: number
  metros_por_kg?: number | null
  kg_total?: number | null
  kg_total_margem?: number | null
  unidade_principal?: 'kg' | 'm'
}

export interface IsoEntreColunasLado {
  lado: string
  n_barras: number
  tiras_necessarias: number
  fator_margem: number
  altura_feixe_reta_mm: number | null
  largura_corte_mm: number | null
  comprimento_tira_mm: number | null
  largura_rolo_mm: number | null
  fonte_altura?: string
  indisponivel?: boolean
  motivo?: string
}

export interface IsoEntreColunasCorte {
  material_nome: string
  material_codigo?: string
  lados: IsoEntreColunasLado[]
  lados_labels: string[]
  n_barras_total: number
  largura_rolo_mm: number
  comprimento_rolo_m: number | null
  altura_feixe_reta_mm: number
  largura_corte_mm: number
  comprimento_tira_mm: number
  fonte_altura?: string
  tiras_por_comprimento: number
  tiras_necessarias: number
  comprimentos_de_corte: number
  tiras_obtidas: number
  tiras_sobrantes: number
  metros_total: number
  tiras_necessarias_margem: number
  comprimentos_de_corte_margem: number
  tiras_obtidas_margem: number
  tiras_sobrantes_margem: number
  metros_total_margem: number
}

export interface IsoEntreColunasMaterial {
  material?: { id?: number; nome?: string } | null
  material_nome: string
  material_codigo?: string
  lados: IsoEntreColunasLado[]
  lados_labels: string[]
  lados_pendentes: { lado: string; motivo: string }[]
  status: 'calculavel' | 'parcial' | 'indisponivel'
  calculavel: boolean
  motivo_indisponivel?: string | null
  aviso?: string | null
  n_barras_total: number
  largura_rolo_mm: number | null
  comprimento_rolo_m: number | null
  cortes: IsoEntreColunasCorte[]
  tiras_necessarias: number
  tiras_necessarias_margem: number
  comprimentos_de_corte: number
  comprimentos_de_corte_margem: number
  tiras_obtidas: number
  tiras_obtidas_margem: number
  tiras_sobrantes: number
  tiras_sobrantes_margem: number
  metros_total: number
  metros_total_margem: number
  unidade_principal: 'm'
}

export interface IsoEntreColunasConsolidado {
  calculavel: boolean
  parcial: boolean
  motivo_indisponivel?: string | null
  aviso?: string | null
  lados_pendentes: { lado: string; motivo: string }[]
  multiplos_materiais: boolean
  multiplos_cortes: boolean
  materiais: IsoEntreColunasMaterial[]
  cortes: IsoEntreColunasCorte[]
  tiras_necessarias: number
  tiras_necessarias_margem: number
  comprimentos_de_corte: number
  comprimentos_de_corte_margem: number
  tiras_obtidas: number
  tiras_obtidas_margem: number
  tiras_sobrantes: number
  tiras_sobrantes_margem: number
  metros_total: number
  metros_total_margem: number
  unidade_principal: 'm'
}


export interface PassoMemoriaCalculo {
  titulo: string
  formula: string
  substituicao: string
}

export interface MemoriaCalculo {
  titulo: string
  passos: PassoMemoriaCalculo[]
  observacao?: string | null
}

export interface InsumoFitaCrepe {
  calculavel: boolean
  quantidade: number | null
  unidade: 'rolo'
  capacidade: number
  base_tipo: 'barras' | 'bobinas'
  quantidade_pecas: number | null
  barras_fundo?: number | null
  barras_topo?: number | null
  motivo_indisponivel?: string | null
  memoria_calculo?: MemoriaCalculo | null
}

export interface InsumoEscovaRotativaLado {
  rotulo: string
  barras: number | null
  condutores_por_barra: number | null
  subtotal_condutores: number | null
}

export interface InsumoEscovaRotativa {
  calculavel: boolean
  quantidade: number | null
  pares?: number | null
  unidade: 'un.'
  capacidade: number
  unidades_por_par?: number
  lados: {
    fundo?: InsumoEscovaRotativaLado
    topo?: InsumoEscovaRotativaLado
  }
  total_condutores: number | null
  motivo_indisponivel?: string | null
  memoria_calculo?: MemoriaCalculo | null
}

export interface InsumosCorteCondutores {
  fita_crepe?: InsumoFitaCrepe
  escova_rotativa?: InsumoEscovaRotativa
}

export interface FixacaoCuraCalculo {
  id?: number
  tipo: 'barra_roscada' | 'porca'
  tamanho: string
  comprimento_mm: string
  quantidade: number
  ordem?: number
}

export interface FerramentaLoteRoebelResumo {
  automatico: number | null
  manual: number | null
  efetivo: number | null
  lotes: number | null
  tamanho_lote: number
  pecas_por_lote: number
}

export interface FerramentasFabricacaoResumo {
  quantidade_pecas: number
  unidade: string
  is_multiespira?: boolean
  etiquetas: { automatico: number; manual: number | null; efetivo: number }
  lixas: { automatico: number; manual: number | null; efetivo: number }
  cura_cond_barra_roscada_1?: FerramentaLoteRoebelResumo
  cura_cond_porca_1?: FerramentaLoteRoebelResumo
  memorias?: {
    etiquetas?: MemoriaCalculo
    lixas?: MemoriaCalculo
    cura_cond_barra_roscada_1?: MemoriaCalculo
    cura_cond_porca_1?: MemoriaCalculo
  }
  campos?: {
    cura_cond_pote_plastico_qtd?: number | null
    cura_cond_barra_roscada_qtd?: number | null
    cura_cond_porca_qtd?: number | null
    cura_cond_formas_qtd?: number | null
    cura_cond_observacoes?: string
    acab_cond_gabarito_qtd?: number | null
    conf_cura_cond_gabarito_qtd?: number | null
    conf_cura_iso_gabarito_qtd?: number | null
    acab_iso_lixa_qtd?: number | null
  }
  fixacoes_cura_isolacao?: FixacaoCuraCalculo[]
}

export interface CalculosPayload {
  em_projeto?: boolean
  em_janela?: boolean
  secao_inicial: SecaoCalculos
  ordens: OrdemResumo[]
  ordem_selecionada: {
    id: number
    numero: string
    nome?: string
    cliente: string
  } | null
  maquina: {
    id: number
    numero_serie: string
    prontuario_url: string
  } | null
  calculos: CalculosResultado | null
  impregnacao?: ImpregnacaoPolitica | null
  lote?: LoteCalculoState | null
  ferramentas_fabricacao: FerramentasFabricacaoResumo | null
  materiais_referencia?: Record<string, string | null>
  simulacao: SimulacaoState
  opcoes: {
    condutores: OpcaoMaterial[]
    isolacoes_principal: OpcaoMaterial[]
    isolacoes_secundaria: OpcaoMaterial[]
    isolacoes_espiras?: OpcaoMaterial[]
    armalon_adesivado?: OpcaoMaterial[]
    armalon_sem_adesivo?: OpcaoMaterial[]
    fitas_condutiva?: OpcaoMaterial[]
    fitas_semicondutiva?: OpcaoMaterial[]
    fitas_fibra_vidro?: OpcaoMaterial[]
    quimicos?: OpcaoMaterial[]
    termoretrateis?: OpcaoMaterial[]
    soldas?: OpcaoMaterial[]
  }
  urls: {
    portal_home: string
    api_compilar: string
    api_selecao_material?: string
    exportar_materiais: string
    exportar_resultados_pdf: string
    home: string
    fabricacao?: string
    bobinagem?: string
    condutor: string
    isolamento: string
    pintura: string
  }
  csrf_token: string
}
