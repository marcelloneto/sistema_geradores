import type { ConjuntoNode, DocPrevisto, FormOsInitialData } from './types'

let uidCounter = 1

export function nextUid(prefix: string): string {
  uidCounter += 1
  return `${prefix}_${uidCounter}`
}

export function proximoCodigo(codigos: string[], digitos: number): string {
  let maior = 0
  for (const raw of codigos) {
    const v = raw.trim()
    if (/^\d+$/.test(v)) {
      const n = parseInt(v, 10)
      if (n > maior) maior = n
    }
  }
  return String(maior + 1).padStart(digitos, '0')
}

export function extrairNumeroDoc(numero?: string): string {
  if (!numero) return 'YYYY'
  const dig = String(numero).replace(/\D/g, '')
  if (dig.length >= 4) return dig.slice(0, 4)
  return String(numero).split('.')[0].slice(0, 4) || 'YYYY'
}

export function hidratarHierarquia(
  raw: FormOsInitialData['valores_iniciais']['hierarquia'],
): ConjuntoNode[] {
  return (raw || []).map((c) => ({
    uid: nextUid('conj'),
    acronimo_vv: c.acronimo_vv || '',
    titulo_1: c.titulo_1 || '',
    subconjuntos: (c.subconjuntos || []).map((s) => ({
      uid: nextUid('sub'),
      acronimo_uu: s.acronimo_uu || '',
      titulo_2: s.titulo_2 || '',
      itens: (s.itens || []).map((it) => ({
        uid: nextUid('it'),
        acronimo_tt: it.acronimo_tt || '',
        titulo_3: it.titulo_3 || '',
        tipos_doc: Array.isArray(it.tipos_doc) ? [...it.tipos_doc] : [],
      })),
    })),
    itens: (c.itens || []).map((it) => ({
      uid: nextUid('it'),
      acronimo_tt: it.acronimo_tt || '',
      titulo_3: it.titulo_3 || '',
      tipos_doc: Array.isArray(it.tipos_doc) ? [...it.tipos_doc] : [],
    })),
  }))
}

export function toggleTipoEmLista(lista: string[], cod: string): string[] {
  return lista.includes(cod) ? lista.filter((x) => x !== cod) : [...lista, cod]
}

export function pertenceAoEscopo(doc: DocPrevisto, escopo: string): boolean {
  if (!escopo) return true
  if (escopo.startsWith('conj:')) return doc.conjuntoKey === escopo.slice(5)
  if (escopo.startsWith('sub:')) return doc.subconjuntoKey === escopo.slice(4)
  return true
}

