import type { RefObject } from 'react'
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Loader2, RefreshCw, Wrench } from 'lucide-react'
import type { PendenciaItem } from './types'

export function calcularChavesPendencias(pendencias: PendenciaItem[]): string[] {
  const contadores = new Map<string, number>()
  return pendencias.map((p) => {
    const base = `${p.lado}||${p.item}||${p.edicao_material?.material_id ?? ''}`
    const n = contadores.get(base) ?? 0
    contadores.set(base, n + 1)
    return `${base}||${n}`
  })
}

interface Props {
  pendencias: PendenciaItem[]
  abertas: boolean
  onToggle: () => void
  onEditarMaterial: (pendencia: PendenciaItem, chaveLinha: string) => void
  recalculoPendente: boolean
  recalculando: boolean
  erroRecalculo: string | null
  onTentarRecalcular: () => void
  toggleButtonRef: RefObject<HTMLButtonElement | null>
  registrarBotaoLinhaRef: (chave: string, el: HTMLButtonElement | null) => void
}

export function PendenciasCalculo({
  pendencias,
  abertas,
  onToggle,
  onEditarMaterial,
  recalculoPendente,
  recalculando,
  erroRecalculo,
  onTentarRecalcular,
  toggleButtonRef,
  registrarBotaoLinhaRef,
}: Props) {
  if (pendencias.length === 0 && !recalculoPendente) {
    return null
  }

  const chaves = calcularChavesPendencias(pendencias)

  return (
    <div className="space-y-2.5">
      {recalculoPendente && (
        <div
          role="status"
          aria-live="polite"
          className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950 shadow-xs"
        >
          <div className="flex items-start gap-2.5">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
            <div>
              <p className="font-bold text-amber-950">Material salvo. Tentar recalcular</p>
              <p className="mt-0.5 text-amber-900">
                O cadastro do material foi atualizado, mas não foi possível recalcular esta OS.
                Os resultados exibidos em tela ainda são anteriores à alteração.
                {erroRecalculo ? ` (${erroRecalculo})` : ''}
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={recalculando}
            onClick={onTentarRecalcular}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-amber-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {recalculando ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <RefreshCw className="h-3.5 w-3.5" />
            )}
            Tentar recalcular
          </button>
        </div>
      )}

      {pendencias.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-rose-200 bg-rose-50 shadow-xs">
          <button
            ref={toggleButtonRef}
            type="button"
            aria-expanded={abertas}
            aria-controls="calculos-pendencias-lista"
            onClick={onToggle}
            className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-xs font-bold text-rose-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-rose-500"
          >
            <span className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
              <span>
                {pendencias.length} pendência(s) identificada(s) nos dados ou cadastro de materiais
              </span>
            </span>
            <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-rose-600 px-2.5 py-0.5 text-[11px] font-bold text-white">
              {abertas ? 'Ocultar' : 'Ver detalhes'}
              {abertas ? (
                <ChevronUp className="h-3.5 w-3.5" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" />
              )}
            </span>
          </button>

          {abertas && (
            <div
              id="calculos-pendencias-lista"
              className="border-t border-rose-200 bg-white px-4 py-3 text-xs text-slate-700 sm:px-5"
            >
              <ul className="divide-y divide-slate-100">
                {pendencias.map((p, idx) => {
                  const chave = chaves[idx]
                  const acao = p.edicao_material
                  const podeCompletar = Boolean(acao && acao.url && acao.campos?.length > 0)
                  return (
                    <li
                      key={chave}
                      className="flex flex-col gap-2 py-2 first:pt-0 last:pb-0 sm:flex-row sm:items-start sm:justify-between sm:gap-4"
                    >
                      <div className="min-w-0 flex-1 leading-relaxed">
                        <span className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-rose-500 align-middle" />
                        <strong className="text-slate-900">
                          [{p.lado} — {p.item}]:
                        </strong>{' '}
                        <span>{p.motivo}</span>
                      </div>

                      {podeCompletar && (
                        <button
                          ref={(el) => registrarBotaoLinhaRef(chave, el)}
                          type="button"
                          disabled={recalculando}
                          onClick={() => onEditarMaterial(p, chave)}
                          className="inline-flex shrink-0 items-center justify-center gap-1.5 self-start rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-semibold text-amber-900 transition hover:bg-amber-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          <Wrench className="h-3.5 w-3.5" />
                          Completar cadastro
                        </button>
                      )}
                    </li>
                  )
                })}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
