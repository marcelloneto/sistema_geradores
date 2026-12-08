export type PrioridadePCP = 'baixa' | 'normal' | 'alta' | 'urgente'

export type SituacaoExecucaoPCP =
  | 'aguardando_fila'
  | 'programada'
  | 'em_execucao'
  | 'pausada'
  | 'bloqueada'
  | 'aguardando_terceiro'
  | 'concluida'

export type StatusVivoRecurso = 'livre' | 'em_execucao' | 'pausada' | 'manutencao' | 'inativo'

export interface OpcaoChoice {
  value: string
  label: string
}

export interface ApontamentoAtivoInfo {
  id: number
  etapa_id: number
  os_id: number
  os_numero: string
  alvo_label: string
  etapa_nome: string
  recurso_id: number | null
  recurso_nome: string
  operador_nome: string
  funcionario_id: number | null
  funcionario_nome: string
  funcionario_cargo: string
  quantidade_meta_execucao: number | null
  quantidade_planejada: number
  quantidade_produzida_acumulada: number
  tipo_evento: string
  tipo_evento_display: string
  inicio_em: string
  minutos_decorridos: number
}

export interface ApontamentoHistoricoItem {
  id: number
  recurso_nome: string
  operador_nome: string
  funcionario_nome: string
  funcionario_cargo: string
  tipo_evento: string
  tipo_evento_display: string
  quantidade_meta_execucao: number | null
  quantidade_produzida: number
  quantidade_refugo: number
  inicio_em: string
  fim_em: string | null
  duracao_min: number
  observacao: string
}

export interface SegmentoFilaRecurso {
  etapa_id: number
  os_numero: string
  alvo_label: string
  etapa_nome: string
  situacao: SituacaoExecucaoPCP
  prioridade: PrioridadePCP
  minutos: number
  quantidade_produzida: number
  quantidade_planejada: number
  funcionario_nome: string
}

export interface RecursoPCP {
  id: number
  codigo: string
  nome: string
  setor_id: number
  setor_nome: string
  tipo_recurso: string
  tipo_recurso_display: string
  capacidade_diaria_min: number
  capacidade_semanal_min: number
  permite_execucao_simultanea: boolean
  status_operacional: 'disponivel' | 'manutencao' | 'inativo'
  status_operacional_display: string
  status_vivo: StatusVivoRecurso
  observacoes: string
  processos_habilitados_ids: number[]
  apontamentos_ativos: ApontamentoAtivoInfo[]
  fila_count: number
  fila_etapas_ids: number[]
  segmentos_fila: SegmentoFilaRecurso[]
  carga_em_execucao_min: number
  carga_fila_min: number
  carga_programada_min: number
  taxa_ocupacao_semanal_pct: number
  sobrecarregado: boolean
}

export interface SetorPCP {
  id: number
  codigo: string
  nome: string
  cor_badge: string
  ordem: number
  processos_padrao_ids: number[]
  recursos: RecursoPCP[]
  total_recursos: number
  em_execucao_count: number
  livres_count: number
  manutencao_count: number
  carga_em_execucao_min: number
  carga_fila_min: number
  carga_programada_min: number
  capacidade_semanal_min: number
  taxa_ocupacao_semanal_pct: number
}

export interface FuncionarioPCP {
  id: number
  nome: string
  cargo: string
  matricula: string
  setor_padrao_id: number | null
  setor_padrao_nome: string
  ativo: boolean
  em_execucao_agora: ApontamentoAtivoInfo[]
}

export interface EtapaPCP {
  etapa_id: number
  rota_id: number
  ordem: number
  nome: string
  descricao: string
  processo_catalogo_id: number | null
  processo_catalogo_nome: string
  processo_catalogo_codigo: string
  tipo_execucao: 'interna' | 'terceiros'
  tipo_execucao_display: string
  opcional: boolean
  status_engenharia: string
  status_engenharia_display: string
  tempo_estimado_min: number | null
  prazo_estimado_dias: number | null
  base_tempo: 'unidade' | 'lote'
  base_tempo_display: string
  quantidade_referencia: number
  quantidade_planejada: number
  quantidade_produzida_total: number
  quantidade_refugo_total: number
  quantidade_restante: number
  percentual_quantidade: number
  tempo_medio_real_unidade_min: number | null
  tempo_previsto_total_min: number
  tempo_previsto_restante_min: number
  tempo_realizado_min: number
  os_id: number
  os_numero: string
  os_nome: string
  os_cliente: string
  os_url: string
  alvo_tipo: string
  alvo_id: number
  alvo_label: string
  alvo_caminho: string
  etapa_anterior_pendente: boolean
  etapas_anteriores_pendentes: string[]
  setores_sugeridos_ids: number[]
  recursos_sugeridos_ids: number[]
  programacao_id: number | null
  setor_id: number | null
  setor_nome: string
  recurso_id: number | null
  recurso_nome: string
  prioridade: PrioridadePCP
  prioridade_display: string
  ordem_fila: number
  data_inicio_prevista: string | null
  data_fim_prevista: string | null
  situacao_execucao: SituacaoExecucaoPCP
  situacao_execucao_display: string
  motivo_bloqueio_ou_pausa: string
  fornecedor_terceiro_id: number | null
  fornecedor_terceiro_nome: string
  responsavel_operador_nome: string
  funcionario_responsavel_id: number | null
  funcionario_responsavel_nome: string
  funcionario_responsavel_cargo: string
  observacoes_pcp: string
  apontamento_ativo: ApontamentoAtivoInfo | null
  ultimos_apontamentos: ApontamentoHistoricoItem[]
}

export interface ResumoPCP {
  total_etapas: number
  sem_alocacao: number
  programadas: number
  em_execucao: number
  pausadas_ou_bloqueadas: number
  em_terceiros: number
  concluidas: number
  tempo_previsto_total_min: number
  tempo_previsto_pendente_min: number
  tempo_realizado_total_min: number
  recursos_em_execucao: number
  recursos_livres: number
  recursos_manutencao: number
  recursos_sobrecarregados: number
  funcionarios_ativos: number
}

export interface PcpInitialData {
  gerado_em: string
  resumo: ResumoPCP
  setores: SetorPCP[]
  etapas: EtapaPCP[]
  funcionarios: FuncionarioPCP[]
  opcoes: {
    ordens_servico: { id: number; numero: string; nome: string; cliente: string; url: string }[]
    processos_catalogo: { id: number; codigo: string; nome: string; categoria: string }[]
    fornecedores: { id: number; nome: string }[]
    prioridades: OpcaoChoice[]
    situacoes: OpcaoChoice[]
    tipos_recurso: OpcaoChoice[]
    status_operacionais: OpcaoChoice[]
    tipos_evento: OpcaoChoice[]
  }
  permissoes: {
    pode_planejar: boolean
    pode_apontar: boolean
    pode_gerenciar_recursos: boolean
  }
  urls: {
    portal: string
    organizador: string
    admin_pcp: string
    api_painel: string
    api_criar_recurso: string
    api_criar_funcionario: string
  }
}