export function calcularDocumentosPrevistos(
  hierarquia: ConjuntoNode[],
  docsPadraoSemArvore: string[],
  ehModelo2: boolean,
  osNumero: string | undefined,
  tipoNomePorCodigo: Record<string, string>,
): DocPrevisto[] {
  const yyyy = extrairNumeroDoc(osNumero)
  const out: DocPrevisto[] = []

  if (hierarquia.length > 0) {
    for (const c of hierarquia) {
      const vv = c.acronimo_vv.trim() || (ehModelo2 ? '001' : '01')
      const conjLbl = ehModelo2
        ? `Comp. ${vv}${c.titulo_1 ? ` — ${c.titulo_1}` : ''}`
        : `Conj. ${vv}${c.titulo_1 ? ` — ${c.titulo_1}` : ''}`
      if (ehModelo2) {
        for (const it of c.itens) {
          const tt = it.acronimo_tt.trim() || '001'
          const itemKey = `${vv}|000|${tt}`
          const ctx = [c.titulo_1 || `Comp. ${vv}`, it.titulo_3 || `Item ${tt}`].join(' › ')
          for (const tipo of it.tipos_doc) {
            out.push({
              docKey: `${itemKey}::${tipo}`,
              codigoPrevisto: `${tipo}.${yyyy}.${vv}.${tt}`,
              tipoCodigo: tipo,
              tipoNome: tipoNomePorCodigo[tipo] || tipo,
              contexto: ctx,
              conjuntoKey: vv,
              conjuntoLabel: conjLbl,
            })
          }
        }
      } else {
        for (const s of c.subconjuntos) {
          const uu = s.acronimo_uu.trim() || '01'
          const subKey = `${vv}|${uu}`
          const subLbl = `Conj. ${vv} › Sub. ${uu}${s.titulo_2 ? ` — ${s.titulo_2}` : ''}`
          for (const it of s.itens) {
            const tt = it.acronimo_tt.trim() || '01'
            const itemKey = `${vv}|${uu}|${tt}`
            const ctx = [
              c.titulo_1 || `Conj. ${vv}`,
              s.titulo_2 || `Sub. ${uu}`,
              it.titulo_3 || `Item ${tt}`,
            ].join(' › ')
            for (const tipo of it.tipos_doc) {
              out.push({
                docKey: `${itemKey}::${tipo}`,
                codigoPrevisto: `${tipo}.${yyyy}.${vv}.${uu}.${tt}`,
                tipoCodigo: tipo,
                tipoNome: tipoNomePorCodigo[tipo] || tipo,
                contexto: ctx,
                conjuntoKey: vv,
                conjuntoLabel: conjLbl,
                subconjuntoKey: subKey,
                subconjuntoLabel: subLbl,
              })
            }
          }
        }
      }
    }
  } else if (docsPadraoSemArvore.length > 0) {
    const itemKey = ehModelo2 ? '001|000|001' : '01|01|01'
    const base = ehModelo2 ? `${yyyy}.001.001` : `${yyyy}.01.01.01`
    const ctx = ehModelo2
      ? 'Estrutura inicial padrão (Componente 001 › Item 001)'
      : 'Estrutura inicial padrão (Conjunto 01 › Subconjunto 01 › Item 01)'
    for (const tipo of docsPadraoSemArvore) {
      out.push({
        docKey: `${itemKey}::${tipo}`,
        codigoPrevisto: `${tipo}.${base}`,
        tipoCodigo: tipo,
        tipoNome: tipoNomePorCodigo[tipo] || tipo,
        contexto: ctx,
        conjuntoKey: ehModelo2 ? '001' : '01',
        conjuntoLabel: ehModelo2 ? 'Comp. 001 (Padrão)' : 'Conj. 01 (Padrão)',
        subconjuntoKey: ehModelo2 ? undefined : '01|01',
        subconjuntoLabel: ehModelo2 ? undefined : 'Conj. 01 › Sub. 01 (Padrão)',
      })
    }
  }

  return out
}

export function serializarHierarquiaPayload(
  hierarquia: ConjuntoNode[],
  ehModelo2: boolean,
): string {
  if (!hierarquia.length) return ''
  const data = hierarquia.map((c) =>
    ehModelo2
      ? {
          acronimo_vv: c.acronimo_vv.trim(),
          titulo_1: c.titulo_1.trim(),
          itens: c.itens.map((it) => ({
            acronimo_tt: it.acronimo_tt.trim(),
            titulo_3: it.titulo_3.trim(),
            tipos_doc: it.tipos_doc,
          })),
        }
      : {
          acronimo_vv: c.acronimo_vv.trim(),
          titulo_1: c.titulo_1.trim(),
          subconjuntos: c.subconjuntos.map((s) => ({
            acronimo_uu: s.acronimo_uu.trim(),
            titulo_2: s.titulo_2.trim(),
            itens: s.itens.map((it) => ({
              acronimo_tt: it.acronimo_tt.trim(),
              titulo_3: it.titulo_3.trim(),
              tipos_doc: it.tipos_doc,
            })),
          })),
        },
  )
  return JSON.stringify(data)
}

