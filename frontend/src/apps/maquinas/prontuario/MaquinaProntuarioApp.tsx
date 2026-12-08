import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  Calculator,
  Check,
  CheckCircle2,
  ClipboardList,
  Cpu,
  FolderOpen,
  Layers,
  Loader2,
  Pencil,
  Ruler,
  Save,
  Settings2,
  Wrench,
  X,
} from 'lucide-react'
import type {
  BobinagemCalculos,
  CableGroupKey,
  PerifericoCable,
  ProntuarioField,
  ProntuarioInitialData,
  ProntuarioSection,
  ProntuarioTab,
} from './types'

interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

const ROEBEL_ESTATOR_FIELDS = new Set([
  'numero_barras_total',
  'numero_barras_fundo',
  'numero_barras_topo',
  'condutores_barra_fundo',
  'condutores_barra_topo',
])

const MULTIESPIRA_ONLY_ESTATOR_FIELDS = new Set([
  'numero_bobinas',
  'numero_condutores_por_espira',
  'numero_espiras_por_bobina',
])

interface ProtectionMaterialConfig {
  typeField: string
  varnishField: string
  tapeField: string
}

const PROTECTION_MATERIAL_CONFIGS: Record<string, ProtectionMaterialConfig> = {
  condutivo: {
    typeField: 'protecao_condutiva_tipo',
    varnishField: 'verniz_condutivo',
    tapeField: 'fita_condutiva',
  },
  semicondutivo: {
    typeField: 'protecao_semicondutiva_tipo',
    varnishField: 'verniz_semicondutivo',
    tapeField: 'fita_semicondutiva',
  },
}

function getProtectionConfigByTypeField(fieldName: string): ProtectionMaterialConfig | undefined {
  return Object.values(PROTECTION_MATERIAL_CONFIGS).find(
    (config) => config.typeField === fieldName
  )
}

function atualizarCampoBobinagem(
  values: Record<string, string>,
  fieldName: string,
  newValue: string
): Record<string, string> {
  const nextValues = { ...values, [fieldName]: newValue }
  const protectionConfig = getProtectionConfigByTypeField(fieldName)
  if (protectionConfig) {
    if (newValue === 'verniz') {
      nextValues[protectionConfig.tapeField] = ''
    } else if (newValue === 'fita') {
      nextValues[protectionConfig.varnishField] = ''
    } else {
      nextValues[protectionConfig.varnishField] = ''
      nextValues[protectionConfig.tapeField] = ''
    }
  }
  return nextValues
}

function getCookie(name: string): string {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'))
  return match ? decodeURIComponent(match[2]) : ''
}

const decimalFormatter = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

function parseDecimalValue(value: string): number | null {
  const trimmed = value.trim()
  if (!trimmed) return null

  const normalized = trimmed.includes(',')
    ? trimmed.replace(/\./g, '').replace(',', '.')
    : trimmed
  const numericValue = Number(normalized)
  return Number.isFinite(numericValue) ? numericValue : null
}

function formatDecimalPlaces(value: string): string {
  const numericValue = parseDecimalValue(value)
  return numericValue === null ? value : decimalFormatter.format(numericValue)
}

function normalizeDecimalValue(value: string): string {
  const numericValue = parseDecimalValue(value)
  return numericValue === null ? value : numericValue.toFixed(2)
}

function getFieldDisplay(field: ProntuarioField, tabId: string): string {
  if (tabId === 'geometricos' && field.type === 'number' && typeof field.value === 'string') {
    return formatDecimalPlaces(field.value) || field.display || '—'
  }
  return field.display || '—'
}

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
    case 'bobinagem':
      return <Layers className="h-4 w-4 shrink-0" />
    default:
      return <ClipboardList className="h-4 w-4 shrink-0" />
  }
}

function getTipoBobinaFromSection(
  section: ProntuarioSection,
  tipoBobinaOverride?: string
): string {
  if (section.id !== 'bobinado') return ''
  return tipoBobinaOverride !== undefined
    ? tipoBobinaOverride
    : String(section.fields.find((f) => f.name === 'tipo_bobina')?.value ?? '')
}

function isMultiespirasBobinado(
  section: ProntuarioSection,
  tipoBobinaOverride?: string
): boolean {
  return section.id === 'bobinado' && getTipoBobinaFromSection(section, tipoBobinaOverride) === 'multiespiras'
}

interface SectionFieldsSplit {
  beforeBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  afterBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  barrasIguais: boolean
  hasDualBarGroup: boolean
  groupTitle: string
  singleBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  topoFields: Array<ProntuarioField & { effectiveLabel: string }>
  fundoFields: Array<ProntuarioField & { effectiveLabel: string }>
}

