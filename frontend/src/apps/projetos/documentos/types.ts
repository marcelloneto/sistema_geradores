export interface Documento {
  id: number
  codigo: string
  titulo: string
  tipo: string
  disciplina: string
  revisao: string
  status: string
  url: string
}

export interface DocumentoLista extends Documento {
  numero_os: string
  projeto: string
  url_projeto: string
}

interface BaseNo {
  id: number
  codigo: string
  titulo: string
}

export type NoDocumental = BaseNo & (
  | { nivel: 'conjunto' | 'componente' | 'subconjunto'; filhos: NoDocumental[] }
  | { nivel: 'item'; documentos: Documento[] }
)

export interface RamoDocumental {
  id: number
  titulo: string
  url: string
  rotulo_url: string
  nos: NoDocumental[]
}

export interface ProjetoDocumental {
  chave: string
  numero_os: string
  titulo: string
  total: number
  url_ramo: string
  url_projeto: string
  ramos: RamoDocumental[] | null
}

export interface FiltroDocumental {
  nome: string
  rotulo: string
  valor: string
  placeholder: string
  max_length: number | null
  opcoes: { valor: string; rotulo: string }[]
  erros: string[]
}

export interface DocumentosInitialData {
  modo: 'hierarquia' | 'lista'
  url_hierarquia: string
  url_lista: string
  url_consulta: string
  url_limpar: string
  url_cadastro: string
  filtros: FiltroDocumental[]
  paginacao: {
    atual: number
    total_paginas: number
    total_resultados: number
    anterior: string
    proxima: string
  }
  grupos: ProjetoDocumental[]
  documentos: DocumentoLista[]
}
