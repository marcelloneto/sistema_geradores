export type SecaoCalculos = 'consolidado' | 'condutor' | 'isolacao' | 'pintura'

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
}

export interface SelecaoLegadaCalculo {
  id: number
  codigo: string
  nome: string
  finalidades: string[]
  mensagem: string
}

export interface SimulacaoState {
  condutor_fundo_id: number | null
  condutor_topo_id: number | null
  iso_condutores_id: number | null
  iso_panqueca_id: number | null
  iso_principal_id: number | null
  selecoes_legadas?: Record<string, SelecaoLegadaCalculo>
  fita_semicondutiva_nome: string
  fita_fibra_vidro_nome: string
  iso_principal_nome: string
  folga_ranhura_mm: number
  coeficiente_seguranca: number
  sobreposicao_iso_principal_pct: number
}

export interface PendenciaItem {
  lado: string
  item: string
  motivo: string
}

export interface CondutorDetalhe {
  id: number
  nome: string
  largura_mm: number | null
  altura_mm: number | null
  largura_isolacao_mm: number | null
  altura_isolacao_mm: number | null
  densidade_kg_m3: number | null
  forma_display: string
  material_display: string
}

// Estrutura dinâmica retornada pelo CompiladorCalculos (campos opcionais conforme tipo de bobina)
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type CalculosResultado = Record<string, any>

export interface CalculosPayload {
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
  simulacao: SimulacaoState
  opcoes: {
    condutores: OpcaoMaterial[]
    isolacoes_principal: OpcaoMaterial[]
    isolacoes_secundaria: OpcaoMaterial[]
  }
  urls: {
    portal_home: string
    api_compilar: string
    home: string
    condutor: string
    isolamento: string
    pintura: string
  }
  csrf_token: string
}
