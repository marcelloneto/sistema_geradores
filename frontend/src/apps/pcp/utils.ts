import type { PrioridadePCP, SituacaoExecucaoPCP, StatusVivoRecurso } from './types'

export function formatarMinutos(minutos: number | null | undefined): string {
  const total = Math.max(0, Math.round(minutos || 0))
  if (total === 0) return '0 min'
  const horas = Math.floor(total / 60)
  const mins = total % 60
  if (horas === 0) return `${mins} min`
  if (mins === 0) return `${horas}h`
  return `${horas}h ${String(mins).padStart(2, '0')}m`
}

export function formatarHorasDecimais(minutos: number | null | undefined): string {
  const horas = Math.max(0, (minutos || 0) / 60)
  return `${horas.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}h`
}

export function formatarDiasUteis(dias: number | null | undefined): string {
  const n = Math.max(0, Math.round(dias || 0))
  if (n === 0) return '0 dias'
  if (n === 1) return '1 dia útil'
  return `${n} dias úteis`
}

export function adicionarDiasUteisIso(dataIso: string, diasUteis: number): string {
  const match = dataIso.match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!match || !diasUteis || diasUteis < 1) return ''
  const dt = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
  let restantes = Math.round(diasUteis)
  while (restantes > 0) {
    dt.setDate(dt.getDate() + 1)
    const dow = dt.getDay()
    if (dow !== 0 && dow !== 6) {
      restantes -= 1
    }
  }
  const y = dt.getFullYear()
  const m = String(dt.getMonth() + 1).padStart(2, '0')
  const d = String(dt.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export function calcularMinutosDecorridos(inicioIso: string, agoraMs: number): number {
  const inicio = Date.parse(inicioIso)
  if (Number.isNaN(inicio)) return 0
  const diffMin = Math.round((agoraMs - inicio) / 60000)
  return Math.max(1, diffMin)
}

export function badgeSituacaoClasses(situacao: SituacaoExecucaoPCP): string {
  switch (situacao) {
    case 'em_execucao':
      return 'bg-blue-100 text-blue-800 border-blue-200'
    case 'programada':
      return 'bg-indigo-50 text-indigo-700 border-indigo-200'
    case 'pausada':
      return 'bg-amber-100 text-amber-800 border-amber-200'
    case 'bloqueada':
      return 'bg-rose-100 text-rose-800 border-rose-200'
    case 'aguardando_terceiro':
      return 'bg-purple-100 text-purple-800 border-purple-200'
    case 'concluida':
      return 'bg-emerald-100 text-emerald-800 border-emerald-200'
    case 'aguardando_fila':
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200'
  }
}

export function badgePrioridadeClasses(prioridade: PrioridadePCP): string {
  switch (prioridade) {
    case 'urgente':
      return 'bg-rose-600 text-white'
    case 'alta':
      return 'bg-orange-100 text-orange-800 border border-orange-200'
    case 'baixa':
      return 'bg-slate-100 text-slate-500 border border-slate-200'
    case 'normal':
    default:
      return 'bg-sky-50 text-sky-700 border border-sky-200'
  }
}

export function statusVivoMeta(status: StatusVivoRecurso): {
  label: string
  dot: string
  badge: string
  cardBorder: string
} {
  switch (status) {
    case 'em_execucao':
      return {
        label: 'Em execução',
        dot: 'bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.8)]',
        badge: 'bg-blue-50 text-blue-700 border-blue-200',
        cardBorder: 'border-blue-300 ring-1 ring-blue-100',
      }
    case 'pausada':
      return {
        label: 'Pausada',
        dot: 'bg-amber-500',
        badge: 'bg-amber-50 text-amber-800 border-amber-200',
        cardBorder: 'border-amber-300',
      }
    case 'manutencao':
      return {
        label: 'Manutenção',
        dot: 'bg-rose-500',
        badge: 'bg-rose-50 text-rose-700 border-rose-200',
        cardBorder: 'border-rose-300 bg-rose-50/30',
      }
    case 'inativo':
      return {
        label: 'Inativo',
        dot: 'bg-slate-400',
        badge: 'bg-slate-100 text-slate-600 border-slate-200',
        cardBorder: 'border-slate-200 opacity-70',
      }
    case 'livre':
    default:
      return {
        label: 'Livre',
        dot: 'bg-emerald-500',
        badge: 'bg-emerald-50 text-emerald-700 border-emerald-200',
        cardBorder: 'border-slate-200',
      }
  }
}

export function corSetorAccent(cor: string): string {
  const mapa: Record<string, string> = {
    blue: 'bg-blue-600',
    orange: 'bg-orange-500',
    violet: 'bg-violet-600',
    amber: 'bg-amber-500',
    emerald: 'bg-emerald-600',
    cyan: 'bg-cyan-600',
    rose: 'bg-rose-600',
    indigo: 'bg-indigo-600',
    slate: 'bg-slate-600',
  }
  return mapa[cor] || 'bg-slate-600'
}
