import { useEffect, useRef, useState } from 'react'
import type {
  CategoriaLm,
  ItemLm,
  MaterialRapidoCriado,
  SugestaoCatalogoAutocomplete,
} from '../types'
import {
  type ExecucaoIaInfo,
  type TentativaModeloIa,
  filtrarItensPreenchidos,
  normalizarItem,
} from './lmUtils'

interface UseListaMaterialParams {
  aberto: boolean
  executarAoAbrir: boolean
  lmSalva: {
    formato: string
    tipo_desenho: string
    itens: ItemLm[]
  }
  urls: {
    extrair_lm_pdf: string
    salvar_lm_pdf: string
    buscar_materiais_catalogo: string
    criar_material_rapido: string
  }
  csrfToken: string
  onToast: (msg: string) => void
  onFechar: () => void
  onSalvo?: () => void | Promise<void>
}

export function useListaMaterialModal({
  aberto,
  executarAoAbrir,
  lmSalva,
  urls,
  csrfToken,
  onToast,
  onFechar,
  onSalvo,
}: UseListaMaterialParams) {
  const [carregando, setCarregando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [observacao, setObservacao] = useState('')
  const [formato, setFormato] = useState(lmSalva.formato || 'A3')
  const [tipoDesenho, setTipoDesenho] = useState(lmSalva.tipo_desenho || 'peca')
  const [modeloIa, setModeloIa] = useState('')
  const [pagina, setPagina] = useState(1)
  const [totalPaginas, setTotalPaginas] = useState(1)
  const [metaStats, setMetaStats] = useState<string[]>([])
  const [execucaoIa, setExecucaoIa] = useState<ExecucaoIaInfo | null>(null)
  const [mostrarDetalhesFallback, setMostrarDetalhesFallback] = useState(false)
  const [previewUrl, setPreviewUrl] = useState('')
  const [mostrarPreview, setMostrarPreview] = useState(true)
  const [itens, setItens] = useState<ItemLm[]>([])
  const [dropdownAddAberto, setDropdownAddAberto] = useState(false)
  const [itemAlvoCadRapido, setItemAlvoCadRapido] = useState<ItemLm | null>(null)

  const [acUid, setAcUid] = useState<string | null>(null)
  const [acItens, setAcItens] = useState<SugestaoCatalogoAutocomplete[]>([])
  const [acIdx, setAcIdx] = useState(-1)
  const [acRect, setAcRect] = useState<{ left: number; top: number; width: number } | null>(null)
  const acTimerRef = useRef<number | null>(null)

  function fecharAutocomplete() {
    setAcUid(null)
    setAcItens([])
    setAcIdx(-1)
    setAcRect(null)
  }

  async function executarExtracao(usarOverrides: boolean) {
    fecharAutocomplete()
    setErro(null)
    setObservacao('')
    setCarregando(true)

    const payload: Record<string, unknown> = { pagina: 1 }
    if (usarOverrides) {
      payload.formato = formato
      payload.tipo_desenho = tipoDesenho
      payload.modelo = modeloIa
      payload.pagina = pagina
    }

    const ctrl = new AbortController()
    const timer = window.setTimeout(() => ctrl.abort(), 95000)

    try {
      const resp = await fetch(urls.extrair_lm_pdf, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(payload),
        signal: ctrl.signal,
      })
      window.clearTimeout(timer)
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setErro(data.error || 'Não foi possível extrair a lista de materiais.')
        return
      }

      setFormato(data.formato || 'A3')
      setTipoDesenho(data.tipo_desenho || 'peca')
      setTotalPaginas(Number(data.total_paginas || 1))
      setPagina(Number(data.pagina_analisada || 1))

      const tokensTxt = data.usage?.total_tokens ? `${data.usage.total_tokens} tokens` : 'concluído'
      const tentativas: TentativaModeloIa[] = Array.isArray(data.tentativas_modelos)
        ? data.tentativas_modelos
        : []
      const executouFallback = Boolean(
        data.executou_fallback ??
          (Array.isArray(data.fallbacks_acionados) && data.fallbacks_acionados.length > 0),
      )
      setExecucaoIa({
        modelo: data.modelo || 'gemini-4-hydrogen',
        modeloLabel: data.modelo_label || data.modelo || 'gemini-4-hydrogen',
        modoCascata: data.modo_cascata !== false,
        executouFallback,
        tentativas,
      })
      setMostrarDetalhesFallback(executouFallback)
      setMetaStats([`Recorte: ${data.area_recorte_pct}% da folha`, tokensTxt])

      if (data.preview_recorte_data_url) {
        setPreviewUrl(data.preview_recorte_data_url)
        setMostrarPreview(true)
      }
      if (data.observacoes) {
        setObservacao(`Observação da IA: ${data.observacoes}`)
      }

      const listaExtraida =
        Array.isArray(data.itens) && data.itens.length > 0
          ? data.itens.map((x: Partial<ItemLm>) => normalizarItem(x))
          : [normalizarItem({ categoria_item: 'estrutural' })]
      setItens(listaExtraida)
    } catch (err) {
      window.clearTimeout(timer)
      const isAbort = err instanceof Error && err.name === 'AbortError'
      setErro(
        isAbort
          ? "A extração excedeu o tempo limite. Tente novamente ou selecione 'Gemini 4 Hydrogen (low)' em Modelo IA."
          : 'Erro de comunicação ao extrair lista de materiais.',
      )
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    if (!aberto) {
      fecharAutocomplete()
      setDropdownAddAberto(false)
      return
    }
    if (!executarAoAbrir && lmSalva.itens.length > 0) {
      setErro(null)
      setObservacao('')
      setPreviewUrl('')
      setFormato(lmSalva.formato || 'A3')
      setTipoDesenho(lmSalva.tipo_desenho || 'peca')
      setTotalPaginas(1)
      setPagina(1)
      setExecucaoIa(null)
      setMostrarDetalhesFallback(false)
      setMetaStats(['Carregada do banco'])
      setItens(lmSalva.itens.map((it) => normalizarItem(it)))
      return
    }
    executarExtracao(false)
  }, [aberto, executarAoAbrir])

  function atualizarCampo(uid: string, campo: keyof ItemLm, valor: unknown) {
    setItens((prev) =>
      prev.map((it) => {
        if (it.uid !== uid) return it
        const atualizado = { ...it, [campo]: valor }
        if (campo === 'descricao') {
          atualizado.material_catalogo_id = null
          atualizado.material_catalogo_tipo = ''
          atualizado.material_catalogo_tipo_display = ''
        }
        return atualizado
      }),
    )
  }

  function removerLinha(uid: string) {
    setItens((prev) => prev.filter((it) => it.uid !== uid))
  }

  function adicionarLinha(cat: CategoriaLm) {
    setItens((prev) => [...prev, normalizarItem({ categoria_item: cat })])
    setDropdownAddAberto(false)
  }

  function acionarAutocomplete(
    uid: string,
    categoria: CategoriaLm,
    valor: string,
    inputEl: HTMLInputElement,
  ) {
    if (acTimerRef.current) window.clearTimeout(acTimerRef.current)
    const q = valor.trim()
    if (q.length < 3) {
      fecharAutocomplete()
      return
    }
    const rect = inputEl.getBoundingClientRect()
    acTimerRef.current = window.setTimeout(async () => {
      try {
        const qs = new URLSearchParams({ q, categoria })
        const resp = await fetch(`${urls.buscar_materiais_catalogo}?${qs.toString()}`, {
          credentials: 'same-origin',
        })
        if (!resp.ok) return
        const data = await resp.json()
        const found: SugestaoCatalogoAutocomplete[] = data.items || []
        if (found.length === 0) {
          fecharAutocomplete()
          return
        }
        setAcUid(uid)
        setAcItens(found)
        setAcIdx(-1)
        setAcRect({
          left: Math.max(8, rect.left),
          top: rect.bottom + 2,
          width: Math.max(rect.width, 340),
        })
      } catch {
        // ignora falha silenciosa
      }
    }, 140)
  }

  function aplicarSugestao(uid: string, sug: SugestaoCatalogoAutocomplete) {
    setItens((prev) =>
      prev.map((it) => {
        if (it.uid !== uid) return it
        return {
          ...it,
          descricao: sug.nome || it.descricao,
          material_catalogo_id: sug.id,
          material_catalogo_nome: sug.nome || '',
          material_catalogo_tipo: sug.tipo_material || '',
          material_catalogo_tipo_display: sug.tipo_display || '',
          categoria_item: (sug.categoria_lm_sugerida as CategoriaLm) || it.categoria_item,
          codigo_interno: sug.codigo_material || it.codigo_interno,
          material: sug.liga_metalica?.trim() ? sug.liga_metalica : it.material,
          numero_peca: !it.numero_peca.trim() && sug.norma ? sug.norma : it.numero_peca,
          precisa_cadastro_catalogo: false,
        }
      }),
    )
    fecharAutocomplete()
  }

  function handleAutocompleteKeyDown(e: React.KeyboardEvent<HTMLInputElement>, uid: string) {
    if (acUid !== uid || acItens.length === 0) return
    if (e.key === 'Escape') {
      e.preventDefault()
      fecharAutocomplete()
      return
    }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      const total = acItens.length
      setAcIdx((prev) => (e.key === 'ArrowDown' ? (prev + 1) % total : (prev - 1 + total) % total))
      return
    }
    if (e.key === 'Enter' && acIdx >= 0 && acItens[acIdx]) {
      e.preventDefault()
      aplicarSugestao(uid, acItens[acIdx])
    }
  }

  function handleMaterialRapidoCriado(criado: MaterialRapidoCriado) {
    if (itemAlvoCadRapido) {
      const uidAlvo = itemAlvoCadRapido.uid
      setItens((prev) =>
        prev.map((it) => {
          if (it.uid !== uidAlvo) return it
          return {
            ...it,
            material_catalogo_id: criado.id,
            material_catalogo_nome: criado.nome || '',
            material_catalogo_tipo: criado.tipo_material || '',
            material_catalogo_tipo_display: criado.tipo_material_display || '',
            precisa_cadastro_catalogo: false,
            descricao: criado.nome || it.descricao,
            codigo_interno: criado.codigo_material || it.codigo_interno,
            material: criado.liga_metalica?.trim() ? criado.liga_metalica : it.material,
            numero_peca: !it.numero_peca.trim() && criado.norma ? criado.norma : it.numero_peca,
            categoria_item: criado.categoria_item || it.categoria_item,
          }
        }),
      )
    }
    setItemAlvoCadRapido(null)
    onToast(`Material '${criado.nome}' criado e vinculado à linha!`)
  }

  async function salvarLm() {
    setSalvando(true)
    const filtrados = filtrarItensPreenchidos(itens)

    try {
      const resp = await fetch(urls.salvar_lm_pdf, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          formato,
          tipo_desenho: tipoDesenho,
          itens: filtrados,
        }),
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setErro(data.error || 'Não foi possível salvar a lista de materiais.')
        setSalvando(false)
        return
      }
      if (onSalvo) {
        setSalvando(false)
        await onSalvo()
        onFechar()
      } else {
        window.location.reload()
      }
    } catch {
      setErro('Erro de comunicação ao salvar a lista de materiais.')
      setSalvando(false)
    }
  }

  return {
    carregando,
    salvando,
    erro,
    observacao,
    formato,
    setFormato,
    tipoDesenho,
    setTipoDesenho,
    modeloIa,
    setModeloIa,
    pagina,
    setPagina,
    totalPaginas,
    metaStats,
    execucaoIa,
    mostrarDetalhesFallback,
    setMostrarDetalhesFallback,
    previewUrl,
    mostrarPreview,
    setMostrarPreview,
    itens,
    dropdownAddAberto,
    setDropdownAddAberto,
    itemAlvoCadRapido,
    setItemAlvoCadRapido,
    acUid,
    acItens,
    acIdx,
    acRect,
    fecharAutocomplete,
    executarExtracao,
    atualizarCampo,
    removerLinha,
    adicionarLinha,
    acionarAutocomplete,
    aplicarSugestao,
    handleAutocompleteKeyDown,
    handleMaterialRapidoCriado,
    salvarLm,
  }
}
