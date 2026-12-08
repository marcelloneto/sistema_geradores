export type AbaModal = 'acoes' | 'historico' | 'arquivos' | 'lm'
export type VisaoLm = 'consolidado' | 'direto' | 'submontagens'

export interface NovoAdendoRow {
  idx: number
  finalidade: string
  descricao: string
  arquivo: File | null
}

export interface ExplorerCadState {
  aberto: boolean
  tipo: 'modelo_3d' | 'detalhamento_2d'
  pastaInicial: string
}
