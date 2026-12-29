import type { ReactNode } from 'react'
import { ArrowLeft } from 'lucide-react'

export type VarianteCabecalhoListagem =
  | 'blue'
  | 'emerald'
  | 'teal'
  | 'cyan'
  | 'rose'
  | 'indigo'
  | 'slate'

export type LarguraCabecalhoListagem = 'padrao' | 'larga'

const ESTILOS_VARIANTE: Record<
  VarianteCabecalhoListagem,
  {
    fundo: string
    anel: string
    icone: string
  }
> = {
  blue: {
    fundo: 'from-slate-900 via-slate-800 to-blue-950',
    anel: 'border-blue-400/10',
    icone: 'text-sky-400',
  },
  emerald: {
    fundo: 'from-slate-900 via-slate-800 to-emerald-950',
    anel: 'border-emerald-400/10',
    icone: 'text-emerald-400',
  },
  teal: {
    fundo: 'from-slate-900 via-slate-800 to-teal-950',
    anel: 'border-teal-400/10',
    icone: 'text-teal-400',
  },
  cyan: {
    fundo: 'from-slate-900 via-slate-800 to-cyan-950',
    anel: 'border-cyan-400/10',
    icone: 'text-cyan-400',
  },
  rose: {
    fundo: 'from-slate-900 via-slate-800 to-rose-950',
    anel: 'border-rose-400/10',
    icone: 'text-rose-400',
  },
  indigo: {
    fundo: 'from-slate-900 via-slate-800 to-indigo-950',
    anel: 'border-indigo-400/10',
    icone: 'text-indigo-400',
  },
  slate: {
    fundo: 'from-slate-900 via-slate-800 to-slate-700',
    anel: 'border-white/5',
    icone: 'text-sky-400',
  },
}

const CLASSES_LARGURA: Record<LarguraCabecalhoListagem, string> = {
  padrao: 'max-w-7xl',
  larga: 'max-w-[1440px]',
}

export interface CabecalhoListagemProps {
  titulo: string
  descricao?: string
  icone?: ReactNode
  voltarHref: string
  acoes?: ReactNode
  variante: VarianteCabecalhoListagem
  largura?: LarguraCabecalhoListagem
}

export function CabecalhoListagem({
  titulo,
  descricao,
  icone,
  voltarHref,
  acoes,
  variante,
  largura = 'padrao',
}: CabecalhoListagemProps) {
  const estilo = ESTILOS_VARIANTE[variante]
  const larguraClasse = CLASSES_LARGURA[largura]

  return (
    <header
      className={`relative overflow-hidden bg-gradient-to-br ${estilo.fundo} text-white`}
    >
      <div
        aria-hidden="true"
        className={`pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] ${estilo.anel}`}
      />
      <div className={`mx-auto w-full ${larguraClasse} px-4 pb-6 pt-5 sm:px-6 sm:pb-7 sm:pt-6 lg:px-8`}>
        <div className="mb-3">
          <a
            href={voltarHref}
            className="inline-flex max-w-full items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/90 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900"
          >
            <ArrowLeft className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>Voltar ao Portal</span>
          </a>
        </div>

        <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
          <div className="min-w-0 flex-1">
            <h1 className="flex items-start gap-3 text-2xl font-bold tracking-tight text-white sm:text-3xl">
              {icone && (
                <span
                  aria-hidden="true"
                  className={`mt-0.5 inline-flex shrink-0 items-center ${estilo.icone}`}
                >
                  {icone}
                </span>
              )}
              <span className="min-w-0 break-words">{titulo}</span>
            </h1>
            {descricao && (
              <p className="mt-1.5 max-w-3xl text-sm text-slate-300 break-words">
                {descricao}
              </p>
            )}
          </div>

          {acoes ? (
            <div className="flex flex-wrap items-center gap-2.5 md:shrink-0 md:justify-end">
              {acoes}
            </div>
          ) : null}
        </div>
      </div>
    </header>
  )
}
