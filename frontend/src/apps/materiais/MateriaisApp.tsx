import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ArrowUpDown,
  Ban,
  Building2,
  CheckCircle2,
  Eye,
  Layers,
  Loader2,
  Package,
  Pencil,
  Plus,
  Search,
  Trash2,
  X,
} from 'lucide-react'
import { CountFilterDropdown } from '../../components/CountFilterDropdown'
import type { MateriaisInitialData, MaterialItem } from './types'

type SortField =
  | 'codigo_material'
  | 'nome'
  | 'tipo_display'
  | 'fornecedor_nome'
  | 'preco'
  | 'ativo'

type SortDirection = 'asc' | 'desc'

interface ToastMessage {
  type: 'success' | 'error' | 'warning'
  text: string
}

declare global {
  interface Window {
    initMultiFinalidades?: (container: HTMLElement) => void
  }
}

const currencyFmt = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
})
const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

function atualizarCamposCondutor(container: HTMLElement) {
  const selectForma = container.querySelector<HTMLSelectElement>('#id_forma')
  if (!selectForma) return

  const forma = selectForma.value
  const grupos: Record<string, string[]> = {
    retangular: ['largura_mm', 'altura_mm', 'largura_isolacao_mm', 'altura_isolacao_mm'],
    roebel: ['largura_mm', 'altura_mm', 'largura_isolacao_mm', 'altura_isolacao_mm'],
    quadrado: ['lado_mm', 'lado_isolacao_mm'],
    redondo: ['diametro_mm', 'diametro_isolacao_mm'],
  }

  const todosCampos = [
    'largura_mm',
    'altura_mm',
    'largura_isolacao_mm',
    'altura_isolacao_mm',
    'lado_mm',
    'lado_isolacao_mm',
    'diametro_mm',
    'diametro_isolacao_mm',
  ]
  const visiveis = new Set(grupos[forma] || grupos.retangular)

  todosCampos.forEach((nome) => {
    const wrapper = container.querySelector<HTMLElement>(`[data-field-name="${nome}"]`)
    if (!wrapper) return
    if (visiveis.has(nome)) {
      wrapper.classList.remove('d-none')
    } else {
      wrapper.classList.add('d-none')
      const input = wrapper.querySelector<HTMLInputElement>('input')
      if (input) input.value = ''
    }
  })
}

function atualizarBlocoMistura(container: HTMLElement) {
  const selectSistema = container.querySelector<HTMLSelectElement>('#id_sistema_componentes')
  const blocoMistura = container.querySelector<HTMLElement>('#bloco-componentes-mistura')
  if (!selectSistema || !blocoMistura) return

  const precisaMistura = ['bicomponente', 'multicomponente'].includes(selectSistema.value)
  blocoMistura.classList.toggle('d-none', !precisaMistura)
}

function sincronizarWidgetsPainel(container: HTMLElement | null) {
  if (!container) return
  atualizarCamposCondutor(container)
  atualizarBlocoMistura(container)
  if (window.initMultiFinalidades) {
    window.initMultiFinalidades(container)
  }
}

interface Props {
  initialData: MateriaisInitialData
}

