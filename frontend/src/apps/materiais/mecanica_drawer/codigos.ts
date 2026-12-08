import { lerConfigMecanica, parseNum } from './comuns'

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

export function inicializarSugestaoCodigo(container: HTMLElement) {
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
