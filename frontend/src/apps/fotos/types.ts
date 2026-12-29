export type EtapaFoto = '' | 'antes' | 'durante' | 'depois' | 'pendencia'

export interface Fotografo {
  key: string
  usuario_id: number | null
  funcionario_id: number | null
  nome: string
  label: string
  funcao: string
}

export interface FotoOS {
  id: number
  nome_arquivo: string
  nome_original: string
  tipo_midia: 'imagem' | 'video'
  thumb_url: string
  original_url: string
  data_referencia: string
  sequencial_dia: number
  origem_data: 'exif' | 'upload' | 'manual'
  data_captura_exif: string | null
  largura_px: number | null
  altura_px: number | null
  tamanho_bytes: number | null
  fotografo_nome: string
  enviado_por_nome: string
  legenda: string
  etapa: EtapaFoto
  destaque_relatorio: boolean
  criado_em: string
  atualizado_em: string
}

export interface ServicoFoto {
  id: number
  nome: string
  nome_pasta: string
  descricao: string
  total_fotos: number
  primeira_alteracao_em?: string
  ultima_alteracao_em?: string
  fotos_preview?: FotoOS[]
  url_zip?: string
}

export interface OrdemServicoFotos {
  id: number
  numero: string
  nome: string
  cliente: string
  unidade: string
  usinas: string[]
  tipos_servico: string[]
  componentes: string[]
  total_servicos: number
  total_fotos: number
  ultima_foto_em: string | null
  capas: FotoOS[]
  url_galeria: string
}

export interface Pagina<T> {
  results: T[]
  count: number
  page: number
  page_size: number
  pages: number
  has_next: boolean
  has_previous: boolean
}

export interface EtapaOpcao {
  value: EtapaFoto
  label: string
}

export interface PermissoesFotos {
  criar_servico: boolean
  editar_servico: boolean
  excluir_servico: boolean
  enviar_midia: boolean
  editar_midia: boolean
  excluir_midia: boolean
}

export interface GaleriaOSData {
  os: OrdemServicoFotos
  servicos: ServicoFoto[]
  fotografos: Fotografo[]
  sugestoes_servicos: string[]
  etapas: EtapaOpcao[]
  url_zip: string
  url_relatorio_pdf?: string
  permissoes?: PermissoesFotos
  hoje: string
  limite_video_bytes: number
}

export interface FotosListaInitialData {
  api_os: string
  portal_home: string
  hoje: string
  csrf_token: string
}

export interface FotosOSInitialData {
  lista_os_url?: string
  os_id: number
  api_galeria: string
  csrf_token: string
}

export type OperacaoEdicaoImagem = 'recortar' | 'girar'
export type DestinoEdicaoImagem = 'arquivo' | 'nova'
export type AnguloRotacaoImagem = 90 | 180 | 270

export interface RetanguloRecorteImagem {
  x: number
  y: number
  largura: number
  altura: number
}

export interface PreviaEdicaoImagem {
  blobUrl: string
  largura: number
  altura: number
  versao: string
}

export type PayloadEdicaoImagem =
  | {
      operacao: 'recortar'
      destino: 'nova'
      versao: string
      retangulo: RetanguloRecorteImagem
    }
  | {
      operacao: 'girar'
      destino: DestinoEdicaoImagem
      versao: string
      graus: AnguloRotacaoImagem
    }

export interface RespostaEdicaoImagem {
  destino: DestinoEdicaoImagem
  foto: FotoOS
}