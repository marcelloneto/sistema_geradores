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
  ChevronLeft,
  ChevronRight,
  Eye,
  Layers,
  Loader2,
  Package,
  Pencil,
  Plus,
  Search,
  Settings,
  Trash2,
  X,
} from 'lucide-react'
import { CountFilterDropdown } from '../../components/CountFilterDropdown'
import { ConfiguracoesMateriaisModal } from './ConfiguracoesMateriaisModal'
import {
  adicionarNovaNormaCriada,
  adicionarNovaRoscaCriada,
  inicializarFormsetPrecosFornecedores,
  inicializarWidgetsMecanicos,
  lerConfigMecanica,
  recalcularMassaMecanica,
  selecionarNovaBitolaCriada,
} from './mecanicaDrawer'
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
const ITENS_POR_PAGINA = 25

function calcularPaginasVisiveis(paginaAtual: number, totalPaginas: number): Array<number | 'ellipsis'> {
  if (totalPaginas <= 7) {
    return Array.from({ length: totalPaginas }, (_, i) => i + 1)
  }
  const paginas: Array<number | 'ellipsis'> = [1]
  const inicio = Math.max(2, paginaAtual - 1)
  const fim = Math.min(totalPaginas - 1, paginaAtual + 1)
  if (inicio > 2) paginas.push('ellipsis')
  for (let p = inicio; p <= fim; p++) paginas.push(p)
  if (fim < totalPaginas - 1) paginas.push('ellipsis')
  paginas.push(totalPaginas)
  return paginas
}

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
  inicializarWidgetsMecanicos(container)
  inicializarFormsetPrecosFornecedores(container)
  if (window.initMultiFinalidades) {
    window.initMultiFinalidades(container)
  }
}

function materialTemFornecedor(m: MaterialItem, fornecedorIdStr: string): boolean {
  if (!fornecedorIdStr) return true
  const alvo = Number(fornecedorIdStr)
  if (Array.isArray(m.fornecedores_ids) && m.fornecedores_ids.length > 0) {
    return m.fornecedores_ids.includes(alvo)
  }
  return String(m.fornecedor_id ?? '') === fornecedorIdStr
}

function textoBuscaMaterial(m: MaterialItem): string {
  return [
    m.codigo_material,
    m.ncm,
    m.grupo_material,
    m.grupo_material_display,
    m.codigo_fornecedor,
    ...(m.referencias_fornecedores || []),
    m.nome,
    m.descricao,
    m.tipo_display,
    m.resumo_tecnico,
    m.fornecedor_nome,
    ...(m.fornecedores_nomes || []),
  ]
    .join(' ')
    .toLowerCase()
}

interface Props {
  initialData: MateriaisInitialData
}

