import { useCallback, useEffect, useRef, useState } from 'react'
import {
  inicializarFormsetPrecosFornecedores,
  inicializarWidgetsMecanicos,
  lerConfigMecanica,
} from '../../mecanicaDrawer'
import type { ToastMessage } from '../catalogo/useMateriaisCatalogo'

declare global {
  interface Window {
    initMultiFinalidades?: (container: HTMLElement) => void
    initSeletoresMaterialSelect?: (container: HTMLElement) => (() => void)
  }
}

export interface AbrirBitolaContext {
  tipo: string
  tipoAbas: string
  formato: string
}

export interface AbrirOpcaoContext {
  grupo: string
  titulo: string
  placeholder: string
  selectId: string
  sistemaRosca: string
}

function atualizarCamposCondutor(container: HTMLElement) {
  const selectForma = container.querySelector<HTMLSelectElement>('#id_forma')
  if (!selectForma) return

  const forma = selectForma.value
  const grupos: Record<string, string[]> = {
    retangular: ['largura_mm', 'altura_mm', 'largura_isolacao_mm', 'altura_isolacao_mm'],
    quadrado: ['lado_mm', 'lado_isolacao_mm'],
    redondo: ['diametro_mm', 'diametro_isolacao_mm'],
  }

  const todosCampos = [
    'largura_mm',
    'altura_mm',
    'largura_isolacao_mm',
    'altura_isolacao_mm',
    'lado_mm',
    'lado_isolacao_mm',
    'diametro_mm',
    'diametro_isolacao_mm',
  ]
  const visiveis = new Set(grupos[forma] || grupos.retangular)

  todosCampos.forEach((nome) => {
    const wrapper = container.querySelector<HTMLElement>(`[data-field-name="${nome}"]`)
    if (!wrapper) return
    if (visiveis.has(nome)) {
      wrapper.classList.remove('d-none')
    } else {
      wrapper.classList.add('d-none')
      const input = wrapper.querySelector<HTMLInputElement>('input')
      if (input) input.value = ''
    }
  })
}

function atualizarBlocoMistura(container: HTMLElement) {
  const selectSistema = container.querySelector<HTMLSelectElement>('#id_sistema_componentes')
  const blocoMistura = container.querySelector<HTMLElement>('#bloco-componentes-mistura')
  if (!selectSistema || !blocoMistura) return

  const precisaMistura = ['bicomponente', 'multicomponente'].includes(selectSistema.value)
  blocoMistura.classList.toggle('d-none', !precisaMistura)
}

function atualizarCamposIsolacao(container: HTMLElement) {
  const selectCategoria = container.querySelector<HTMLSelectElement>('#id_categoria')
  const wrapperMetrosPorKg = container.querySelector<HTMLElement>('[data-field-name="metros_por_kg"]')
  if (!selectCategoria || !wrapperMetrosPorKg) return

  const ehPapelFilme = selectCategoria.value === 'papel_filme'
  wrapperMetrosPorKg.classList.toggle('d-none', !ehPapelFilme)
  if (!ehPapelFilme) {
    const input = wrapperMetrosPorKg.querySelector<HTMLInputElement>('input')
    if (input) input.value = ''
  }
}

function sincronizarWidgetsPainel(container: HTMLElement | null): (() => void) | undefined {
  if (!container) return undefined
  atualizarCamposCondutor(container)
  atualizarCamposIsolacao(container)
  atualizarBlocoMistura(container)
  inicializarWidgetsMecanicos(container)
  inicializarFormsetPrecosFornecedores(container)
  if (window.initMultiFinalidades) {
    window.initMultiFinalidades(container)
  }
  if (window.initSeletoresMaterialSelect) {
    return window.initSeletoresMaterialSelect(container)
  }
  return undefined
}

interface UsePainelMaterialParams {
  novoPainelUrl: string
  csrfToken: string
  onMaterialSalvo: () => Promise<void>
  onNotificar: (msg: ToastMessage) => void
  onAbrirModalLiga: () => void
  onAbrirModalBitola: (ctx: AbrirBitolaContext) => void
  onAbrirModalOpcao: (ctx: AbrirOpcaoContext) => void
  onAbrirModalNorma: () => void
}

