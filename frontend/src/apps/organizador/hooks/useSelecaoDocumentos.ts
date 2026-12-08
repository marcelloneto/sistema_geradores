import { useState } from 'react'
import { toggleSetValue } from '../utils/documentos'

export function useSelecaoDocumentos(idsVisiveis: number[]) {
  const [docsSelecionados, setDocsSelecionados] = useState<Set<number>>(() => new Set())

  function toggleDocumento(docId: number) {
    setDocsSelecionados((prev) => toggleSetValue(prev, docId))
  }

  function toggleSelecionarTodosVisiveis() {
    const todosMarcados =
      idsVisiveis.length > 0 && idsVisiveis.every((id) => docsSelecionados.has(id))
    if (todosMarcados) {
      setDocsSelecionados((prev) => {
        const next = new Set(prev)
        idsVisiveis.forEach((id) => next.delete(id))
        return next
      })
    } else {
      setDocsSelecionados((prev) => {
        const next = new Set(prev)
        idsVisiveis.forEach((id) => next.add(id))
        return next
      })
    }
  }

  function limparSelecao() {
    setDocsSelecionados(new Set())
  }

  const todosVisiveisSelecionados =
    idsVisiveis.length > 0 && idsVisiveis.every((id) => docsSelecionados.has(id))

  return {
    docsSelecionados,
    toggleDocumento,
    toggleSelecionarTodosVisiveis,
    limparSelecao,
    todosVisiveisSelecionados,
  }
}
