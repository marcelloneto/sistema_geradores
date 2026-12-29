import type { FieldOption, ProntuarioField, ProntuarioSection, ProntuarioTab } from './types'

export function resolverOpcoesCampo(
  field: Pick<ProntuarioField, 'options' | 'options_ref' | 'options_extra'> | null | undefined,
  catalogoMateriais?: Record<string, FieldOption[]>
): FieldOption[] {
  if (!field) return []
  if (Array.isArray(field.options)) return field.options
  const base = (field.options_ref && catalogoMateriais?.[field.options_ref]) || []
  const extras = field.options_extra || []
  if (extras.length === 0) return base
  const vistos = new Set(base.map((opt) => opt.value))
  const combinadas = [...base]
  for (const extra of extras) {
    if (!vistos.has(extra.value)) {
      combinadas.push(extra)
      vistos.add(extra.value)
    }
  }
  return combinadas
}

export function mostrarCampoResinaImpregnacao(section: ProntuarioSection, processo?: string): boolean {
  const info = section.impregnacao_info
  const efetivo = info?.obrigatorio ? info.processo_efetivo : processo ?? info?.processo_efetivo
  return Boolean(efetivo && info?.processos_com_resina?.includes(efetivo))
}

export interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

export const PRONTUARIO_INPUT_BASE =
  'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 disabled:cursor-not-allowed disabled:bg-slate-100 disabled:text-slate-500'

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

export interface ProtectionMaterialConfig {
  typeField: string
  varnishField: string
  tapeField: string
}

export const PROTECTION_MATERIAL_CONFIGS: Record<string, ProtectionMaterialConfig> = {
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

export function atualizarCampoBobinagem(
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

export function getCookie(name: string): string {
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

export function formatDecimalPlaces(value: string): string {
  const numericValue = parseDecimalValue(value)
  return numericValue === null ? value : decimalFormatter.format(numericValue)
}

export function normalizeDecimalValue(value: string): string {
  const numericValue = parseDecimalValue(value)
  return numericValue === null ? value : numericValue.toFixed(2)
}

export function getFieldDisplay(field: ProntuarioField, tabId: string): string {
  if (tabId === 'geometricos' && field.type === 'number' && typeof field.value === 'string') {
    return formatDecimalPlaces(field.value) || field.display || '—'
  }
  return field.display || '—'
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

export function isMultiespirasBobinado(
  section: ProntuarioSection,
  tipoBobinaOverride?: string
): boolean {
  return section.id === 'bobinado' && getTipoBobinaFromSection(section, tipoBobinaOverride) === 'multiespiras'
}

export interface SectionFieldsSplit {
  beforeBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  afterBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  barrasIguais: boolean
  hasDualBarGroup: boolean
  groupTitle: string
  singleBarFields: Array<ProntuarioField & { effectiveLabel: string }>
  topoFields: Array<ProntuarioField & { effectiveLabel: string }>
  fundoFields: Array<ProntuarioField & { effectiveLabel: string }>
}

export function splitSectionFields(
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
  if (section.fields_after_barras?.length) {
    const camposAposBarras = new Set(section.fields_after_barras)
    beforeBarFields = normalFields.filter((field) => !camposAposBarras.has(field.name))
    afterBarFields = normalFields.filter((field) => camposAposBarras.has(field.name))
  } else if (section.id === 'bobinado') {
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

export function extrairMapaBobinagem(bobTab?: ProntuarioTab): {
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