export function usePainelMaterial({
  novoPainelUrl,
  csrfToken,
  onMaterialSalvo,
  onNotificar,
  onAbrirModalLiga,
  onAbrirModalBitola,
  onAbrirModalOpcao,
  onAbrirModalNorma,
}: UsePainelMaterialParams) {
  const [drawerAberto, setDrawerAberto] = useState(false)
  const [drawerCarregando, setDrawerCarregando] = useState(false)
  const [drawerHtml, setDrawerHtml] = useState('')
  const [drawerErro, setDrawerErro] = useState<string | null>(null)
  const drawerContentRef = useRef<HTMLDivElement>(null)

  const fecharDrawer = useCallback(() => {
    setDrawerAberto(false)
  }, [])

  const abrirPainelMaterial = useCallback(async (url: string) => {
    setDrawerAberto(true)
    setDrawerCarregando(true)
    setDrawerErro(null)
    setDrawerHtml('')

    try {
      const resp = await fetch(url, {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        credentials: 'same-origin',
      })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const html = await resp.text()
      setDrawerHtml(html)
    } catch {
      setDrawerErro('Erro ao carregar o painel do material.')
    } finally {
      setDrawerCarregando(false)
    }
  }, [])

  useEffect(() => {
    if (!drawerHtml || !drawerContentRef.current) return
    const cleanupSeletores = sincronizarWidgetsPainel(drawerContentRef.current)
    const observer = new MutationObserver(() => {
      if (drawerContentRef.current && window.initSeletoresMaterialSelect) {
        window.initSeletoresMaterialSelect(drawerContentRef.current)
      }
    })
    observer.observe(drawerContentRef.current, { childList: true, subtree: true })
    return () => {
      observer.disconnect()
      cleanupSeletores?.()
    }
  }, [drawerHtml])

  useEffect(() => {
    const container = drawerContentRef.current
    if (!container || !drawerAberto) return

    function handleChange(e: Event) {
      const target = e.target as HTMLSelectElement | null
      if (!target) return

      if (target.id === 'select-tipo-material') {
        const baseUrl = target.getAttribute('data-base-url') || novoPainelUrl
        abrirPainelMaterial(`${baseUrl}?tipo=${encodeURIComponent(target.value)}`)
        return
      }
      if (target.id === 'id_forma') {
        atualizarCamposCondutor(container!)
      }
      if (target.id === 'id_categoria') {
        atualizarCamposIsolacao(container!)
      }
      if (target.id === 'id_sistema_componentes') {
        atualizarBlocoMistura(container!)
      }
    }

    function handleClick(e: MouseEvent) {
      const target = e.target as HTMLElement | null
      if (!target) return

      if (target.closest('[data-bs-dismiss="offcanvas"]')) {
        e.preventDefault()
        fecharDrawer()
        return
      }

      if (target.closest('[data-bs-dismiss="alert"]')) {
        target.closest('.alert')?.remove()
        return
      }

      if (target.closest('[data-abrir-modal-liga]')) {
        e.preventDefault()
        onAbrirModalLiga()
        return
      }

      if (target.closest('[data-abrir-modal-bitola]')) {
        e.preventDefault()
        const cfg = lerConfigMecanica(container!)
        const tipo = cfg?.tipo_material || ''
        const tipoAbas = container!.querySelector<HTMLSelectElement>('#id_tipo_abas')?.value || 'iguais'
        const formato = container!.querySelector<HTMLSelectElement>('#id_formato')?.value || ''
        onAbrirModalBitola({ tipo, tipoAbas, formato })
        return
      }

      if (target.closest('[data-abrir-modal-rosca]')) {
        e.preventDefault()
        const sis = container!.querySelector<HTMLSelectElement>('#fix-cascata-sistema')?.value || 'metrico'
        onAbrirModalOpcao({
          grupo: sis === 'polegada' ? 'rosca_polegada' : 'rosca_metrica',
          titulo: sis === 'polegada' ? 'Nova Rosca em Polegada' : 'Nova Rosca Métrica',
          placeholder: sis === 'polegada' ? 'Ex.: 9/16" UNC' : 'Ex.: M14',
          selectId: '',
          sistemaRosca: sis,
        })
        return
      }

      if (target.closest('[data-abrir-modal-norma]')) {
        e.preventDefault()
        onAbrirModalNorma()
        return
      }

      const btnOpcao = target.closest<HTMLElement>('[data-abrir-modal-opcao-grupo]')
      if (btnOpcao) {
        e.preventDefault()
        onAbrirModalOpcao({
          grupo: btnOpcao.getAttribute('data-abrir-modal-opcao-grupo') || '',
          titulo: btnOpcao.getAttribute('data-opcao-titulo') || 'Nova Opção Técnica',
          placeholder: btnOpcao.getAttribute('data-opcao-placeholder') || 'Digite o nome da opção...',
          selectId: btnOpcao.getAttribute('data-opcao-select-id') || '',
          sistemaRosca: '',
        })
        return
      }

      const trigger = target.closest<HTMLElement>('[data-painel-url]')
      if (trigger) {
        e.preventDefault()
        const url = trigger.getAttribute('data-painel-url')
        if (url) abrirPainelMaterial(url)
      }
    }

    async function handleSubmit(e: Event) {
      const target = e.target as HTMLElement | null
      const form = target?.closest<HTMLFormElement>('form[data-painel-form]')
      if (!form) return
      e.preventDefault()

      const btnSubmit = form.querySelector<HTMLButtonElement>('button[type="submit"]')
      if (btnSubmit) btnSubmit.disabled = true

      try {
        const formData = new FormData(form)
        const token =
          form.querySelector<HTMLInputElement>('[name="csrfmiddlewaretoken"]')?.value || csrfToken

        if (token && !formData.get('csrfmiddlewaretoken')) {
          formData.set('csrfmiddlewaretoken', token)
        }

        const resp = await fetch(form.action, {
          method: 'POST',
          body: formData,
          credentials: 'same-origin',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            ...(token ? { 'X-CSRFToken': token } : {}),
          },
        })

        const html = await resp.text()
        setDrawerHtml(html)

        if (resp.headers.get('X-Material-Salvo') === '1') {
          await onMaterialSalvo()
          onNotificar({ type: 'success', text: 'Material salvo e catálogo atualizado.' })
        }
      } catch {
        onNotificar({ type: 'error', text: 'Erro ao salvar o material. Tente novamente.' })
      } finally {
        if (btnSubmit) btnSubmit.disabled = false
      }
    }

    container.addEventListener('change', handleChange)
    container.addEventListener('click', handleClick)
    container.addEventListener('submit', handleSubmit)

    return () => {
      container.removeEventListener('change', handleChange)
      container.removeEventListener('click', handleClick)
      container.removeEventListener('submit', handleSubmit)
    }
  }, [
    drawerAberto,
    drawerHtml,
    abrirPainelMaterial,
    fecharDrawer,
    onMaterialSalvo,
    onNotificar,
    onAbrirModalLiga,
    onAbrirModalBitola,
    onAbrirModalOpcao,
    onAbrirModalNorma,
    csrfToken,
    novoPainelUrl,
  ])

  return {
    drawerAberto,
    drawerCarregando,
    drawerHtml,
    drawerErro,
    drawerContentRef,
    abrirPainelMaterial,
    fecharDrawer,
  }
}
