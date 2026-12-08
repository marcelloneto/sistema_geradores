export type ArvoreModalSpec =
  | {
      kind: 'conjunto'
      mode: 'create' | 'edit'
      url: string
      title: string
      osId: number
      ehModelo2: boolean
      numeroDoc: string
      nomeOs: string
      modeloDisplay: string
      initial?: { acronimo_vv: string; titulo_1: string; criado_por: string }
    }
  | {
      kind: 'subconjunto'
      mode: 'create' | 'edit'
      url: string
      title: string
      conjuntoId: number
      initial?: { acronimo_uu: string; titulo_2: string; criado_por: string }
    }
  | {
      kind: 'item'
      mode: 'create' | 'edit'
      url: string
      title: string
      ehModelo2: boolean
      subconjuntoId?: number
      conjuntoId?: number
      initial?: { subconjunto: number; acronimo_tt: string; titulo_3: string; criado_por: string }
    }
  | {
      kind: 'documento'
      mode: 'create' | 'edit'
      url: string
      title: string
      itemId: number
      ehModelo2: boolean
      codigoAtual?: string
      initial?: {
        tipo_documento: string
        disciplina: string
        responsavel: string
        data_emissao_inicial: string
        data_emissao_final: string
        esconder_titulo_2: boolean
        esconder_titulo_3: boolean
        titulo_2_custom: string
        titulo_3_custom: string
        criado_por: string
      }
    }

export interface CascataDocMeta {
  disciplina: string
  responsavel: string
}

export interface CascataFilhoRow {
  uid: number
  codigo: string
  nome: string
  item_codigo: string
  item_nome: string
  tipos_doc: string[]
  docs_config: Record<string, CascataDocMeta>
}

export interface CascataDocRow {
  uid: number
  tipo_documento: string
  disciplina: string
  responsavel: string
  status: string
  revisao: string
  data_emissao_inicial: string
  data_emissao_final: string
}

export interface ArvoreModalOpcoes {
  status: string[]
  tipos_documento: { codigo: string; nome: string }[]
  disciplinas: { value: string; label: string }[]
  revisoes: string[]
  responsaveis: string[]
  componentes_sugeridos: string[]
}
