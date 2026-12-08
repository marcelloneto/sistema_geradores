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
