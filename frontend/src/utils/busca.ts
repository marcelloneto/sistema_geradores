export type ModoBusca = 'palavras' | 'frase'

export function normalizarTextoBusca(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}

/**
 * Avalia se `alvo` corresponde à `consulta`:
 * - modo 'frase': exige a frase exata contígua (ignorando maiúsculas e acentos).
 * - modo 'palavras':
 *   - Grupos separados por `;` ou `,` funcionam como OU (basta 1 grupo bater).
 *   - Dentro de cada grupo, palavras separadas por espaço funcionam como E (todas precisam aparecer em qualquer ordem).
 *   - Trechos entre aspas `"..."` exigem frase exata daquele trecho.
 */
export function correspondeBusca(
  alvo: string,
  consulta: string,
  modo: ModoBusca = 'palavras'
): boolean {
  const q = normalizarTextoBusca(consulta.trim())
  if (!q) return true

  const texto = normalizarTextoBusca(alvo)
  if (modo === 'frase') {
    return texto.includes(q)
  }

  const grupos: string[] = []
  let atual = ''
  let dentroAspas = false
  for (let i = 0; i < q.length; i += 1) {
    const ch = q[i]
    if (ch === '"') {
      dentroAspas = !dentroAspas
      atual += ch
    } else if (!dentroAspas && (ch === ';' || ch === ',')) {
      if (atual.trim()) grupos.push(atual.trim())
      atual = ''
    } else {
      atual += ch
    }
  }
  if (atual.trim()) grupos.push(atual.trim())
  if (grupos.length === 0) return true

  return grupos.some((grupo) => {
    const tokens: string[] = []
    const regex = /"([^"]+)"|(\S+)/g
    let match: RegExpExecArray | null
    while ((match = regex.exec(grupo)) !== null) {
      const tok = (match[1] ?? match[2] ?? '').trim()
      if (tok) tokens.push(tok)
    }
    if (tokens.length === 0) return true
    return tokens.every((tok) => texto.includes(tok))
  })
}
