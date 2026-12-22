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
      conjuntoId?: number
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
      itemId?: number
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

interface OpcaoHierarquia {
  id: number
  label: string
}

export interface OpcaoConjunto extends OpcaoHierarquia {
  acronimo_vv: string
  titulo_1: string
  next_code?: string
}

export interface OpcaoSubconjunto extends OpcaoHierarquia {
  conjunto_id: number
  acronimo_uu: string
  titulo_2: string
  next_code?: string
}

export interface OpcaoItem extends OpcaoHierarquia {
  conjunto_id: number
  subconjunto_id: number
  acronimo_tt: string
  titulo_3: string
}

export interface OpcoesVinculo {
  conjuntos: OpcaoConjunto[]
  subconjuntos: OpcaoSubconjunto[]
  itens: OpcaoItem[]
}

export interface CaminhoVinculo {
  conjunto: string
  subconjunto: string
  item: string
}

export interface CascataDocMeta {
  disciplina: string
  responsavel: string
}

export interface CascataItem {
  uid: number
  codigo: string
  nome: string
  tipos_doc: string[]
  docs_config: Record<string, CascataDocMeta>
}

export interface CascataSubconjunto {
  uid: number
  codigo: string
  nome: string
  itens: CascataItem[]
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