export function MateriaisApp({ initialData }: Props) {
  const [materiais, setMateriais] = useState<MaterialItem[]>(initialData.materiais)
  const [busca, setBusca] = useState(initialData.filtros_iniciais.q || '')
  const [tipoFiltro, setTipoFiltro] = useState(initialData.filtros_iniciais.tipo || '')
  const [grupoSankhyaFiltro, setGrupoSankhyaFiltro] = useState('')
  const [fornecedorFiltro, setFornecedorFiltro] = useState(
    initialData.filtros_iniciais.fornecedor || ''
  )
  const [statusFiltro, setStatusFiltro] = useState(initialData.filtros_iniciais.status || '')

  const [sortField, setSortField] = useState<SortField>('nome')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')

  // Seleção em lote
  const [selecionados, setSelecionados] = useState<Set<number>>(new Set())
  const [confirmandoExclusaoLote, setConfirmandoExclusaoLote] = useState(false)
  const [processandoLote, setProcessandoLote] = useState(false)

  // Painel Lateral (Drawer) — carrega os 11 formulários especializados do Django
  const [drawerAberto, setDrawerAberto] = useState(false)
  const [drawerCarregando, setDrawerCarregando] = useState(false)
  const [drawerHtml, setDrawerHtml] = useState('')
  const [drawerErro, setDrawerErro] = useState<string | null>(null)

  const [toast, setToast] = useState<ToastMessage | null>(() => {
    const first = initialData.mensagens[0]
    if (!first) return null
    return {
      type: first.tags.includes('error')
        ? 'error'
        : first.tags.includes('warning')
        ? 'warning'
        : 'success',
      text: first.text,
    }
  })

  const drawerContentRef = useRef<HTMLDivElement>(null)
  const searchInputRef = useRef<HTMLInputElement>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const fecharDrawer = useCallback(() => {
    setDrawerAberto(false)
  }, [])

  const recarregarListaApi = useCallback(async () => {
    try {
      const resp = await fetch(initialData.urls.api_lista, { credentials: 'same-origin' })
      if (!resp.ok) return
      const data = await resp.json()
      if (Array.isArray(data.materiais)) {
        setMateriais(data.materiais)
      }
    } catch {
      // ignora falha silenciosa
    }
  }, [initialData.urls.api_lista])

  const abrirPainelMaterial = useCallback(async (url: string) => {
    setDrawerAberto(true)
    setDrawerCarregando(true)
    setDrawerErro(null)
    setDrawerHtml('')

    try {
      const resp = await fetch(url, {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        credentials: 'same-origin',
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const html = await resp.text()
      setDrawerHtml(html)
    } catch {
      setDrawerErro('Erro ao carregar o painel do material.')
    } finally {
      setDrawerCarregando(false)
    }
  }, [])

  // Sincroniza widgets dinâmicos (forma do condutor, mistura e multi_finalidades.js) sempre que drawerHtml mudar
  useEffect(() => {
    if (!drawerHtml || !drawerContentRef.current) return
    sincronizarWidgetsPainel(drawerContentRef.current)
  }, [drawerHtml])

  // Delegação de eventos dentro do painel lateral (troca de família, editar/visualizar, fechar, submit)
  useEffect(() => {
    const container = drawerContentRef.current
    if (!container || !drawerAberto) return

    function handleChange(e: Event) {
      const target = e.target as HTMLSelectElement | null
      if (!target) return

      if (target.id === 'select-tipo-material') {
        const baseUrl = target.getAttribute('data-base-url') || initialData.urls.novo_painel
        abrirPainelMaterial(`${baseUrl}?tipo=${encodeURIComponent(target.value)}`)
        return
      }
      if (target.id === 'id_forma') {
        atualizarCamposCondutor(container!)
      }
      if (target.id === 'id_sistema_componentes') {
        atualizarBlocoMistura(container!)
      }
    }

    function handleClick(e: MouseEvent) {
      const target = e.target as HTMLElement | null
      if (!target) return

      if (target.closest('[data-bs-dismiss="offcanvas"]')) {
        e.preventDefault()
        fecharDrawer()
        return
      }

      if (target.closest('[data-bs-dismiss="alert"]')) {
        target.closest('.alert')?.remove()
        return
      }

      const trigger = target.closest<HTMLElement>('[data-painel-url]')
      if (trigger) {
        e.preventDefault()
        const url = trigger.getAttribute('data-painel-url')
        if (url) abrirPainelMaterial(url)
      }
    }

    async function handleSubmit(e: Event) {
      const target = e.target as HTMLElement | null
      const form = target?.closest<HTMLFormElement>('form[data-painel-form]')
      if (!form) return
      e.preventDefault()

      const btnSubmit = form.querySelector<HTMLButtonElement>('button[type="submit"]')
      if (btnSubmit) btnSubmit.disabled = true

      try {
        const formData = new FormData(form)
        const token =
          form.querySelector<HTMLInputElement>('[name="csrfmiddlewaretoken"]')?.value || csrfToken

        if (token && !formData.get('csrfmiddlewaretoken')) {
          formData.set('csrfmiddlewaretoken', token)
        }

        const resp = await fetch(form.action, {
          method: 'POST',
          body: formData,
          credentials: 'same-origin',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            ...(token ? { 'X-CSRFToken': token } : {}),
          },
        })

        const html = await resp.text()
        setDrawerHtml(html)

        if (resp.headers.get('X-Material-Salvo') === '1') {
          await recarregarListaApi()
          setToast({ type: 'success', text: 'Material salvo e catálogo atualizado.' })
        }
      } catch {
        setToast({ type: 'error', text: 'Erro ao salvar o material. Tente novamente.' })
      } finally {
        if (btnSubmit) btnSubmit.disabled = false
      }
    }

    container.addEventListener('change', handleChange)
    container.addEventListener('click', handleClick)
    container.addEventListener('submit', handleSubmit)

    return () => {
      container.removeEventListener('change', handleChange)
      container.removeEventListener('click', handleClick)
      container.removeEventListener('submit', handleSubmit)
    }
  }, [
    drawerAberto,
    drawerHtml,
    abrirPainelMaterial,
    fecharDrawer,
    recarregarListaApi,
    csrfToken,
    initialData.urls.novo_painel,
  ])

  // Atalho "/" e "Esc"
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (confirmandoExclusaoLote && !processandoLote) setConfirmandoExclusaoLote(false)
        else if (drawerAberto) fecharDrawer()
      }
      if (
        e.key === '/' &&
        !drawerAberto &&
        !confirmandoExclusaoLote &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'SELECT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [drawerAberto, confirmandoExclusaoLote, processandoLote, fecharDrawer])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 4500)
    return () => window.clearTimeout(t)
  }, [toast])

  // Contagens por família para a sidebar
  const familiasComContagem = useMemo(() => {
    const mapa: Record<string, number> = {}
    materiais.forEach((m) => {
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (grupoSankhyaFiltro && (m.grupo_sankhya || '') !== grupoSankhyaFiltro) return
      if (fornecedorFiltro && String(m.fornecedor_id ?? '') !== fornecedorFiltro) return
      mapa[m.tipo_material] = (mapa[m.tipo_material] || 0) + 1
    })
    return initialData.familias.map((f) => ({
      ...f,
      total: mapa[f.codigo] || 0,
    }))
  }, [materiais, statusFiltro, grupoSankhyaFiltro, fornecedorFiltro, initialData.familias])

  // Grupos Sankhya com contagem dinâmica
  const gruposSankhyaComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (fornecedorFiltro && String(m.fornecedor_id ?? '') !== fornecedorFiltro) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo) {
        const txt = [
          m.codigo_material,
          m.ncm,
          m.grupo_sankhya,
          m.grupo_sankhya_display,
          m.codigo_fornecedor,
          m.nome,
          m.descricao,
          m.resumo_tecnico,
          m.fornecedor_nome,
        ]
          .join(' ')
          .toLowerCase()
        if (!txt.includes(termo)) return
      }

      total += 1
      if (m.grupo_sankhya) {
        const cur = mapa.get(m.grupo_sankhya)
        if (cur) cur.count += 1
        else
          mapa.set(m.grupo_sankhya, {
            label: m.grupo_sankhya_display || m.grupo_sankhya,
            count: 1,
          })
      }
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, fornecedorFiltro, statusFiltro, busca])

  // Fornecedores com contagem dinâmica
  const fornecedoresComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (grupoSankhyaFiltro && (m.grupo_sankhya || '') !== grupoSankhyaFiltro) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo) {
        const txt = [
          m.codigo_material,
          m.ncm,
          m.grupo_sankhya,
          m.grupo_sankhya_display,
          m.codigo_fornecedor,
          m.nome,
          m.descricao,
          m.resumo_tecnico,
          m.fornecedor_nome,
        ]
          .join(' ')
          .toLowerCase()
        if (!txt.includes(termo)) return
      }

      total += 1
      if (m.fornecedor_id && m.fornecedor_nome) {
        const idStr = String(m.fornecedor_id)
        const cur = mapa.get(idStr)
        if (cur) cur.count += 1
        else mapa.set(idStr, { label: m.fornecedor_nome, count: 1 })
      }
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, grupoSankhyaFiltro, statusFiltro, busca])

  // Filtragem + Ordenação
  const materiaisFiltrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtrados = materiais.filter((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return false
      if (grupoSankhyaFiltro && (m.grupo_sankhya || '') !== grupoSankhyaFiltro) return false
      if (fornecedorFiltro && String(m.fornecedor_id ?? '') !== fornecedorFiltro) return false
      if (statusFiltro === 'ativos' && !m.ativo) return false
      if (statusFiltro === 'inativos' && m.ativo) return false
      if (!termo) return true

      const txt = [
        m.codigo_material,
        m.ncm,
        m.grupo_sankhya,
        m.grupo_sankhya_display,
        m.codigo_fornecedor,
        m.nome,
        m.descricao,
        m.tipo_display,
        m.resumo_tecnico,
        m.fornecedor_nome,
      ]
        .join(' ')
        .toLowerCase()
      return txt.includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1
    return [...filtrados].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]

      if (valA === null || valA === '') return valB === null || valB === '' ? 0 : 1
      if (valB === null || valB === '') return -1

      if (typeof valA === 'boolean' && typeof valB === 'boolean') {
        return (Number(valB) - Number(valA)) * fator
      }
      if (typeof valA === 'number' && typeof valB === 'number') {
        return (valA - valB) * fator
      }

      return (
        String(valA).localeCompare(String(valB), 'pt-BR', {
          numeric: true,
          sensitivity: 'base',
        }) * fator
      )
    })
  }, [materiais, busca, tipoFiltro, grupoSankhyaFiltro, fornecedorFiltro, statusFiltro, sortField, sortDir])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    const ativos = materiaisFiltrados.filter((m) => m.ativo).length
    const familiasUnicas = new Set(materiaisFiltrados.map((m) => m.tipo_material)).size
    const fornecedoresUnicos = new Set(
      materiaisFiltrados.map((m) => m.fornecedor_id).filter(Boolean)
    ).size
    return {
      total: materiaisFiltrados.length,
      ativos,
      familiasUnicas,
      fornecedoresUnicos,
    }
  }, [materiaisFiltrados])

  const temFiltroAtivo = Boolean(
    busca.trim() || tipoFiltro || grupoSankhyaFiltro || fornecedorFiltro || statusFiltro
  )

  const todosVisiveisSelecionados =
    materiaisFiltrados.length > 0 && materiaisFiltrados.every((m) => selecionados.has(m.id))

  function toggleSelecionarTodos() {
    if (todosVisiveisSelecionados) {
      setSelecionados(new Set())
    } else {
      setSelecionados(new Set(materiaisFiltrados.map((m) => m.id)))
    }
  }

  function toggleSelecionado(id: number) {
    setSelecionados((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  async function executarAcaoLote(acao: 'inativar' | 'excluir') {
    if (selecionados.size === 0) return
    setProcessandoLote(true)

    try {
      const resp = await fetch(initialData.urls.api_lote, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          ids: Array.from(selecionados),
          acao,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast({ type: 'error', text: data.error || 'Erro ao executar ação em lote.' })
        return
      }

      if (Array.isArray(data.materiais)) {
        setMateriais(data.materiais)
      }
      setSelecionados(new Set())
      setConfirmandoExclusaoLote(false)
      setToast({
        type: data.tipo === 'warning' ? 'warning' : 'success',
        text: data.mensagem,
      })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação na ação em lote.' })
    } finally {
      setProcessandoLote(false)
    }
  }

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir('asc')
    }
  }

  function renderSortIcon(field: SortField) {
    if (sortField !== field) {
      return <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-rose-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-rose-600" />
    )
  }

  function limparFiltros() {
    setBusca('')
    setTipoFiltro('')
    setGrupoSankhyaFiltro('')
    setFornecedorFiltro('')
    setStatusFiltro('')
  }

  const labelFamiliaAtiva = useMemo(() => {
    if (!tipoFiltro) return ''
    return initialData.familias.find((f) => f.codigo === tipoFiltro)?.label || tipoFiltro
  }, [tipoFiltro, initialData.familias])

  const nomeFornecedorAtivo = useMemo(() => {
    if (!fornecedorFiltro) return ''
    return (
      initialData.fornecedores.find((f) => String(f.id) === fornecedorFiltro)?.nome ||
      fornecedorFiltro
    )
  }, [fornecedorFiltro, initialData.fornecedores])

  const totalBaseSidebar = useMemo(() => {
    return familiasComContagem.reduce((acc, f) => acc + f.total, 0)
  }, [familiasComContagem])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho Hero */}
      <header className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-rose-950 text-white">
        <div className="pointer-events-none absolute -right-20 -top-20 h-72 w-72 rounded-full border-[32px] border-rose-400/10" />
        <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-rose-400/30 bg-rose-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-rose-200">
                <span className="h-2 w-2 rounded-full bg-rose-400 shadow-[0_0_8px_#fb7185]" />
                Matérias-Primas &amp; Insumos • React
              </div>
              <h1 className="flex items-center gap-3 text-2xl font-bold tracking-tight sm:text-3xl">
                <Layers className="h-7 w-7 text-rose-400" />
                Catálogo de Materiais
              </h1>
              <p className="mt-1 text-sm text-slate-300">
                Gerencie condutores, isolações, fitas, resinas, vernizes, soldas, sensores, fornecedores e cotações.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={() => {
                  const url = tipoFiltro
                    ? `${initialData.urls.novo_painel}?tipo=${encodeURIComponent(tipoFiltro)}`
                    : initialData.urls.novo_painel
                  abrirPainelMaterial(url)
                }}
                className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-500"
              >
                <Plus className="h-4 w-4" />
                Novo Material
              </button>
              <a
                href={initialData.urls.portal_home}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/15"
              >
                <ArrowLeft className="h-4 w-4" />
                Voltar ao Portal
              </a>
            </div>
          </div>
        </div>
      </header>

      {/* Conteúdo Principal */}
      <main className="relative z-10 mx-auto -mt-10 max-w-[1440px] px-4 pb-12 sm:px-6 lg:px-8">
        {/* KPIs Dinâmicos */}
        <section className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Materiais Exibidos</span>
              <Package className="h-4 w-4 text-rose-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-2xl font-extrabold text-slate-900">
                {intFmt.format(kpis.total)}
              </span>
              {temFiltroAtivo && (
                <span className="text-xs font-medium text-slate-400">
                  de {intFmt.format(materiais.length)}
                </span>
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Materiais Ativos</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {intFmt.format(kpis.ativos)}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Famílias</span>
              <Layers className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {kpis.familiasUnicas}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-slate-500">
              <span>Fornecedores</span>
              <Building2 className="h-4 w-4 text-indigo-600" />
            </div>
            <div className="mt-2 text-2xl font-extrabold text-slate-900">
              {kpis.fornecedoresUnicos}
            </div>
          </div>
        </section>

        {/* Layout Sidebar + Tabela */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Sidebar de Famílias */}
          <aside className="lg:col-span-3 xl:col-span-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm lg:sticky lg:top-4">
              <div className="mb-2.5 flex items-center justify-between px-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Famílias
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-600">
                  {intFmt.format(totalBaseSidebar)}
                </span>
              </div>

              <nav className="flex flex-row gap-1.5 overflow-x-auto pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
                <button
                  type="button"
                  onClick={() => setTipoFiltro('')}
                  className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                    !tipoFiltro
                      ? 'bg-rose-600 text-white shadow-xs'
                      : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  <span>Todos os materiais</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      !tipoFiltro ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {intFmt.format(totalBaseSidebar)}
                  </span>
                </button>

                {familiasComContagem.map((fam) => {
                  const ativo = tipoFiltro === fam.codigo
                  return (
                    <button
                      key={fam.codigo}
                      type="button"
                      onClick={() => setTipoFiltro(ativo ? '' : fam.codigo)}
                      className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                        ativo
                          ? 'bg-rose-600 text-white shadow-xs'
                          : 'text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      <span className="truncate">{fam.label}</span>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${
                          ativo ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {fam.total}
                      </span>
                    </button>
                  )
                })}
              </nav>
            </div>
          </aside>

          {/* Área Principal */}
          <div className="space-y-4 lg:col-span-9 xl:col-span-10">
            {/* Barra de Filtros */}
            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
                <div className="md:col-span-4">
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Buscar por código Sankhya, nome, especificação ou fornecedor
                  </label>
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                    <input
                      ref={searchInputRef}
                      type="text"
                      value={busca}
                      onChange={(e) => setBusca(e.target.value)}
                      placeholder="Ex.: 20141, Nomex, Araldite... (/)"
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-8 text-sm text-slate-900 placeholder:text-slate-400 focus:border-rose-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-rose-500/20"
                    />
                    {busca && (
                      <button
                        type="button"
                        onClick={() => setBusca('')}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>

                <div className="md:col-span-3">
                  <CountFilterDropdown
                    label="Grupo Sankhya"
                    allLabel="Todos os grupos"
                    allCount={gruposSankhyaComContagem.total}
                    value={grupoSankhyaFiltro}
                    options={gruposSankhyaComContagem.options}
                    accent="rose"
                    onChange={setGrupoSankhyaFiltro}
                  />
                </div>

                <div className="md:col-span-2">
                  <CountFilterDropdown
                    label="Fornecedor"
                    allLabel="Todos"
                    allCount={fornecedoresComContagem.total}
                    value={fornecedorFiltro}
                    options={fornecedoresComContagem.options}
                    accent="rose"
                    onChange={setFornecedorFiltro}
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Status
                  </label>
                  <select
                    value={statusFiltro}
                    onChange={(e) => setStatusFiltro(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900 focus:border-rose-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-rose-500/20"
                  >
                    <option value="">Todos</option>
                    <option value="ativos">Somente Ativos</option>
                    <option value="inativos">Somente Inativos</option>
                  </select>
                </div>

                <div className="flex items-end md:col-span-1">
                  <button
                    type="button"
                    onClick={limparFiltros}
                    disabled={!temFiltroAtivo}
                    className="inline-flex w-full items-center justify-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45"
                    title="Limpar filtros"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {temFiltroAtivo && (
                <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                  <span className="text-xs font-medium text-slate-500">Filtros ativos:</span>
                  {tipoFiltro && (
                    <button
                      type="button"
                      onClick={() => setTipoFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                    >
                      Família: {labelFamiliaAtiva} <X className="h-3 w-3" />
                    </button>
                  )}
                  {grupoSankhyaFiltro && (
                    <button
                      type="button"
                      onClick={() => setGrupoSankhyaFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800 hover:bg-amber-100"
                    >
                      Sankhya: {grupoSankhyaFiltro} <X className="h-3 w-3" />
                    </button>
                  )}
                  {busca.trim() && (
                    <button
                      type="button"
                      onClick={() => setBusca('')}
                      className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                    >
                      Busca: “{busca.trim()}” <X className="h-3 w-3" />
                    </button>
                  )}
                  {fornecedorFiltro && (
                    <button
                      type="button"
                      onClick={() => setFornecedorFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                    >
                      Fornecedor: {nomeFornecedorAtivo} <X className="h-3 w-3" />
                    </button>
                  )}
                  {statusFiltro && (
                    <button
                      type="button"
                      onClick={() => setStatusFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                    >
                      Status: {statusFiltro} <X className="h-3 w-3" />
                    </button>
                  )}
                </div>
              )}
            </section>

            {/* Barra Contextual de Seleção em Lote */}
            {selecionados.size > 0 && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 shadow-xs">
                <span className="text-xs font-bold text-rose-900">
                  {selecionados.size} material(is) selecionado(s)
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={processandoLote}
                    onClick={() => executarAcaoLote('inativar')}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    <Ban className="h-3.5 w-3.5" />
                    Inativar Selecionados
                  </button>
                  <button
                    type="button"
                    disabled={processandoLote}
                    onClick={() => setConfirmandoExclusaoLote(true)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Excluir Selecionados
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelecionados(new Set())}
                    className="rounded-xl px-2 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    Desmarcar
                  </button>
                </div>
              </div>
            )}

            {/* Tabela */}
            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              {materiaisFiltrados.length === 0 ? (
                <div className="px-6 py-16 text-center">
                  <Package className="mx-auto h-10 w-10 text-slate-300" />
                  <h3 className="mt-3 text-base font-semibold text-slate-800">
                    Nenhum material encontrado
                  </h3>
                  <p className="mt-1 text-sm text-slate-500">
                    {temFiltroAtivo
                      ? 'Nenhum material corresponde aos filtros aplicados.'
                      : 'Cadastre o primeiro material clicando em "Novo Material".'}
                  </p>
                  {temFiltroAtivo && (
                    <button
                      type="button"
                      onClick={limparFiltros}
                      className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                    >
                      Limpar filtros
                    </button>
                  )}
                </div>
              ) : (
                <>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                      <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="w-10 px-4 py-3.5">
                            <input
                              type="checkbox"
                              checked={todosVisiveisSelecionados}
                              onChange={toggleSelecionarTodos}
                              className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                              title="Selecionar todos visíveis"
                            />
                          </th>
                          <th className="px-3 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('codigo_material')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Código {renderSortIcon('codigo_material')}
                            </button>
                          </th>
                          <th className="px-3 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Material {renderSortIcon('nome')}
                            </button>
                          </th>
                          <th className="px-3 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('tipo_display')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Família {renderSortIcon('tipo_display')}
                            </button>
                          </th>
                          <th className="px-3 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('fornecedor_nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Fornecedor {renderSortIcon('fornecedor_nome')}
                            </button>
                          </th>
                          <th className="px-3 py-3.5 text-right">
                            <button
                              type="button"
                              onClick={() => handleSort('preco')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Preço {renderSortIcon('preco')}
                            </button>
                          </th>
                          <th className="px-3 py-3.5">
                            <button
                              type="button"
                              onClick={() => handleSort('ativo')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Status {renderSortIcon('ativo')}
                            </button>
                          </th>
                          <th className="px-4 py-3.5 text-right">Ações</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {materiaisFiltrados.map((m) => (
                          <tr
                            key={m.id}
                            onClick={() => abrirPainelMaterial(m.painel_url)}
                            className={`cursor-pointer transition hover:bg-rose-50/40 ${
                              !m.ativo ? 'bg-slate-50/70 opacity-65' : ''
                            }`}
                          >
                            <td
                              className="px-4 py-3"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <input
                                type="checkbox"
                                checked={selecionados.has(m.id)}
                                onChange={() => toggleSelecionado(m.id)}
                                className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                              />
                            </td>
                            <td className="whitespace-nowrap px-3 py-3">
                              <span className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700">
                                {m.codigo_material || '—'}
                              </span>
                              {m.ncm && (
                                <div className="mt-1 font-mono text-[11px] text-slate-500">
                                  NCM: {m.ncm}
                                </div>
                              )}
                              {m.codigo_fornecedor && (
                                <div className="mt-0.5 font-mono text-[11px] text-slate-400">
                                  Ref: {m.codigo_fornecedor}
                                </div>
                              )}
                            </td>
                            <td className="max-w-[280px] px-3 py-3">
                              <div className="truncate font-semibold text-slate-900" title={m.nome}>
                                {m.nome}
                              </div>
                              {m.descricao && (
                                <div className="truncate text-xs text-slate-400" title={m.descricao}>
                                  {m.descricao}
                                </div>
                              )}
                            </td>
                            <td className="whitespace-nowrap px-3 py-3">
                              <span className="inline-flex rounded-md bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700 ring-1 ring-blue-200/70">
                                {m.tipo_display}
                              </span>
                              {m.grupo_sankhya_display && (
                                <div className="mt-1 text-[11px] font-medium text-amber-700">
                                  {m.grupo_sankhya_display}
                                </div>
                              )}
                            </td>
                            <td className="whitespace-nowrap px-3 py-3 text-xs text-slate-700">
                              {m.fornecedor_nome || '—'}
                            </td>
                            <td className="whitespace-nowrap px-3 py-3 text-right font-mono text-xs text-slate-700">
                              {m.preco !== null ? (
                                <>
                                  {currencyFmt.format(m.preco)}
                                  {m.unidade_preco && (
                                    <span className="text-slate-400"> / {m.unidade_preco}</span>
                                  )}
                                </>
                              ) : (
                                <span className="text-slate-400">—</span>
                              )}
                            </td>
                            <td className="whitespace-nowrap px-3 py-3">
                              {m.ativo ? (
                                <span className="inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
                                  Ativo
                                </span>
                              ) : (
                                <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-bold text-slate-500 ring-1 ring-slate-200">
                                  Inativo
                                </span>
                              )}
                            </td>
                            <td
                              className="whitespace-nowrap px-4 py-3 text-right"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <div className="inline-flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() => abrirPainelMaterial(m.painel_url)}
                                  className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                                  title="Visualizar"
                                >
                                  <Eye className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  type="button"
                                  onClick={() => abrirPainelMaterial(m.editar_painel_url)}
                                  className="rounded-lg border border-rose-200 bg-rose-50 p-1.5 text-rose-700 transition hover:bg-rose-600 hover:text-white"
                                  title="Editar"
                                >
                                  <Pencil className="h-3.5 w-3.5" />
                                </button>
                                <a
                                  href={m.remover_url}
                                  className="rounded-lg border border-slate-200 bg-white p-1.5 text-rose-600 transition hover:border-rose-300 hover:bg-rose-600 hover:text-white"
                                  title="Remover"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </a>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
                    <span>
                      Clique em qualquer material para abrir especificações e edição rápida no painel lateral.
                    </span>
                    <span className="font-medium text-slate-600">
                      {materiaisFiltrados.length} material(is)
                    </span>
                  </div>
                </>
              )}
            </section>
          </div>
        </div>
      </main>

      {/* Painel Lateral (Drawer) */}
      {drawerAberto && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-slate-900/55 backdrop-blur-[1px]"
          onClick={fecharDrawer}
        >
          <aside
            className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            {drawerCarregando ? (
              <div className="flex flex-1 flex-col items-center justify-center p-12 text-slate-500">
                <Loader2 className="h-8 w-8 animate-spin text-rose-600" />
                <span className="mt-3 text-sm font-medium">Carregando dados do material...</span>
              </div>
            ) : drawerErro ? (
              <div className="p-6">
                <div className="flex items-start justify-between gap-3">
                  <div className="rounded-xl bg-rose-50 p-4 text-sm font-semibold text-rose-700 ring-1 ring-rose-200">
                    {drawerErro}
                  </div>
                  <button
                    type="button"
                    onClick={fecharDrawer}
                    className="rounded-xl p-2 text-slate-400 hover:bg-slate-100"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
              </div>
            ) : (
              <div
                ref={drawerContentRef}
                className="mat-drawer-legacy"
                dangerouslySetInnerHTML={{ __html: drawerHtml }}
              />
            )}
          </aside>
        </div>
      )}

      {/* Modal de Confirmação de Exclusão em Lote */}
      {confirmandoExclusaoLote && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!processandoLote) setConfirmandoExclusaoLote(false)
          }}
        >
          <div
            className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-rose-600 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <AlertTriangle className="h-4 w-4" />
                Excluir em Lote
              </h2>
              <button
                type="button"
                disabled={processandoLote}
                onClick={() => setConfirmandoExclusaoLote(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="px-5 py-5 text-center">
              <p className="text-sm text-slate-600">
                Confirma a exclusão de{' '}
                <strong className="text-rose-600">{selecionados.size} material(is)</strong>?
              </p>
              <p className="mt-2 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
                Materiais vinculados a máquinas ou orçamentos serão preservados automaticamente.
              </p>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={processandoLote}
                onClick={() => setConfirmandoExclusaoLote(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={processandoLote}
                onClick={() => executarAcaoLote('excluir')}
                className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                {processandoLote ? 'Excluindo...' : 'Confirmar Exclusão'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-[70]">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success'
                ? 'bg-emerald-600'
                : toast.type === 'warning'
                ? 'bg-amber-600'
                : 'bg-rose-600'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <AlertTriangle className="h-4 w-4" />
            )}
            <span>{toast.text}</span>
          </div>
        </div>
      )}
    </div>
  )
}
