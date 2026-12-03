/**
 * Lógica dinâmica dos formulários no Drawer do Catálogo de Materiais:
 *  - Seleção de Bitola Comercial (tabela BitolaComercial em mm) com botão '+' de criação rápida
 *  - Bloco compacto somente leitura com medidas da bitola, densidade e peso linear/específico
 *  - Preenchimento automático de Densidade (kg/m³) pela Liga (LigaMetalicaConfig) e Metal do Condutor
 *  - Cascata progressiva em Fixadores (Categoria -> Estilo -> Cabeça -> Norma (+ '+') -> Rosca (+ '+'))
 *  - Gerenciamento dinâmico do inline formset de Preços por Fornecedor / Cotações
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

interface ResumoCardItem {
  label: string
  valor: string
  destaque?: boolean
}

const CAMPOS_DERIVADOS_ESTRUTURAIS: Record<string, string[]> = {
  chapa: ['espessura_mm', 'densidade_kg_m3', 'peso_especifico_kg_m2'],
  barra_chata: ['largura_mm', 'espessura_mm', 'densidade_kg_m3', 'peso_linear_kg_m'],
  cantoneira: ['aba_a_mm', 'aba_b_mm', 'espessura_mm', 'densidade_kg_m3', 'peso_linear_kg_m'],
  tubo_perfil: [
    'diametro_externo_mm',
    'altura_mm',
    'largura_mm',
    'espessura_parede_mm',
    'densidade_kg_m3',
    'peso_linear_kg_m',
  ],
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

function setFieldVisible(container: HTMLElement, fieldName: string, visible: boolean) {
  const wrap = container.querySelector<HTMLElement>(`[data-field-name="${fieldName}"]`)
  if (!wrap) return
  wrap.classList.toggle('d-none', !visible)
}

function setInputVal(container: HTMLElement, id: string, val: number | string | null | undefined) {
  const el = container.querySelector<HTMLInputElement>(`#${id}`)
  if (!el) return
  if (val === null || val === undefined || val === '') {
    el.value = ''
    return
  }
  el.value = String(val)
}

function parseNum(container: HTMLElement, id: string): number {
  const el = container.querySelector<HTMLInputElement>(`#${id}`)
  if (!el || !el.value) return 0
  const n = parseFloat(el.value.replace(',', '.'))
  return Number.isFinite(n) ? n : 0
}

function fmtBr(n: number, maxCasas = 3): string {
  return n.toLocaleString('pt-BR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: maxCasas,
  })
}

function renderizarResumoDerivado(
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

export function atualizarResumoDerivadoEstrutural(container: HTMLElement) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return
  if (!['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil'].includes(cfg.tipo_material)) return

  const dens = parseNum(container, 'id_densidade_kg_m3')
  const itens: ResumoCardItem[] = []

  if (cfg.tipo_material === 'chapa') {
    const esp = parseNum(container, 'id_espessura_mm')
    const peso = parseNum(container, 'id_peso_especifico_kg_m2')
    if (esp > 0) itens.push({ label: 'Espessura', valor: `${fmtBr(esp, 3)} mm` })
    if (dens > 0) itens.push({ label: 'Densidade', valor: `${fmtBr(dens, 2)} kg/m³` })
    if (peso > 0) itens.push({ label: 'Peso específico', valor: `${fmtBr(peso, 3)} kg/m²`, destaque: true })
  } else if (cfg.tipo_material === 'barra_chata') {
    const larg = parseNum(container, 'id_largura_mm')
    const esp = parseNum(container, 'id_espessura_mm')
    const peso = parseNum(container, 'id_peso_linear_kg_m')
    if (larg > 0) itens.push({ label: 'Largura', valor: `${fmtBr(larg, 3)} mm` })
    if (esp > 0) itens.push({ label: 'Espessura', valor: `${fmtBr(esp, 3)} mm` })
    if (dens > 0) itens.push({ label: 'Densidade', valor: `${fmtBr(dens, 2)} kg/m³` })
    if (peso > 0) itens.push({ label: 'Peso linear', valor: `${fmtBr(peso, 3)} kg/m`, destaque: true })
  } else if (cfg.tipo_material === 'cantoneira') {
    const tipoAbas = container.querySelector<HTMLSelectElement>('#id_tipo_abas')?.value || 'iguais'
    const abaA = parseNum(container, 'id_aba_a_mm')
    const abaB = tipoAbas === 'iguais' ? abaA : parseNum(container, 'id_aba_b_mm')
    const esp = parseNum(container, 'id_espessura_mm')
    const peso = parseNum(container, 'id_peso_linear_kg_m')
    if (abaA > 0) {
      itens.push({ label: tipoAbas === 'iguais' ? 'Aba' : 'Aba A', valor: `${fmtBr(abaA, 3)} mm` })
    }
    if (tipoAbas === 'desiguais' && abaB > 0) {
      itens.push({ label: 'Aba B', valor: `${fmtBr(abaB, 3)} mm` })
    }
    if (esp > 0) itens.push({ label: 'Espessura', valor: `${fmtBr(esp, 3)} mm` })
    if (dens > 0) itens.push({ label: 'Densidade', valor: `${fmtBr(dens, 2)} kg/m³` })
    if (peso > 0) itens.push({ label: 'Peso linear', valor: `${fmtBr(peso, 3)} kg/m`, destaque: true })
  } else if (cfg.tipo_material === 'tubo_perfil') {
    const fmt = container.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
    const d = parseNum(container, 'id_diametro_externo_mm')
    const h = parseNum(container, 'id_altura_mm')
    const b = ['tubo_quadrado', 'barra_quadrada'].includes(fmt) ? h : parseNum(container, 'id_largura_mm')
    const t = parseNum(container, 'id_espessura_parede_mm')
    const peso = parseNum(container, 'id_peso_linear_kg_m')

    if (d > 0 && ['tubo_redondo', 'barra_redonda'].includes(fmt)) {
      itens.push({ label: 'Diâmetro externo', valor: `Ø ${fmtBr(d, 3)} mm` })
    }
    if (h > 0 && !['tubo_redondo', 'barra_redonda'].includes(fmt)) {
      itens.push({
        label: ['tubo_quadrado', 'barra_quadrada'].includes(fmt) ? 'Lado' : 'Altura',
        valor: `${fmtBr(h, 3)} mm`,
      })
    }
    if (b > 0 && ['tubo_retangular', 'perfil_u', 'perfil_i', 'outro'].includes(fmt)) {
      itens.push({ label: 'Largura', valor: `${fmtBr(b, 3)} mm` })
    }
    if (t > 0 && !['barra_redonda', 'barra_quadrada'].includes(fmt)) {
      itens.push({ label: 'Espessura parede', valor: `${fmtBr(t, 3)} mm` })
    }
    if (dens > 0) itens.push({ label: 'Densidade', valor: `${fmtBr(dens, 2)} kg/m³` })
    if (peso > 0) itens.push({ label: 'Peso linear', valor: `${fmtBr(peso, 3)} kg/m`, destaque: true })
  }

  renderizarResumoDerivado(
    container,
    itens,
    'Selecione uma bitola comercial ou clique em (+) para cadastrar uma nova.'
  )
}

export function recalcularMassaMecanica(container: HTMLElement) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return
  const dens = parseNum(container, 'id_densidade_kg_m3')

  if (dens > 0) {
    if (cfg.tipo_material === 'chapa') {
      const esp = parseNum(container, 'id_espessura_mm')
      if (esp > 0) {
        const massaM2 = (esp / 1000) * dens
        setInputVal(container, 'id_peso_especifico_kg_m2', massaM2.toFixed(3))
      } else {
        setInputVal(container, 'id_peso_especifico_kg_m2', '')
      }
    } else if (cfg.tipo_material === 'barra_chata') {
      const esp = parseNum(container, 'id_espessura_mm')
      const larg = parseNum(container, 'id_largura_mm')
      if (esp > 0 && larg > 0) {
        const areaM2 = (esp * larg) / 1_000_000
        setInputVal(container, 'id_peso_linear_kg_m', (areaM2 * dens).toFixed(4))
      } else {
        setInputVal(container, 'id_peso_linear_kg_m', '')
      }
    } else if (cfg.tipo_material === 'cantoneira') {
      const tipoAbas = container.querySelector<HTMLSelectElement>('#id_tipo_abas')?.value || 'iguais'
      const abaA = parseNum(container, 'id_aba_a_mm')
      const abaB = tipoAbas === 'iguais' ? abaA : parseNum(container, 'id_aba_b_mm')
      const esp = parseNum(container, 'id_espessura_mm')
      if (abaA > 0 && abaB > 0 && esp > 0) {
        const areaMm2 = (abaA + abaB - esp) * esp
        if (areaMm2 > 0) {
          setInputVal(container, 'id_peso_linear_kg_m', ((areaMm2 / 1_000_000) * dens).toFixed(4))
        }
      } else {
        setInputVal(container, 'id_peso_linear_kg_m', '')
      }
    } else if (cfg.tipo_material === 'tubo_perfil') {
      const fmt = container.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
      const d = parseNum(container, 'id_diametro_externo_mm')
      const h = parseNum(container, 'id_altura_mm')
      const b = ['tubo_quadrado', 'barra_quadrada'].includes(fmt) ? h : parseNum(container, 'id_largura_mm')
      const t = parseNum(container, 'id_espessura_parede_mm')
      let areaMm2 = 0
      if (fmt === 'barra_redonda' && d > 0) {
        areaMm2 = Math.PI * (d / 2) ** 2
      } else if (fmt === 'tubo_redondo' && d > 0 && t > 0 && d > 2 * t) {
        areaMm2 = Math.PI * ((d / 2) ** 2 - (d / 2 - t) ** 2)
      } else if (fmt === 'barra_quadrada' && h > 0) {
        areaMm2 = h * h
      } else if ((fmt === 'tubo_quadrado' || fmt === 'tubo_retangular') && h > 0 && b > 0 && t > 0) {
        areaMm2 = h * b - Math.max(0, h - 2 * t) * Math.max(0, b - 2 * t)
      } else if ((fmt === 'perfil_u' || fmt === 'perfil_i') && h > 0 && b > 0 && t > 0) {
        areaMm2 = (h + 2 * Math.max(0, b - t)) * t
      }
      if (areaMm2 > 0) {
        setInputVal(container, 'id_peso_linear_kg_m', ((areaMm2 / 1_000_000) * dens).toFixed(4))
      } else {
        setInputVal(container, 'id_peso_linear_kg_m', '')
      }
    }
  }

  atualizarResumoDerivadoEstrutural(container)
}

export function sincronizarDensidadePorLiga(container: HTMLElement, forcar = true) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return
  const selLiga = container.querySelector<HTMLSelectElement>('#id_liga_metalica')
  const inpDens = container.querySelector<HTMLInputElement>('#id_densidade_kg_m3')
  if (!selLiga || !inpDens) return

  const dens = cfg.densidades_ligas[selLiga.value]
  if (dens && (forcar || !inpDens.value.trim())) {
    inpDens.value = dens.toFixed(2)
  }
  recalcularMassaMecanica(container)
}

function limparDimensoesEstruturais(container: HTMLElement) {
  ;[
    'id_espessura_mm',
    'id_largura_mm',
    'id_aba_a_mm',
    'id_aba_b_mm',
    'id_altura_mm',
    'id_diametro_externo_mm',
    'id_espessura_parede_mm',
    'id_peso_especifico_kg_m2',
    'id_peso_linear_kg_m',
  ].forEach((id) => setInputVal(container, id, ''))
}

function popularSelectBitolas(container: HTMLElement, cfg: ConfigMecanicaDrawer, valorForcado?: string) {
  const selBitola = container.querySelector<HTMLSelectElement>('#select-bitola-comercial')
  const inpManual = container.querySelector<HTMLInputElement>('#id_bitola_comercial')
  if (!selBitola || !inpManual) return

  let lista = cfg.bitolas || []
  if (cfg.tipo_material === 'cantoneira') {
    const tipoAbas = container.querySelector<HTMLSelectElement>('#id_tipo_abas')?.value || 'iguais'
    lista = lista.filter((b) => !b.tipo_abas || b.tipo_abas === tipoAbas)
  } else if (cfg.tipo_material === 'tubo_perfil') {
    const fmt = container.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
    if (fmt) lista = lista.filter((b) => !b.formato || b.formato === fmt)
  }

  const valorAtual = (valorForcado ?? inpManual.value ?? '').trim()
  selBitola.innerHTML = '<option value="">Selecione a bitola comercial...</option>'
  let encontrou = false
  lista.forEach((b) => {
    const opt = document.createElement('option')
    opt.value = b.rotulo
    opt.textContent = b.rotulo
    if (valorAtual && b.rotulo === valorAtual) {
      opt.selected = true
      encontrou = true
    }
    selBitola.appendChild(opt)
  })

  // Preserva rótulo já salvo em materiais legados que ainda não estejam na tabela BitolaComercial
  if (valorAtual && !encontrou) {
    const optLegado = document.createElement('option')
    optLegado.value = valorAtual
    optLegado.textContent = valorAtual
    optLegado.selected = true
    selBitola.appendChild(optLegado)
  }
}

function aplicarBitolaSelecionada(container: HTMLElement, cfg: ConfigMecanicaDrawer) {
  const selBitola = container.querySelector<HTMLSelectElement>('#select-bitola-comercial')
  const inpManual = container.querySelector<HTMLInputElement>('#id_bitola_comercial')
  if (!selBitola || !inpManual) return

  const rotulo = selBitola.value
  inpManual.value = rotulo
  const item = cfg.bitolas.find((b) => b.rotulo === rotulo)
  if (!item) {
    if (!rotulo) limparDimensoesEstruturais(container)
    recalcularMassaMecanica(container)
    return
  }

  if (cfg.tipo_material === 'chapa') {
    setInputVal(container, 'id_espessura_mm', item.espessura_mm)
  } else if (cfg.tipo_material === 'barra_chata') {
    setInputVal(container, 'id_largura_mm', item.largura_mm)
    setInputVal(container, 'id_espessura_mm', item.espessura_mm)
  } else if (cfg.tipo_material === 'cantoneira') {
    setInputVal(container, 'id_aba_a_mm', item.largura_mm)
    setInputVal(container, 'id_aba_b_mm', item.aba_b_mm ?? item.largura_mm)
    setInputVal(container, 'id_espessura_mm', item.espessura_mm)
  } else if (cfg.tipo_material === 'tubo_perfil') {
    setInputVal(container, 'id_diametro_externo_mm', item.diametro_externo_mm)
    setInputVal(container, 'id_altura_mm', item.altura_mm)
    setInputVal(container, 'id_largura_mm', item.largura_mm)
    setInputVal(container, 'id_espessura_parede_mm', item.espessura_mm)
  }
  recalcularMassaMecanica(container)
}

export function selecionarNovaBitolaCriada(container: HTMLElement, novaBitola: BitolaOption) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return
  cfg.bitolas = [...cfg.bitolas.filter((b) => b.rotulo !== novaBitola.rotulo), novaBitola]
  salvarConfigMecanica(container, cfg)
  popularSelectBitolas(container, cfg, novaBitola.rotulo)
  aplicarBitolaSelecionada(container, cfg)
}

// ---------------------------------------------------------------------------
// Cascata progressiva de Fixadores (com seleção de Norma + Rosca e criação rápida '+')
// ---------------------------------------------------------------------------
function atualizarResumoFixador(container: HTMLElement) {
  const selTipoFix = container.querySelector<HTMLSelectElement>('#id_tipo_fixador')
  const selCat = container.querySelector<HTMLSelectElement>('#fix-cascata-categoria')
  const selEst = container.querySelector<HTMLSelectElement>('#fix-cascata-estilo')
  const inpNorma = container.querySelector<HTMLInputElement>('#id_norma')
  const inpRosca = container.querySelector<HTMLInputElement>('#id_rosca_bitola')
  const tipoLabel = selTipoFix?.selectedOptions[0]?.textContent?.trim() || selTipoFix?.value || '—'
  const normaVal = (inpNorma?.value || '').trim() || '—'
  const roscaVal = (inpRosca?.value || '').trim() || '—'

  let labelBitola = 'Rosca / Bitola'
  if (selCat?.value === 'anel_elastico') {
    labelBitola = selEst?.value === 'interno' ? 'Diâmetro do Furo' : 'Diâmetro do Eixo'
  } else if (selCat?.value === 'pino_chaveta' || selCat?.value === 'outro') {
    labelBitola = 'Bitola / Dimensão'
  }

  renderizarResumoDerivado(container, [
    { label: 'Tipo de Fixador', valor: tipoLabel },
    { label: 'Norma Técnica', valor: normaVal },
    { label: labelBitola, valor: roscaVal, destaque: true },
  ])
}

function popularSelectNormasFixador(
  container: HTMLElement,
  cfg: ConfigMecanicaDrawer,
  valorAlvo?: string
) {
  const selNorma = container.querySelector<HTMLSelectElement>('#fix-cascata-norma')
  const inpNorma = container.querySelector<HTMLInputElement>('#id_norma')
  if (!selNorma) return

  const atual = (valorAlvo ?? inpNorma?.value ?? '').trim()
  selNorma.innerHTML = '<option value="">Selecione a norma...</option>'
  let encontrou = false
  cfg.normas_fixador.forEach((n) => {
    const label = n.descricao ? `${n.codigo} — ${n.descricao}` : n.codigo
    const opt = new Option(label, n.codigo)
    if (atual && n.codigo.toUpperCase() === atual.toUpperCase()) {
      opt.selected = true
      encontrou = true
    }
    selNorma.add(opt)
  })
  if (atual && !encontrou) {
    const optExtra = new Option(atual, atual, true, true)
    selNorma.add(optExtra)
  }
}

function inicializarCascataFixador(container: HTMLElement, cfg: ConfigMecanicaDrawer) {
  const bloco = container.querySelector<HTMLElement>('#bloco-cascata-fixador')
  if (!bloco) return

  const selCat = container.querySelector<HTMLSelectElement>('#fix-cascata-categoria')!
  const selEst = container.querySelector<HTMLSelectElement>('#fix-cascata-estilo')!
  const selCab = container.querySelector<HTMLSelectElement>('#fix-cascata-cabeca')!
  const selNorma = container.querySelector<HTMLSelectElement>('#fix-cascata-norma')
  const selSis = container.querySelector<HTMLSelectElement>('#fix-cascata-sistema')!
  const selRosca = container.querySelector<HTMLSelectElement>('#fix-cascata-rosca')!

  const wrapEst = container.querySelector<HTMLElement>('#fix-wrap-estilo')!
  const lblEst = container.querySelector<HTMLElement>('#fix-lbl-estilo')!
  const wrapCab = container.querySelector<HTMLElement>('#fix-wrap-cabeca')!
  const wrapSis = container.querySelector<HTMLElement>('#fix-wrap-sistema')!
  const wrapRosca = container.querySelector<HTMLElement>('#fix-wrap-rosca-sel')!

  const inpTipoFix = container.querySelector<HTMLSelectElement>('#id_tipo_fixador')
  const inpNorma = container.querySelector<HTMLInputElement>('#id_norma')
  const inpRosca = container.querySelector<HTMLInputElement>('#id_rosca_bitola')

  // Campos controlados pela cascata ficam ocultos e exibidos no resumo somente leitura
  setFieldVisible(container, 'tipo_fixador', false)
  setFieldVisible(container, 'norma', false)

  function popularEstilos() {
    const cat = selCat.value
    selEst.innerHTML = ''
    if (cat === 'parafuso') {
      lblEst.textContent = '2. Acionamento (Parafuso)'
      wrapEst.classList.remove('d-none')
      ;[
        ['allen', 'Allen (Sextavado Interno)'],
        ['sextavado', 'Sextavado'],
        ['outro', 'Outro Parafuso'],
      ].forEach(([v, l]) => selEst.add(new Option(l, v)))
    } else if (cat === 'arruela') {
      lblEst.textContent = '2. Tipo de Arruela'
      wrapEst.classList.remove('d-none')
      ;[
        ['lisa', 'Arruela Lisa (DIN 125)'],
        ['pressao', 'Arruela de Pressão (DIN 127)'],
      ].forEach(([v, l]) => selEst.add(new Option(l, v)))
    } else if (cat === 'anel_elastico') {
      lblEst.textContent = '2. Aplicação (Anel Elástico)'
      wrapEst.classList.remove('d-none')
      ;[
        ['externo', 'Para Eixo / Externo (DIN 471)'],
        ['interno', 'Para Furo / Interno (DIN 472)'],
      ].forEach(([v, l]) => selEst.add(new Option(l, v)))
    } else {
      wrapEst.classList.add('d-none')
    }
  }

  function popularRoscas() {
    const cfgAtual = lerConfigMecanica(container) || cfg
    const sis = selSis.value
    const atual = (inpRosca?.value || '').trim()
    selRosca.innerHTML = ''
    const opcoes = sis === 'polegada' ? cfgAtual.roscas_polegada : cfgAtual.roscas_metricas
    selRosca.add(new Option('Selecione a rosca...', ''))
    let encontrou = false
    opcoes.forEach((r) => {
      const opt = new Option(r, r)
      if (atual && r === atual) {
        opt.selected = true
        encontrou = true
      }
      selRosca.add(opt)
    })
    if (atual && !encontrou && ['parafuso', 'porca', 'arruela', 'prisioneiro'].includes(selCat.value)) {
      selRosca.add(new Option(atual, atual, true, true))
    }
  }

  function sincronizarCamposFixador(sugerirNorma: boolean) {
    const cfgAtual = lerConfigMecanica(container) || cfg
    const cat = selCat.value
    const est = selEst.value
    const cab = selCab.value

    wrapCab.classList.toggle('d-none', !(cat === 'parafuso' && est === 'allen'))

    const temComprimento = ['parafuso', 'prisioneiro', 'pino_chaveta', 'outro'].includes(cat)
    setFieldVisible(container, 'comprimento_mm', temComprimento)
    if (!temComprimento) {
      setInputVal(container, 'id_comprimento_mm', '')
    }

    const temClasseResistencia = ['parafuso', 'porca', 'prisioneiro', 'outro'].includes(cat)
    setFieldVisible(container, 'classe_resistencia', temClasseResistencia)
    if (!temClasseResistencia) {
      setInputVal(container, 'id_classe_resistencia', '')
    }

    const usaRoscaPadrao = ['parafuso', 'porca', 'arruela', 'prisioneiro'].includes(cat)
    wrapSis.classList.toggle('d-none', !usaRoscaPadrao)
    wrapRosca.classList.toggle('d-none', !usaRoscaPadrao)
    // Para categorias sem rosca padrão (ex.: anel elástico / chaveta), mantém o campo editável com rótulo contextual
    setFieldVisible(container, 'rosca_bitola', !usaRoscaPadrao)
    const wrapRoscaField = container.querySelector<HTMLElement>('[data-field-name="rosca_bitola"]')
    const lblRoscaField = wrapRoscaField?.querySelector<HTMLLabelElement>('label')
    if (lblRoscaField && inpRosca) {
      if (cat === 'anel_elastico') {
        const isInterno = est === 'interno'
        lblRoscaField.textContent = isInterno ? 'Diâmetro do Furo (mm)' : 'Diâmetro do Eixo (mm)'
        inpRosca.placeholder = isInterno ? 'Ex.: I 170 ou 170' : 'Ex.: E 170 ou 170'
      } else if (!usaRoscaPadrao) {
        lblRoscaField.textContent = 'Bitola / Dimensão'
        inpRosca.placeholder = 'Ex.: 12 × 8 mm'
      } else {
        lblRoscaField.textContent = 'Rosca / Bitola'
        inpRosca.placeholder = ''
      }
    }

    let tipoFix = 'outro'
    let normaSug = ''
    if (cat === 'parafuso') {
      if (est === 'allen') {
        if (cab === 'conica') {
          tipoFix = 'parafuso_allen_conico'
          normaSug = 'ISO 10642'
        } else if (cab === 'sem_cabeca') {
          tipoFix = 'parafuso_allen'
          normaSug = 'DIN 916'
        } else {
          tipoFix = 'parafuso_allen'
          normaSug = 'DIN 912'
        }
      } else if (est === 'sextavado') {
        tipoFix = 'parafuso_sextavado'
        normaSug = 'DIN 933'
      }
    } else if (cat === 'porca') {
      tipoFix = 'porca'
      normaSug = 'DIN 934'
    } else if (cat === 'arruela') {
      tipoFix = est === 'pressao' ? 'arruela_pressao' : 'arruela_lisa'
      normaSug = est === 'pressao' ? 'DIN 127' : 'DIN 125'
    } else if (cat === 'prisioneiro') {
      tipoFix = 'prisioneiro'
      normaSug = 'DIN 975'
    } else if (cat === 'anel_elastico') {
      tipoFix = 'pino_chaveta'
      normaSug = est === 'interno' ? 'DIN 472' : 'DIN 471'
    } else if (cat === 'pino_chaveta') {
      tipoFix = 'pino_chaveta'
      normaSug = 'DIN 6885'
    }

    if (inpTipoFix) inpTipoFix.value = tipoFix
    if (sugerirNorma && normaSug) {
      if (inpNorma) inpNorma.value = normaSug
      popularSelectNormasFixador(container, cfgAtual, normaSug)
    } else {
      popularSelectNormasFixador(container, cfgAtual)
    }

    atualizarResumoFixador(container)
  }

  // Inicializa cascata a partir do valor existente no modo edição
  const tipoAtual = inpTipoFix?.value || 'parafuso_allen'
  const normaAtual = (inpNorma?.value || '').toUpperCase()
  if (normaAtual.includes('471') || normaAtual.includes('472')) selCat.value = 'anel_elastico'
  else if (tipoAtual === 'porca') selCat.value = 'porca'
  else if (tipoAtual === 'arruela_lisa' || tipoAtual === 'arruela_pressao') selCat.value = 'arruela'
  else if (tipoAtual === 'prisioneiro') selCat.value = 'prisioneiro'
  else if (tipoAtual === 'pino_chaveta') selCat.value = 'pino_chaveta'
  else if (tipoAtual === 'outro') selCat.value = 'outro'
  else selCat.value = 'parafuso'

  popularEstilos()
  if (selCat.value === 'parafuso') {
    selEst.value = tipoAtual === 'parafuso_sextavado' ? 'sextavado' : 'allen'
    if (tipoAtual === 'parafuso_allen_conico') selCab.value = 'conica'
    else if (normaAtual.includes('916') || normaAtual.includes('4029')) selCab.value = 'sem_cabeca'
    else selCab.value = 'cilindrica'
  } else if (selCat.value === 'arruela') {
    selEst.value = tipoAtual === 'arruela_pressao' ? 'pressao' : 'lisa'
  } else if (selCat.value === 'anel_elastico') {
    selEst.value = normaAtual.includes('472') ? 'interno' : 'externo'
  }

  const roscaAtual = (inpRosca?.value || '').trim()
  if (roscaAtual && cfg.roscas_polegada.includes(roscaAtual)) selSis.value = 'polegada'
  else selSis.value = 'metrico'

  popularRoscas()
  sincronizarCamposFixador(!normaAtual)

  selCat.addEventListener('change', () => {
    popularEstilos()
    popularRoscas()
    sincronizarCamposFixador(true)
  })
  selEst.addEventListener('change', () => sincronizarCamposFixador(true))
  selCab.addEventListener('change', () => sincronizarCamposFixador(true))
  selSis.addEventListener('change', () => {
    popularRoscas()
    sincronizarCamposFixador(false)
  })
  selRosca.addEventListener('change', () => {
    if (inpRosca) inpRosca.value = selRosca.value
    atualizarResumoFixador(container)
  })
  selNorma?.addEventListener('change', () => {
    if (inpNorma) inpNorma.value = selNorma.value
    atualizarResumoFixador(container)
  })
  inpRosca?.addEventListener('input', () => atualizarResumoFixador(container))
}

export function adicionarNovaRoscaCriada(container: HTMLElement, sistema: string, nome: string) {
  const cfg = lerConfigMecanica(container)
  if (cfg) {
    if (sistema === 'polegada') {
      if (!cfg.roscas_polegada.includes(nome)) cfg.roscas_polegada.push(nome)
    } else {
      if (!cfg.roscas_metricas.includes(nome)) cfg.roscas_metricas.push(nome)
    }
    salvarConfigMecanica(container, cfg)
  }
  const selRosca = container.querySelector<HTMLSelectElement>('#fix-cascata-rosca')
  const inpRosca = container.querySelector<HTMLInputElement>('#id_rosca_bitola')
  if (selRosca) {
    const exists = Array.from(selRosca.options).some((o) => o.value === nome)
    if (!exists) selRosca.add(new Option(nome, nome, true, true))
    selRosca.value = nome
  }
  if (inpRosca) inpRosca.value = nome
  atualizarResumoFixador(container)
}

export function adicionarNovaNormaCriada(container: HTMLElement, norma: NormaFixadorOption) {
  const cfg = lerConfigMecanica(container)
  if (cfg) {
    cfg.normas_fixador = [
      ...cfg.normas_fixador.filter((n) => n.codigo !== norma.codigo),
      norma,
    ]
    salvarConfigMecanica(container, cfg)
    popularSelectNormasFixador(container, cfg, norma.codigo)
  }
  const inpNorma = container.querySelector<HTMLInputElement>('#id_norma')
  if (inpNorma) inpNorma.value = norma.codigo
  atualizarResumoFixador(container)
}

// ---------------------------------------------------------------------------
// Condutor: densidade automática pelo metal base + seção estimada somente leitura
// ---------------------------------------------------------------------------
function sincronizarResumoCondutor(container: HTMLElement, forcarDensidade = false) {
  const selMetal = container.querySelector<HTMLSelectElement>('#id_material_condutor')
  const inpDens = container.querySelector<HTMLInputElement>('#id_densidade_kg_m3')
  const selForma = container.querySelector<HTMLSelectElement>('#id_forma')
  if (!selMetal || !inpDens) return

  setFieldVisible(container, 'densidade_kg_m3', false)

  const metal = selMetal.value || 'cobre'
  const densPadrao = metal === 'aluminio' ? 2700 : 8960
  if (forcarDensidade || !inpDens.value.trim()) {
    inpDens.value = densPadrao.toFixed(2)
  }

  const dens = parseNum(container, 'id_densidade_kg_m3') || densPadrao
  const forma = selForma?.value || 'retangular'
  let secaoMm2 = 0
  if (forma === 'redondo') {
    const d = parseNum(container, 'id_diametro_mm')
    if (d > 0) secaoMm2 = Math.PI * (d / 2) ** 2
  } else if (forma === 'quadrado') {
    const l = parseNum(container, 'id_lado_mm')
    if (l > 0) secaoMm2 = l * l
  } else {
    const w = parseNum(container, 'id_largura_mm')
    const h = parseNum(container, 'id_altura_mm')
    if (w > 0 && h > 0) secaoMm2 = w * h
  }

  const itens: ResumoCardItem[] = [
    {
      label: 'Metal base',
      valor: selMetal.selectedOptions[0]?.textContent?.trim() || metal,
    },
    {
      label: 'Densidade',
      valor: `${fmtBr(dens, 2)} kg/m³`,
    },
  ]
  if (secaoMm2 > 0) {
    itens.push({
      label: 'Seção metálica est.',
      valor: `${fmtBr(secaoMm2, 2)} mm²`,
      destaque: true,
    })
  }
  renderizarResumoDerivado(container, itens)
}

export function inicializarWidgetsMecanicos(container: HTMLElement) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return

  // 0) Sugestão automática de Código Interno quando o campo está vazio + botão "Sugerir"
  inicializarSugestaoCodigo(container)

  // 1) Materiais estruturais: trava/oculta campos derivados e exibe resumo somente leitura
  if (['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil'].includes(cfg.tipo_material)) {
    const derivados = CAMPOS_DERIVADOS_ESTRUTURAIS[cfg.tipo_material] || []
    derivados.forEach((campo) => setFieldVisible(container, campo, false))

    sincronizarDensidadePorLiga(container, false)
    const selLiga = container.querySelector<HTMLSelectElement>('#id_liga_metalica')
    selLiga?.addEventListener('change', () => sincronizarDensidadePorLiga(container, true))

    popularSelectBitolas(container, cfg)
    atualizarResumoDerivadoEstrutural(container)

    container.querySelector<HTMLSelectElement>('#select-bitola-comercial')?.addEventListener('change', () => {
      const cfgAtual = lerConfigMecanica(container) || cfg
      aplicarBitolaSelecionada(container, cfgAtual)
    })

    if (cfg.tipo_material === 'cantoneira') {
      container.querySelector<HTMLSelectElement>('#id_tipo_abas')?.addEventListener('change', () => {
        const cfgAtual = lerConfigMecanica(container) || cfg
        setInputVal(container, 'id_bitola_comercial', '')
        limparDimensoesEstruturais(container)
        popularSelectBitolas(container, cfgAtual, '')
        recalcularMassaMecanica(container)
      })
    } else if (cfg.tipo_material === 'tubo_perfil') {
      container.querySelector<HTMLSelectElement>('#id_formato')?.addEventListener('change', () => {
        const cfgAtual = lerConfigMecanica(container) || cfg
        setInputVal(container, 'id_bitola_comercial', '')
        limparDimensoesEstruturais(container)
        popularSelectBitolas(container, cfgAtual, '')
        recalcularMassaMecanica(container)
      })
    }
    return
  }

  // 2) Cascata de Fixadores
  if (cfg.tipo_material === 'fixador') {
    inicializarCascataFixador(container, cfg)
    return
  }

  // 3) Condutor (densidade automática e resumo)
  if (cfg.tipo_material === 'condutor') {
    sincronizarResumoCondutor(container, false)
    container.querySelector<HTMLSelectElement>('#id_material_condutor')?.addEventListener('change', () => {
      sincronizarResumoCondutor(container, true)
    })
    container.querySelector<HTMLSelectElement>('#id_forma')?.addEventListener('change', () => {
      sincronizarResumoCondutor(container, false)
    })
    ;['id_largura_mm', 'id_altura_mm', 'id_lado_mm', 'id_diametro_mm'].forEach((id) => {
      container.querySelector<HTMLInputElement>(`#${id}`)?.addEventListener('input', () => {
        sincronizarResumoCondutor(container, false)
      })
    })
  }
}

/**
 * Gerencia dinamicamente o inline formset de Preços por Fornecedor / Cotações
 * dentro do drawer de edição/criação de qualquer Material.
 */
