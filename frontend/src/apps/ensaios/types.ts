export interface ChoiceOption {
  value: string
  label: string
}

export interface FlashMessage {
  tags: string
  text: string
}

export interface EnsaioItem {
  id: number
  data_iso: string
  data_sort: string
  data_br: string
  os_numero: string
  maquina_id: number | null
  maquina_serie: string
  maquina_url: string | null
  tipo_id: number | null
  tipo_nome: string
  norma_referencia: string
  responsavel_id: number | null
  responsavel_nome: string
  resultado: 'AP' | 'RP' | 'AR' | 'AN' | string
  resultado_display: string
  observacoes: string
  laudo_url: string | null
  detalhe_url: string
  editar_url: string
  excluir_url: string
}

export interface EnsaiosInitialData {
  projeto_os_numero?: string
  ensaios: EnsaioItem[]
  resultados_choices: ChoiceOption[]
  filtros_iniciais: {
    os: string
    maquina: string
    tipo: string
    responsavel: string
    data_inicio: string
    data_fim: string
  }
  urls: {
    portal_home: string
    novo_ensaio: string
  }
  mensagens: FlashMessage[]
  csrf_token: string
}
