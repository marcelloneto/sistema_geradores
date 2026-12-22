import type { ConjuntoNode, DocumentoItemNode } from '../types'

export type AlertaFiltro = '' | 'green' | 'yellow' | 'red'
export type ArquivoFiltro = '' | 'sem_arquivo' | 'com_arquivo'

export function documentoTemAlgumArquivo(d: DocumentoItemNode): boolean {
  const temAdendo = Boolean((d.adicionais && d.adicionais.length > 0) || d.tem_adicional)
  const temCadOuEdit = d.eh_desenho_tecnico
    ? Boolean(d.tem_modelo_3d || d.tem_detalhamento_2d)
    : Boolean(d.tem_editavel)
  return Boolean(d.tem_pdf || temCadOuEdit || temAdendo)
}

export function contarArquivosDocumento(d: DocumentoItemNode): number {
  const qtdAdendos = d.adicionais?.length || (d.tem_adicional ? 1 : 0)
  return (
    (d.tem_pdf ? 1 : 0) +
    (d.eh_desenho_tecnico
      ? (d.tem_modelo_3d ? 1 : 0) + (d.tem_detalhamento_2d ? 1 : 0)
      : d.tem_editavel
        ? 1
        : 0) +
    qtdAdendos
  )
}

export function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^|;\\s*)' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

export function setCookie(name: string, value: string, maxAgeSeconds = 60 * 60 * 24 * 365): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; path=/; max-age=${maxAgeSeconds}; SameSite=Lax`
}

export function toggleSetValue<T>(prev: Set<T>, val: T): Set<T> {
  const next = new Set(prev)
  if (next.has(val)) next.delete(val)
  else next.add(val)
  return next
}

export function getPrazoStyles(alerta: DocumentoItemNode['alerta_prazo']) {
  if (alerta === 'green') {
    return {
      border: 'border-l-emerald-500',
      badge: 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200',
    }
  }
  if (alerta === 'yellow') {
    return {
      border: 'border-l-amber-500',
      badge: 'bg-amber-50 text-amber-800 ring-1 ring-amber-200',
    }
  }
  if (alerta === 'red') {
    return {
      border: 'border-l-rose-500',
      badge: 'bg-rose-50 text-rose-700 ring-1 ring-rose-200',
    }
  }
  return {
    border: 'border-l-slate-300',
    badge: 'bg-slate-100 text-slate-600',
  }
}

export interface KpisArvore {
  totalDocs: number
  comPdf: number
  comEditavel: number
  criticos: number
}

export function calcularKpisArvore(conjuntos: ConjuntoNode[]): KpisArvore {
  let totalDocs = 0
  let comPdf = 0
  let comEditavel = 0
  let criticos = 0
  conjuntos.forEach((c) => {
    c.subconjuntos.forEach((s) => {
      s.itens.forEach((i) => {
        i.documentos.forEach((d) => {
          totalDocs += 1
          if (d.tem_pdf) comPdf += 1
          if (d.eh_desenho_tecnico ? d.tem_modelo_3d || d.tem_detalhamento_2d : d.tem_editavel) {
            comEditavel += 1
          }
          if (d.alerta_prazo === 'red') criticos += 1
        })
      })
    })
  })
  return { totalDocs, comPdf, comEditavel, criticos }
}
