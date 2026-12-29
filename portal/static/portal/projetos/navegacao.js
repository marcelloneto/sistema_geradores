const layout = document.querySelector('[data-projetos-layout]')
const menu = document.querySelector('#menu-projeto')
const alternarMenu = document.querySelector('[data-menu-toggle]')

if (layout && menu && alternarMenu) {
  const viewportCompacta = window.matchMedia('(max-width: 760px)')
  const mostrarMenu = (aberto) => {
    menu.hidden = !aberto
    layout.toggleAttribute('data-menu-recolhido', !aberto)
    alternarMenu.setAttribute('aria-expanded', String(aberto))
  }

  alternarMenu.hidden = false
  mostrarMenu(!viewportCompacta.matches)
  viewportCompacta.addEventListener('change', (evento) => mostrarMenu(!evento.matches))
  alternarMenu.addEventListener('click', () => mostrarMenu(menu.hidden))
}

for (const link of document.querySelectorAll('[data-projetos-abrir-janela]')) {
  link.addEventListener('click', (evento) => {
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return
    const janela = window.open('', '_blank', 'popup,width=1240,height=880')
    if (!janela) return
    evento.preventDefault()
    janela.opener = null
    janela.location.replace(link.href)
  })
}

for (const formulario of document.querySelectorAll('form[data-proteger-edicao]')) {
  const confirmarSaida = (evento) => {
    evento.preventDefault()
    evento.returnValue = ''
  }
  formulario.addEventListener('input', () => window.addEventListener('beforeunload', confirmarSaida))
  formulario.addEventListener('change', () => window.addEventListener('beforeunload', confirmarSaida))
  formulario.addEventListener('submit', () => window.removeEventListener('beforeunload', confirmarSaida))
}

const seletor = document.querySelector('[data-projetos-seletor]')
if (seletor) ativarBuscaOrdens(seletor)

function ativarBuscaOrdens(seletor) {
  const campo = seletor.querySelector('input[data-url]')
  const busca = seletor.querySelector('[data-busca-os]')
  const resultados = seletor.querySelector('[data-busca-resultados]')
  const recentes = seletor.querySelector('[data-ordens-recentes]')
  const status = seletor.querySelector('[data-busca-status]')
  const mais = seletor.querySelector('[data-busca-mais]')
  let proximaPagina = null
  let temporizador
  let requisicao

  busca.hidden = false
  const carregar = async (pagina) => {
    const termo = campo.value.trim()
    const controle = new AbortController()
    requisicao = controle
    mais.hidden = true
    status.textContent = 'Buscando OS…'
    try {
      const url = new URL(campo.dataset.url, window.location.origin)
      url.search = new URLSearchParams({ q: termo, secao: campo.dataset.secao, page: pagina })
      const resposta = await fetch(url, { signal: controle.signal, headers: { Accept: 'application/json' } })
      if (!resposta.ok) throw new Error('Busca indisponível')
      const dados = await resposta.json()
      if (controle.signal.aborted) return
      for (const ordem of dados.resultados) {
        const item = document.createElement('li')
        const link = document.createElement('a')
        const numero = document.createElement('strong')
        const detalhe = document.createElement('span')
        link.href = ordem.url
        numero.textContent = ordem.numero
        detalhe.textContent = ordem.nome ? `${ordem.nome} · ${ordem.cliente}` : ordem.cliente
        link.append(numero, detalhe)
        item.append(link)
        resultados.append(item)
      }
      proximaPagina = dados.proxima_pagina
      mais.hidden = !proximaPagina
      status.textContent = resultados.childElementCount ? '' : 'Nenhuma OS encontrada.'
    } catch {
      if (!controle.signal.aborted) status.textContent = 'Busca indisponível. Use a lista de OS.'
    }
  }

  campo.addEventListener('input', () => {
    clearTimeout(temporizador)
    requisicao?.abort()
    resultados.replaceChildren()
    proximaPagina = null
    mais.hidden = true
    const pesquisando = Boolean(campo.value.trim())
    recentes.hidden = pesquisando
    status.textContent = ''
    if (pesquisando) temporizador = setTimeout(() => carregar(1), 200)
  })
  mais.addEventListener('click', () => {
    if (proximaPagina) carregar(proximaPagina)
  })
  seletor.addEventListener('toggle', () => {
    if (seletor.open) campo.focus()
  })
  seletor.addEventListener('keydown', (evento) => {
    if (evento.key !== 'Escape' || !seletor.open) return
    seletor.open = false
    seletor.querySelector('summary').focus()
  })
}
