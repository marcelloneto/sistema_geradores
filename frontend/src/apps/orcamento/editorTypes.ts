import type { BobinagemVisualizacao } from "../../components/BobinagemSecaoSvg";
export type EtapaId = "cadastro" | "setores" | "itens" | "dados" | "resultados";

export interface EtapaDefinicao {
  id: EtapaId;
  num: number;
  label: string;
  sub: string;
}

export interface AbaDadosSetor {
  id: string;
  nome: string;
  itens: ItemCatalogo[];
}

export interface OrcamentoEditorPayload {
  dados_gerais: OrcamentoFormState["dados_gerais"];
  escopo_setores: string[];
  escopo_itens: string[];
  geometria: OrcamentoFormState["geometria"];
  materiais: Record<string, string>;
  parametros: OrcamentoFormState["parametros"];
  itens_manuais: Record<string, ItemManualConfig>;
  ferramentas_fabricacao: FerramentasFabricacaoState;
}

export interface SelecaoLegadaMaterial {
  id: number;
  codigo: string;
  nome: string;
  finalidades: string[];
  inativo?: boolean;
  motivo?: string;
}

export interface SalvarOrcamentoResponse {
  ok?: boolean;
  id?: number;
  codigo?: string;
  redirect_url?: string;
  editar_url?: string;
  erro?: string;
  erros_campos?: Record<string, string>;
}

export interface SetorCatalogo {
  id: string;
  nome: string;
  descricao: string;
  ordem: number;
  grupo_processo?: "fabricacao" | "ferramentas" | "bobinagem";
}

export interface ItemCatalogo {
  id: string;
  setor: string;
  nome: string;
  descricao: string;
  tipos_bobina: string[];
  campo_material: string | null;
  lista_materiais: string;
  modo_calculo: "automatico" | "manual_extensivel" | "manual";
  requisitos: string[];
  grupo_processo?: "fabricacao" | "ferramentas" | "bobinagem";
  etapa_fabricacao?: number | null;
  etapa_nome?: string | null;
  campo_ferramenta?: string;
  campos_ferramenta?: string[];
  oculto?: boolean;
}

export interface PresetEscopo {
  id: string;
  nome: string;
  descricao: string;
  tipo_bobina: string;
  setores: string[];
  itens: string[];
}

export interface OpcaoMaterial {
  id: number;
  codigo: string;
  nome: string;
  label: string;
  preco_fmt: string;
  unidade: string;
  tipo_material?: string;
  tipo_display?: string;
  categoria_codigo?: string;
  categoria_label?: string;
  ativo?: boolean;
  resumo_curto?: string;
  referencia?: string;
  forma?: string;
  adesivado?: boolean | null;
  tipo_fita_isolante?: string;
  tipo_fita_isolante_label?: string;
  medidas?: Record<string, string | null>;
  propriedades?: Record<string, string>;
  familia_id?: number | null;
  familia_nome?: string;
}

export interface ItemManualConfig {
  quantidade: string;
  observacao: string;
}

export interface FixacaoCuraOrcamento {
  tipo: "barra_roscada" | "porca";
  tamanho: string;
  comprimento_mm: string;
  quantidade: string;
  ordem?: number;
}

export interface FerramentasFabricacaoState {
  [campo: string]: string | number | FixacaoCuraOrcamento[] | undefined;
  fixacoes_cura_isolacao?: FixacaoCuraOrcamento[];
}

export interface BobinaVariacaoOrcamento {
  id: number | null;
  ordem: number;
  passo: string;
  quantidade: string;
  parte_reta_mm: string;
  cabeceira_a_mm: string;
  cabeceira_b_mm: string;
  raio_cabeceira_mm: string;
  ponta_mm: string;
}

export interface OrcamentoFormState {
  id: number | null;
  codigo: string;
  dados_gerais: {
    cliente: string;
    tipo_planta: string;
    usina: string;
    unidade_fabril: string;
    tag_equipamento: string;
    maquina: string;
    tensao_nominal_v: string;
    processo_impregnacao: string;
    tipo_acionamento: string;
    quantidade_barras: string;
    tipo_bobina: string;
    tipo_bobinado: string;
    tipo_construcao_roebel: string;
    status: string;
    data_validade: string;
    observacoes: string;
    sobressalente_bobinas: string;
    coeficiente_seguranca_bobinas: string;
  };
  escopo_setores: string[];
  escopo_itens: string[];
  geometria: {
    fundo_a: string;
    fundo_b: string;
    fundo_c: string;
    fundo_d: string;
    fundo_l: string;
    fundo_num_condutores: string;
    fundo_tipo_construcao_roebel: string;
    fundo_comprimento_transposicao_mm: string;
    fundo_n_transposicao: string;
    fundo_num_espiras: string;
    fundo_condutores_por_espira: string;
    fundo_condutor: string;
    topo_a: string;
    topo_b: string;
    topo_c: string;
    topo_d: string;
    topo_l: string;
    topo_num_condutores: string;
    topo_tipo_construcao_roebel: string;
    topo_comprimento_transposicao_mm: string;
    topo_n_transposicao: string;
    topo_num_espiras: string;
    topo_condutores_por_espira: string;
    topo_condutor: string;
    croqui_j: string;
    croqui_k: string;
    croqui_l: string;
    croqui_ponta: string;
    passo: string;
    possui_varios_tamanhos_bobina: boolean;
    variacoes_bobinas: BobinaVariacaoOrcamento[];
    tipo_canal: string;
    numero_espiras: string;
    condutores_por_espira: string;
    ranhura_a: string;
    ranhura_b: string;
    ranhura_c: string;
    ranhura_d: string;
    tipo_parametro_ranhura: string;
    folga_ranhura: string;
    espessura_isolacao: string;
    feixe_largura_mm: string;
    feixe_altura_mm: string;
  };
  materiais: Record<string, string>;
  selecoes_legadas?: Record<string, SelecaoLegadaMaterial>;
  parametros: {
    sobreposicao_iso_principal: string;
    sobreposicao_iso_panqueca: string;
    sobreposicao_semicondutiva: string;
    comprimento_semicondutiva_cabeceira_mm: string;
    sobreposicao_fibra_vidro: string;
  };
  itens_manuais: Record<string, ItemManualConfig>;
  ferramentas_fabricacao: FerramentasFabricacaoState;
}

