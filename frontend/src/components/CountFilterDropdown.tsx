import { useEffect, useRef, useState } from 'react'
import { Check, ChevronDown } from 'lucide-react'

export interface CountDropdownOption {
  value: string
  label: string
  count: number
}

interface CountFilterDropdownProps {
  label: string
  allLabel: string
  allCount: number
  value: string
  options: CountDropdownOption[]
  accent?: 'teal' | 'emerald' | 'indigo' | 'blue' | 'rose' | 'cyan'
  onChange: (value: string) => void
}

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

const ACCENTS = {
  teal: {
    openBorder: 'border-teal-600 bg-white ring-2 ring-teal-500/20',
    chevron: 'text-teal-600',
    activeItem: 'bg-teal-600 text-white',
  },
  emerald: {
    openBorder: 'border-emerald-600 bg-white ring-2 ring-emerald-500/20',
    chevron: 'text-emerald-600',
    activeItem: 'bg-emerald-600 text-white',
  },
  indigo: {
    openBorder: 'border-indigo-600 bg-white ring-2 ring-indigo-500/20',
    chevron: 'text-indigo-600',
    activeItem: 'bg-indigo-600 text-white',
  },
  blue: {
    openBorder: 'border-blue-600 bg-white ring-2 ring-blue-500/20',
    chevron: 'text-blue-600',
    activeItem: 'bg-blue-600 text-white',
  },
  rose: {
    openBorder: 'border-rose-600 bg-white ring-2 ring-rose-500/20',
    chevron: 'text-rose-600',
    activeItem: 'bg-rose-600 text-white',
  },
  cyan: {
    openBorder: 'border-cyan-600 bg-white ring-2 ring-cyan-500/20',
    chevron: 'text-cyan-600',
    activeItem: 'bg-cyan-600 text-white',
  },
}

export function CountFilterDropdown({
  label,
  allLabel,
  allCount,
  value,
  options,
  accent = 'blue',
  onChange,
}: CountFilterDropdownProps) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const theme = ACCENTS[accent]

  useEffect(() => {
    if (!open) return
    function onClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    function onEsc(e: KeyboardEvent) {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onClickOutside)
    window.addEventListener('keydown', onEsc)
    return () => {
      document.removeEventListener('mousedown', onClickOutside)
      window.removeEventListener('keydown', onEsc)
    }
  }, [open])

  const selectedOption = options.find((o) => o.value === value)
  const displayLabel = selectedOption ? selectedOption.label : allLabel
  const displayCount = selectedOption ? selectedOption.count : allCount

  return (
    <div ref={ref}>
      <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </label>
      <div className="relative">
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-sm transition ${
            open ? theme.openBorder : 'border-slate-200 bg-slate-50 hover:bg-white'
          }`}
        >
          <span className="flex min-w-0 items-center gap-2">
            <span className="truncate font-medium text-slate-900">{displayLabel}</span>
            <span className="shrink-0 rounded-full bg-slate-200/80 px-1.5 py-0.5 font-mono text-[11px] font-bold text-slate-600">
              {intFmt.format(displayCount)}
            </span>
          </span>
          <ChevronDown
            className={`h-4 w-4 shrink-0 text-slate-400 transition-transform ${
              open ? `rotate-180 ${theme.chevron}` : ''
            }`}
          />
        </button>

        {open && (
          <div className="absolute left-0 z-30 mt-1.5 max-h-72 w-full min-w-[200px] overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl">
            <button
              type="button"
              onClick={() => {
                onChange('')
                setOpen(false)
              }}
              className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                !value ? theme.activeItem : 'text-slate-700 hover:bg-slate-100'
              }`}
            >
              <span className="flex min-w-0 items-center gap-1.5 truncate">
                {!value && <Check className="h-3.5 w-3.5 shrink-0" />}
                <span className="truncate">{allLabel}</span>
              </span>
              <span
                className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                  !value ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                }`}
              >
                {intFmt.format(allCount)}
              </span>
            </button>

            <div className="my-1 border-t border-slate-100" />

            {options.map((opt) => {
              const selected = value === opt.value
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    onChange(opt.value)
                    setOpen(false)
                  }}
                  className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                    selected ? theme.activeItem : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex min-w-0 items-center gap-1.5 truncate">
                    {selected && <Check className="h-3.5 w-3.5 shrink-0" />}
                    <span className="truncate">{opt.label}</span>
                  </span>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[11px] font-bold ${
                      selected ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {intFmt.format(opt.count)}
                  </span>
                </button>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