export function MateriaisApp({ initialData }: Props) {
  const [materiais, setMateriais] = useState<MaterialItem[]>(initialData.materiais)
  const [busca, setBusca] = useState(initialData.filtros_iniciais.q || '')
  const [tipoFiltro, setTipoFiltro] = useState(initialData.filtros_iniciais.tipo || '')
  const [grupoMaterialFiltro, setGrupoMaterialFiltro] = useState('')
  const [fornecedorFiltro, setFornecedorFiltro] = useState(
    initialData.filtros_iniciais.fornecedor || ''
  )
  const [statusFiltro, setStatusFiltro] = useState(initialData.filtros_iniciais.status || '')

  const [sortField, setSortField] = useState<SortField>('nome')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')
  const [paginaAtual, setPaginaAtual] = useState(1)

  // Seleção em lote
  const [selecionados, setSelecionados] = useState<Set<number>>(new Set())
  const [confirmandoExclusaoLote, setConfirmandoExclusaoLote] = useState(false)
  const [processandoLote, setProcessandoLote] = useState(false)

  // Painel Lateral (Drawer) — carrega os formulários especializados do Django
  const [drawerAberto, setDrawerAberto] = useState(false)
  const [drawerCarregando, setDrawerCarregando] = useState(false)
  const [drawerHtml, setDrawerHtml] = useState('')
  const [drawerErro, setDrawerErro] = useState<string | null>(null)

  // Modal de Configurações do Catálogo (bitolas, ligas, normas, opções, regras)
  const [modalConfigAberto, setModalConfigAberto] = useState(false)

  // Pop-up rápido de criação de Liga Metálica
  const [modalLigaAberto, setModalLigaAberto] = useState(false)
  const [ligaCodigo, setLigaCodigo] = useState('')
  const [ligaNome, setLigaNome] = useState('')
  const [ligaSigla, setLigaSigla] = useState('')
  const [ligaDensidade, setLigaDensidade] = useState('7850.00')
  const [ligaAliases, setLigaAliases] = useState('')
  const [ligaErro, setLigaErro] = useState<string | null>(null)
  const [salvandoLiga, setSalvandoLiga] = useState(false)

  // Pop-up rápido de criação de Bitola Comercial (Chapa, Barra Chata, Cantoneira, Tubo/Perfil)
  const [modalBitolaAberto, setModalBitolaAberto] = useState(false)
  const [bitolaTipo, setBitolaTipo] = useState('')
  const [bitolaTipoAbas, setBitolaTipoAbas] = useState('iguais')
  const [bitolaFormato, setBitolaFormato] = useState('')
  const [bitolaRotulo, setBitolaRotulo] = useState('')
  const [bitolaRotuloEditado, setBitolaRotuloEditado] = useState(false)
  const [bitolaEspessura, setBitolaEspessura] = useState('')
  const [bitolaLargura, setBitolaLargura] = useState('')
  const [bitolaAbaB, setBitolaAbaB] = useState('')
  const [bitolaAltura, setBitolaAltura] = useState('')
  const [bitolaDiametro, setBitolaDiametro] = useState('')
  const [bitolaErro, setBitolaErro] = useState<string | null>(null)
  const [salvandoBitola, setSalvandoBitola] = useState(false)

  // Pop-up rápido de criação de Opção Técnica (Rosca, Isolação, Substrato, Base Química, Subtipo)
  const [modalOpcaoAberto, setModalOpcaoAberto] = useState(false)
  const [opcaoGrupo, setOpcaoGrupo] = useState('')
  const [opcaoTitulo, setOpcaoTitulo] = useState('')
  const [opcaoPlaceholder, setOpcaoPlaceholder] = useState('')
  const [opcaoSelectId, setOpcaoSelectId] = useState('')
  const [opcaoSistemaRosca, setOpcaoSistemaRosca] = useState('')
  const [opcaoNome, setOpcaoNome] = useState('')
  const [opcaoErro, setOpcaoErro] = useState<string | null>(null)
  const [salvandoOpcao, setSalvandoOpcao] = useState(false)

  // Pop-up rápido de criação de Norma Técnica (Fixador)
  const [modalNormaAberto, setModalNormaAberto] = useState(false)
  const [normaCodigo, setNormaCodigo] = useState('')
  const [normaOrgao, setNormaOrgao] = useState('DIN')
  const [normaDescricao, setNormaDescricao] = useState('')
  const [normaErro, setNormaErro] = useState<string | null>(null)
  const [salvandoNorma, setSalvandoNorma] = useState(false)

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

      if (target.closest('[data-abrir-modal-liga]')) {
        e.preventDefault()
        setLigaCodigo('')
        setLigaNome('')
        setLigaSigla('')
        setLigaDensidade('7850.00')
        setLigaAliases('')
        setLigaErro(null)
        setModalLigaAberto(true)
        return
      }

      if (target.closest('[data-abrir-modal-bitola]')) {
        e.preventDefault()
        const cfg = lerConfigMecanica(container!)
        const tipo = cfg?.tipo_material || ''
        const tipoAbas = container!.querySelector<HTMLSelectElement>('#id_tipo_abas')?.value || 'iguais'
        const formato = container!.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
        setBitolaTipo(tipo)
        setBitolaTipoAbas(tipoAbas)
        setBitolaFormato(formato)
        setBitolaRotulo('')
        setBitolaRotuloEditado(false)
        setBitolaEspessura('')
        setBitolaLargura('')
        setBitolaAbaB('')
        setBitolaAltura('')
        setBitolaDiametro('')
        setBitolaErro(null)
        setModalBitolaAberto(true)
        return
      }

      if (target.closest('[data-abrir-modal-rosca]')) {
        e.preventDefault()
        const sis = container!.querySelector<HTMLSelectElement>('#fix-cascata-sistema')?.value || 'metrico'
        setOpcaoGrupo(sis === 'polegada' ? 'rosca_polegada' : 'rosca_metrica')
        setOpcaoTitulo(sis === 'polegada' ? 'Nova Rosca em Polegada' : 'Nova Rosca Métrica')
        setOpcaoPlaceholder(sis === 'polegada' ? 'Ex.: 9/16" UNC' : 'Ex.: M14')
        setOpcaoSelectId('')
        setOpcaoSistemaRosca(sis)
        setOpcaoNome('')
        setOpcaoErro(null)
        setModalOpcaoAberto(true)
        return
      }

      if (target.closest('[data-abrir-modal-norma]')) {
        e.preventDefault()
        setNormaCodigo('')
        setNormaOrgao('DIN')
        setNormaDescricao('')
        setNormaErro(null)
        setModalNormaAberto(true)
        return
      }

      const btnOpcao = target.closest<HTMLElement>('[data-abrir-modal-opcao-grupo]')
      if (btnOpcao) {
        e.preventDefault()
        setOpcaoGrupo(btnOpcao.getAttribute('data-abrir-modal-opcao-grupo') || '')
        setOpcaoTitulo(btnOpcao.getAttribute('data-opcao-titulo') || 'Nova Opção Técnica')
        setOpcaoPlaceholder(btnOpcao.getAttribute('data-opcao-placeholder') || 'Digite o nome da opção...')
        setOpcaoSelectId(btnOpcao.getAttribute('data-opcao-select-id') || '')
        setOpcaoSistemaRosca('')
        setOpcaoNome('')
        setOpcaoErro(null)
        setModalOpcaoAberto(true)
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

  // Contagens por tipo para a sidebar
  const familiasComContagem = useMemo(() => {
    const mapa: Record<string, number> = {}
    materiais.forEach((m) => {
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return
      mapa[m.tipo_material] = (mapa[m.tipo_material] || 0) + 1
    })
    return initialData.familias.map((f) => ({
      ...f,
      total: mapa[f.codigo] || 0,
    }))
  }, [materiais, statusFiltro, grupoMaterialFiltro, fornecedorFiltro, initialData.familias])

  // Famílias de material com contagem dinâmica
  const gruposMateriaisComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo && !textoBuscaMaterial(m).includes(termo)) return

      total += 1
      if (m.grupo_material) {
        const cur = mapa.get(m.grupo_material)
        if (cur) cur.count += 1
        else
          mapa.set(m.grupo_material, {
            label: m.grupo_material_display || m.grupo_material,
            count: 1,
          })
      }
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, fornecedorFiltro, statusFiltro, busca])

  // Fornecedores com contagem dinâmica (considerando todos os fornecedores vinculados ao material)
  const fornecedoresComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo && !textoBuscaMaterial(m).includes(termo)) return

      total += 1
      const ids = m.fornecedores_ids && m.fornecedores_ids.length > 0
        ? m.fornecedores_ids
        : (m.fornecedor_id ? [m.fornecedor_id] : [])
      const nomes = m.fornecedores_nomes && m.fornecedores_nomes.length > 0
        ? m.fornecedores_nomes
        : (m.fornecedor_nome ? [m.fornecedor_nome] : [])

      ids.forEach((fid, idx) => {
        const idStr = String(fid)
        const nome = nomes[idx] || initialData.fornecedores.find((f) => f.id === fid)?.nome || `#${fid}`
        const cur = mapa.get(idStr)
        if (cur) cur.count += 1
        else mapa.set(idStr, { label: nome, count: 1 })
      })
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, grupoMaterialFiltro, statusFiltro, busca, initialData.fornecedores])

  // Filtragem + Ordenação
  const materiaisFiltrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtrados = materiais.filter((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return false
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return false
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return false
      if (statusFiltro === 'ativos' && !m.ativo) return false
      if (statusFiltro === 'inativos' && m.ativo) return false
      if (!termo) return true

      return textoBuscaMaterial(m).includes(termo)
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
  }, [materiais, busca, tipoFiltro, grupoMaterialFiltro, fornecedorFiltro, statusFiltro, sortField, sortDir])

  // KPIs dinâmicos
  const kpis = useMemo(() => {
    const ativos = materiaisFiltrados.filter((m) => m.ativo).length
    const familiasUnicas = new Set(materiaisFiltrados.map((m) => m.tipo_material)).size
    const fornSet = new Set<number>()
    materiaisFiltrados.forEach((m) => {
      if (Array.isArray(m.fornecedores_ids) && m.fornecedores_ids.length > 0) {
        m.fornecedores_ids.forEach((id) => fornSet.add(id))
      } else if (m.fornecedor_id) {
        fornSet.add(m.fornecedor_id)
      }
    })
    return {
      total: materiaisFiltrados.length,
      ativos,
      familiasUnicas,
      fornecedoresUnicos: fornSet.size,
    }
  }, [materiaisFiltrados])

  // Reseta para página 1 quando filtros ou ordenação mudam
  useEffect(() => {
    setPaginaAtual(1)
  }, [busca, tipoFiltro, grupoMaterialFiltro, fornecedorFiltro, statusFiltro, sortField, sortDir])

  const totalPaginas = Math.max(1, Math.ceil(materiaisFiltrados.length / ITENS_POR_PAGINA))
  const paginaSegura = Math.min(paginaAtual, totalPaginas)

  const materiaisPaginados = useMemo(() => {
    const inicio = (paginaSegura - 1) * ITENS_POR_PAGINA
    return materiaisFiltrados.slice(inicio, inicio + ITENS_POR_PAGINA)
  }, [materiaisFiltrados, paginaSegura])

  const paginasVisiveis = useMemo(
    () => calcularPaginasVisiveis(paginaSegura, totalPaginas),
    [paginaSegura, totalPaginas]
  )

  const indiceInicio = materiaisFiltrados.length === 0 ? 0 : (paginaSegura - 1) * ITENS_POR_PAGINA + 1
  const indiceFim = Math.min(paginaSegura * ITENS_POR_PAGINA, materiaisFiltrados.length)

  const temFiltroAtivo = Boolean(
    busca.trim() || tipoFiltro || grupoMaterialFiltro || fornecedorFiltro || statusFiltro
  )

  const todosVisiveisSelecionados =
    materiaisPaginados.length > 0 && materiaisPaginados.every((m) => selecionados.has(m.id))

  function toggleSelecionarTodos() {
    if (todosVisiveisSelecionados) {
      setSelecionados((prev) => {
        const next = new Set(prev)
        materiaisPaginados.forEach((m) => next.delete(m.id))
        return next
      })
    } else {
      setSelecionados((prev) => {
        const next = new Set(prev)
        materiaisPaginados.forEach((m) => next.add(m.id))
        return next
      })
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
    setGrupoMaterialFiltro('')
    setFornecedorFiltro('')
    setStatusFiltro('')
  }

  const labelFamiliaAtiva = useMemo(() => {
    if (!tipoFiltro) return ''
    return initialData.familias.find((f) => f.codigo === tipoFiltro)?.label || tipoFiltro
  }, [tipoFiltro, initialData.familias])

  const labelGrupoMaterialAtivo = useMemo(() => {
    if (!grupoMaterialFiltro) return ''
  return (
      initialData.grupos_materiais?.find((g) => g.codigo === grupoMaterialFiltro)?.label ||
      gruposMateriaisComContagem.options.find((g) => g.value === grupoMaterialFiltro)?.label ||
      grupoMaterialFiltro
    )
  }, [grupoMaterialFiltro, initialData.grupos_materiais, gruposMateriaisComContagem.options])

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


  function sugerirRotuloBitola(
    tipo: string,
    tipoAbas: string,
    formato: string,
    vals: { esp: string; larg: string; abaB: string; alt: string; diam: string }
  ): string {
    const fmt = (s: string) => {
      const n = parseFloat(s.replace(',', '.'))
      if (!Number.isFinite(n) || n <= 0) return ''
      return Number(n.toFixed(3)).toString().replace('.', ',')
    }
    const e = fmt(vals.esp)
    const l = fmt(vals.larg)
    const ab = fmt(vals.abaB)
    const h = fmt(vals.alt)
    const d = fmt(vals.diam)

    if (tipo === 'chapa') return e ? `${e} mm` : ''
    if (tipo === 'barra_chata') return l && e ? `${l} × ${e} mm` : ''
    if (tipo === 'cantoneira') {
      if (tipoAbas === 'desiguais') return l && ab && e ? `${l} × ${ab} × ${e} mm` : ''
      return l && e ? `${l} × ${e} mm` : ''
    }
    if (tipo === 'tubo_perfil') {
      if (formato === 'barra_redonda') return d ? `Ø ${d} mm` : ''
      if (formato === 'tubo_redondo') return d && e ? `Ø ${d} × ${e} mm` : ''
      if (formato === 'barra_quadrada') return h ? `${h} × ${h} mm` : ''
      if (formato === 'tubo_quadrado') return h && e ? `${h} × ${h} × ${e} mm` : ''
      if (h && l && e) return `${h} × ${l} × ${e} mm`
      if (h && l) return `${h} × ${l} mm`
    }
    return ''
  }

  function atualizarDimBitolaModal(
    patch: Partial<{ esp: string; larg: string; abaB: string; alt: string; diam: string }>
  ) {
    const next = {
      esp: patch.esp ?? bitolaEspessura,
      larg: patch.larg ?? bitolaLargura,
      abaB: patch.abaB ?? bitolaAbaB,
      alt: patch.alt ?? bitolaAltura,
      diam: patch.diam ?? bitolaDiametro,
    }
    if (patch.esp !== undefined) setBitolaEspessura(patch.esp)
    if (patch.larg !== undefined) setBitolaLargura(patch.larg)
    if (patch.abaB !== undefined) setBitolaAbaB(patch.abaB)
    if (patch.alt !== undefined) setBitolaAltura(patch.alt)
    if (patch.diam !== undefined) setBitolaDiametro(patch.diam)
    if (!bitolaRotuloEditado) {
      setBitolaRotulo(sugerirRotuloBitola(bitolaTipo, bitolaTipoAbas, bitolaFormato, next))
    }
  }

  async function salvarNovaBitolaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_bitola || '/materiais/api/bitolas/criar/'

    setSalvandoBitola(true)
    setBitolaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tipo_material: bitolaTipo,
          tipo_abas: bitolaTipoAbas,
          formato: bitolaFormato,
          rotulo: bitolaRotulo,
          espessura_mm: bitolaEspessura,
          largura_mm: bitolaLargura,
          aba_b_mm: bitolaAbaB,
          altura_mm: bitolaAltura,
          diametro_externo_mm: bitolaDiametro,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setBitolaErro(data.error || 'Não foi possível cadastrar a bitola.')
        return
      }

      if (container && data.bitola) {
        selecionarNovaBitolaCriada(container, data.bitola)
      }
      setModalBitolaAberto(false)
      setToast({ type: 'success', text: `Bitola '${data.bitola.rotulo}' cadastrada e selecionada.` })
    } catch {
      setBitolaErro('Erro de comunicação ao cadastrar a bitola.')
    } finally {
      setSalvandoBitola(false)
    }
  }

  async function salvarNovaOpcaoRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_opcao_tecnica || '/materiais/api/opcoes-tecnicas/criar/'

    setSalvandoOpcao(true)
    setOpcaoErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          grupo: opcaoGrupo,
          nome: opcaoNome,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setOpcaoErro(data.error || 'Não foi possível cadastrar a opção.')
        return
      }

      const nova = data.opcao
      if (container && nova) {
        if (opcaoSistemaRosca) {
          adicionarNovaRoscaCriada(container, opcaoSistemaRosca, nova.nome)
        } else if (opcaoSelectId) {
          const sel = container.querySelector<HTMLSelectElement>(`#${opcaoSelectId}`)
          if (sel) {
            sel.add(new Option(nova.nome, nova.codigo, true, true))
            sel.value = nova.codigo
          }
        }
      }
      setModalOpcaoAberto(false)
      setToast({ type: 'success', text: `Opção '${nova.nome}' cadastrada e selecionada.` })
    } catch {
      setOpcaoErro('Erro de comunicação ao cadastrar a opção.')
    } finally {
      setSalvandoOpcao(false)
    }
  }

  async function salvarNovaNormaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_norma || '/materiais/api/normas/criar/'

    setSalvandoNorma(true)
    setNormaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          codigo: normaCodigo,
          orgao: normaOrgao,
          categoria_lm: 'fixador',
          descricao: normaDescricao,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setNormaErro(data.error || 'Não foi possível cadastrar a norma.')
        return
      }

      if (container && data.norma) {
        adicionarNovaNormaCriada(container, data.norma)
      }
      setModalNormaAberto(false)
      setToast({ type: 'success', text: `Norma '${data.norma.codigo}' cadastrada e selecionada.` })
    } catch {
      setNormaErro('Erro de comunicação ao cadastrar a norma.')
    } finally {
      setSalvandoNorma(false)
    }
  }

  async function salvarNovaLigaRapida() {
    const container = drawerContentRef.current
    const cfg = container ? lerConfigMecanica(container) : null
    const url = cfg?.url_criar_liga || '/materiais/api/ligas/criar/'

    setSalvandoLiga(true)
    setLigaErro(null)
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          codigo: ligaCodigo,
          nome: ligaNome,
          sigla_codigo: ligaSigla,
          densidade_kg_m3: ligaDensidade,
          aliases: ligaAliases,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setLigaErro(data.error || 'Não foi possível cadastrar a liga.')
        return
      }

      const nova = data.liga
      if (container && nova) {
        const selLiga = container.querySelector<HTMLSelectElement>('#id_liga_metalica')
        if (selLiga) {
          selLiga.add(new Option(nova.nome, nova.codigo, true, true))
          selLiga.value = nova.codigo
        }
        const scriptCfg = container.querySelector<HTMLScriptElement>('#mat-config-mecanica')
        if (scriptCfg && cfg) {
          cfg.densidades_ligas[nova.codigo] = Number(nova.densidade_kg_m3)
          scriptCfg.textContent = JSON.stringify(cfg)
        }
        const inpDens = container.querySelector<HTMLInputElement>('#id_densidade_kg_m3')
        if (inpDens) {
          inpDens.value = Number(nova.densidade_kg_m3).toFixed(2)
        }
        recalcularMassaMecanica(container)
      }

      setModalLigaAberto(false)
      setToast({ type: 'success', text: `Liga '${nova.nome}' cadastrada e selecionada.` })
    } catch {
      setLigaErro('Erro de comunicação ao cadastrar a liga.')
    } finally {
      setSalvandoLiga(false)
    }
  }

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
                onClick={() => setModalConfigAberto(true)}
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2.5 text-sm font-semibold text-white transition hover:bg-white/20"
                title="Configurações de Materiais (Bitolas, Ligas, Normas e Opções)"
              >
                <Settings className="h-4 w-4" />
                <span className="hidden sm:inline">Configurações</span>
              </button>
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
              <span>Tipos</span>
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
          {/* Sidebar de Tipos */}
          <aside className="lg:col-span-3 xl:col-span-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm lg:sticky lg:top-4">
              <div className="mb-2.5 flex items-center justify-between px-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Tipos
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
                    Buscar por código, nome, especificação ou fornecedor
                  </label>
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                    <input
                      ref={searchInputRef}
                      type="text"
                      value={busca}
                      onChange={(e) => setBusca(e.target.value)}
                      placeholder="Ex.: FIX-PA-M12, CHAPA, Nomex... (/)"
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
                    label="Família"
                    allLabel="Todas as famílias"
                    allCount={gruposMateriaisComContagem.total}
                    value={grupoMaterialFiltro}
                    options={gruposMateriaisComContagem.options}
                    accent="rose"
                    onChange={setGrupoMaterialFiltro}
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
                      Tipo: {labelFamiliaAtiva} <X className="h-3 w-3" />
                    </button>
                  )}
                  {grupoMaterialFiltro && (
                    <button
                      type="button"
                      onClick={() => setGrupoMaterialFiltro('')}
                      className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800 hover:bg-amber-100"
                    >
                      Família: {labelGrupoMaterialAtivo} <X className="h-3 w-3" />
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
                    <table className="w-full divide-y divide-slate-200 text-left text-sm">
                      <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="w-9 px-3 py-3">
                            <input
                              type="checkbox"
                              checked={todosVisiveisSelecionados}
                              onChange={toggleSelecionarTodos}
                              className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                              title="Selecionar todos desta página"
                            />
                          </th>
                          <th className="px-2.5 py-3">
                            <button
                              type="button"
                              onClick={() => handleSort('codigo_material')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Código {renderSortIcon('codigo_material')}
                            </button>
                          </th>
                          <th className="px-2.5 py-3">
                            <button
                              type="button"
                              onClick={() => handleSort('nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Material {renderSortIcon('nome')}
                            </button>
                          </th>
                          <th className="px-2.5 py-3">
                            <button
                              type="button"
                              onClick={() => handleSort('tipo_display')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Tipo / Família {renderSortIcon('tipo_display')}
                            </button>
                          </th>
                          <th className="px-2.5 py-3">
                            <button
                              type="button"
                              onClick={() => handleSort('fornecedor_nome')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Fornecedor {renderSortIcon('fornecedor_nome')}
                            </button>
                          </th>
                          <th className="px-2.5 py-3 text-right">
                            <button
                              type="button"
                              onClick={() => handleSort('preco')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Preço {renderSortIcon('preco')}
                            </button>
                          </th>
                          <th className="px-2.5 py-3">
                            <button
                              type="button"
                              onClick={() => handleSort('ativo')}
                              className="inline-flex items-center gap-1 hover:text-slate-900"
                            >
                              Status {renderSortIcon('ativo')}
                            </button>
                          </th>
                          <th className="sticky right-0 bg-slate-50 px-3 py-3 text-right shadow-[-6px_0_8px_-6px_rgba(15,23,42,0.12)]">
                            Ações
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {materiaisPaginados.map((m) => (
                          <tr
                            key={m.id}
                            onClick={() => abrirPainelMaterial(m.painel_url)}
                            className={`group cursor-pointer transition hover:bg-rose-50/40 ${
                              !m.ativo ? 'bg-slate-50/70 opacity-65' : ''
                            }`}
                          >
                            <td
                              className="px-3 py-2.5"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <input
                                type="checkbox"
                                checked={selecionados.has(m.id)}
                                onChange={() => toggleSelecionado(m.id)}
                                className="h-4 w-4 rounded border-slate-300 accent-rose-600"
                              />
                            </td>
                            <td className="max-w-[140px] whitespace-nowrap px-2.5 py-2.5">
                              <span
                                className="inline-block max-w-full truncate rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-xs font-semibold text-slate-700"
                                title={m.codigo_material || ''}
                              >
                                {m.codigo_material || '—'}
                              </span>
                              {m.ncm && (
                                <div className="mt-1 truncate font-mono text-[11px] text-slate-500">
                                  NCM: {m.ncm}
                                </div>
                              )}
                              {m.codigo_fornecedor && (
                                <div
                                  className="mt-0.5 truncate font-mono text-[11px] text-slate-400"
                                  title={m.codigo_fornecedor}
                                >
                                  Ref: {m.codigo_fornecedor}
                                </div>
                              )}
                            </td>
                            <td className="max-w-[240px] px-2.5 py-2.5">
                              <div className="truncate font-semibold text-slate-900" title={m.nome}>
                                {m.nome}
                              </div>
                              {m.descricao && (
                                <div className="truncate text-xs text-slate-400" title={m.descricao}>
                                  {m.descricao}
                                </div>
                              )}
                            </td>
                            <td className="max-w-[170px] px-2.5 py-2.5">
                              <span
                                className="inline-block max-w-full truncate rounded-md bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700 ring-1 ring-blue-200/70"
                                title={m.tipo_display}
                              >
                                {m.tipo_display}
                              </span>
                              {m.grupo_material_display && (
                                <div
                                  className="mt-1 truncate text-[11px] font-medium text-amber-700"
                                  title={m.grupo_material_display}
                                >
                                  {m.grupo_material_display}
                                </div>
                              )}
                            </td>
                            <td
                              className="max-w-[175px] px-2.5 py-2.5 text-xs text-slate-700"
                              title={(m.fornecedores_nomes && m.fornecedores_nomes.length > 0 ? m.fornecedores_nomes.join(', ') : m.fornecedor_nome) || ''}
                            >
                              <div className="flex items-center gap-1.5">
                                <span className="truncate font-medium text-slate-700">
                                  {m.fornecedor_nome || '—'}
                                </span>
                                {(m.total_fornecedores ?? 0) > 1 && (
                                  <span
                                    className="shrink-0 rounded-full bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700 ring-1 ring-indigo-200"
                                    title={`${m.total_fornecedores} fornecedores ativos: ${(m.fornecedores_nomes || []).join(', ')}`}
                                  >
                                    +{(m.total_fornecedores ?? 0) - 1}
                                  </span>
                                )}
                              </div>
                              {(m.total_fornecedores ?? 0) > 0 ? (
                                <div className="mt-0.5 text-[10px] text-slate-400">
                                  {m.total_fornecedores === 1
                                    ? '1 fornecedor'
                                    : `${m.total_fornecedores} fornecedores`}
                                  {(m.total_cotacoes ?? 0) > (m.total_fornecedores ?? 0) &&
                                    ` (${m.total_cotacoes} cot.)`}
                                </div>
                              ) : (m.total_cotacoes ?? 0) > 0 ? (
                                <div className="mt-0.5 text-[10px] text-slate-400">
                                  {m.total_cotacoes} cotação(ões)
                                </div>
                              ) : null}
                            </td>
                            <td className="whitespace-nowrap px-2.5 py-2.5 text-right font-mono text-xs text-slate-700">
                              {m.preco !== null ? (
                                <div>
                                  <div>
                                    {currencyFmt.format(m.preco)}
                                    {m.unidade_preco && (
                                      <span className="text-slate-400"> / {m.unidade_preco}</span>
                                    )}
                                  </div>
                                  {m.data_cotacao && (
                                    <div className="mt-0.5 font-sans text-[10px] text-slate-400">
                                      Cot. {m.data_cotacao}
                                    </div>
                                  )}
                                </div>
                              ) : (
                                <span className="text-slate-400">—</span>
                              )}
                            </td>
                            <td className="whitespace-nowrap px-2.5 py-2.5">
                              {m.ativo ? (
                                <span className="inline-flex rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-bold text-emerald-700 ring-1 ring-emerald-200">
                                  Ativo
                                </span>
                              ) : (
                                <span className="inline-flex rounded-full bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-500 ring-1 ring-slate-200">
                                  Inativo
                                </span>
                              )}
                            </td>
                            <td
                              className="sticky right-0 whitespace-nowrap bg-white px-3 py-2.5 text-right shadow-[-6px_0_8px_-6px_rgba(15,23,42,0.10)] group-hover:bg-rose-50/40"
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

                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
                    <span className="font-medium text-slate-600">
                      Mostrando {intFmt.format(indiceInicio)}–{intFmt.format(indiceFim)} de{' '}
                      {intFmt.format(materiaisFiltrados.length)} material(is) • Página {paginaSegura} de{' '}
                      {totalPaginas}
                    </span>

                    {totalPaginas > 1 && (
                      <nav className="flex flex-wrap items-center gap-1" aria-label="Paginação">
                        <button
                          type="button"
                          disabled={paginaSegura <= 1}
                          onClick={() => setPaginaAtual((p) => Math.max(1, p - 1))}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          <ChevronLeft className="h-3.5 w-3.5" />
                          Anterior
                        </button>

                        {paginasVisiveis.map((item, idx) =>
                          item === 'ellipsis' ? (
                            <span key={`el-${idx}`} className="px-1.5 text-slate-400">
                              …
                            </span>
                          ) : (
                            <button
                              key={item}
                              type="button"
                              onClick={() => setPaginaAtual(item)}
                              className={`min-w-[30px] rounded-lg px-2 py-1.5 text-xs font-semibold transition ${
                                item === paginaSegura
                                  ? 'bg-rose-600 text-white shadow-xs'
                                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
                              }`}
                            >
                              {item}
                            </button>
                          )
                        )}

                        <button
                          type="button"
                          disabled={paginaSegura >= totalPaginas}
                          onClick={() => setPaginaAtual((p) => Math.min(totalPaginas, p + 1))}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-45"
                        >
                          Próxima
                          <ChevronRight className="h-3.5 w-3.5" />
                        </button>
                      </nav>
                    )}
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

      {/* Pop-up de Criação Rápida de Liga Metálica */}
      {modalLigaAberto && (
        <div
          className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!salvandoLiga) setModalLigaAberto(false)
          }}
        >
          <div
            className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <Plus className="h-4 w-4 text-rose-400" />
                Cadastrar Nova Liga Metálica
              </h2>
              <button
                type="button"
                disabled={salvandoLiga}
                onClick={() => setModalLigaAberto(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 px-5 py-4">
              {ligaErro && (
                <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
                  {ligaErro}
                </div>
              )}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Código da Liga <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={ligaCodigo}
                    onChange={(e) => setLigaCodigo(e.target.value)}
                    placeholder="Ex.: AISI 410"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Sigla no Código
                  </label>
                  <input
                    type="text"
                    value={ligaSigla}
                    onChange={(e) => setLigaSigla(e.target.value)}
                    placeholder="Ex.: 410"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Nome de Exibição
                </label>
                <input
                  type="text"
                  value={ligaNome}
                  onChange={(e) => setLigaNome(e.target.value)}
                  placeholder="Ex.: Aço Inox AISI 410"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Densidade (kg/m³) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={ligaDensidade}
                    onChange={(e) => setLigaDensidade(e.target.value)}
                    placeholder="7850.00"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Sinônimos PDF (opcional)
                  </label>
                  <input
                    type="text"
                    value={ligaAliases}
                    onChange={(e) => setLigaAliases(e.target.value)}
                    placeholder="Ex.: 410,INOX 410"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              </div>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={salvandoLiga}
                onClick={() => setModalLigaAberto(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={salvandoLiga}
                onClick={salvarNovaLigaRapida}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                {salvandoLiga ? 'Salvando...' : 'Criar Liga'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pop-up de Criação Rápida de Bitola Comercial */}
      {modalBitolaAberto && (
        <div
          className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!salvandoBitola) setModalBitolaAberto(false)
          }}
        >
          <div
            className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <Plus className="h-4 w-4 text-rose-400" />
                Cadastrar Nova Bitola Comercial
              </h2>
              <button
                type="button"
                disabled={salvandoBitola}
                onClick={() => setModalBitolaAberto(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 px-5 py-4">
              {bitolaErro && (
                <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
                  {bitolaErro}
                </div>
              )}

              {bitolaTipo === 'chapa' && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Espessura (mm) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={bitolaEspessura}
                    onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                    placeholder="Ex.: 6,35"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
              )}

              {bitolaTipo === 'barra_chata' && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Largura (mm) <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      value={bitolaLargura}
                      onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                      placeholder="Ex.: 50,8"
                      className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Espessura (mm) <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      value={bitolaEspessura}
                      onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                      placeholder="Ex.: 6,35"
                      className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                    />
                  </div>
                </div>
              )}

              {bitolaTipo === 'cantoneira' && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      {bitolaTipoAbas === 'desiguais' ? 'Aba A (mm)' : 'Aba (mm)'}{' '}
                      <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      value={bitolaLargura}
                      onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                      placeholder="Ex.: 63,5"
                      className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                    />
                  </div>
                  {bitolaTipoAbas === 'desiguais' && (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600">
                        Aba B (mm) <span className="text-rose-600">*</span>
                      </label>
                      <input
                        type="text"
                        value={bitolaAbaB}
                        onChange={(e) => atualizarDimBitolaModal({ abaB: e.target.value })}
                        placeholder="Ex.: 50,8"
                        className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                      />
                    </div>
                  )}
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Espessura (mm) <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      value={bitolaEspessura}
                      onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                      placeholder="Ex.: 6,35"
                      className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                    />
                  </div>
                </div>
              )}

              {bitolaTipo === 'tubo_perfil' && (
                <div className="grid grid-cols-2 gap-3">
                  {['tubo_redondo', 'barra_redonda'].includes(bitolaFormato) && (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600">
                        Diâmetro Externo (mm) <span className="text-rose-600">*</span>
                      </label>
                      <input
                        type="text"
                        value={bitolaDiametro}
                        onChange={(e) => atualizarDimBitolaModal({ diam: e.target.value })}
                        placeholder="Ex.: 50,8"
                        className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                      />
                    </div>
                  )}
                  {!['tubo_redondo', 'barra_redonda'].includes(bitolaFormato) && (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600">
                        {['tubo_quadrado', 'barra_quadrada'].includes(bitolaFormato)
                          ? 'Lado (mm)'
                          : 'Altura (mm)'}{' '}
                        <span className="text-rose-600">*</span>
                      </label>
                      <input
                        type="text"
                        value={bitolaAltura}
                        onChange={(e) => atualizarDimBitolaModal({ alt: e.target.value })}
                        placeholder="Ex.: 50"
                        className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                      />
                    </div>
                  )}
                  {['tubo_retangular', 'perfil_u', 'perfil_i', 'outro', ''].includes(bitolaFormato) && (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600">
                        Largura (mm) <span className="text-rose-600">*</span>
                      </label>
                      <input
                        type="text"
                        value={bitolaLargura}
                        onChange={(e) => atualizarDimBitolaModal({ larg: e.target.value })}
                        placeholder="Ex.: 30"
                        className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                      />
                    </div>
                  )}
                  {!['barra_redonda', 'barra_quadrada'].includes(bitolaFormato) && (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600">
                        Espessura Parede (mm) <span className="text-rose-600">*</span>
                      </label>
                      <input
                        type="text"
                        value={bitolaEspessura}
                        onChange={(e) => atualizarDimBitolaModal({ esp: e.target.value })}
                        placeholder="Ex.: 3,0"
                        className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                      />
                    </div>
                  )}
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Rótulo Comercial (exibição na lista)
                </label>
                <input
                  type="text"
                  value={bitolaRotulo}
                  onChange={(e) => {
                    setBitolaRotulo(e.target.value)
                    setBitolaRotuloEditado(true)
                  }}
                  placeholder='Ex.: 2.1/2" × 1/4" ou 63,5 × 6,35 mm'
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                />
                <p className="mt-1 text-[11px] text-slate-400">
                  Preenchido automaticamente em mm; você pode personalizar com a bitola em polegadas se desejar.
                </p>
              </div>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={salvandoBitola}
                onClick={() => setModalBitolaAberto(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={salvandoBitola}
                onClick={salvarNovaBitolaRapida}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                {salvandoBitola ? 'Salvando...' : 'Criar Bitola'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pop-up de Criação Rápida de Opção Técnica (Rosca, Substrato, Base Química, Subtipo, Isolação) */}
      {modalOpcaoAberto && (
        <div
          className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!salvandoOpcao) setModalOpcaoAberto(false)
          }}
        >
          <div
            className="w-full max-w-sm overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <Plus className="h-4 w-4 text-rose-400" />
                {opcaoTitulo || 'Cadastrar Nova Opção'}
              </h2>
              <button
                type="button"
                disabled={salvandoOpcao}
                onClick={() => setModalOpcaoAberto(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 px-5 py-4">
              {opcaoErro && (
                <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
                  {opcaoErro}
                </div>
              )}
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Nome / Valor <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  value={opcaoNome}
                  onChange={(e) => setOpcaoNome(e.target.value)}
                  placeholder={opcaoPlaceholder}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={salvandoOpcao}
                onClick={() => setModalOpcaoAberto(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={salvandoOpcao}
                onClick={salvarNovaOpcaoRapida}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                {salvandoOpcao ? 'Salvando...' : 'Cadastrar'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Pop-up de Criação Rápida de Norma Técnica */}
      {modalNormaAberto && (
        <div
          className="fixed inset-0 z-[75] flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
          onClick={() => {
            if (!salvandoNorma) setModalNormaAberto(false)
          }}
        >
          <div
            className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
              <h2 className="flex items-center gap-2 text-sm font-bold">
                <Plus className="h-4 w-4 text-rose-400" />
                Cadastrar Nova Norma Técnica
              </h2>
              <button
                type="button"
                disabled={salvandoNorma}
                onClick={() => setModalNormaAberto(false)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="space-y-3 px-5 py-4">
              {normaErro && (
                <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 ring-1 ring-rose-200">
                  {normaErro}
                </div>
              )}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">
                    Código da Norma <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    value={normaCodigo}
                    onChange={(e) => setNormaCodigo(e.target.value)}
                    placeholder="Ex.: ISO 4017"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono text-sm focus:border-rose-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600">Órgão</label>
                  <select
                    value={normaOrgao}
                    onChange={(e) => setNormaOrgao(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                  >
                    <option value="DIN">DIN</option>
                    <option value="ISO">ISO</option>
                    <option value="ABNT">ABNT / NBR</option>
                    <option value="ASTM">ASTM</option>
                    <option value="SAE">SAE / AISI</option>
                    <option value="ANSI">ANSI / ASME</option>
                    <option value="OUTRO">Outro</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Descrição (opcional)
                </label>
                <input
                  type="text"
                  value={normaDescricao}
                  onChange={(e) => setNormaDescricao(e.target.value)}
                  placeholder="Ex.: Parafuso Sextavado Rosca Total"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-rose-600 focus:outline-none"
                />
              </div>
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">
              <button
                type="button"
                disabled={salvandoNorma}
                onClick={() => setModalNormaAberto(false)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="button"
                disabled={salvandoNorma}
                onClick={salvarNovaNormaRapida}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
              >
                {salvandoNorma ? 'Salvando...' : 'Criar Norma'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal de Configurações de Materiais */}
      <ConfiguracoesMateriaisModal
        aberto={modalConfigAberto}
        onFechar={() => setModalConfigAberto(false)}
        apiUrl={initialData.urls.api_configuracoes || '/materiais/api/configuracoes/'}
        csrfToken={csrfToken}
        onNotificar={(msg) => setToast(msg)}
      />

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
