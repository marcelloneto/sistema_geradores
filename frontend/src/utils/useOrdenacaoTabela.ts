import { useCallback, useState } from 'react'

export type DirecaoOrdenacao = 'asc' | 'desc'

interface EstadoOrdenacao<TCampo extends string> {
  campo: TCampo
  direcao: DirecaoOrdenacao
}

export interface OpcoesOrdenacaoTabela<TCampo extends string> {
  campoInicial: TCampo
  direcaoInicial?: DirecaoOrdenacao
  direcaoPadraoPorCampo?: Partial<Record<TCampo, DirecaoOrdenacao>>
}

export function useOrdenacaoTabela<TCampo extends string>({
  campoInicial,
  direcaoInicial = 'asc',
  direcaoPadraoPorCampo,
}: OpcoesOrdenacaoTabela<TCampo>) {
  const [estado, setEstado] = useState<EstadoOrdenacao<TCampo>>({
    campo: campoInicial,
    direcao: direcaoInicial,
  })

  const handleSort = useCallback(
    (campo: TCampo) => {
      setEstado((prev) => {
        if (prev.campo === campo) {
          return {
            campo,
            direcao: prev.direcao === 'asc' ? 'desc' : 'asc',
          }
        }
        return {
          campo,
          direcao: direcaoPadraoPorCampo?.[campo] ?? 'asc',
        }
      })
    },
    [direcaoPadraoPorCampo],
  )

  return {
    sortField: estado.campo,
    sortDir: estado.direcao,
    handleSort,
  }
}
