import { useEffect, useRef, useState } from 'react'
import {
  Check,
  ChevronDown,
  Eye,
  EyeOff,
  Loader2,
  Plus,
  RefreshCw,
  Save,
  Trash2,
  X,
} from 'lucide-react'
import { CadastroRapidoMaterialModal } from './CadastroRapidoMaterialModal'
import {
  CATEGORIAS_LM_CONFIG,
  type CategoriaLm,
  type ItemLm,
  type MaterialRapidoCriado,
  type SelectOption,
  type SugestaoCatalogoAutocomplete,
} from './types'

interface Props {
  aberto: boolean
  executarAoAbrir: boolean
  codigoDocumento: string
  lmSalva: {
    formato: string
    tipo_desenho: string
    itens: ItemLm[]
  }
  ligasChoices: SelectOption[]
  tiposFixadorChoices: SelectOption[]
  subtiposTransmissaoChoices: SelectOption[]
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

interface TentativaModeloIa {
  ordem: number
  model: string
  label: string
  status: 'sucesso' | 'falha'
  motivo: string
  duracao_ms: number
}

interface ExecucaoIaInfo {
  modelo: string
  modeloLabel: string
  modoCascata: boolean
  executouFallback: boolean
  tentativas: TentativaModeloIa[]
}

let uidSeq = 1
function gerarUid(): string {
  uidSeq += 1
  return `lm-row-${uidSeq}-${Date.now()}`
}

function normalizarItem(raw: Partial<ItemLm>): ItemLm {
  return {
    uid: raw.uid || gerarUid(),
    id: raw.id,
    categoria_item: (raw.categoria_item as CategoriaLm) || 'estrutural',
    pos: raw.pos || '',
    qtd: raw.qtd || '',
    descricao: raw.descricao || '',
    numero_peca: raw.numero_peca || '',
    documento_referencia_codigo: raw.documento_referencia_codigo || '',
    material_catalogo_id: raw.material_catalogo_id ?? null,
    material_catalogo_nome: raw.material_catalogo_nome || '',
    material_catalogo_tipo: raw.material_catalogo_tipo || '',
    material_catalogo_tipo_display: raw.material_catalogo_tipo_display || '',
    codigo_interno: raw.codigo_interno || '',
    bitola_identificada: raw.bitola_identificada || '',
    dimensoes_mm: raw.dimensoes_mm || '',
    area_unitaria_m2: raw.area_unitaria_m2 || '',
    area_total_m2: raw.area_total_m2 || '',
    comprimento_unitario_m: raw.comprimento_unitario_m || '',
    material: raw.material || '',
    peso_kg: raw.peso_kg || '',
    precisa_cadastro_catalogo: Boolean(raw.precisa_cadastro_catalogo),
    familia_sugerida: raw.familia_sugerida || '',
    familia_sugerida_label: raw.familia_sugerida_label || '',
    codigo_sugerido: raw.codigo_sugerido || '',
    dados_sugeridos: raw.dados_sugeridos || {},
    url_cadastro_catalogo: raw.url_cadastro_catalogo || '',
  }
}

export function ListaMaterialModal({
  aberto,
  executarAoAbrir,
  codigoDocumento,
  lmSalva,
  ligasChoices,
  tiposFixadorChoices,
  subtiposTransmissaoChoices,
  urls,
  csrfToken,
  onToast,
  onFechar,
  onSalvo,
}: Props) {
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

  // Pop-up de cadastro rápido
  const [itemAlvoCadRapido, setItemAlvoCadRapido] = useState<ItemLm | null>(null)

  // Autocomplete flutuante (>= 3 letras)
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
          (Array.isArray(data.fallbacks_acionados) && data.fallbacks_acionados.length > 0)
      )
      setExecucaoIa({
        modelo: data.modelo || 'gemini-4-hydrogen',
        modeloLabel: data.modelo_label || data.modelo || 'gemini-4-hydrogen',
        modoCascata: data.modo_cascata !== false,
        executouFallback,
        tentativas,
      })
      setMostrarDetalhesFallback(executouFallback)
      setMetaStats([
        `Recorte: ${data.area_recorte_pct}% da folha`,
        tokensTxt,
      ])