export function inicializarFormsetPrecosFornecedores(container: HTMLElement) {
  const bloco = container.querySelector<HTMLElement>('#bloco-precos-fornecedores')
  if (!bloco || bloco.dataset.precoInit === '1') return
  bloco.dataset.precoInit = '1'

  const lista = bloco.querySelector<HTMLElement>('#lista-precos-fornecedores')
  const btnAdd = bloco.querySelector<HTMLButtonElement>('#btn-add-preco-fornecedor')
  const tpl = bloco.querySelector<HTMLTemplateElement>('#tpl-preco-fornecedor-empty')
  const totalInput = bloco.querySelector<HTMLInputElement>('input[name="precos-TOTAL_FORMS"]')
  const avisoVazio = bloco.querySelector<HTMLElement>('#precos-vazio-aviso')

  if (!lista || !btnAdd || !tpl || !totalInput) return

  function atualizarNumeracao() {
    if (!lista) return
    const cards = Array.from(lista.querySelectorAll<HTMLElement>('.preco-fornecedor-item'))
    let visiveis = 0
    cards.forEach((card) => {
      if (card.classList.contains('d-none')) return
      visiveis += 1
      const badge = card.querySelector<HTMLElement>('.js-preco-indice')
      if (badge) badge.textContent = `Cotação #${visiveis}`
    })
    if (avisoVazio) {
      avisoVazio.classList.toggle('d-none', visiveis > 0)
    }
  }

  btnAdd.addEventListener('click', () => {
    const idx = parseInt(totalInput.value || '0', 10)
    const html = tpl.innerHTML.replace(/__prefix__/g, String(idx)).trim()
    const wrapper = document.createElement('div')
    wrapper.innerHTML = html
    const novoCard = wrapper.firstElementChild as HTMLElement | null
    if (!novoCard) return

    lista.appendChild(novoCard)
    totalInput.value = String(idx + 1)
    atualizarNumeracao()

    const firstSelect = novoCard.querySelector<HTMLSelectElement>('select')
    firstSelect?.focus()
  })

  lista.addEventListener('click', (e) => {
    const target = e.target as HTMLElement | null
    const btnRem = target?.closest<HTMLElement>('[data-remover-preco-row]')
    if (!btnRem) return

    const card = btnRem.closest<HTMLElement>('.preco-fornecedor-item')
    if (!card) return

    const delInput = card.querySelector<HTMLInputElement>('input[name$="-DELETE"]')
    if (delInput) {
      delInput.checked = true
    }
    const idInput = card.querySelector<HTMLInputElement>('input[name$="-id"]')
    if (!idInput || !idInput.value) {
      card.querySelectorAll<HTMLInputElement | HTMLSelectElement>('input, select').forEach((el) => {
        if (el.name.endsWith('-DELETE') || el.name.endsWith('-id') || el.name.endsWith('-material')) return
        if (el instanceof HTMLInputElement && el.type === 'checkbox') {
          el.checked = false
        } else if (el instanceof HTMLSelectElement) {
          el.selectedIndex = 0
        } else {
          el.value = ''
        }
      })
    }

    card.classList.add('d-none')
    atualizarNumeracao()
  })

  lista.addEventListener('change', (e) => {
    const target = e.target as HTMLInputElement | null
    if (!target || !target.classList.contains('js-preco-preferencial') || !target.checked) return
    lista.querySelectorAll<HTMLInputElement>('.js-preco-preferencial').forEach((other) => {
      if (other !== target) other.checked = false
    })
  })

  atualizarNumeracao()
}

