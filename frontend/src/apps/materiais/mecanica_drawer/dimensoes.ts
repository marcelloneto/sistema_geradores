import {
  BitolaOption,
  ConfigMecanicaDrawer,
  ResumoCardItem,
  fmtBr,
  lerConfigMecanica,
  parseNum,
  renderizarResumoDerivado,
  salvarConfigMecanica,
  setFieldVisible,
  setInputVal,
} from './comuns'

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

export const TIPOS_ESTRUTURAIS = ['chapa', 'barra_chata', 'cantoneira', 'tubo_perfil']

export function atualizarResumoDerivadoEstrutural(container: HTMLElement) {
  const cfg = lerConfigMecanica(container)
  if (!cfg) return
  if (!TIPOS_ESTRUTURAIS.includes(cfg.tipo_material)) return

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

export function inicializarEstruturais(container: HTMLElement, cfg: ConfigMecanicaDrawer) {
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
}
