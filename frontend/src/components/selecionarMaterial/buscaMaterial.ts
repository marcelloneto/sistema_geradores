import { normalizarTextoBusca } from '../../utils/busca'
import type { OpcaoMaterialSelecao } from './types'

/**
 * Normaliza acentos (reaproveitando `normalizarTextoBusca`), caixa,
 * vírgula decimal entre dígitos e separadores x/× entre medidas.
 * Espelha exatamente `normalizar_texto_busca_material` no backend Python.
 */
export function normalizarTextoBuscaMaterial(texto: string): string {
  if (!texto) return ''
  return normalizarTextoBusca(String(texto))
    .replace(/(\d),(\d)/g, '$1.$2')
    .replace(/(\d)\s*[x×]\s*(\d)/g, '$1 x $2')
    .replace(/×/g, ' x ')
    .replace(/\s+/g, ' ')
    .trim()
}

function normalizarNumeroToken(tok: string): string {
  if (/^\d+\.\d+$/.test(tok)) {
    const limpo = tok.replace(/0+$/, '').replace(/\.$/, '')
    return limpo || '0'
  }
  return tok
}

export function tokenizarBuscaMaterial(consulta: string): string[] {
  const norm = normalizarTextoBuscaMaterial(consulta)
  if (!norm) return []
  const brutos = norm.split(' ')
  const tokens: string[] = []
  for (let i = 0; i < brutos.length; i += 1) {
    const tok = brutos[i]
    if (!tok) continue
    if (tok === 'x') {
      const antNum = i > 0 && /\d$/.test(brutos[i - 1])
      const proxNum = i + 1 < brutos.length && /^\d/.test(brutos[i + 1])
      if (antNum && proxNum) continue
    }
    tokens.push(normalizarNumeroToken(tok))
  }
  return tokens
}

function fmtMedidaPontoCurto(val: string | null | undefined): string {
  if (val === null || val === undefined || val === '') return ''
  const s = String(val).trim().replace(',', '.')
  if (!/^\d+(?:\.\d+)?$/.test(s)) return s
  return normalizarNumeroToken(s)
}

export function construirTextoPesquisavelOpcao(op: OpcaoMaterialSelecao): string {
  const partes: string[] = [
    op.nome || '',
    op.codigo || '',
    op.referencia || '',
    op.categoria_label || '',
    op.tipo_display || '',
    op.resumo_curto || '',
    op.familia_nome || '',
  ]
  const dims: string[] = []
  if (op.medidas) {
    Object.values(op.medidas).forEach((v) => {
      const c = fmtMedidaPontoCurto(v)
      if (c) {
        dims.push(c)
        partes.push(c)
      }
    })
  }
  if (dims.length >= 2) {
    partes.push(dims.join(' x '))
  }
  return normalizarTextoBuscaMaterial(partes.filter(Boolean).join(' '))
}

export function filtrarEOrdenarOpcoesLocais(
  opcoes: OpcaoMaterialSelecao[],
  consulta: string,
  excluirInativos = true,
): OpcaoMaterialSelecao[] {
  const tokens = tokenizarBuscaMaterial(consulta)
  const consultaUnida = tokens.join(' ')

  const ranqueados: { score: number; nomeNorm: string; item: OpcaoMaterialSelecao }[] = []

  for (const op of opcoes) {
    if (excluirInativos && op.ativo === false) continue
    const nomeNorm = normalizarTextoBuscaMaterial(op.nome || '')
    const codNorm = normalizarTextoBuscaMaterial(op.codigo || '')

    if (tokens.length === 0) {
      ranqueados.push({ score: 0, nomeNorm, item: op })
      continue
    }

    const haystack = construirTextoPesquisavelOpcao(op)
    if (!tokens.every((t) => haystack.includes(t))) continue

    let score = 3
    if (codNorm && (codNorm === consultaUnida || tokens.every((t) => t === codNorm))) {
      score = 0
    } else if (nomeNorm.startsWith(consultaUnida) || (codNorm && codNorm.startsWith(consultaUnida))) {
      score = 1
    } else if (tokens.every((t) => nomeNorm.includes(t) || (codNorm && codNorm.includes(t)))) {
      score = 2
    }
    ranqueados.push({ score, nomeNorm, item: op })
  }

  ranqueados.sort((a, b) => {
    if (a.score !== b.score) return a.score - b.score
    const cmp = a.nomeNorm.localeCompare(b.nomeNorm, 'pt-BR')
    if (cmp !== 0) return cmp
    return a.item.id - b.item.id
  })

  return ranqueados.map((r) => r.item)
}

export function formatarMedidaBr(valor: string | null | undefined, unidade?: string): string {
  if (valor === null || valor === undefined || valor === '') return 'Medida não cadastrada'
  const limpo = String(valor).trim().replace(',', '.')
  const semZeros = limpo.includes('.') ? limpo.replace(/0+$/, '').replace(/\.$/, '') : limpo
  const br = semZeros.replace('.', ',')
  return unidade ? `${br} ${unidade}` : br
}