// ---------------------------------------------------------------------------
// Sugestão automática de Código Interno (#id_codigo_material)
// ---------------------------------------------------------------------------
function slugCodigo(texto: string, maxLen = 20): string {
  return (texto || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toUpperCase()
    .replace(/"/g, 'POL')
    .replace(/,/g, '.')
    .replace(/[×]/g, 'X')
    .replace(/[^A-Z0-9/.\\-]+/g, '-')
    .replace(/-{2,}/g, '-')
    .replace(/^[-/]+|[-/]+$/g, '')
    .slice(0, maxLen)
}

function fmtNumCod(val: number): string {
  return Number(val.toFixed(2)).toString()
}

export function montarSugestaoCodigo(container: HTMLElement): string {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return ''

  const tipo = cfg.tipo_material
  const regras = cfg.regras_codificacao || []
  const siglas = cfg.siglas_ligas || {}
  const nome = (container.querySelector<HTMLInputElement>('#id_nome')?.value || '').trim()

  const buscarRegra = (sub: string) =>
    regras.find((r) => r.subtipo === sub) || regras.find((r) => !r.subtipo)

  if (tipo === 'fixador') {
    const normaVal = (container.querySelector<HTMLInputElement>('#id_norma')?.value || '').trim().toUpperCase()
    const tipoFix = container.querySelector<HTMLSelectElement>('#id_tipo_fixador')?.value || ''
    const roscaRaw = (container.querySelector<HTMLInputElement>('#id_rosca_bitola')?.value || '').trim()
    const comp = parseNum(container, 'id_comprimento_mm')

    const normaObj = cfg.normas_fixador.find((n) => n.codigo.toUpperCase() === normaVal)
    let prefixo = ''
    let sufixo = ''
    if (normaObj?.prefixo_codigo) {
      prefixo = normaObj.prefixo_codigo.startsWith('FIX-')
        ? normaObj.prefixo_codigo
        : `FIX-${normaObj.prefixo_codigo}`
      sufixo = normaObj.sufixo_codigo || ''
    } else {
      const regra = buscarRegra(tipoFix)
      prefixo = regra?.prefixo || 'FIX'
      sufixo = regra?.sufixo || ''
    }

    let dim = roscaRaw.replace(/\s+/g, '').toUpperCase()
    const selCat = container.querySelector<HTMLSelectElement>('#fix-cascata-categoria')
    const selEst = container.querySelector<HTMLSelectElement>('#fix-cascata-estilo')
    if (selCat?.value === 'anel_elastico' && dim && /^\d+(?:[.,]\d+)?$/.test(dim)) {
      const prefAnel = selEst?.value === 'interno' ? 'I' : 'E'
      dim = `${prefAnel}${dim}`
    }
    if (!dim && nome) {
      const mAnel = nome.toUpperCase().match(/\b([EI]\s*\d{1,4})\b/)
      const mRosca = nome.toUpperCase().match(/\b(M\d{1,2})\b/)
      dim = (mAnel?.[1] || mRosca?.[1] || '').replace(/\s+/g, '')
    }
    if (dim && comp > 0) {
      dim = `${dim}X${fmtNumCod(comp)}`
    }
    const base = dim ? `${prefixo}-${slugCodigo(dim, 18)}` : prefixo
    return `${base}${sufixo}`
  }

  if (['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil'].includes(tipo)) {
    const liga = container.querySelector<HTMLSelectElement>('#id_liga_metalica')?.value || ''
    const siglaLiga = siglas[liga] || slugCodigo(liga, 8)
    const fmt = container.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
    const regra =
      tipo === 'tubo_perfil'
        ? buscarRegra(fmt) || buscarRegra(['tubo_quadrado', 'tubo_retangular'].includes(fmt) ? 'metalon' : '')
        : buscarRegra('')
    const defaultsPref: Record<string, string> = {
      chapa: 'CH',
      barra_chata: 'BC',
      cantoneira: 'CANT',
      tubo_perfil: 'TP',
    }
    const prefixo = regra?.prefixo || defaultsPref[tipo] || 'EST'
    const bitola = (container.querySelector<HTMLInputElement>('#id_bitola_comercial')?.value || '').trim()

    let dim = ''
    if (tipo === 'chapa') {
      const esp = parseNum(container, 'id_espessura_mm')
      dim = esp > 0 ? `${fmtNumCod(esp)}MM` : slugCodigo(bitola, 14)
    } else if (tipo === 'barra_chata') {
      const l = parseNum(container, 'id_largura_mm')
      const e = parseNum(container, 'id_espessura_mm')
      dim = l > 0 && e > 0 ? `${fmtNumCod(l)}X${fmtNumCod(e)}` : slugCodigo(bitola, 14)
    } else if (tipo === 'cantoneira') {
      const a = parseNum(container, 'id_aba_a_mm')
      const e = parseNum(container, 'id_espessura_mm')
      dim = a > 0 && e > 0 ? `${fmtNumCod(a)}X${fmtNumCod(e)}` : slugCodigo(bitola, 14)
    } else {
      dim = slugCodigo(bitola, 16)
    }

    return [prefixo, siglaLiga, dim].filter(Boolean).join('-')
  }

  if (tipo === 'transmissao_movimentacao') {
    const sub = container.querySelector<HTMLSelectElement>('#id_subtipo')?.value || ''
    const ref = (container.querySelector<HTMLInputElement>('#id_codigo_referencia')?.value || '').trim()
    const regra = buscarRegra(sub)
    const prefixo = regra?.prefixo || 'TM'
    const sufixo = slugCodigo(ref || nome, 18)
    return sufixo ? `${prefixo}-${sufixo}` : prefixo
  }

  const defaultsOutros: Record<string, string> = {
    condutor: 'COND',
    isolacao: 'ISO',
    fita: 'FIT',
    termorretratil: 'TER',
    resina_verniz: 'RES',
    solda: 'SOL',
    cordao_pavio: 'COR',
    calco: 'CAL',
    cunha: 'CUN',
    sensor: 'SEN',
    auxiliar: 'AUX',
  }
  const regra = buscarRegra('')
  const prefixo = regra?.prefixo || defaultsOutros[tipo] || 'MAT'
  const slugNome = slugCodigo(nome, 18)
  return slugNome ? `${prefixo}-${slugNome}` : prefixo
}

function inicializarSugestaoCodigo(container: HTMLElement) {
  const inpCodigo = container.querySelector<HTMLInputElement>('#id_codigo_material')
  const btnSugerir = container.querySelector<HTMLButtonElement>('[data-sugerir-codigo]')
  if (!inpCodigo) return

  function aplicarSeVazioOuAuto(forcar = false) {
    if (!inpCodigo) return
    const podePreencher = forcar || !inpCodigo.value.trim() || inpCodigo.dataset.autoSugerido === '1'
    if (!podePreencher) return
    const sug = montarSugestaoCodigo(container)
    if (sug) {
      inpCodigo.value = sug
      inpCodigo.dataset.autoSugerido = forcar ? '0' : '1'
    }
  }

  inpCodigo.addEventListener('input', () => {
    inpCodigo.dataset.autoSugerido = '0'
  })

  btnSugerir?.addEventListener('click', () => {
    aplicarSeVazioOuAuto(true)
    inpCodigo.focus()
  })

  // Sugere automaticamente quando o campo está vazio ao abrir (ex.: itens vindos do BOM PDF)
  if (!inpCodigo.value.trim()) {
    window.setTimeout(() => aplicarSeVazioOuAuto(false), 0)
  }

  const form = inpCodigo.closest('form')
  form?.addEventListener('change', (e) => {
    const target = e.target as HTMLElement | null
    if (!target || target === inpCodigo) return
    aplicarSeVazioOuAuto(false)
  })
}
