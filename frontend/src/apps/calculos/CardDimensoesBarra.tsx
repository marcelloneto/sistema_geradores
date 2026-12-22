import type { CalculosResultado } from './types'

const numFmt = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function roundHalfUp(val: number, casas: number): number {
  const fator = 10 ** casas
  const sinal = val < 0 ? -1 : 1
  const rounded = Math.floor(Math.abs(val) * fator + 0.5 + 1e-12) / fator
  return rounded === 0 ? 0 : sinal * rounded
}

export function fmtNumero(
  val: unknown,
  opcoes?: { minCasas?: number; maxCasas?: number; halfUp?: boolean },
): string {
  if (val === null || val === undefined || val === '') return '—'
  const n = Number(val)
  if (!Number.isFinite(n)) return '—'
  const maxCasas = opcoes?.maxCasas ?? 2
  const minCasas = opcoes?.minCasas ?? 0
  const valor = opcoes?.halfUp ? roundHalfUp(n, maxCasas) : n
  return new Intl.NumberFormat('pt-BR', {
    minimumFractionDigits: minCasas,
    maximumFractionDigits: maxCasas,
  }).format(valor)
}

export function fmtMetrosTransposicao(val: unknown): string {
  return fmtNumero(val, { minCasas: 0, maxCasas: 3, halfUp: true })
}

export function fmtRolosTransposicao(val: unknown): string {
  return fmtNumero(val, { minCasas: 0, maxCasas: 1, halfUp: true })
}

export function rotuloRoloExibicao(val: unknown): string {
  if (val === null || val === undefined || val === '') return 'rolos'
  const n = Number(val)
  if (!Number.isFinite(n)) return 'rolos'
  return roundHalfUp(n, 1) <= 1 ? 'rolo' : 'rolos'
}

export function fmt2(val: unknown): string {
  if (val === null || val === undefined || val === '') return '—'
  const n = Number(val)
  if (Number.isNaN(n)) return '—'
  return numFmt.format(n)
}

export function MetricBox({
  label,
  value,
  sub,
  highlight = false,
}: {
  label: string
  value: string
  sub?: string
  highlight?: boolean
}) {
  return (
    <div
      className={`flex h-full flex-col justify-between rounded-xl border p-3.5 ${
        highlight
          ? 'border-blue-200 bg-blue-50/70'
          : 'border-slate-200 bg-white'
      }`}
    >
      <span className="text-[11px] font-semibold text-slate-500">{label}</span>
      <div
        className={`mt-1 font-mono text-sm font-bold ${
          highlight ? 'text-blue-700' : 'text-slate-900'
        }`}
      >
        {value}
      </div>
      {sub && <span className="mt-1 text-[11px] text-slate-500">{sub}</span>}
    </div>
  )
}

interface CardDimensoesProps {
  res: CalculosResultado | null | undefined
  titulo: string
  escopo: 'geral' | 'condutor' | 'isolacao'
}

export function CardDimensoesBarra({ res, titulo, escopo }: CardDimensoesProps) {
  if (!res || !res.geometria_valida) return null

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-5 py-3">
        <h3 className="text-sm font-bold text-slate-900">{titulo}</h3>
        <span className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
          Seção Reta / Cabeceira
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 p-4 sm:grid-cols-2 lg:grid-cols-3">
        {(escopo === 'geral' || escopo === 'condutor') && (
          <>
            {res.n_espiras_bobina && (
              <MetricBox
                label="Espiras por Bobina × Condutores/Espira"
                value={`${res.n_espiras_bobina} esp. × ${res.n_condutores_espira} cond.`}
                sub={`Espira média: ${fmt2(res.comprimento_espira_media_mm)} mm`}
              />
            )}
            <MetricBox
              label="Área do Condutor"
              value={`${fmt2(res.area_condutor_mm2)} mm²`}
              sub="Seção individual cobre nu"
            />
            <MetricBox
              label="Área da Espira (Cobre)"
              value={`${fmt2(res.area_total_cobre_barra_mm2)} mm²`}
              sub={`${res.n_condutores ?? 0} cond. × ${fmt2(res.area_condutor_mm2)} mm²`}
            />
            <MetricBox
              label="Largura × Altura Barra Consolidada (s/ Isolação)"
              value={`${fmt2(res.largura_feixe_mm)} × ${fmt2(res.altura_feixe_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.largura_feixe_mm)} × ${fmt2(res.altura_feixe_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Perímetro Barra Consolidada (s/ Isolação)"
              value={`${fmt2(res.perimetro_int_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.perimetro_int_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Comprimento Total do Condutor (L+A+B+C+D)"
              value={`${fmt2(res.comprimento_total_cobre_mm)} mm`}
              sub={`Parte Reta (L): ${fmt2(res.comprimento_parte_reta_mm)} mm`}
            />
          </>
        )}

        {(escopo === 'geral' || escopo === 'isolacao') && (
          <>
            <MetricBox
              label="Largura × Altura Médias (Fita Isolante)"
              value={`${fmt2(res.largura_media_mm)} × ${fmt2(res.altura_media_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.largura_media_mm)} × ${fmt2(res.altura_media_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Perímetro Médio (Fita Isolante)"
              value={`${fmt2(res.perimetro_med_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.perimetro_med_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Largura × Altura Barra Isolada"
              value={`${fmt2(res.largura_barra_isolada_mm)} × ${fmt2(res.altura_barra_isolada_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.largura_barra_isolada_mm)} × ${fmt2(res.altura_barra_isolada_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Perímetro Externo (Barra Isolada)"
              value={`${fmt2(res.perimetro_ext_reta_mm)} mm`}
              sub={`Cabeceira: ${fmt2(res.perimetro_ext_cabeceira_mm)} mm`}
            />
            <MetricBox
              label="Comprimento Isolado (L + A + B)"
              value={`${fmt2(res.comprimento_isolado_mm)} mm`}
              sub={`Cabeceiras (A + B): ${fmt2(res.comprimento_cabeceiras_mm)} mm`}
            />
          </>
        )}
      </div>
    </div>
  )
}
