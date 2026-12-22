import {
  Activity,
  ArrowLeft,
  Calculator,
  ClipboardList,
  Cpu,
  FolderOpen,
  Layers,
  Ruler,
  Settings2,
  Wrench,
} from 'lucide-react'
import type { ProntuarioInitialData, ProntuarioTab } from '../types'

function getTabIcon(tabId: string) {
  switch (tabId) {
    case 'dados_gerais':
      return <ClipboardList className="h-4 w-4 shrink-0" />
    case 'estator':
      return <Cpu className="h-4 w-4 shrink-0" />
    case 'perifericos':
      return <Settings2 className="h-4 w-4 shrink-0" />
    case 'geometricos':
      return <Ruler className="h-4 w-4 shrink-0" />
    case 'construtivos':
      return <Wrench className="h-4 w-4 shrink-0" />
    case 'ensaios':
      return <Activity className="h-4 w-4 shrink-0" />
    case 'fabricacao':
      return <Wrench className="h-4 w-4 shrink-0" />
    case 'bobinagem':
      return <Layers className="h-4 w-4 shrink-0" />
    default:
      return <ClipboardList className="h-4 w-4 shrink-0" />
  }
}

interface ProntuarioHeaderProps {
  maquina: ProntuarioInitialData['maquina']
  urls: ProntuarioInitialData['urls']
  tabs: ProntuarioTab[]
  activeTabId: string
  onTrocarAba: (tab: ProntuarioTab) => void
}

export function ProntuarioHeader({
  maquina,
  urls,
  tabs,
  activeTabId,
  onTrocarAba,
}: ProntuarioHeaderProps) {
  return (
    <>
      <header className="bg-gradient-to-r from-slate-900 via-slate-800 to-emerald-950 text-white shadow-sm">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div className="min-w-0">
            <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-emerald-300">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2.5 py-0.5 font-semibold uppercase tracking-wider">
                Prontuário da Máquina
              </span>
              {maquina.cliente_nome && (
                <span className="text-slate-300">• {maquina.cliente_nome}</span>
              )}
              {maquina.usina_nome && (
                <span className="text-slate-300">• {maquina.usina_nome}</span>
              )}
            </div>
            <h1 className="flex items-center gap-2.5 truncate text-xl font-bold sm:text-2xl">
              <Cpu className="h-6 w-6 text-emerald-400" />
              <span className="font-mono">{maquina.numero_serie}</span>
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={urls.ir_calculos}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500"
            >
              <Calculator className="h-4 w-4" />
              Cálculos
            </a>
            <a
              href={urls.lista_os}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <FolderOpen className="h-4 w-4" />
              OS da Máquina
            </a>
            <a
              href={urls.lista_maquinas}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <ArrowLeft className="h-4 w-4" />
              Máquinas
            </a>
          </div>
        </div>
      </header>

      <nav className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-7xl items-center gap-1 overflow-x-auto px-4 py-2 sm:px-6 lg:px-8">
          {tabs.map((tab) => {
            const ativo = tab.id === activeTabId
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onTrocarAba(tab)}
                className={`inline-flex shrink-0 items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  ativo
                    ? 'bg-emerald-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                {getTabIcon(tab.id)}
                <span>{tab.title}</span>
              </button>
            )
          })}
        </div>
      </nav>
    </>
  )
}
