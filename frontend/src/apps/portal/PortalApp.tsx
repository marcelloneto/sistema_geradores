import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Activity,
  ArrowRight,
  Calculator,
  Camera,
  Cpu,
  Factory,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Gauge,
  Layers,
  Search,
  Settings,
  X,
} from 'lucide-react'

export interface PortalInitialData {
  stats: {
    maquinas: number
    usinas: number
    materiais: number
    ordens_servico: number
    orcamentos_ativos: number
  }
  hoje: string
  urls: {
    admin: string
    listagem: string
    usinas: string
    maquinas: string
    orcamento: string
    calculos: string
    ensaios: string
    materiais: string
    organizador: string
    pcp: string
    fotos: string
  }
}

type CategoriaModulo = 'todos' | 'engenharia' | 'cadastros' | 'gestao'

interface ModuloCard {
  id: string
  titulo: string
  descricao: string
  tag: string
  cta: string
  href: string
  categoria: Exclude<CategoriaModulo, 'todos'>
  keywords: string
  accentTop: string
  iconBg: string
  iconColor: string
  pillBg: string
  pillColor: string
  footerColor: string
  hoverBorder: string
  Icon: typeof FolderOpen
}

const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

interface Props {
  initialData: PortalInitialData
}

export function PortalApp({ initialData }: Props) {
  const { stats, hoje, urls } = initialData
  const [busca, setBusca] = useState('')
  const [categoria, setCategoria] = useState<CategoriaModulo>('todos')
  const searchRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const modulos: ModuloCard[] = useMemo(
    () => [
      {
        id: 'listagem',
        titulo: 'Projetos Existentes',
        descricao:
          'Consulte o histórico de projetos executados, especificações anteriores e referências técnicas.',
        tag: 'Acervo',
        cta: 'Acessar projetos',
        href: urls.listagem,
        categoria: 'gestao',
        keywords: 'projetos existentes listagem referencia historico os ordens servico',
        accentTop: 'bg-blue-600',
        iconBg: 'bg-blue-50',
        iconColor: 'text-blue-600',
        pillBg: 'bg-blue-50',
        pillColor: 'text-blue-700',
        footerColor: 'text-blue-600',
        hoverBorder: 'hover:border-blue-400',
        Icon: FolderOpen,
      },
      {
        id: 'usinas',
        titulo: 'Usinas & Instalações',
        descricao:
          'Cadastre e consulte usinas geradoras (UHE, PCH, CGH, UTE) e instalações industriais / plantas fabris, códigos CEG, unidades e infraestrutura.',
        tag: `${intFmt.format(stats.usinas)} cadastrada${stats.usinas === 1 ? '' : 's'}`,
        cta: 'Explorar instalações',
        href: urls.usinas,
        categoria: 'cadastros',
        keywords:
          'usinas instalacoes industriais planta fabril motogerador hidreletricas termeletricas uhe pch cgh ute ind ceg aneel ug',
        accentTop: 'bg-teal-600',
        iconBg: 'bg-teal-50',
        iconColor: 'text-teal-600',
        pillBg: 'bg-teal-50',
        pillColor: 'text-teal-700',
        footerColor: 'text-teal-600',
        hoverBorder: 'hover:border-teal-400',
        Icon: Factory,
      },
      {
        id: 'maquinas',
        titulo: 'Máquinas',
        descricao:
          'Gerencie dados construtivos de geradores, estatores, ranhuras, periféricos e usinas vinculadas.',
        tag: `${intFmt.format(stats.maquinas)} unidades`,
        cta: 'Abrir catálogo',
        href: urls.maquinas,
        categoria: 'cadastros',
        keywords: 'maquinas geradores estator rotor usinas prontuario',
        accentTop: 'bg-emerald-600',
        iconBg: 'bg-emerald-50',
        iconColor: 'text-emerald-600',
        pillBg: 'bg-emerald-50',
        pillColor: 'text-emerald-700',
        footerColor: 'text-emerald-600',
        hoverBorder: 'hover:border-emerald-400',
        Icon: Cpu,
      },
      {
        id: 'orcamento',
        titulo: 'Orçamentos',
        descricao:
          'Crie e acompanhe orçamentos de barras Roebel e bobinas com dimensionamento e lista de insumos.',
        tag: `${intFmt.format(stats.orcamentos_ativos)} ativos`,
        cta: 'Gerenciar orçamentos',
        href: urls.orcamento,
        categoria: 'gestao',
        keywords: 'orcamentos bobinas roebel multiespira propostas custos',
        accentTop: 'bg-indigo-600',
        iconBg: 'bg-indigo-50',
        iconColor: 'text-indigo-600',
        pillBg: 'bg-indigo-50',
        pillColor: 'text-indigo-700',
        footerColor: 'text-indigo-600',
        hoverBorder: 'hover:border-indigo-400',
        Icon: FileSpreadsheet,
      },
      {
        id: 'calculos',
        titulo: 'Cálculos Personalizados',
        descricao:
          'Execute rotinas de cálculo de enrolamento, peso de cobre, isolação, simulações e verificações dimensionais.',
        tag: 'Engenharia',
        cta: 'Iniciar cálculos',
        href: urls.calculos,
        categoria: 'engenharia',
        keywords: 'calculos personalizados cobre isolacao engenharia simulacao roebel',
        accentTop: 'bg-amber-500',
        iconBg: 'bg-amber-50',
        iconColor: 'text-amber-600',
        pillBg: 'bg-amber-50',
        pillColor: 'text-amber-700',
        footerColor: 'text-amber-600',
        hoverBorder: 'hover:border-amber-400',
        Icon: Calculator,
      },
      {
        id: 'ensaios',
        titulo: 'Ensaios',
        descricao:
          'Registre e avalie medições de resistência de isolamento, Hipot, Surge, Bump, Loop Test e laudos PDF.',
        tag: 'Qualidade',
        cta: 'Ver ensaios',
        href: urls.ensaios,
        categoria: 'engenharia',
        keywords: 'ensaios resistencia isolamento testes eletricos laudos hipot surge bump loop',
        accentTop: 'bg-cyan-600',
        iconBg: 'bg-cyan-50',
        iconColor: 'text-cyan-600',
        pillBg: 'bg-cyan-50',
        pillColor: 'text-cyan-700',
        footerColor: 'text-cyan-600',
        hoverBorder: 'hover:border-cyan-400',
        Icon: Activity,
      },
      {
        id: 'materiais',
        titulo: 'Materiais',
        descricao:
          'Consulte matérias-primas, condutores, isolantes, parâmetros técnicos, fornecedores e custos.',
        tag: `${intFmt.format(stats.materiais)} ativos`,
        cta: 'Explorar materiais',
        href: urls.materiais,
        categoria: 'cadastros',
        keywords: 'materiais materia prima condutores fitas verniz resinas fornecedores',
        accentTop: 'bg-rose-600',
        iconBg: 'bg-rose-50',
        iconColor: 'text-rose-600',
        pillBg: 'bg-rose-50',
        pillColor: 'text-rose-700',
        footerColor: 'text-rose-600',
        hoverBorder: 'hover:border-rose-400',
        Icon: Layers,
      },
      {
        id: 'organizador',
        titulo: 'Gestão de Documentos',
        descricao:
          'Controle Ordens de Serviço, desenhos de fabricação, arquivos SolidWorks, revisões e pacotes de produção.',
        tag: `${intFmt.format(stats.ordens_servico)} OS`,
        cta: 'Abrir organizador',
        href: urls.organizador,
        categoria: 'gestao',
        keywords: 'gestao documentos ordem servico solidworks cad arquivos ged revisoes',
        accentTop: 'bg-slate-700',
        iconBg: 'bg-slate-100',
        iconColor: 'text-slate-700',
        pillBg: 'bg-slate-100',
        pillColor: 'text-slate-700',
        footerColor: 'text-slate-700',
        hoverBorder: 'hover:border-slate-500',
        Icon: FileText,
      },
      {
        id: 'fotos',
        titulo: 'Registro Fotogr\u00e1fico',
        descricao: 'Organize fotos de campo e oficina por ordem de servi\u00e7o e servi\u00e7o executado.',
        tag: 'Campo e oficina',
        cta: 'Abrir galerias',
        href: urls.fotos,
        categoria: 'engenharia',
        keywords: 'fotos imagens galeria os reforma campo inspe\u00e7\u00e3o registro fotografico',
        accentTop: 'bg-violet-600',
        iconBg: 'bg-violet-50',
        iconColor: 'text-violet-600',
        pillBg: 'bg-violet-50',
        pillColor: 'text-violet-700',
        footerColor: 'text-violet-600',
        hoverBorder: 'hover:border-violet-400',
        Icon: Camera,
      },
      {
        id: 'pcp',
        titulo: 'PCP — Produção',
        descricao:
          'Acompanhe a ocupação de setores e máquinas, filtre a carteira global de processos e controle serviços em execução no chão de fábrica.',
        tag: 'Produção',
        cta: 'Abrir painel PCP',
        href: urls.pcp,
        categoria: 'gestao',
        keywords: 'pcp producao planejamento controle maquinas setores ocupacao fila processos apontamento fabrica',
        accentTop: 'bg-orange-600',
        iconBg: 'bg-orange-50',
        iconColor: 'text-orange-600',
        pillBg: 'bg-orange-50',
        pillColor: 'text-orange-700',
        footerColor: 'text-orange-600',
        hoverBorder: 'hover:border-orange-400',
        Icon: Gauge,
      },
    ],
    [stats, urls]
  )

  const modulosFiltrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    return modulos.filter((m) => {
      if (categoria !== 'todos' && m.categoria !== categoria) return false
      if (!termo) return true
      return `${m.titulo} ${m.descricao} ${m.tag} ${m.keywords}`.toLowerCase().includes(termo)
    })
  }, [modulos, busca, categoria])

  return (
    <div className="sg-portal-bg flex min-h-screen flex-col bg-slate-100 text-slate-900">
      {/* Hero Header */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-blue-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-80 w-80 rounded-full border-[40px] border-blue-400/10" />
        <div className="mx-auto max-w-6xl px-4 pb-20 pt-10 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-5">
            <div>
              <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-300">
                <span className="h-2 w-2 rounded-full bg-sky-400 shadow-[0_0_8px_#38bdf8]" />
                Engenharia &amp; Manutenção Eletromecânica
              </div>
              <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
                Sistema de Geradores
              </h1>
              <p className="mt-1.5 text-sm text-slate-300 sm:text-base">
                Central integrada de projetos, especificações de máquinas, cálculos, ensaios e orçamentação.
              </p>
            </div>

            <div className="flex items-center gap-3">
              <span className="rounded-xl border border-white/15 bg-white/10 px-3.5 py-2 font-mono text-xs font-semibold text-slate-200">
                {hoje}
              </span>
              <a
                href={urls.admin}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold text-white transition hover:-translate-y-0.5 hover:bg-white/20"
              >
                <Settings className="h-4 w-4" />
                Administração
              </a>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10 mx-auto -mt-11 w-full max-w-6xl flex-1 px-4 pb-14 sm:px-6">
        {/* KPI Strip */}
        <section className="mb-8 grid grid-cols-2 gap-3.5 sm:grid-cols-3 lg:grid-cols-5">
          {[
            { label: 'Máquinas Cadastradas', value: stats.maquinas, href: urls.maquinas },
            { label: 'Usinas e Instalações', value: stats.usinas, href: urls.usinas },
            { label: 'Orçamentos Ativos', value: stats.orcamentos_ativos, href: urls.orcamento },
            { label: 'Matérias-Primas', value: stats.materiais, href: urls.materiais },
            { label: 'Ordens de Serviço', value: stats.ordens_servico, href: urls.listagem },
          ].map((kpi) => (
            <a
              key={kpi.label}
              href={kpi.href}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
            >
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                {kpi.label}
              </span>
              <span className="mt-2 text-2xl font-extrabold text-slate-900">
                {intFmt.format(kpi.value)}
              </span>
            </a>
          ))}
        </section>

        {/* Barra de seção, categorias e busca */}
        <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="mr-2 text-lg font-bold text-slate-800">Módulos do Sistema</h2>
            {(
              [
                { id: 'todos', label: 'Todos' },
                { id: 'engenharia', label: 'Engenharia' },
                { id: 'cadastros', label: 'Cadastros' },
                { id: 'gestao', label: 'Gestão' },
              ] as const
            ).map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => setCategoria(cat.id)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  categoria === cat.id
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {cat.label}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              ref={searchRef}
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Filtrar módulo... (atalho /)"
              className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-8 text-sm text-slate-900 shadow-2xs transition placeholder:text-slate-400 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            />
            {busca && (
              <button
                type="button"
                onClick={() => setBusca('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>

        {/* Grade de Módulos */}
        {modulosFiltrados.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center shadow-sm">
            <p className="text-sm font-semibold text-slate-700">
              Nenhum módulo encontrado para “{busca}”.
            </p>
            <button
              type="button"
              onClick={() => {
                setBusca('')
                setCategoria('todos')
              }}
              className="mt-3 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Mostrar todos os módulos
            </button>
          </div>
        ) : (
          <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {modulosFiltrados.map((mod) => {
              const IconComp = mod.Icon
              return (
                <a
                  key={mod.id}
                  href={mod.href}
                  className={`group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition duration-200 hover:-translate-y-1 hover:shadow-lg ${mod.hoverBorder}`}
                >
                  <div className={`absolute inset-x-0 top-0 h-1 ${mod.accentTop}`} />

                  <div>
                    <div className="mb-4 flex items-start justify-between gap-2">
                      <div
                        className={`flex h-12 w-12 items-center justify-center rounded-xl ${mod.iconBg} ${mod.iconColor}`}
                      >
                        <IconComp className="h-6 w-6" />
                      </div>
                      <span
                        className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${mod.pillBg} ${mod.pillColor}`}
                      >
                        {mod.tag}
                      </span>
                    </div>

                    <h3 className="text-lg font-bold text-slate-900">{mod.titulo}</h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-500">
                      {mod.descricao}
                    </p>
                  </div>

                  <div
                    className={`mt-5 flex items-center justify-between border-t border-slate-100 pt-3.5 text-sm font-semibold ${mod.footerColor}`}
                  >
                    <span>{mod.cta}</span>
                    <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                  </div>
                </a>
              )
            })}
          </section>
        )}
      </main>

      <footer className="py-5 text-center text-xs text-slate-500">
        Sistema de Geradores • Ambiente Interno de Engenharia
      </footer>
    </div>
  )
}
