import {
  ConfigMecanicaDrawer,
  NormaFixadorOption,
  lerConfigMecanica,
  renderizarResumoDerivado,
  salvarConfigMecanica,
  setFieldVisible,
  setInputVal,
} from './comuns'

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

export function inicializarCascataFixador(container: HTMLElement, cfg: ConfigMecanicaDrawer) {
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
