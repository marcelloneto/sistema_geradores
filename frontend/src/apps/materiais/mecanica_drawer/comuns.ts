/**
 * Tipos e utilitários compartilhados pelos widgets do Drawer do Catálogo de Materiais.
 */

export interface BitolaOption {
  id: number
  tipo_material: string
  rotulo: string
  formato: string
  tipo_abas: string
  espessura_mm: number | null
  largura_mm: number | null
  aba_b_mm: number | null
  altura_mm: number | null
  diametro_externo_mm: number | null
}

export interface NormaFixadorOption {
  codigo: string
  tipo_fixador_padrao: string
  prefixo_codigo: string
  sufixo_codigo?: string
  descricao: string
}

export interface RegraCodificacaoOption {
  subtipo: string
  prefixo: string
  sufixo: string
}

export interface ConfigMecanicaDrawer {
  tipo_material: string
  bitolas: BitolaOption[]
  densidades_ligas: Record<string, number>
  siglas_ligas?: Record<string, string>
  regras_codificacao?: RegraCodificacaoOption[]
  roscas_metricas: string[]
  roscas_polegada: string[]
  normas_fixador: NormaFixadorOption[]
  url_criar_liga: string
  url_criar_bitola: string
  url_criar_opcao_tecnica: string
  url_criar_norma: string
}

export interface ResumoCardItem {
  label: string
  valor: string
  destaque?: boolean
}

export function lerConfigMecanica(container: HTMLElement): ConfigMecanicaDrawer | null {
  const el = container.querySelector<HTMLScriptElement>('#mat-config-mecanica')
  if (!el || !el.textContent) return null
  try {
    return JSON.parse(el.textContent) as ConfigMecanicaDrawer
  } catch {
    return null
  }
}

export function salvarConfigMecanica(container: HTMLElement, cfg: ConfigMecanicaDrawer) {
  const el = container.querySelector<HTMLScriptElement>('#mat-config-mecanica')
  if (el) el.textContent = JSON.stringify(cfg)
}

export function setFieldVisible(container: HTMLElement, fieldName: string, visible: boolean) {
  const wrap = container.querySelector<HTMLElement>(`[data-field-name="${fieldName}"]`)
  if (!wrap) return
  wrap.classList.toggle('d-none', !visible)
}

export function setInputVal(container: HTMLElement, id: string, val: number | string | null | undefined) {
  const el = container.querySelector<HTMLInputElement>(`#${id}`)
  if (!el) return
  if (val === null || val === undefined || val === '') {
    el.value = ''
    return
  }
  el.value = String(val)
}

export function parseNum(container: HTMLElement, id: string): number {
  const el = container.querySelector<HTMLInputElement>(`#${id}`)
  if (!el || !el.value) return 0
  const n = parseFloat(el.value.replace(',', '.'))
  return Number.isFinite(n) ? n : 0
}

export function fmtBr(n: number, maxCasas = 3): string {
  return n.toLocaleString('pt-BR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: maxCasas,
  })
}

export function renderizarResumoDerivado(
  container: HTMLElement,
  itens: ResumoCardItem[],
  mensagemVazio?: string
) {
  const bloco = container.querySelector<HTMLElement>('#bloco-resumo-derivado')
  const grid = container.querySelector<HTMLElement>('#resumo-derivado-grid')
  const vazio = container.querySelector<HTMLElement>('#resumo-derivado-vazio')
  if (!bloco || !grid) return

  bloco.classList.remove('d-none')
  grid.innerHTML = ''

  if (itens.length === 0) {
    if (vazio) {
      if (mensagemVazio) vazio.textContent = mensagemVazio
      vazio.classList.remove('d-none')
    }
    return
  }

  if (vazio) vazio.classList.add('d-none')

  const colClass = itens.length <= 2 ? 'col-6' : 'col-6 col-sm-4'
  itens.forEach((item) => {
    const col = document.createElement('div')
    col.className = colClass

    const card = document.createElement('div')
    card.className = item.destaque
      ? 'border border-primary-subtle rounded-2 bg-white h-100'
      : 'border rounded-2 bg-white h-100'
    card.style.padding = '0.45rem 0.65rem'

    const lbl = document.createElement('div')
    lbl.className = 'text-muted'
    lbl.style.fontSize = '0.72rem'
    lbl.textContent = item.label

    const val = document.createElement('div')
    val.className = item.destaque
      ? 'fw-bold text-primary small font-monospace mt-1'
      : 'fw-semibold text-dark small font-monospace mt-1'
    val.textContent = item.valor || '—'

    card.appendChild(lbl)
    card.appendChild(val)
    col.appendChild(card)
    grid.appendChild(col)
  })
}