      if (data.preview_recorte_data_url) {
        setPreviewUrl(data.preview_recorte_data_url)
        setMostrarPreview(true)
      }
      if (data.observacoes) {
        setObservacao(`Observação da IA: ${data.observacoes}`)
      }

      const listaExtraida = Array.isArray(data.itens) && data.itens.length > 0
        ? data.itens.map((x: Partial<ItemLm>) => normalizarItem(x))
        : [normalizarItem({ categoria_item: 'estrutural' })]
      setItens(listaExtraida)
    } catch (err) {
      window.clearTimeout(timer)
      const isAbort = err instanceof Error && err.name === 'AbortError'
      setErro(
        isAbort
          ? "A extração excedeu o tempo limite. Tente novamente ou selecione 'Gemini 4 Hydrogen (low)' em Modelo IA."
          : 'Erro de comunicação ao extrair lista de materiais.'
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
      })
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
    inputEl: HTMLInputElement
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
      })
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
        })
      )
    }
    setItemAlvoCadRapido(null)
    onToast(`Material '${criado.nome}' criado e vinculado à linha!`)
  }

  async function salvarLm() {
    setSalvando(true)
    const filtrados = itens.filter(
      (it) =>
        it.pos.trim() ||
        it.qtd.trim() ||
        it.descricao.trim() ||
        it.numero_peca.trim() ||
        it.codigo_interno.trim() ||
        it.material.trim() ||
        it.peso_kg.trim() ||
        it.dimensoes_mm.trim()
    )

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

  if (!aberto) return null

  return (
    <>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-5"
        onClick={() => {
          fecharAutocomplete()
          if (!salvando) onFechar()
        }}
      >
        <div
          className="flex max-h-[92vh] w-full max-w-7xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
          onClick={(e) => {
            e.stopPropagation()
            setDropdownAddAberto(false)
          }}
        >
          {/* Cabeçalho */}
          <div className="flex items-start justify-between gap-3 bg-indigo-600 px-5 py-3.5 text-white">
            <div>
              <h3 className="text-base font-bold">
                Extrair Lista de Materiais do PDF — {codigoDocumento}
              </h3>
              <p className="mt-0.5 text-xs text-indigo-100">
                Recorte automático acima da legenda (A3 / A4) + cascata econômica{' '}
                <code className="rounded bg-white/15 px-1.5 py-0.5 font-mono text-[11px]">
                  Gemma 4 26B → Gemma 4 31B → Hydrogen (low)
                </code>
                .
              </p>
            </div>
            <button
              type="button"
              onClick={onFechar}
              className="rounded-lg p-1.5 text-white/80 hover:bg-white/15"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Corpo */}
          <div
            className="flex-1 overflow-y-auto p-5"
            onScroll={() => fecharAutocomplete()}
          >
            {erro && (
              <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                {erro}
              </div>
            )}

            {carregando ? (
              <div className="flex flex-col items-center justify-center py-16 text-center">
                <Loader2 className="h-9 w-9 animate-spin text-indigo-600" />
                <p className="mt-3 text-sm font-bold text-slate-800">Analisando desenho técnico...</p>
                <p className="mt-1 text-xs text-slate-500">
                  Detectando formato (A3/A4), recortando a tabela acima da legenda e lendo com IA.
                </p>
              </div>
            ) : (
              <>
                {/* Barra de metadados e reanálise */}
                <div className="mb-4 grid grid-cols-2 items-end gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 md:grid-cols-12">
                  <div className="md:col-span-2">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Formato</label>
                    <select
                      value={formato}
                      onChange={(e) => setFormato(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="A3">A3 (Paisagem)</option>
                      <option value="A4">A4 (Retrato)</option>
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Tipo</label>
                    <select
                      value={tipoDesenho}
                      onChange={(e) => setTipoDesenho(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="peca">Peça (5 col.)</option>
                      <option value="montagem">Montagem (6 col.)</option>
                    </select>
                  </div>
                  <div className="col-span-2 md:col-span-3">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Modelo IA</label>
                    <select
                      value={modeloIa}
                      onChange={(e) => setModeloIa(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="">Auto (Gemma 26B → 31B → Hydrogen low)</option>
                      <option value="gemma-4-26b-a4b-it">Gemma 4 26B (mais leve)</option>
                      <option value="gemma-4-31b-it">Gemma 4 31B</option>
                      <option value="gemini-4-hydrogen">Gemini 4 Hydrogen (low)</option>
                    </select>
                  </div>
                  <div className="md:col-span-1">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">Pág.</label>
                    <select
                      value={pagina}
                      onChange={(e) => setPagina(Number(e.target.value))}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                    >
                      {Array.from({ length: totalPaginas }, (_, i) => i + 1).map((p) => (
                        <option key={p} value={p}>
                          {p}/{totalPaginas}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <button
                      type="button"
                      onClick={() => executarExtracao(true)}
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Reanalisar
                    </button>
                  </div>
                  <div className="col-span-2 flex flex-wrap justify-end gap-1 md:col-span-2">
                    {execucaoIa && (
                      <span
                        className={`rounded-md px-2 py-0.5 text-[10px] font-bold ${
                          execucaoIa.executouFallback
                            ? 'bg-amber-500 text-slate-950'
                            : execucaoIa.modoCascata
                            ? 'bg-emerald-600 text-white'
                            : 'bg-indigo-600 text-white'
                        }`}
                        title={
                          execucaoIa.executouFallback
                            ? `Fallback acionado — concluído em ${execucaoIa.modeloLabel}`
                            : execucaoIa.modoCascata
                            ? `Executado direto no modelo primário (${execucaoIa.modeloLabel}), sem fallback`
                            : `Modelo selecionado manualmente (${execucaoIa.modeloLabel})`
                        }
                      >
                        {execucaoIa.executouFallback
                          ? `Fallback → ${execucaoIa.modelo}`
                          : execucaoIa.modoCascata
                          ? `Primário: ${execucaoIa.modelo}`
                          : `Manual: ${execucaoIa.modelo}`}
                      </span>
                    )}
                    {metaStats.map((st, i) => (
                      <span
                        key={i}
                        className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-white"
                      >
                        {st}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Trilha explícita da cascata / fallback de IA */}
                {execucaoIa && execucaoIa.tentativas.length > 0 && (
                  <div
                    className={`mb-4 rounded-xl border px-3.5 py-2.5 text-xs ${
                      execucaoIa.executouFallback
                        ? 'border-amber-200 bg-amber-50/80 text-amber-950'
                        : 'border-emerald-200 bg-emerald-50/70 text-emerald-950'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-bold">
                          {execucaoIa.executouFallback
                            ? `Fallback acionado (${execucaoIa.tentativas.length} tentativa(s)):`
                            : execucaoIa.modoCascata
                            ? 'Cascata sem fallback (1ª tentativa):'
                            : 'Execução em modelo manual:'}
                        </span>
                        {execucaoIa.tentativas.map((t, idx) => (
                          <span key={`${t.model}-${t.ordem}`} className="inline-flex items-center gap-1">
                            {idx > 0 && <span className="text-slate-400">→</span>}
                            <span
                              className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 font-mono text-[10.5px] font-semibold ${
                                t.status === 'sucesso'
                                  ? 'bg-emerald-600 text-white'
                                  : 'border border-rose-200 bg-rose-100 text-rose-800'
                              }`}
                              title={t.motivo ? `Motivo da falha: ${t.motivo}` : 'Concluído com sucesso'}
                            >
                              {t.status === 'sucesso' ? '✓' : '✗'} {t.model}
                              {t.duracao_ms > 0 && (
                                <span className="opacity-80">({(t.duracao_ms / 1000).toFixed(1)}s)</span>
                              )}
                            </span>
                          </span>
                        ))}
                      </div>
                      {execucaoIa.executouFallback && (
                        <button
                          type="button"
                          onClick={() => setMostrarDetalhesFallback((v) => !v)}
                          className="text-[11px] font-semibold text-amber-800 underline hover:text-amber-950"
                        >
                          {mostrarDetalhesFallback ? 'Ocultar motivos' : 'Ver motivos do fallback'}
                        </button>
                      )}
                    </div>
                    {execucaoIa.executouFallback && mostrarDetalhesFallback && (
                      <ul className="mt-2 space-y-1 border-t border-amber-200/80 pt-2 text-[11px] text-amber-900">
                        {execucaoIa.tentativas
                          .filter((t) => t.status === 'falha')
                          .map((t) => (
                            <li key={`err-${t.model}-${t.ordem}`} className="font-mono">
                              <strong className="text-rose-800">{t.ordem}º {t.label}:</strong>{' '}
                              {t.motivo || 'falha sem detalhe'}
                            </li>
                          ))}
                      </ul>
                    )}
                  </div>
                )}

                {/* Prévia do recorte */}
                {previewUrl && (
                  <div className="mb-4">
                    <div className="mb-1 flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-600">
                        Recorte enviado ao modelo (para conferência):
                      </span>
                      <button
                        type="button"
                        onClick={() => setMostrarPreview((v) => !v)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
                      >
                        {mostrarPreview ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                        {mostrarPreview ? 'Ocultar recorte' : 'Mostrar recorte'}
                      </button>
                    </div>
                    {mostrarPreview && (
                      <div className="max-h-64 overflow-auto rounded-xl border border-slate-200 bg-white p-2 text-center">
                        <img src={previewUrl} alt="Recorte da tabela" className="mx-auto max-w-full" />
                      </div>
                    )}
                  </div>
                )}

                {observacao && (
                  <div className="mb-4 rounded-xl border border-sky-200 bg-sky-50 px-3.5 py-2 text-xs text-sky-800">
                    {observacao}
                  </div>
                )}

                {/* Toolbar unificada: + Adicionar Linha dropdown */}
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    Itens Separados por Tipo — Digite 3+ letras na Descrição para buscar no catálogo
                  </span>
                  <div className="relative" onClick={(e) => e.stopPropagation()}>
                    <button
                      type="button"
                      onClick={() => setDropdownAddAberto((v) => !v)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-indigo-700"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Adicionar Linha
                      <ChevronDown className="h-3.5 w-3.5" />
                    </button>
                    {dropdownAddAberto && (
                      <div className="absolute right-0 z-20 mt-1.5 w-64 overflow-hidden rounded-xl border border-slate-200 bg-white py-1 shadow-lg">
                        {CATEGORIAS_LM_CONFIG.map((cfg) => (
                          <button
                            key={cfg.codigo}
                            type="button"
                            onClick={() => adicionarLinha(cfg.codigo)}
                            className="flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-xs font-medium text-slate-700 hover:bg-slate-50"
                          >
                            <span className={`h-2.5 w-2.5 shrink-0 rounded-sm ${cfg.dotClass}`} />
                            {cfg.titulo}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Tabelas agrupadas por categoria */}
                <div className="space-y-4">
                  {CATEGORIAS_LM_CONFIG.map((cfg) => {
                    const doGrupo = itens.filter((it) => it.categoria_item === cfg.codigo)
                    if (doGrupo.length === 0) return null

                    return (
                      <div
                        key={cfg.codigo}
                        className="overflow-hidden rounded-xl border border-slate-200 bg-white"
                      >
                        <div className="flex items-center gap-2 border-b border-slate-200 bg-slate-50 px-3.5 py-2">
                          <span className={`rounded-md px-2 py-0.5 text-xs font-bold ${cfg.badgeClass}`}>
                            {cfg.titulo}
                          </span>
                          <span className="text-xs font-semibold text-slate-500">
                            {doGrupo.length} item(ns)
                          </span>
                        </div>

                        <div className="overflow-x-auto">
                          <table className="w-full divide-y divide-slate-100 text-left text-xs">
                            <thead className="bg-slate-50/70 text-[11px] font-bold uppercase text-slate-500">
                              <tr>
                                <th className="w-9 px-1.5 py-2 text-center" />
                                <th className="w-14 px-1.5 py-2">POS.</th>
                                <th className="w-16 px-1.5 py-2">QTD</th>
                                <th className="px-1.5 py-2">
                                  {cfg.usaCatalogo ? 'DESCRIÇÃO (CATÁLOGO)' : 'DESCRIÇÃO'}
                                </th>
                                {cfg.codigo === 'estrutural' && (
                                  <th className="w-36 px-1.5 py-2">DIMENSÕES (mm)</th>
                                )}
                                {cfg.usaCatalogo && <th className="w-36 px-1.5 py-2">CÓDIGO</th>}
                                {(cfg.codigo === 'submontagem' || cfg.codigo === 'peca') && (
                                  <th className="w-40 px-1.5 py-2">Nº DO DESENHO</th>
                                )}
                                {cfg.codigo === 'fixador' && <th className="w-28 px-1.5 py-2">NORMA</th>}
                                {cfg.codigo === 'transmissao' && (
                                  <th className="w-32 px-1.5 py-2">REF. / MODELO</th>
                                )}
                                {cfg.codigo !== 'submontagem' && (
                                  <th className="w-28 px-1.5 py-2">MATERIAL</th>
                                )}
                                <th className="w-24 px-1.5 py-2">PESO (Kg)</th>
                                <th className="w-24 px-1.5 py-2">TIPO</th>
                                <th className="w-9 px-1.5 py-2" />
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                              {doGrupo.map((it) => {
                                const uid = it.uid!
                                const temCatalogo = Boolean(it.material_catalogo_id)
                                const podeCadRapido =
                                  !temCatalogo &&
                                  !it.documento_referencia_codigo &&
                                  (cfg.usaCatalogo || it.precisa_cadastro_catalogo)

                                return (
                                  <tr key={uid} className="hover:bg-slate-50/70">
                                    {/* Coluna esquerda: botão rápido + ou badge ✓ */}
                                    <td className="px-1.5 py-1.5 text-center">
                                      {temCatalogo ? (
                                        <span
                                          className="inline-flex h-6 w-6 items-center justify-center rounded-md border border-emerald-200 bg-emerald-50 text-emerald-700"
                                          title="Vinculado ao Catálogo de Materiais"
                                        >
                                          <Check className="h-3.5 w-3.5" />
                                        </span>
                                      ) : podeCadRapido ? (
                                        <button
                                          type="button"
                                          onClick={() => setItemAlvoCadRapido(it)}
                                          className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-amber-400 font-bold text-slate-900 shadow-xs transition hover:bg-amber-500"
                                          title="Item não registrado no catálogo — clique para cadastrar rapidamente"
                                        >
                                          <Plus className="h-3.5 w-3.5" />
                                        </button>
                                      ) : null}
                                    </td>

                                    <td className="px-1 py-1.5">
                                      <input
                                        type="text"
                                        value={it.pos}
                                        onChange={(e) => atualizarCampo(uid, 'pos', e.target.value)}
                                        className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                      />
                                    </td>
                                    <td className="px-1 py-1.5">
                                      <input
                                        type="text"
                                        value={it.qtd}
                                        onChange={(e) => atualizarCampo(uid, 'qtd', e.target.value)}
                                        className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                      />
                                    </td>
                                    <td className="px-1 py-1.5">
                                      <input
                                        type="text"
                                        value={it.descricao}
                                        autoComplete="off"
                                        placeholder={
                                          cfg.usaCatalogo
                                            ? 'Digite 3+ letras p/ catálogo...'
                                            : 'Descrição do desenho'
                                        }
                                        onChange={(e) => {
                                          const v = e.target.value
                                          atualizarCampo(uid, 'descricao', v)
                                          if (cfg.usaCatalogo) {
                                            acionarAutocomplete(uid, cfg.codigo, v, e.currentTarget)
                                          }
                                        }}
                                        onKeyDown={(e) => handleAutocompleteKeyDown(e, uid)}
                                        className="w-full rounded-lg border border-slate-200 px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
                                      />
                                      {temCatalogo && it.material_catalogo_tipo_display && (
                                        <div className="mt-1 flex items-center gap-1">
                                          <span
                                            className="inline-flex items-center rounded border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                                            title="Família do material no Catálogo"
                                          >
                                            Família: {it.material_catalogo_tipo_display}
                                          </span>
                                        </div>
                                      )}
                                      {podeCadRapido && it.precisa_cadastro_catalogo && (
                                        <div className="mt-0.5 text-[10.5px] text-amber-700">
                                          Não cadastrado —{' '}
                                          <button
                                            type="button"
                                            onClick={() => setItemAlvoCadRapido(it)}
                                            className="font-semibold text-indigo-700 underline hover:text-indigo-900"
                                          >
                                            + Registrar ({it.familia_sugerida_label || 'Catálogo'})
                                          </button>
                                        </div>
                                      )}
                                    </td>

                                    {cfg.codigo === 'estrutural' && (
                                      <td className="px-1 py-1.5">
                                        <input
                                          type="text"
                                          value={it.dimensoes_mm}
                                          placeholder="Ex.: 1346 × 607"
                                          onChange={(e) =>
                                            atualizarCampo(uid, 'dimensoes_mm', e.target.value)
                                          }
                                          className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                        />
                                        {it.area_unitaria_m2 ? (
                                          <div className="mt-0.5 font-mono text-[10px] text-emerald-700">
                                            {it.area_unitaria_m2} m²
                                            {it.area_total_m2 ? ` (tot. ${it.area_total_m2} m²)` : ''}
                                          </div>
                                        ) : it.comprimento_unitario_m ? (
                                          <div className="mt-0.5 font-mono text-[10px] text-emerald-700">
                                            {it.comprimento_unitario_m} m
                                          </div>
                                        ) : null}
                                      </td>
                                    )}

                                    {cfg.usaCatalogo && (
                                      <td className="px-1 py-1.5">
                                        <input
                                          type="text"
                                          value={it.codigo_interno}
                                          placeholder="Auto"
                                          onChange={(e) =>
                                            atualizarCampo(uid, 'codigo_interno', e.target.value)
                                          }
                                          className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                        />
                                      </td>
                                    )}

                                    {(cfg.codigo === 'submontagem' ||
                                      cfg.codigo === 'peca' ||
                                      cfg.codigo === 'fixador' ||
                                      cfg.codigo === 'transmissao') && (
                                      <td className="px-1 py-1.5">
                                        <input
                                          type="text"
                                          value={it.numero_peca}
                                          placeholder={
                                            cfg.codigo === 'fixador'
                                              ? 'DIN / ISO'
                                              : cfg.codigo === 'transmissao'
                                              ? 'Ref. / Modelo'
                                              : 'DT.xxxx.xxx.xxx'
                                          }
                                          onChange={(e) =>
                                            atualizarCampo(uid, 'numero_peca', e.target.value)
                                          }
                                          className="w-full rounded-lg border border-slate-200 px-2 py-1 font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                        />
                                        {it.documento_referencia_codigo && (
                                          <div className="mt-0.5 font-mono text-[10px] text-blue-600">
                                            ↗ {it.documento_referencia_codigo}
                                          </div>
                                        )}
                                      </td>
                                    )}

                                    {cfg.codigo !== 'submontagem' && (
                                      <td className="px-1 py-1.5">
                                        <input
                                          type="text"
                                          value={it.material}
                                          onChange={(e) =>
                                            atualizarCampo(uid, 'material', e.target.value)
                                          }
                                          className="w-full rounded-lg border border-slate-200 px-2 py-1 text-xs focus:border-indigo-500 focus:outline-none"
                                        />
                                      </td>
                                    )}

                                    <td className="px-1 py-1.5">
                                      <input
                                        type="text"
                                        value={it.peso_kg}
                                        onChange={(e) => atualizarCampo(uid, 'peso_kg', e.target.value)}
                                        className="w-full rounded-lg border border-slate-200 px-2 py-1 text-right font-mono text-xs focus:border-indigo-500 focus:outline-none"
                                      />
                                    </td>

                                    <td className="px-1 py-1.5">
                                      <select
                                        value={it.categoria_item}
                                        onChange={(e) =>
                                          atualizarCampo(
                                            uid,
                                            'categoria_item',
                                            e.target.value as CategoriaLm
                                          )
                                        }
                                        className="w-full rounded-lg border border-slate-200 bg-white px-1.5 py-1 text-[11px] focus:border-indigo-500 focus:outline-none"
                                      >
                                        {CATEGORIAS_LM_CONFIG.map((op) => (
                                          <option key={op.codigo} value={op.codigo}>
                                            {op.tituloCurto}
                                          </option>
                                        ))}
                                      </select>
                                    </td>

                                    <td className="px-1 py-1.5 text-center">
                                      <button
                                        type="button"
                                        onClick={() => removerLinha(uid)}
                                        className="rounded-lg p-1 text-rose-500 hover:bg-rose-50 hover:text-rose-700"
                                        title="Remover linha"
                                      >
                                        <Trash2 className="h-3.5 w-3.5" />
                                      </button>
                                    </td>
                                  </tr>
                                )
                              })}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </>
            )}
          </div>

          {/* Rodapé */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3">
            <span className="text-xs text-slate-500">Revise os dados antes de salvar.</span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onFechar}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Fechar
              </button>
              <button
                type="button"
                disabled={carregando || salvando}
                onClick={salvarLm}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-50"
              >
                {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
                {salvando ? 'Salvando...' : 'Salvar Lista de Materiais'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Autocomplete flutuante */}
      {acUid && acRect && acItens.length > 0 && (
        <div
          style={{ left: acRect.left, top: acRect.top, width: acRect.width }}
          className="fixed z-[65] max-h-64 overflow-y-auto rounded-xl border border-slate-300 bg-white shadow-xl"
        >
          {acItens.map((sug, idx) => (
            <button
              key={sug.id}
              type="button"
              onMouseDown={(e) => {
                e.preventDefault()
                aplicarSugestao(acUid, sug)
              }}
              className={`block w-full border-b border-slate-100 px-3 py-2 text-left text-xs last:border-b-0 ${
                idx === acIdx ? 'bg-indigo-50' : 'hover:bg-indigo-50/70'
              }`}
            >
              <div className="font-semibold text-slate-900">{sug.nome}</div>
              <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[11px]">
                {sug.codigo_material && (
                  <span className="rounded bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white">
                    {sug.codigo_material}
                  </span>
                )}
                <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] text-slate-600">
                  {sug.tipo_display}
                </span>
                {sug.liga_metalica && <span className="text-slate-400">· {sug.liga_metalica}</span>}
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Pop-up de Cadastro Rápido */}
      <CadastroRapidoMaterialModal
        aberto={Boolean(itemAlvoCadRapido)}
        itemAlvo={itemAlvoCadRapido}
        ligasChoices={ligasChoices}
        tiposFixadorChoices={tiposFixadorChoices}
        subtiposTransmissaoChoices={subtiposTransmissaoChoices}
        urlCriarMaterialRapido={urls.criar_material_rapido}
        csrfToken={csrfToken}
        onCriado={handleMaterialRapidoCriado}
        onFechar={() => setItemAlvoCadRapido(null)}
      />
    </>
  )
}