export interface OrcamentoEditorInitialData {
  modo: "novo" | "editar";
  orcamento: OrcamentoFormState;
  catalogo: {
    setores: SetorCatalogo[];
    itens: ItemCatalogo[];
    presets: PresetEscopo[];
  };
  clientes: { id: number; nome: string }[];
  maquinas: { id: number; numero_serie: string; cliente_id: number | null; cliente__nome: string | null; tensao_v?: string }[];
  usinas: { id: number; nome: string }[];
  tipos_planta: { value: string; label: string }[];
  tipos_acionamento: { value: string; label: string }[];
  tipos_bobina: { value: string; label: string }[];
  tipos_bobinado: { value: string; label: string }[];
  processos_impregnacao?: { value: string; label: string }[];
  status_choices: { value: string; label: string }[];
  materiais: Record<string, OpcaoMaterial[]>;
  urls: {
    lista: string;
    materiais: string;
    api_selecao_material?: string;
    importar_maquina: string;
    simular: string;
    salvar: string;
    img_roebel: string;
    img_ranhura: string;
    img_condutor: string;
  };
}

export interface LinhaFinanceira {
  item_id: string;
  setor_id: string;
  setor_nome: string;
  etapa: string;
  codigo: string;
  nome: string;
  fornecedor: string;
  detalhe: string;
  qtd_calc_fmt: string;
  qtd_rec_fmt: string;
  preco_unitario_fmt: string;
  subtotal_calc_fmt: string;
  subtotal_rec_fmt: string;
  sem_preco: boolean;
  contabilizado: boolean;
  pendente_tecnico?: boolean;
  situacao_tecnica?: string;
  grupo_processo?: "fabricacao" | "ferramentas" | "bobinagem";
  etapa_fabricacao?: number | null;
  etapa_nome?: string | null;
}

export interface SetorFinanceiroResumo {
  id: string;
  nome: string;
  subtotal_calc_fmt: string;
  subtotal_rec_fmt: string;
  itens_quantificados: LinhaFinanceira[];
  itens_complementares: LinhaFinanceira[];
}

export interface SimulacaoOrcamentoResult {
  visualizacao?: BobinagemVisualizacao | null;
  status: string;
  tipo: string;
  mensagem: string;
  quantidade_barras_considerada: number;
  impregnacao?: {
    tensao_volts?: number | null;
    tensao_formatada?: string;
    processo_efetivo?: string;
    processo_efetivo_label?: string;
    compactacao_texto?: string;
    motivo_pendencia?: string;
  } | null;
  variacoes_bobinas?: {
    ordem: number;
    nome: string;
    passo: string;
    quantidade: number;
    quantidade_sobressalentes: number;
    parte_reta_mm: number | string;
    cabeceira_a_mm: number | string;
    cabeceira_b_mm: number | string;
    raio_cabeceira_mm: number | string | null;
    comprimento_espira_media_mm: number | string;
    peso_cobre_total_kg: number | string;
    peso_cobre_total_margem_kg: number | string;
  }[];
  pendencias: { lado?: string; item: string; motivo: string; tipo: string }[];
  cards_tecnicos: {
    item_id: string;
    setor_id: string;
    titulo: string;
    valor_principal: string;
    detalhes: string[];
    grupo_processo?: "fabricacao" | "ferramentas" | "bobinagem";
    etapa_fabricacao?: number | null;
    etapa_nome?: string | null;
  }[];
  financeiro: {
    total_itens: number;
    qtd_precificados: number;
    qtd_sem_preco: number;
    qtd_pendentes_tecnicos?: number;
    subtotal_parcial?: boolean;
    tem_sem_preco: boolean;
    total_calculado_fmt: string;
    total_recomendado_fmt: string;
    custo_por_barra_fmt: string;
    quantidade_barras: number;
    setores_resumo: SetorFinanceiroResumo[];
  };
}