export function validarHierarquiaLocal(
  hierarquia: ConjuntoNode[],
  ehModelo2: boolean,
): string | null {
  const rotuloConj = ehModelo2 ? 'Componente' : 'Conjunto'
  const vvVistos = new Set<string>()
  const t1Vistos = new Set<string>()

  for (let idxC = 0; idxC < hierarquia.length; idxC += 1) {
    const c = hierarquia[idxC]
    const vv = c.acronimo_vv.trim()
    const t1 = c.titulo_1.trim()
    const filhos = ehModelo2 ? c.itens : c.subconjuntos
    if (!vv && !t1 && filhos.length === 0) continue

    if (!vv) return `${rotuloConj} #${idxC + 1}: informe o número.`
    if (vv.length > 10) return `${rotuloConj} '${vv}': o número pode ter no máximo 10 caracteres.`
    const kVv = vv.toLowerCase()
    if (vvVistos.has(kVv)) return `${rotuloConj} '${vv}': número duplicado na hierarquia.`
    vvVistos.add(kVv)

    if (t1) {
      if (t1.length > 150) return `${rotuloConj} '${vv}': o nome pode ter no máximo 150 caracteres.`
      const kT1 = t1.toLowerCase()
      if (t1Vistos.has(kT1)) return `${rotuloConj} '${t1}': nome duplicado na hierarquia.`
      t1Vistos.add(kT1)
    }

    if (ehModelo2) {
      const ttVistos = new Set<string>()
      const t3Vistos = new Set<string>()
      for (let idxI = 0; idxI < c.itens.length; idxI += 1) {
        const it = c.itens[idxI]
        const tt = it.acronimo_tt.trim()
        const t3 = it.titulo_3.trim()
        if (!tt && !t3 && it.tipos_doc.length === 0) continue
        if (!tt) return `${rotuloConj} '${vv}' — Item #${idxI + 1}: informe o número (TTT).`
        if (tt.length > 10) return `${rotuloConj} '${vv}' — Item '${tt}': o número pode ter no máximo 10 caracteres.`
        const kTt = tt.toLowerCase()
        if (ttVistos.has(kTt)) return `${rotuloConj} '${vv}': Item '${tt}' duplicado.`
        ttVistos.add(kTt)
        if (t3) {
          if (t3.length > 150) return `${rotuloConj} '${vv}' — Item '${tt}': o nome pode ter no máximo 150 caracteres.`
          const kT3 = t3.toLowerCase()
          if (t3Vistos.has(kT3)) return `${rotuloConj} '${vv}': nome de Item '${t3}' duplicado.`
          t3Vistos.add(kT3)
        }
      }
    } else {
      const uuVistos = new Set<string>()
      const t2Vistos = new Set<string>()
      for (let idxS = 0; idxS < c.subconjuntos.length; idxS += 1) {
        const s = c.subconjuntos[idxS]
        const uu = s.acronimo_uu.trim()
        const t2 = s.titulo_2.trim()
        if (!uu && !t2 && s.itens.length === 0) continue
        if (!uu) return `Conjunto '${vv}' — Subconjunto #${idxS + 1}: informe o número (UU).`
        if (uu.length > 10) return `Conjunto '${vv}' — Subconjunto '${uu}': o número pode ter no máximo 10 caracteres.`
        if (uu === '000') return `Conjunto '${vv}': código '000' é reservado para o Modelo 2.`
        const kUu = uu.toLowerCase()
        if (uuVistos.has(kUu)) return `Conjunto '${vv}': Subconjunto '${uu}' duplicado.`
        uuVistos.add(kUu)
        if (t2) {
          if (t2.length > 150) return `Conjunto '${vv}' — Subconjunto '${uu}': o nome pode ter no máximo 150 caracteres.`
          const kT2 = t2.toLowerCase()
          if (t2Vistos.has(kT2)) return `Conjunto '${vv}': nome de Subconjunto '${t2}' duplicado.`
          t2Vistos.add(kT2)
        }

        const ttVistos = new Set<string>()
        const t3Vistos = new Set<string>()
        for (let idxI = 0; idxI < s.itens.length; idxI += 1) {
          const it = s.itens[idxI]
          const tt = it.acronimo_tt.trim()
          const t3 = it.titulo_3.trim()
          if (!tt && !t3 && it.tipos_doc.length === 0) continue
          if (!tt) return `Conjunto '${vv}' / Subconjunto '${uu}' — Item #${idxI + 1}: informe o número (TT).`
          if (tt.length > 10) return `Conjunto '${vv}' / Subconjunto '${uu}' — Item '${tt}': o número pode ter no máximo 10 caracteres.`
          const kTt = tt.toLowerCase()
          if (ttVistos.has(kTt)) return `Conjunto '${vv}' / Subconjunto '${uu}': Item '${tt}' duplicado.`
          ttVistos.add(kTt)
          if (t3) {
            if (t3.length > 150) return `Conjunto '${vv}' / Subconjunto '${uu}' — Item '${tt}': o nome pode ter no máximo 150 caracteres.`
            const kT3 = t3.toLowerCase()
            if (t3Vistos.has(kT3)) return `Conjunto '${vv}' / Subconjunto '${uu}': nome de Item '${t3}' duplicado.`
            t3Vistos.add(kT3)
          }
        }
      }
    }
  }

  return null
}
