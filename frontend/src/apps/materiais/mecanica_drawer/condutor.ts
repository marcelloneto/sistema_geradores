import {
  ResumoCardItem,
  fmtBr,
  parseNum,
  renderizarResumoDerivado,
  setFieldVisible,
} from './comuns'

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

export function inicializarCondutor(container: HTMLElement) {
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
