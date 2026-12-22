import { AlertCircle } from 'lucide-react'
import { FormulaInfoTooltip } from './FormulaInfoTooltip'
import type {
  InsumoEscovaRotativa,
  InsumoFitaCrepe,
  InsumosCorteCondutores as InsumosCorteCondutoresData,
} from './types'

interface Props {
  insumos?: InsumosCorteCondutoresData | null
}

function fmtInt(valor: number): string {
  return new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 }).format(valor)
}

function formatarRolos(quantidade: number): string {
  return `${fmtInt(quantidade)} ${quantidade === 1 ? 'rolo' : 'rolos'}`
}

function formatarUnidades(quantidade: number): string {
  return `${fmtInt(quantidade)} un.`
}

function formatarPares(pares: number): string {
  return `${fmtInt(pares)} ${pares === 1 ? 'par' : 'pares'}`
}

function CardFitaCrepe({ item }: { item: InsumoFitaCrepe }) {
  const plur = item.base_tipo === 'bobinas' ? 'bobinas' : 'barras'
  const temLadosRoebel =
    item.base_tipo === 'barras' &&
    item.barras_fundo !== undefined &&
    item.barras_fundo !== null &&
    item.barras_topo !== undefined &&
    item.barras_topo !== null

  return (
    <article className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-start justify-between gap-3 rounded-t-2xl border-b border-slate-100 bg-slate-50/80 px-4 py-3">
        <div>
          <span className="inline-flex rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-indigo-800">
            Ferramenta • Etapa 1
          </span>
          <h4 className="mt-1 text-sm font-bold text-slate-900">Fita crepe</h4>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-[10px] font-semibold text-slate-600">
            Lote consolidado
          </span>
          <FormulaInfoTooltip
            memoria={item.memoria_calculo}
            label="Ver fórmula da fita crepe"
          />
        </div>
      </div>

      <div className="space-y-3 p-4">
        {item.calculavel && item.quantidade !== null ? (
          <>
            <div className="rounded-xl border border-amber-200/80 bg-amber-50/70 px-3.5 py-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-amber-800">
                Consumo recomendado do lote
              </div>
              <div className="mt-1 flex items-baseline justify-between gap-2">
                <span className="text-xs font-medium text-slate-600">Quantidade calculada</span>
                <span className="font-mono text-base font-extrabold text-slate-900">
                  {formatarRolos(item.quantidade)}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs text-slate-700">
              <div className="flex items-center justify-between gap-2">
                <span className="text-slate-500">Base efetiva do lote</span>
                <span className="font-mono font-semibold text-slate-900">
                  {item.quantidade_pecas !== null ? `${fmtInt(item.quantidade_pecas)} ${plur}` : '—'}
                </span>
              </div>
              {temLadosRoebel && (
                <div className="flex items-center justify-between gap-2">
                  <span className="text-slate-500">Distribuição (Fundo / Topo)</span>
                  <span className="font-mono font-semibold text-slate-900">
                    {fmtInt(item.barras_fundo!)} / {fmtInt(item.barras_topo!)} barras
                  </span>
                </div>
              )}
              <div className="flex items-center justify-between gap-2">
                <span className="text-slate-500">Capacidade fixa</span>
                <span className="font-mono font-semibold text-slate-900">
                  {fmtInt(item.capacidade)} {plur}/rolo
                </span>
              </div>
            </div>
          </>
        ) : (
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-3 py-2.5 text-xs text-amber-900">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="font-bold">Cálculo indisponível</p>
              <p className="mt-0.5 text-amber-800">
                {item.motivo_indisponivel || 'Quantidade indisponível para o lote atual.'}
              </p>
            </div>
          </div>
        )}
      </div>
    </article>
  )
}

function CardEscovaRotativa({ item }: { item: InsumoEscovaRotativa }) {
  const ladosLista = [item.lados?.fundo, item.lados?.topo].filter(
    (lado): lado is NonNullable<typeof lado> => Boolean(lado && (lado.barras ?? 0) > 0),
  )
  const unPorPar = item.unidades_por_par ?? 2
  const pares =
    item.pares !== undefined && item.pares !== null
      ? item.pares
      : item.quantidade !== null
        ? Math.round(item.quantidade / unPorPar)
        : null

  return (
    <article className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-xs">
      <div className="flex items-start justify-between gap-3 rounded-t-2xl border-b border-slate-100 bg-slate-50/80 px-4 py-3">
        <div>
          <span className="inline-flex rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-indigo-800">
            Ferramenta • Limpeza de pontas (Roebel)
          </span>
          <h4 className="mt-1 text-sm font-bold text-slate-900">Escova rotativa</h4>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-[10px] font-semibold text-slate-600">
            Lote consolidado
          </span>
          <FormulaInfoTooltip
            memoria={item.memoria_calculo}
            label="Ver fórmula da escova rotativa"
          />
        </div>
      </div>

      <div className="space-y-3 p-4">
        {item.calculavel && item.quantidade !== null ? (
          <>
            <div className="rounded-xl border border-amber-200/80 bg-amber-50/70 px-3.5 py-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-amber-800">
                Consumo recomendado do lote
              </div>
              <div className="mt-1 flex items-baseline justify-between gap-2">
                <span className="text-xs font-medium text-slate-600">Quantidade unitária</span>
                <span className="font-mono text-base font-extrabold text-slate-900">
                  {formatarUnidades(item.quantidade)}
                </span>
              </div>
              {pares !== null && (
                <div className="mt-0.5 text-right text-[11px] font-medium text-amber-800">
                  Equivalente a {formatarPares(pares)} ({unPorPar} un./par)
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-100 bg-slate-50/70 px-3.5 py-2.5 text-xs text-slate-700">
              {ladosLista.map((lado) => (
                <div key={lado.rotulo} className="flex items-center justify-between gap-2">
                  <span className="text-slate-500">{lado.rotulo}</span>
                  <span className="font-mono font-semibold text-slate-900">
                    {fmtInt(lado.barras ?? 0)} × {fmtInt(lado.condutores_por_barra ?? 0)} ={' '}
                    {fmtInt(lado.subtotal_condutores ?? 0)} cond.
                  </span>
                </div>
              ))}
              <div className="flex items-center justify-between gap-2 border-t border-slate-200/70 pt-1.5">
                <span className="font-semibold text-slate-600">Total de condutores</span>
                <span className="font-mono font-bold text-slate-900">
                  {item.total_condutores !== null ? `${fmtInt(item.total_condutores)} condutores` : '—'}
                </span>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span className="text-slate-500">Capacidade fixa</span>
                <span className="font-mono font-semibold text-slate-900">
                  {fmtInt(item.capacidade)} condutores/par ({unPorPar} un./par)
                </span>
              </div>
            </div>
          </>
        ) : (
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-3 py-2.5 text-xs text-amber-900">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="font-bold">Cálculo indisponível</p>
              <p className="mt-0.5 text-amber-800">
                {item.motivo_indisponivel || 'Dados insuficientes para calcular a escova rotativa.'}
              </p>
            </div>
          </div>
        )}
      </div>
    </article>
  )
}

export function InsumosCorteCondutores({ insumos }: Props) {
  if (!insumos || (!insumos.fita_crepe && !insumos.escova_rotativa)) {
    return null
  }

  return (
    <>
      {insumos.fita_crepe && <CardFitaCrepe item={insumos.fita_crepe} />}
      {insumos.escova_rotativa && <CardEscovaRotativa item={insumos.escova_rotativa} />}
    </>
  )
}
