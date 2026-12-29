import { ArrowDown, ArrowUp, ArrowUpDown } from 'lucide-react'
import type { DirecaoOrdenacao } from '../utils/useOrdenacaoTabela'

export type VarianteColunaOrdenavel =
  | 'blue'
  | 'emerald'
  | 'teal'
  | 'cyan'
  | 'rose'
  | 'indigo'
  | 'slate'

export type AlinhamentoColuna = 'left' | 'center' | 'right'

const ESTILOS_ATIVO: Record<
  VarianteColunaOrdenavel,
  {
    texto: string
    icone: string
    foco: string
  }
> = {
  blue: {
    texto: 'text-blue-700',
    icone: 'text-blue-600',
    foco: 'focus-visible:ring-blue-500',
  },
  emerald: {
    texto: 'text-emerald-700',
    icone: 'text-emerald-600',
    foco: 'focus-visible:ring-emerald-500',
  },
  teal: {
    texto: 'text-teal-700',
    icone: 'text-teal-600',
    foco: 'focus-visible:ring-teal-500',
  },
  cyan: {
    texto: 'text-cyan-700',
    icone: 'text-cyan-600',
    foco: 'focus-visible:ring-cyan-500',
  },
  rose: {
    texto: 'text-rose-700',
    icone: 'text-rose-600',
    foco: 'focus-visible:ring-rose-500',
  },
  indigo: {
    texto: 'text-indigo-700',
    icone: 'text-indigo-600',
    foco: 'focus-visible:ring-indigo-500',
  },
  slate: {
    texto: 'text-slate-900',
    icone: 'text-slate-800',
    foco: 'focus-visible:ring-slate-500',
  },
}

const CLASSES_ALINHAMENTO_TH: Record<AlinhamentoColuna, string> = {
  left: 'text-left',
  center: 'text-center',
  right: 'text-right',
}

const CLASSES_ALINHAMENTO_BTN: Record<AlinhamentoColuna, string> = {
  left: 'justify-start',
  center: 'justify-center',
  right: 'justify-end',
}

export interface ColunaOrdenavelProps {
  rotulo: string
  direcao?: DirecaoOrdenacao | null
  onOrdenar: () => void
  alinhamento?: AlinhamentoColuna
  variante?: VarianteColunaOrdenavel
  compacta?: boolean
  className?: string
}

export function ColunaOrdenavel({
  rotulo,
  direcao = null,
  onOrdenar,
  alinhamento = 'left',
  variante = 'slate',
  compacta = false,
  className = '',
}: ColunaOrdenavelProps) {
  const ativo = direcao === 'asc' || direcao === 'desc'
  const estilo = ESTILOS_ATIVO[variante]
  const paddingClasse = compacta ? 'px-2.5 py-3' : 'px-4 py-3.5'

  return (
    <th
      scope="col"
      aria-sort={ativo ? (direcao === 'asc' ? 'ascending' : 'descending') : undefined}
      className={`${paddingClasse} ${CLASSES_ALINHAMENTO_TH[alinhamento]} ${className}`.trim()}
    >
      <button
        type="button"
        onClick={onOrdenar}
        className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md px-1 py-0.5 uppercase tracking-wider transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-1 ${CLASSES_ALINHAMENTO_BTN[alinhamento]} ${estilo.foco} ${
          ativo ? `${estilo.texto} font-bold` : 'text-slate-500 hover:text-slate-900'
        }`}
      >
        <span>{rotulo}</span>
        {ativo ? (
          direcao === 'asc' ? (
            <ArrowUp
              aria-hidden="true"
              className={`h-3.5 w-3.5 shrink-0 ${estilo.icone}`}
              strokeWidth={2.5}
            />
          ) : (
            <ArrowDown
              aria-hidden="true"
              className={`h-3.5 w-3.5 shrink-0 ${estilo.icone}`}
              strokeWidth={2.5}
            />
          )
        ) : (
          <ArrowUpDown
            aria-hidden="true"
            className="h-3.5 w-3.5 shrink-0 text-slate-400 opacity-75"
          />
        )}
      </button>
    </th>
  )
}