function splitSectionFields(
  section: ProntuarioSection,
  barrasIguaisOverride?: boolean,
  tipoBobinaOverride?: string
): SectionFieldsSplit {
  const tipoBobina = getTipoBobinaFromSection(section, tipoBobinaOverride)
  const ehMultiespiras = section.id === 'bobinado' && tipoBobina === 'multiespiras'
  const ehRoebelBobinado = section.id === 'bobinado' && tipoBobina === 'barra_roebel'

  const filtered = section.fields.filter((f) => {
    if (ehMultiespiras && ROEBEL_ESTATOR_FIELDS.has(f.name)) return false
    if (ehRoebelBobinado && MULTIESPIRA_ONLY_ESTATOR_FIELDS.has(f.name)) return false
    return true
  })

  const toggle = section.barras_toggle
  if (!toggle || ehMultiespiras) {
    return {
      beforeBarFields: filtered.map((f) => ({ ...f, effectiveLabel: f.label })),
      afterBarFields: [],
      barrasIguais: true,
      hasDualBarGroup: false,
      groupTitle: '',
      singleBarFields: [],
      topoFields: [],
      fundoFields: [],
    }
  }

  const iguais = barrasIguaisOverride ?? toggle.value
  const pairNames = new Set<string>()
  toggle.pairs.forEach((p) => {
    pairNames.add(p.fundo)
    pairNames.add(p.topo)
  })
  const fieldByName = new Map(filtered.map((f) => [f.name, f]))

  const normalFields = filtered
    .filter((f) => !pairNames.has(f.name))
    .map((f) => ({ ...f, effectiveLabel: f.label }))

  let beforeBarFields = normalFields
  let afterBarFields: Array<ProntuarioField & { effectiveLabel: string }> = []
  if (section.id === 'bobinado') {
    const idxTotal = normalFields.findIndex((f) => f.name === 'numero_barras_total')
    const idxCor = normalFields.findIndex((f) => f.name === 'cor_estator')
    const splitIdx = idxTotal >= 0 ? idxTotal : idxCor
    if (splitIdx >= 0) {
      beforeBarFields = normalFields.slice(0, splitIdx + 1)
      afterBarFields = normalFields.slice(splitIdx + 1)
    }
  }

  const singleBarFields: Array<ProntuarioField & { effectiveLabel: string }> = []
  const topoFields: Array<ProntuarioField & { effectiveLabel: string }> = []
  const fundoFields: Array<ProntuarioField & { effectiveLabel: string }> = []

  for (const p of toggle.pairs) {
    const fFundo = fieldByName.get(p.fundo)
    const fTopo = fieldByName.get(p.topo)
    if (fFundo) {
      singleBarFields.push({ ...fFundo, effectiveLabel: p.label_igual })
      fundoFields.push({ ...fFundo, effectiveLabel: p.label_fundo })
    }
    if (fTopo) {
      topoFields.push({ ...fTopo, effectiveLabel: p.label_topo })
    }
  }

  return {
    beforeBarFields,
    afterBarFields,
    barrasIguais: iguais,
    hasDualBarGroup: toggle.pairs.length > 0,
    groupTitle: toggle.group_title || 'Barra (Topo e Fundo)',
    singleBarFields,
    topoFields,
    fundoFields,
  }
}

function extrairMapaBobinagem(bobTab?: ProntuarioTab): {
  byPos: Record<string, Record<string, string>>
  copiarTopo: Record<string, boolean>
} {
  const byPos: Record<string, Record<string, string>> = {}
  let copiarTopo: Record<string, boolean> = {}
  bobTab?.bobinagem_positions?.forEach((pos) => {
    const m: Record<string, string> = {}
    pos.sections.forEach((sec) => {
      sec.fields.forEach((f) => {
        m[f.name] =
          typeof f.value === 'boolean' ? (f.value ? 'true' : '') : String(f.value ?? '')
      })
    })
    byPos[pos.posicao] = m
    if (pos.posicao === 'fundo') {
      copiarTopo = { ...(pos.copiar_topo_campos || {}) }
    }
  })
  return { byPos, copiarTopo }
}

interface Props {
  initialData: ProntuarioInitialData
}

