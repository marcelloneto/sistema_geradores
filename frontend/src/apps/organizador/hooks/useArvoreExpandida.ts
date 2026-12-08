import { useEffect, useState } from 'react'
import type { ConjuntoNode } from '../types'
import { toggleSetValue } from '../utils/documentos'

export function useArvoreExpandida(
  osId: number,
  conjuntosIniciais: ConjuntoNode[],
  conjuntosAtuais: ConjuntoNode[],
  temFiltroDoc: boolean,
) {
  const storageKeyArvore = `organizador_arvore_os_${osId}`

  const [nosAbertos, setNosAbertos] = useState<Set<string>>(() => {
    try {
      const salvo = window.sessionStorage.getItem(storageKeyArvore)
      if (salvo) {
        const parsed = JSON.parse(salvo)
        if (Array.isArray(parsed)) return new Set(parsed.map(String))
      }
    } catch {
      // ignora erro de storage
    }
    const iniciais = new Set<string>()
    conjuntosIniciais.forEach((c) => iniciais.add(`c-${c.id}`))
    return iniciais
  })

  useEffect(() => {
    try {
      window.sessionStorage.setItem(storageKeyArvore, JSON.stringify(Array.from(nosAbertos)))
    } catch {
      // ignora erro de storage
    }
  }, [nosAbertos, storageKeyArvore])

  function toggleNo(chave: string) {
    setNosAbertos((prev) => toggleSetValue(prev, chave))
  }

  function abrirNo(chave: string) {
    setNosAbertos((prev) => {
      const next = new Set(prev)
      next.add(chave)
      return next
    })
  }

  function expandirTodos(abrir: boolean) {
    if (!abrir) {
      setNosAbertos(new Set())
      return
    }
    const todos = new Set<string>()
    conjuntosAtuais.forEach((c) => {
      todos.add(`c-${c.id}`)
      c.subconjuntos.forEach((s) => {
        todos.add(`s-${s.id}`)
        s.itens.forEach((i) => todos.add(`i-${i.id}`))
      })
    })
    setNosAbertos(todos)
  }

  const noEstaAberto = (chave: string) => temFiltroDoc || nosAbertos.has(chave)

  return {
    nosAbertos,
    toggleNo,
    abrirNo,
    expandirTodos,
    noEstaAberto,
  }
}