export function MaquinaProntuarioApp({ initialData }: Props) {
  const [tabs, setTabs] = useState<ProntuarioTab[]>(initialData.tabs)
  const [activeTabId, setActiveTabId] = useState<string>(initialData.active_tab || 'dados_gerais')
  const [bobinagemCalculos, setBobinagemCalculos] = useState<BobinagemCalculos>(
    initialData.bobinagem_calculos
  )
  const [calculandoBobinagem, setCalculandoBobinagem] = useState(false)

  // Estado da aba Bobinagem por posição ('unica' | 'topo' | 'fundo')
  const inicialBob = useMemo(
    () => extrairMapaBobinagem(initialData.tabs.find((t) => t.id === 'bobinagem')),
    [initialData.tabs]
  )
  const [bobinagemByPos, setBobinagemByPos] = useState<Record<string, Record<string, string>>>(
    inicialBob.byPos
  )
  const [copiarTopoMap, setCopiarTopoMap] = useState<Record<string, boolean>>(
    inicialBob.copiarTopo
  )
  const [bobPosAtiva, setBobPosAtiva] = useState<'unica' | 'topo' | 'fundo' | 'compartilhada'>(() => {
    const bobTab = initialData.tabs.find((t) => t.id === 'bobinagem')
    return bobTab?.bobinagem_positions?.[0]?.posicao || 'topo'
  })
  const [bobinagemDirty, setBobinagemDirty] = useState(false)
  const [salvandoBobinagem, setSalvandoBobinagem] = useState(false)

  // Modal de edição por seção/subseção
  const [editingSection, setEditingSection] = useState<{
    tabId: string
    section: ProntuarioSection
  } | null>(null)
  const [modalValues, setModalValues] = useState<Record<string, string | boolean>>({})
  const [modalBarrasIguais, setModalBarrasIguais] = useState<boolean>(true)
  const [modalCables, setModalCables] = useState<Record<CableGroupKey, PerifericoCable[]>>({ barra_terminal: [], fora_carcaca: [] })
  const [modalErrors, setModalErrors] = useState<Record<string, string[]>>({})
  const [salvandoModal, setSalvandoModal] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(null)
  const calcDebounceRef = useRef<number | null>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const activeTab = useMemo(
    () => tabs.find((t) => t.id === activeTabId) || tabs[0],
    [tabs, activeTabId]
  )

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(timer)
  }, [toast])

  useEffect(() => {
    if (!editingSection) return
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && !salvandoModal) {
        setEditingSection(null)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [editingSection, salvandoModal])

  // Garante que bobPosAtiva existe nas posições da aba Bobinagem
  useEffect(() => {
    const bobTab = tabs.find((t) => t.id === 'bobinagem')
    const positions = bobTab?.bobinagem_positions || []
    if (positions.length > 0 && !positions.some((p) => p.posicao === bobPosAtiva)) {
      setBobPosAtiva(positions[0].posicao)
    }
  }, [tabs, bobPosAtiva])

  function trocarAba(tab: ProntuarioTab) {
    setActiveTabId(tab.id)
    if (tab.url && window.location.pathname !== tab.url) {
      window.history.replaceState({}, '', tab.url)
    }
  }

  function abrirModalSecao(tabId: string, section: ProntuarioSection) {
    const vals: Record<string, string | boolean> = {}
    section.fields.forEach((f) => {
      vals[f.name] =
        tabId === 'geometricos' && f.type === 'number' && typeof f.value === 'string'
          ? formatDecimalPlaces(f.value)
          : f.value
    })
    setModalValues(vals)
    setModalCables(section.cable_groups || { barra_terminal: [], fora_carcaca: [] })
    setModalBarrasIguais(section.barras_toggle ? section.barras_toggle.value : true)
    setModalErrors({})
    setEditingSection({ tabId, section })
  }

  function atualizarCabo(tipo: CableGroupKey, index: number, values: Partial<PerifericoCable>) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: prev[tipo].map((cabo, i) => (i === index ? { ...cabo, ...values } : cabo)),
    }))
  }

  function adicionarCabo(tipo: CableGroupKey) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: [...prev[tipo], { numero: null, descricao: '', comprimento: '', quantidade: '' }],
    }))
  }

  function atualizarTabsNoEstado(
    updatedTabs: ProntuarioTab[],
    updatedCalc?: BobinagemCalculos
  ) {
    const byId = new Map(updatedTabs.map((t) => [t.id, t]))
    setTabs((prev) => prev.map((t) => byId.get(t.id) || t))
    if (updatedCalc) {
      setBobinagemCalculos(updatedCalc)
    }
    const bobTab = byId.get('bobinagem')
    if (bobTab) {
      const { byPos, copiarTopo } = extrairMapaBobinagem(bobTab)
      setBobinagemByPos(byPos)
      setCopiarTopoMap(copiarTopo)
      setBobinagemDirty(false)
    }
  }

  async function alternarBarrasIguaisDireto(
    tabId: string,
    toggleField: string,
    novoValor: boolean
  ) {
    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: tabId,
          fields: { [toggleField]: novoValor },
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast({ type: 'error', text: data.error || 'Erro ao atualizar opção de barras.' })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos)
      setToast({
        type: 'success',
        text: novoValor
          ? 'Barras de fundo e topo configuradas como iguais nesta seção.'
          : 'Barras de fundo e topo separadas nesta seção.',
      })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar opção.' })
    }
  }

  async function salvarModalSecao(e: React.FormEvent) {
    e.preventDefault()
    if (!editingSection) return
    setSalvandoModal(true)
    setModalErrors({})

    const modalTipoBobina =
      editingSection.section.id === 'bobinado'
        ? String(modalValues['tipo_bobina'] ?? '')
        : undefined
    const ocultarToggleModal = isMultiespirasBobinado(editingSection.section, modalTipoBobina)
    const split = splitSectionFields(
      editingSection.section,
      editingSection.section.barras_toggle ? modalBarrasIguais : undefined,
      modalTipoBobina
    )

    const fieldsToSend = [
      ...split.beforeBarFields,
      ...split.afterBarFields,
      ...(split.hasDualBarGroup
        ? split.barrasIguais
          ? split.singleBarFields
          : [...split.topoFields, ...split.fundoFields]
        : []),
    ]

    const payloadFields: Record<string, unknown> = {}
    fieldsToSend.forEach((f) => {
      const value = modalValues[f.name] ?? ''
      payloadFields[f.name] =
        editingSection.tabId === 'geometricos' &&
        f.type === 'number' &&
        typeof value === 'string'
          ? normalizeDecimalValue(value)
          : value
    })
    if (
      editingSection.section.barras_toggle &&
      !editingSection.section.barras_toggle.readonly_toggle &&
      !ocultarToggleModal
    ) {
      payloadFields[editingSection.section.barras_toggle.field] = modalBarrasIguais
    }

    if (editingSection.tabId === 'perifericos' && editingSection.section.id === 'inferior') {
      payloadFields.cabos = modalCables
    }

    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: editingSection.tabId,
          fields: payloadFields,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) setModalErrors(data.errors)
        else setToast({ type: 'error', text: data.error || 'Não foi possível salvar a seção.' })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos)
      setEditingSection(null)
      setToast({ type: 'success', text: data.mensagem || 'Seção atualizada com sucesso.' })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar a seção.' })
    } finally {
      setSalvandoModal(false)
    }
  }

  function dispararRecalculoBobinagem(
    posicao: 'unica' | 'topo' | 'fundo' | 'compartilhada',
    overrides: Record<string, string>
  ) {
    if (calcDebounceRef.current) {
      window.clearTimeout(calcDebounceRef.current)
    }
    calcDebounceRef.current = window.setTimeout(async () => {
      setCalculandoBobinagem(true)
      try {
        const resp = await fetch(initialData.urls.api_calcular_bobinagem, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
          },
          credentials: 'same-origin',
          body: JSON.stringify({ overrides, posicao }),
        })
        if (resp.ok) {
          const data: BobinagemCalculos = await resp.json()
          setBobinagemCalculos(data)
        }
      } catch {
        // mantém último cálculo exibido
      } finally {
        setCalculandoBobinagem(false)
      }
    }, 180)
  }

  function handleBobinagemChange(
    posicao: 'unica' | 'topo' | 'fundo' | 'compartilhada',
    fieldName: string,
    newValue: string
  ) {
    const nextPosVals = atualizarCampoBobinagem(
      bobinagemByPos[posicao] || {},
      fieldName,
      newValue
    )
    const nextByPos: Record<string, Record<string, string>> = {
      ...bobinagemByPos,
      [posicao]: nextPosVals,
    }

    // Se mudou na Barra de Topo e a linha está marcada para copiar na Barra de Fundo, espelha em tempo real
    if (posicao === 'topo' && copiarTopoMap[fieldName]) {
      nextByPos['fundo'] = atualizarCampoBobinagem(
        bobinagemByPos['fundo'] || {},
        fieldName,
        newValue
      )
    }

    setBobinagemByPos(nextByPos)
    setBobinagemDirty(true)
    dispararRecalculoBobinagem(posicao, nextPosVals)
  }

  function handleToggleCopiarTopo(fieldName: string, checked: boolean) {
    const nextCopiar = { ...copiarTopoMap, [fieldName]: checked }
    setCopiarTopoMap(nextCopiar)
    setBobinagemDirty(true)

    if (checked) {
      const valTopo = bobinagemByPos['topo']?.[fieldName] ?? ''
      const nextFundo = atualizarCampoBobinagem(
        bobinagemByPos['fundo'] || {},
        fieldName,
        valTopo
      )
      setBobinagemByPos((prev) => ({ ...prev, fundo: nextFundo }))
      dispararRecalculoBobinagem('fundo', nextFundo)
    }
  }

  async function salvarBobinagem() {
    setSalvandoBobinagem(true)
    const posicaoAtual = bobPosAtiva
    const valsAtual = bobinagemByPos[posicaoAtual] || {}

    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: 'bobinagem',
          posicao: posicaoAtual,
          fields: valsAtual,
          copiar_topo_campos: posicaoAtual === 'fundo' ? copiarTopoMap : undefined,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast({ type: 'error', text: data.error || 'Erro ao salvar materiais de bobinagem.' })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos)
      setToast({ type: 'success', text: 'Materiais de bobinagem salvos com sucesso.' })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar bobinagem.' })
    } finally {
      setSalvandoBobinagem(false)
    }
  }

  const inputBase =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 disabled:cursor-not-allowed disabled:bg-slate-100 disabled:text-slate-500'

  function renderModalInput(field: ProntuarioField & { effectiveLabel: string }) {
    const rawVal = modalValues[field.name]
    const strVal = typeof rawVal === 'boolean' ? (rawVal ? 'true' : '') : String(rawVal ?? '')
    const fieldErr = modalErrors[field.name]
    const formatGeometricDecimal =
      editingSection?.tabId === 'geometricos' && field.type === 'number'

    return (
      <div key={field.name} className={field.type === 'textarea' && !field.name.startsWith('obs_calco_') ? 'sm:col-span-2' : ''}>
        <label className="mb-1 block text-xs font-semibold text-slate-700">
          {field.effectiveLabel}
          {field.required ? ' *' : ''}
        </label>

        {field.type === 'select' ? (
          <select
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            className={inputBase}
          >
            <option value="">— Selecione —</option>
            {field.options?.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        ) : field.type === 'textarea' ? (
          <textarea
            rows={field.name.startsWith('obs_calco_') ? 2 : 3}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            className={inputBase}
          />
        ) : field.type === 'checkbox' ? (
          <input
            type="checkbox"
            checked={Boolean(rawVal)}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.checked }))
            }
            className="h-4 w-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
          />
        ) : (
          <input
            type={
              field.type === 'number' && !formatGeometricDecimal
                ? 'number'
                : field.type === 'date'
                  ? 'date'
                  : 'text'
            }
            inputMode={formatGeometricDecimal ? 'decimal' : undefined}
            step={formatGeometricDecimal ? undefined : field.step || undefined}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            onBlur={
              formatGeometricDecimal
                ? (e) =>
                    setModalValues((prev) => ({
                      ...prev,
                      [field.name]: formatDecimalPlaces(e.target.value),
                    }))
                : undefined
            }
            className={inputBase}
          />
        )}

        {fieldErr && <p className="mt-1 text-xs text-rose-600">{fieldErr.join(' ')}</p>}
      </div>
    )
  }

  const activeBobPosition = useMemo(() => {
    if (activeTab.id !== 'bobinagem') return null
    const positions = activeTab.bobinagem_positions || []
    return positions.find((p) => p.posicao === bobPosAtiva) || positions[0] || null
  }, [activeTab, bobPosAtiva])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      {/* Cabeçalho compacto */}
      <header className="bg-gradient-to-r from-slate-900 via-slate-800 to-emerald-950 text-white shadow-sm">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div className="min-w-0">
            <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-emerald-300">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2.5 py-0.5 font-semibold uppercase tracking-wider">
                Prontuário da Máquina
              </span>
              {initialData.maquina.cliente_nome && (
                <span className="text-slate-300">• {initialData.maquina.cliente_nome}</span>
              )}
              {initialData.maquina.usina_nome && (
                <span className="text-slate-300">• {initialData.maquina.usina_nome}</span>
              )}
            </div>
            <h1 className="flex items-center gap-2.5 truncate text-xl font-bold sm:text-2xl">
              <Cpu className="h-6 w-6 text-emerald-400" />
              <span className="font-mono">{initialData.maquina.numero_serie}</span>
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={initialData.urls.ir_calculos}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500"
            >
              <Calculator className="h-4 w-4" />
              Cálculos
            </a>
            <a
              href={initialData.urls.lista_os}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <FolderOpen className="h-4 w-4" />
              OS da Máquina
            </a>
            <a
              href={initialData.urls.lista_maquinas}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <ArrowLeft className="h-4 w-4" />
              Máquinas
            </a>
          </div>
        </div>
      </header>

      {/* Navegação em linha por abas no canto esquerdo */}
      <nav className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-7xl items-center gap-1 overflow-x-auto px-4 py-2 sm:px-6 lg:px-8">
          {tabs.map((tab) => {
            const ativo = tab.id === activeTab.id
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => trocarAba(tab)}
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

      {/* Conteúdo principal centralizado */}
      <main className="mx-auto max-w-5xl px-4 py-7 sm:px-6 lg:px-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-slate-900">{activeTab.title}</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              {activeTab.id === 'bobinagem'
                ? 'Selecione os materiais por linha para visualizar os cálculos dependentes em tempo real.'
                : 'Visualize os dados organizados por seção e clique em Editar para alterar via modal.'}
            </p>
          </div>

          {activeTab.id === 'bobinagem' && (
            <div className="flex items-center gap-2.5">
              {calculandoBobinagem && (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Recalculando...
                </span>
              )}
              <button
                type="button"
                disabled={salvandoBobinagem || !bobinagemDirty}
                onClick={salvarBobinagem}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {salvandoBobinagem ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                Salvar Materiais
              </button>
            </div>
          )}
        </div>

        {/* Sub-abas da aba Bobinagem quando Barras Roebel estiverem separadas */}
        {activeTab.id === 'bobinagem' &&
          activeTab.bobinagem_mode === 'separadas' &&
          activeTab.bobinagem_positions && (
            <div className="mb-5 flex items-center gap-2 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-xs">
              {activeTab.bobinagem_positions.map((pos) => {
                const selecionada = pos.posicao === bobPosAtiva
                return (
                  <button
                    key={pos.posicao}
                    type="button"
                    onClick={() => {
                      setBobPosAtiva(pos.posicao)
                      dispararRecalculoBobinagem(pos.posicao, bobinagemByPos[pos.posicao] || {})
                    }}
                    className={`flex-1 rounded-xl px-4 py-2 text-xs font-bold transition ${
                      selecionada
                        ? 'bg-emerald-600 text-white shadow-xs'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                    }`}
                  >
                    {pos.title}
                  </button>
                )
              })}
            </div>
          )}

        {/* Renderização da aba Bobinagem */}
        {activeTab.id === 'bobinagem' && activeBobPosition ? (
          <div className="space-y-5">
            {activeBobPosition.sections.map((section) => {
              const ehFundoSeparado =
                activeTab.bobinagem_mode === 'separadas' && activeBobPosition.posicao === 'fundo'
              const posVals = bobinagemByPos[activeBobPosition.posicao] || {}
              const topoVals = bobinagemByPos['topo'] || {}
              const protectionConfig = PROTECTION_MATERIAL_CONFIGS[section.id]
              const selectedProtectionType = protectionConfig
                ? ehFundoSeparado && copiarTopoMap[protectionConfig.typeField]
                  ? topoVals[protectionConfig.typeField] ?? ''
                  : posVals[protectionConfig.typeField] ?? ''
                : ''
              const fieldsToRender = section.fields.filter((field) => {
                if (!protectionConfig) return true
                if (field.name === protectionConfig.varnishField) {
                  return selectedProtectionType === 'verniz'
                }
                if (field.name === protectionConfig.tapeField) {
                  return selectedProtectionType === 'fita'
                }
                return true
              })

              return (
                <section
                  key={`${activeBobPosition.posicao}-${section.id}`}
                  className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs"
                >
                  <div className="border-b border-slate-100 bg-slate-50/80 px-5 py-3.5">
                    <h3 className="text-sm font-bold text-slate-900">{section.title}</h3>
                    {section.subtitle && (
                      <p className="mt-0.5 text-xs text-slate-500">{section.subtitle}</p>
                    )}
                  </div>

                  <div className="divide-y divide-slate-100">
                    {fieldsToRender.map((field) => {
                      const copiarDoTopo = ehFundoSeparado && Boolean(copiarTopoMap[field.name])
                      const val = copiarDoTopo
                        ? topoVals[field.name] ?? ''
                        : posVals[field.name] ?? ''
                      const calcInfo = bobinagemCalculos.campos?.[field.name]

                      return (
                        <div
                          key={field.name}
                          className="grid grid-cols-1 gap-3 px-5 py-3.5 md:grid-cols-12 md:items-center"
                        >
                          {ehFundoSeparado && (
                            <div className="md:col-span-3">
                              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-600">
                                <input
                                  type="checkbox"
                                  checked={copiarDoTopo}
                                  onChange={(e) =>
                                    handleToggleCopiarTopo(field.name, e.target.checked)
                                  }
                                  className="h-3.5 w-3.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                                />
                                <span>Copiar barra de topo</span>
                              </label>
                            </div>
                          )}

                          <div className={ehFundoSeparado ? 'md:col-span-2' : 'md:col-span-3'}>
                            <label className="block text-xs font-semibold text-slate-700">
                              {field.label}
                            </label>
                          </div>

                          <div className={ehFundoSeparado ? 'md:col-span-4' : 'md:col-span-5'}>
                            {field.type === 'select' ? (
                              <select
                                value={val}
                                disabled={copiarDoTopo}
                                onChange={(e) =>
                                  handleBobinagemChange(
                                    activeBobPosition.posicao,
                                    field.name,
                                    e.target.value
                                  )
                                }
                                className={inputBase}
                              >
                                <option value="">
                                  {field.divergente && !val
                                    ? '— Valores divergentes (selecione o valor comum) —'
                                    : '— Selecione um material —'}
                                </option>
                                {field.options?.map((opt) => (
                                  <option key={opt.value} value={opt.value}>
                                    {opt.label}
                                  </option>
                                ))}
                              </select>
                            ) : (
                              <input
                                type={field.type === 'number' ? 'number' : 'text'}
                                step={field.step || 'any'}
                                value={val}
                                disabled={copiarDoTopo}
                                onChange={(e) =>
                                  handleBobinagemChange(
                                    activeBobPosition.posicao,
                                    field.name,
                                    e.target.value
                                  )
                                }
                                placeholder={
                                  field.divergente && !val
                                    ? 'Valores divergentes — informe valor comum'
                                    : undefined
                                }
                                className={inputBase}
                              />
                            )}
                            {field.divergente && !val && field.divergencia_msg && (
                              <p className="mt-1 text-[11px] font-medium text-amber-700">
                                {field.divergencia_msg}
                              </p>
                            )}
                          </div>

                          {/* Resultados dependentes calculados ao lado do material */}
                          <div className={ehFundoSeparado ? 'md:col-span-3' : 'md:col-span-4'}>
                            {calcInfo && calcInfo.calculavel && calcInfo.metricas.length > 0 ? (
                              <div className="flex flex-wrap items-center gap-1.5">
                                {calcInfo.metricas.map((m, idx) => (
                                  <span
                                    key={idx}
                                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 ring-1 ring-emerald-200/80"
                                  >
                                    <span className="text-emerald-600">{m.label}:</span>
                                    <strong className="font-mono">{m.valor}</strong>
                                  </span>
                                ))}
                              </div>
                            ) : calcInfo?.aviso ? (
                              <span className="inline-flex items-center gap-1 rounded-lg bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-800 ring-1 ring-amber-200/80">
                                {calcInfo.aviso}
                              </span>
                            ) : field.type === 'select' && val ? (
                              <span className="text-[11px] text-slate-400">
                                Material selecionado
                              </span>
                            ) : null}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </section>
              )
            })}
          </div>
        ) : (
          /* Demais abas: visualização limpa + botão Editar por seção/subseção */
          <div className="space-y-5">
            {activeTab.sections.map((section) => {
              const split = splitSectionFields(section)

              return (
                <section
                  key={section.id}
                  className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/80 px-5 py-3.5">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{section.title}</h3>
                      {section.subtitle && (
                        <p className="mt-0.5 text-xs text-slate-500">{section.subtitle}</p>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                      {section.barras_toggle &&
                        !section.barras_toggle.readonly_toggle &&
                        !isMultiespirasBobinado(section) && (
                          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700">
                            <input
                              type="checkbox"
                              checked={section.barras_toggle.value}
                              onChange={(e) =>
                                alternarBarrasIguaisDireto(
                                  activeTab.id,
                                  section.barras_toggle!.field,
                                  e.target.checked
                                )
                              }
                              className="h-3.5 w-3.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                            />
                            <span>Barras de fundo e topo iguais</span>
                          </label>
                        )}

                      <button
                        type="button"
                        onClick={() => abrirModalSecao(activeTab.id, section)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-700"
                      >
                        <Pencil className="h-3.5 w-3.5" />
                        Editar
                      </button>
                    </div>
                  </div>

                  <div className="p-5">
                    <div
                      className={
                        section.image_url
                          ? 'grid grid-cols-1 gap-5 lg:grid-cols-12 lg:items-start'
                          : ''
                      }
                    >
                      {section.image_url && (
                        <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200/90 bg-slate-50/70 p-3 lg:col-span-4">
                          <img
                            src={section.image_url}
                            alt={section.image_alt || section.title}
                            className="max-h-60 w-auto rounded-lg object-contain"
                          />
                          <span className="mt-2 text-[11px] font-medium text-slate-400">
                            Referência técnica
                          </span>
                        </div>
                      )}

                      <div className={section.image_url ? 'space-y-4 lg:col-span-8' : 'space-y-4'}>
                        {split.beforeBarFields.length > 0 && (
                          <div
                            className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                              section.image_url ? '' : (section.id === 'calco' || section.id === 'obs_calco' ? 'lg:grid-cols-2' : 'lg:grid-cols-3')
                            }`}
                          >
                            {split.beforeBarFields.map((field) => (
                              <div
                                key={field.name}
                                className={`rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 ${
                                  field.type === 'textarea' && section.id !== 'obs_calco' ? 'sm:col-span-2 lg:col-span-3' : ''
                                }`}
                              >
                                <span className="block text-[11px] font-medium text-slate-500">
                                  {field.effectiveLabel}
                                </span>
                                <strong className="mt-0.5 block break-words text-sm text-slate-900">
                                  {getFieldDisplay(field, activeTab.id)}
                                </strong>
                              </div>
                            ))}
                          </div>
                        )}

                        {split.hasDualBarGroup && (
                          <div className="rounded-xl border border-slate-200/90 bg-slate-50/40 p-3.5">
                            {(split.beforeBarFields.length > 0 || split.afterBarFields.length > 0) && (
                              <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-600">
                                {split.groupTitle}
                              </h4>
                            )}

                            {split.barrasIguais ? (
                              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                                {split.singleBarFields.map((field) => (
                                  <div
                                    key={field.name}
                                    className="rounded-xl border border-slate-200/80 bg-white p-3"
                                  >
                                    <span className="block text-[11px] font-medium text-slate-500">
                                      {field.effectiveLabel}
                                    </span>
                                    <strong className="mt-0.5 block break-words text-sm text-slate-900">
                                      {getFieldDisplay(field, activeTab.id)}
                                    </strong>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                <div className="space-y-2.5 rounded-xl border border-emerald-200/70 bg-white p-3">
                                  <div className="border-b border-emerald-100 pb-1.5 text-xs font-bold text-emerald-800">
                                    Barra de Topo
                                  </div>
                                  {split.topoFields.map((field) => (
                                    <div key={field.name} className="flex items-center justify-between gap-2 text-xs">
                                      <span className="text-slate-500">{field.effectiveLabel}</span>
                                      <strong className="font-mono text-sm text-slate-900">
                                        {getFieldDisplay(field, activeTab.id)}
                                      </strong>
                                    </div>
                                  ))}
                                </div>

                                <div className="space-y-2.5 rounded-xl border border-sky-200/70 bg-white p-3">
                                  <div className="border-b border-sky-100 pb-1.5 text-xs font-bold text-sky-800">
                                    Barra de Fundo
                                  </div>
                                  {split.fundoFields.map((field) => (
                                    <div key={field.name} className="flex items-center justify-between gap-2 text-xs">
                                      <span className="text-slate-500">{field.effectiveLabel}</span>
                                      <strong className="font-mono text-sm text-slate-900">
                                        {getFieldDisplay(field, activeTab.id)}
                                      </strong>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        )}

                        {section.cable_groups && (
                          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                            {([
                              ['barra_terminal', 'Barra à terminal'],
                              ['fora_carcaca', 'Cabo fora da carcaça'],
                            ] as const).map(([tipo, titulo]) => (
                              <div key={tipo} className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3">
                                <h4 className="mb-2 text-[11px] font-semibold text-slate-500">{titulo}</h4>
                                {section.cable_groups?.[tipo].length ? (
                                  <div className="space-y-2">
                                    {section.cable_groups[tipo].map((cabo) => (
                                      <div key={cabo.numero} className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs">
                                        <strong className="text-slate-800">Registro {cabo.numero}: {cabo.descricao || 'Sem descrição'}</strong>
                                        <div className="mt-1 text-slate-600">Comprimento: {cabo.comprimento || '—'} m {'·'} Quantidade: {cabo.quantidade}</div>
                                      </div>
                                    ))}
                                  </div>
                                ) : <span className="text-xs text-slate-400">Nenhum cabo cadastrado</span>}
                              </div>
                            ))}
                          </div>
                        )}

                        {split.afterBarFields.length > 0 && (
                          <div
                            className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
                              section.image_url ? '' : (section.id === 'calco' || section.id === 'obs_calco' ? 'lg:grid-cols-2' : 'lg:grid-cols-3')
                            }`}
                          >
                            {split.afterBarFields.map((field) => (
                              <div
                                key={field.name}
                                className={`rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 ${
                                  field.type === 'textarea' && section.id !== 'obs_calco' ? 'sm:col-span-2 lg:col-span-3' : ''
                                }`}
                              >
                                <span className="block text-[11px] font-medium text-slate-500">
                                  {field.effectiveLabel}
                                </span>
                                <strong className="mt-0.5 block break-words text-sm text-slate-900">
                                  {getFieldDisplay(field, activeTab.id)}
                                </strong>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </section>
              )
            })}
          </div>
        )}
      </main>

      {/* Modal / Pop-up de edição por seção */}
      {editingSection && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-[1px]"
          onClick={() => {
            if (!salvandoModal) setEditingSection(null)
          }}
        >
          <div
            className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between bg-emerald-700 px-5 py-3.5 text-white">
              <div>
                <span className="block text-[11px] font-semibold uppercase tracking-wider text-emerald-200">
                  Editar Seção
                </span>
                <h3 className="text-base font-bold">{editingSection.section.title}</h3>
              </div>
              <button
                type="button"
                disabled={salvandoModal}
                onClick={() => setEditingSection(null)}
                className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={salvarModalSecao} className="space-y-4 overflow-y-auto p-5">
              {(() => {
                const sec = editingSection.section
                let modalImgUrl = sec.image_url
                if (sec.image_selector_field && sec.image_map) {
                  const selVal = String(modalValues[sec.image_selector_field] ?? '')
                  if (selVal && sec.image_map[selVal]) {
                    modalImgUrl = sec.image_map[selVal]
                  }
                }
                if (!modalImgUrl) return null
                return (
                  <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                    <img
                      src={modalImgUrl}
                      alt={sec.image_alt || sec.title}
                      className="max-h-52 w-auto rounded-lg object-contain"
                    />
                  </div>
                )
              })()}

              {(() => {
                const modalTipoBobina =
                  editingSection.section.id === 'bobinado'
                    ? String(modalValues['tipo_bobina'] ?? '')
                    : undefined
                const split = splitSectionFields(
                  editingSection.section,
                  editingSection.section.barras_toggle ? modalBarrasIguais : undefined,
                  modalTipoBobina
                )
                const mostrarToggle =
                  Boolean(editingSection.section.barras_toggle) &&
                  !editingSection.section.barras_toggle?.readonly_toggle &&
                  !isMultiespirasBobinado(editingSection.section, modalTipoBobina)

                return (
                  <>
                    {mostrarToggle && (
                      <label className="flex cursor-pointer items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs font-semibold text-emerald-900">
                        <span>Barras de fundo e topo iguais</span>
                        <input
                          type="checkbox"
                          checked={modalBarrasIguais}
                          onChange={(e) => setModalBarrasIguais(e.target.checked)}
                          className="h-4 w-4 rounded border-emerald-300 text-emerald-600 focus:ring-emerald-500"
                        />
                      </label>
                    )}

                    {split.beforeBarFields.length > 0 && (
                      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                        {split.beforeBarFields.map(renderModalInput)}
                      </div>
                    )}

                    {split.hasDualBarGroup && (
                      <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4">
                        {(split.beforeBarFields.length > 0 || split.afterBarFields.length > 0) && (
                          <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-600">
                            {split.groupTitle}
                          </h4>
                        )}

                        {split.barrasIguais ? (
                          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                            {split.singleBarFields.map(renderModalInput)}
                          </div>
                        ) : (
                          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                            <div className="space-y-3 rounded-xl border border-emerald-200/80 bg-white p-3.5">
                              <div className="border-b border-emerald-100 pb-1.5 text-xs font-bold text-emerald-800">
                                Barra de Topo
                              </div>
                              {split.topoFields.map(renderModalInput)}
                            </div>

                            <div className="space-y-3 rounded-xl border border-sky-200/80 bg-white p-3.5">
                              <div className="border-b border-sky-100 pb-1.5 text-xs font-bold text-sky-800">
                                Barra de Fundo
                              </div>
                              {split.fundoFields.map(renderModalInput)}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {split.afterBarFields.length > 0 && (
                      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                        {split.afterBarFields.map(renderModalInput)}
                      </div>
                    )}

                    {editingSection.tabId === 'perifericos' && editingSection.section.id === 'inferior' && (
                      <div className="space-y-4">
                        {([
                          ['barra_terminal', 'Barra à terminal'],
                          ['fora_carcaca', 'Cabo fora da carcaça'],
                        ] as const).map(([tipo, titulo]) => {
                          const current = modalCables[tipo]
                          const nextNumber = Math.max(0, ...current.map((c) => c.numero || 0))
                          return (
                            <section key={tipo} className="rounded-xl border border-slate-200 p-4">
                              <div className="mb-3 flex items-center justify-between gap-2">
                                <h4 className="text-xs font-bold text-slate-800">{titulo}</h4>
                                <button type="button" onClick={() => adicionarCabo(tipo)} className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700">
                                  Adicionar cabo
                                </button>
                              </div>
                              {current.length === 0 && <p className="text-xs text-slate-400">Nenhum cabo cadastrado.</p>}
                              <div className="space-y-3">
                                {current.map((cabo, index) => (
                                  <div key={tipo + '-' + index} className="grid grid-cols-1 gap-3 rounded-lg bg-slate-50 p-3 sm:grid-cols-12 sm:items-end">
                                    <div className="sm:col-span-1">
                                      <span className="block text-[10px] font-semibold text-slate-500">Nº</span>
                                      <strong className="text-sm">{cabo.numero ?? nextNumber + current.slice(0, index).filter((item) => item.numero === null).length}</strong>
                                    </div>
                                    <label className="sm:col-span-5">
                                      <span className="mb-1 block text-[10px] font-semibold text-slate-600">Descrição</span>
                                      <input value={cabo.descricao} maxLength={150} onChange={(e) => atualizarCabo(tipo, index, { descricao: e.target.value })} className={inputBase} />
                                    </label>
                                    <label className="sm:col-span-3">
                                      <span className="mb-1 block text-[10px] font-semibold text-slate-600">Comprimento (m)</span>
                                      <input type="number" min="0" step="0.01" value={cabo.comprimento} onChange={(e) => atualizarCabo(tipo, index, { comprimento: e.target.value })} className={inputBase} />
                                    </label>
                                    <label className="sm:col-span-2">
                                      <span className="mb-1 block text-[10px] font-semibold text-slate-600">Quantidade</span>
                                      <input type="number" min="1" step="1" value={cabo.quantidade} onChange={(e) => atualizarCabo(tipo, index, { quantidade: e.target.value })} className={inputBase} />
                                    </label>
                                    <button type="button" onClick={() => setModalCables((prev) => ({ ...prev, [tipo]: prev[tipo].filter((_, i) => i !== index) }))} className="rounded-lg p-2 text-rose-600 hover:bg-rose-50 sm:col-span-1" aria-label={'Remover registro ' + (cabo.numero ?? index + 1)}>
                                      <X className="h-4 w-4" />
                                    </button>
                                  </div>
                                ))}
                              </div>
                            </section>
                          )
                        })}
                      </div>
                    )}
                  </>
                )
              })()}

              <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  disabled={salvandoModal}
                  onClick={() => setEditingSection(null)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={salvandoModal}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-60"
                >
                  {salvandoModal ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Check className="h-3.5 w-3.5" />
                  )}
                  Salvar Alterações
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-[60]">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success' ? 'bg-emerald-600' : 'bg-rose-600'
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
