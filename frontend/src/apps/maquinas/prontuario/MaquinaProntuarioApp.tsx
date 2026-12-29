import { useAvisoSaida } from '../../../utils/useAvisoSaida'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2, Save } from 'lucide-react'
import { BobinagemView } from './components/BobinagemView'
import { FabricacaoView } from './components/FabricacaoView'
import { EditarSecaoModal } from './components/EditarSecaoModal'
import { ProntuarioHeader } from './components/ProntuarioHeader'
import { SecoesProntuarioView } from './components/SecoesProntuarioView'
import {
  atualizarCampoBobinagem,
  extrairMapaBobinagem,
  formatDecimalPlaces,
  getCookie,
  isMultiespirasBobinado,
  normalizeDecimalValue,
  mostrarCampoResinaImpregnacao,
  splitSectionFields,
  type ToastMessage,
} from './helpers'
import type {
  BobinaVariacao,
  BobinagemCalculos,
  CableGroupKey,
  FieldOption,
  FixacaoCura,
  PerifericoCable,
  PerifericoShim,
  ProntuarioInitialData,
  ProntuarioSection,
  ProntuarioTab,
} from './types'

interface Props {
  initialData: ProntuarioInitialData
}

export function MaquinaProntuarioApp({ initialData }: Props) {
  const [tabs, setTabs] = useState<ProntuarioTab[]>(initialData.tabs)
  const [catalogoMateriais, setCatalogoMateriais] = useState<Record<string, FieldOption[]>>(
    initialData.catalogo_materiais || {}
  )
  const [activeTabId, setActiveTabId] = useState<string>(initialData.active_tab || 'dados_gerais')
  const [bobinagemCalculos, setBobinagemCalculos] = useState<BobinagemCalculos>(
    initialData.bobinagem_calculos
  )
  const [calculandoBobinagem, setCalculandoBobinagem] = useState(false)

  // Estado da aba Bobinagem por posição ('unica' | 'topo' | 'fundo' | 'compartilhada')
  const inicialBob = useMemo(
    () => extrairMapaBobinagem(initialData.tabs.find((t) => t.id === 'bobinagem')),
    [initialData.tabs]
  )
  const [bobinagemByPos, setBobinagemByPos] = useState<Record<string, Record<string, string>>>(
    inicialBob.byPos
  )
  const [copiarTopoMap, setCopiarTopoMap] = useState<Record<string, boolean>>(
    inicialBob.copiarTopo
  )
  const [bobPosAtiva, setBobPosAtiva] = useState<'unica' | 'topo' | 'fundo' | 'compartilhada'>(() => {
    const bobTab = initialData.tabs.find((t) => t.id === 'bobinagem')
    return bobTab?.bobinagem_positions?.[0]?.posicao || 'topo'
  })
  const [bobinagemDirty, setBobinagemDirty] = useState(false)
  const [salvandoBobinagem, setSalvandoBobinagem] = useState(false)

  // Modal de edição por seção/subseção
  const [editingSection, setEditingSection] = useState<{
    tabId: string
    section: ProntuarioSection
  } | null>(null)
  const estadoInicialModalRef = useRef('')
  const [modalValues, setModalValues] = useState<Record<string, string | boolean>>({})
  const [modalBarrasIguais, setModalBarrasIguais] = useState<boolean>(true)
  const [modalCables, setModalCables] = useState<Record<CableGroupKey, PerifericoCable[]>>({
    barra_terminal: [],
    fora_carcaca: [],
  })
  const [modalShims, setModalShims] = useState<PerifericoShim[]>([])
  const [modalFixacoes, setModalFixacoes] = useState<FixacaoCura[]>([])
  const [modalVariacoesBobina, setModalVariacoesBobina] = useState<BobinaVariacao[]>([])
  const [fabricacaoPosAtiva, setFabricacaoPosAtiva] = useState<'unica' | 'topo' | 'fundo' | 'compartilhada'>(() => {
    const tab = initialData.tabs.find((item) => item.id === 'fabricacao')
    return tab?.fabricacao_positions?.[0]?.posicao || 'topo'
  })
  const [modalErrors, setModalErrors] = useState<Record<string, string[]>>({})
  const [salvandoModal, setSalvandoModal] = useState(false)

  const [toast, setToast] = useState<ToastMessage | null>(null)
  const calcDebounceRef = useRef<number | null>(null)

  const csrfToken = getCookie('csrftoken') || initialData.csrf_token

  const activeTab = useMemo(
    () => tabs.find((t) => t.id === activeTabId) || tabs[0],
    [tabs, activeTabId]
  )

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(null), 4000)
    return () => window.clearTimeout(timer)
  }, [toast])

  const estadoAtualModal = JSON.stringify([
    modalValues, modalCables, modalShims, modalFixacoes, modalVariacoesBobina, modalBarrasIguais,
  ])
  const temEdicaoPendente = bobinagemDirty || Boolean(
    editingSection && estadoAtualModal !== estadoInicialModalRef.current
  ) || salvandoModal || salvandoBobinagem
  useAvisoSaida(temEdicaoPendente)

  const fecharModalSecao = useCallback(() => {
    if (salvandoModal) return
    if (estadoAtualModal !== estadoInicialModalRef.current &&
        !window.confirm('Descartar as alterações não salvas desta seção?')) return
    setEditingSection(null)
  }, [estadoAtualModal, salvandoModal])

  useEffect(() => {
    if (!editingSection) return
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && !e.defaultPrevented) {
        e.preventDefault()
        fecharModalSecao()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [editingSection, fecharModalSecao])

  // Garante que bobPosAtiva existe nas posições da aba Bobinagem
  useEffect(() => {
    const bobTab = tabs.find((t) => t.id === 'bobinagem')
    const positions = bobTab?.bobinagem_positions || []
    if (positions.length > 0 && !positions.some((p) => p.posicao === bobPosAtiva)) {
      setBobPosAtiva(positions[0].posicao)
    }
  }, [tabs, bobPosAtiva])

  useEffect(() => {
    const tab = tabs.find((item) => item.id === 'fabricacao')
    const positions = tab?.fabricacao_positions || []
    if (positions.length > 0 && !positions.some((item) => item.posicao === fabricacaoPosAtiva)) {
      setFabricacaoPosAtiva(positions[0].posicao)
    }
  }, [tabs, fabricacaoPosAtiva])

  function trocarAba(tab: ProntuarioTab) {
    setActiveTabId(tab.id)
    if (tab.url && window.location.pathname !== tab.url) {
      window.history.replaceState({}, '', tab.url + window.location.search)
    }
  }

  function abrirModalSecao(tabId: string, section: ProntuarioSection) {
    const vals: Record<string, string | boolean> = {}
    section.fields.forEach((f) => {
      vals[f.name] =
        tabId === 'geometricos' && f.type === 'number' && typeof f.value === 'string'
          ? formatDecimalPlaces(f.value)
          : f.value
    })
    const cabos = section.cable_groups || { barra_terminal: [], fora_carcaca: [] }
    const calcos = section.shim_groups || []
    const fixacoes = section.fixacao_groups || []
    const variacoes = section.variacoes_bobina || []
    const barrasIguais = section.barras_toggle?.value ?? true
    estadoInicialModalRef.current = JSON.stringify([vals, cabos, calcos, fixacoes, variacoes, barrasIguais])
    setModalValues(vals)
    setModalCables(cabos)
    setModalShims(calcos)
    setModalFixacoes(fixacoes)
    setModalVariacoesBobina(variacoes)
    setModalBarrasIguais(barrasIguais)
    setModalErrors({})
    setEditingSection({ tabId, section })
  }

  function atualizarTabsNoEstado(
    updatedTabs: ProntuarioTab[],
    updatedCalc?: BobinagemCalculos,
    updatedCatalogo?: Record<string, FieldOption[]>
  ) {
    const byId = new Map(updatedTabs.map((t) => [t.id, t]))
    setTabs((prev) => prev.map((t) => byId.get(t.id) || t))
    if (updatedCatalogo && Object.keys(updatedCatalogo).length > 0) {
      setCatalogoMateriais((prev) => ({ ...prev, ...updatedCatalogo }))
    }
    if (updatedCalc) {
      setBobinagemCalculos(updatedCalc)
    }
    const bobTab = byId.get('bobinagem')
    if (bobTab) {
      const { byPos, copiarTopo } = extrairMapaBobinagem(bobTab)
      setBobinagemByPos(byPos)
      setCopiarTopoMap(copiarTopo)
      setBobinagemDirty(false)
    }
  }

  async function alternarBarrasIguaisDireto(
    tabId: string,
    toggleField: string,
    novoValor: boolean
  ) {
    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: tabId,
          fields: { [toggleField]: novoValor },
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast({ type: 'error', text: data.error || 'Erro ao atualizar opção de barras.' })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos, data.catalogo_materiais)
      setToast({
        type: 'success',
        text: novoValor
          ? 'Barras de fundo e topo configuradas como iguais nesta seção.'
          : 'Barras de fundo e topo separadas nesta seção.',
      })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar opção.' })
    }
  }

  async function salvarModalSecao(e: React.FormEvent) {
    e.preventDefault()
    if (!editingSection || salvandoModal) return
    setSalvandoModal(true)
    setModalErrors({})

    const modalTipoBobina =
      editingSection.section.id === 'bobinado'
        ? String(modalValues['tipo_bobina'] ?? '')
        : undefined
    const ocultarToggleModal = isMultiespirasBobinado(editingSection.section, modalTipoBobina)
    const split = splitSectionFields(
      editingSection.section,
      editingSection.section.barras_toggle ? modalBarrasIguais : undefined,
      modalTipoBobina
    )
    const secaoPassosCavalete = editingSection.section.id === "passos_cavalete"
    const usarVariacoesPassos = editingSection.tabId === "estator" && Boolean(modalValues.possui_varios_tamanhos_bobina) && (
      secaoPassosCavalete || (editingSection.section.id === "bobinado" &&
        modalValues.tipo_bobina === "multiespiras" && modalValues.tipo_bobinado !== "cavalete")
    )
    const usarVariacoesMedidas = editingSection.tabId === "construtivos" && editingSection.section.id === "croqui" && Boolean(editingSection.section.variacoes_bobina_ativas)

    const camposLegadosCroqui = new Set(["croqui_j", "croqui_k", "croqui_l", "croqui_ponta"])
    const selectorField = editingSection.section.image_selector_field
    const selectorValue = selectorField ? String(modalValues[selectorField] ?? '') : ''
    const dynamicHiddenFields = new Set(
      selectorValue ? editingSection.section.hidden_fields_by_selector?.[selectorValue] || [] : []
    )
    const fieldsToSend = [
      ...split.beforeBarFields,
      ...split.afterBarFields,
      ...(split.hasDualBarGroup
        ? split.barrasIguais
          ? split.singleBarFields
          : [...split.topoFields, ...split.fundoFields]
        : []),
    ].filter((field) => {
      if (dynamicHiddenFields.has(field.name)) return false
      if (
        editingSection.section.id === 'isolacao_barras' &&
        field.name === 'resina_impregnacao' &&
        !mostrarCampoResinaImpregnacao(editingSection.section, String(modalValues.processo_impregnacao ?? ''))
      ) return false
      if (editingSection.section.id === "bobinado" && modalValues.tipo_bobina === "multiespiras" &&
          modalValues.tipo_bobinado === "cavalete" && ["possui_varios_tamanhos_bobina", "passo", "numero_bobinas"].includes(field.name)) return false
      if (usarVariacoesPassos && field.name === "passo") return false
      if (usarVariacoesMedidas && camposLegadosCroqui.has(field.name)) return false
      return true
    })

    const payloadFields: Record<string, unknown> = {}
    fieldsToSend.forEach((f) => {
      const value = modalValues[f.name] ?? ''
      payloadFields[f.name] =
        editingSection.tabId === 'geometricos' &&
        f.type === 'number' &&
        typeof value === 'string'
          ? normalizeDecimalValue(value)
          : value
    })
    if (
      editingSection.section.barras_toggle &&
      !editingSection.section.barras_toggle.readonly_toggle &&
      !ocultarToggleModal
    ) {
      payloadFields[editingSection.section.barras_toggle.field] = modalBarrasIguais
    }

    if (editingSection.tabId === 'perifericos' && editingSection.section.id === 'inferior') {
      payloadFields.cabos = modalCables
    }
    if (editingSection.tabId === 'perifericos' && editingSection.section.id === 'calcos_ranhura') {
      payloadFields.calcos_ranhura = modalShims
    }
    if (editingSection.tabId === 'fabricacao' && editingSection.section.id === 'fixacoes_cura_isolacao') {
      payloadFields.fixacoes_cura_isolacao = modalFixacoes
    }
    if (
      editingSection.tabId === 'fabricacao' &&
      editingSection.section.id === 'isolacao_barras' &&
      'outra_posicao_isolacao_principal' in modalValues
    ) {
      payloadFields.outra_posicao_isolacao_principal = modalValues.outra_posicao_isolacao_principal ?? ''
    }
    if (usarVariacoesPassos) {
      payloadFields.variacoes_bobina = modalVariacoesBobina.map(({ id, passo, quantidade }) => ({
        id, passo, quantidade,
      }))
    } else if (usarVariacoesMedidas) {
      payloadFields.variacoes_bobina = modalVariacoesBobina
    }

    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: editingSection.tabId,
          posicao: editingSection.section.posicao,
          fields: payloadFields,
        }),
      })
      const data = await resp.json().catch(() => null)
      if (!resp.ok) {
        if (data?.errors) setModalErrors(data.errors)
        else setToast({ type: 'error', text: data?.error || `Erro do servidor (${resp.status}) ao salvar a seção.` })
        return
      }
      if (!data) {
        setToast({ type: "error", text: "Resposta inv\u00e1lida do servidor ao salvar a se\u00e7\u00e3o." })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos, data.catalogo_materiais)
      setEditingSection(null)
      setToast({ type: 'success', text: data.mensagem || 'Seção atualizada com sucesso.' })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar a seção.' })
    } finally {
      setSalvandoModal(false)
    }
  }

  async function salvarCopiaMateriaisFabricacao(etapa: string, ativo: boolean) {
    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: 'fabricacao', posicao: 'fundo',
          fields: { copiar_etapa_topo: { etapa, ativo } },
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        setToast({ type: 'error', text: data.error || 'Não foi possível salvar a cópia dos materiais.' })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas, data.bobinagem_calculos, data.catalogo_materiais)
      setToast({ type: 'success', text: ativo ? 'Materiais copiados do Topo.' : 'Edição dos materiais de Fundo liberada.' })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar a cópia dos materiais.' })
    }
  }

  function dispararRecalculoBobinagem(
    posicao: 'unica' | 'topo' | 'fundo' | 'compartilhada',
    overrides: Record<string, string>
  ) {
    if (calcDebounceRef.current) {
      window.clearTimeout(calcDebounceRef.current)
    }
    calcDebounceRef.current = window.setTimeout(async () => {
      setCalculandoBobinagem(true)
      try {
        const resp = await fetch(initialData.urls.api_calcular_bobinagem, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken,
          },
          credentials: 'same-origin',
          body: JSON.stringify({ overrides, posicao }),
        })
        if (resp.ok) {
          const data: BobinagemCalculos = await resp.json()
          setBobinagemCalculos(data)
        }
      } catch {
        // mantém último cálculo exibido
      } finally {
        setCalculandoBobinagem(false)
      }
    }, 180)
  }

  function handleBobinagemChange(
    posicao: 'unica' | 'topo' | 'fundo' | 'compartilhada',
    fieldName: string,
    newValue: string
  ) {
    const nextPosVals = atualizarCampoBobinagem(
      bobinagemByPos[posicao] || {},
      fieldName,
      newValue
    )
    const nextByPos: Record<string, Record<string, string>> = {
      ...bobinagemByPos,
      [posicao]: nextPosVals,
    }

    // Se mudou na Barra de Topo e a linha está marcada para copiar na Barra de Fundo, espelha em tempo real
    if (posicao === 'topo' && copiarTopoMap[fieldName]) {
      nextByPos['fundo'] = atualizarCampoBobinagem(
        bobinagemByPos['fundo'] || {},
        fieldName,
        newValue
      )
    }

    setBobinagemByPos(nextByPos)
    setBobinagemDirty(true)
    dispararRecalculoBobinagem(posicao, nextPosVals)
  }

  function handleToggleCopiarTopo(fieldName: string, checked: boolean) {
    const nextCopiar = { ...copiarTopoMap, [fieldName]: checked }
    setCopiarTopoMap(nextCopiar)
    setBobinagemDirty(true)

    if (checked) {
      const valTopo = bobinagemByPos['topo']?.[fieldName] ?? ''
      const nextFundo = atualizarCampoBobinagem(
        bobinagemByPos['fundo'] || {},
        fieldName,
        valTopo
      )
      setBobinagemByPos((prev) => ({ ...prev, fundo: nextFundo }))
      dispararRecalculoBobinagem('fundo', nextFundo)
    }
  }

  async function salvarBobinagem() {
    setSalvandoBobinagem(true)
    const posicaoAtual = bobPosAtiva
    const valsAtual = bobinagemByPos[posicaoAtual] || {}

    try {
      const resp = await fetch(initialData.urls.api_salvar_secao, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          tab_id: 'bobinagem',
          posicao: posicaoAtual,
          fields: valsAtual,
          copiar_topo_campos: posicaoAtual === 'fundo' ? copiarTopoMap : undefined,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        const erroSobressalentes = data.errors?.sobressalente_barras?.[0] ||
          data.errors?.sobressalente_barras_fundo?.[0] || data.errors?.sobressalente_barras_topo?.[0]
        setToast({ type: 'error', text: erroSobressalentes ? `Sobressalentes: ${erroSobressalentes}` : (data.error || 'Erro ao salvar materiais de bobinagem.') })
        return
      }
      atualizarTabsNoEstado(data.tabs_atualizadas || [data.tab], data.bobinagem_calculos, data.catalogo_materiais)
      setToast({ type: 'success', text: 'Materiais de bobinagem salvos com sucesso.' })
    } catch {
      setToast({ type: 'error', text: 'Erro de comunicação ao salvar bobinagem.' })
    } finally {
      setSalvandoBobinagem(false)
    }
  }

  const activeBobPosition = useMemo(() => {
    if (activeTab.id !== 'bobinagem') return null
    const positions = activeTab.bobinagem_positions || []
    return positions.find((p) => p.posicao === bobPosAtiva) || positions[0] || null
  }, [activeTab, bobPosAtiva])

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <ProntuarioHeader
        maquina={initialData.maquina}
        urls={initialData.urls}
        tabs={tabs}
        activeTabId={activeTab.id}
        onTrocarAba={trocarAba}
      />

      {/* Conteúdo principal centralizado */}
      <main className="mx-auto max-w-5xl px-4 py-7 sm:px-6 lg:px-8">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-slate-900">{activeTab.title}</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              {activeTab.id === 'bobinagem'
                ? 'Selecione os materiais por linha para visualizar os cálculos dependentes em tempo real.'
                : 'Visualize os dados organizados por seção e clique em Editar para alterar via modal.'}
            </p>
          </div>

          {activeTab.id === 'bobinagem' && (
            <div className="flex items-center gap-2.5">
              {calculandoBobinagem && (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Recalculando...
                </span>
              )}
              <button
                type="button"
                disabled={salvandoBobinagem || !bobinagemDirty}
                onClick={salvarBobinagem}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {salvandoBobinagem ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                Salvar Materiais
              </button>
            </div>
          )}
        </div>

        {activeTab.id === 'fabricacao' ? (
          <FabricacaoView
            activeTab={activeTab}
            posicao={fabricacaoPosAtiva}
            onPosicaoChange={setFabricacaoPosAtiva}
            onCopiarMateriais={salvarCopiaMateriaisFabricacao}
            onAlternarBarrasIguais={alternarBarrasIguaisDireto}
            onEditarSecao={abrirModalSecao}
          />
        ) : activeTab.id === 'bobinagem' && activeBobPosition ? (
          <BobinagemView
            activeTab={activeTab}
            activeBobPosition={activeBobPosition}
            bobPosAtiva={bobPosAtiva}
            bobinagemByPos={bobinagemByPos}
            copiarTopoMap={copiarTopoMap}
            bobinagemCalculos={bobinagemCalculos}
            catalogoMateriais={catalogoMateriais}
            onSelecionarPosicao={(pos) => {
              setBobPosAtiva(pos)
              dispararRecalculoBobinagem(pos, bobinagemByPos[pos] || {})
            }}
            onCampoChange={handleBobinagemChange}
            onToggleCopiarTopo={handleToggleCopiarTopo}
          />
        ) : (
          <SecoesProntuarioView
            activeTab={activeTab}
            onAlternarBarrasIguais={alternarBarrasIguaisDireto}
            onEditarSecao={abrirModalSecao}
          />
        )}
      </main>

      <EditarSecaoModal
        editingSection={editingSection}
        catalogoMateriais={catalogoMateriais}
        modalValues={modalValues}
        setModalValues={setModalValues}
        modalBarrasIguais={modalBarrasIguais}
        setModalBarrasIguais={setModalBarrasIguais}
        modalCables={modalCables}
        setModalCables={setModalCables}
        modalShims={modalShims}
        setModalShims={setModalShims}
        modalFixacoes={modalFixacoes}
        setModalFixacoes={setModalFixacoes}
        modalVariacoesBobina={modalVariacoesBobina}
        setModalVariacoesBobina={setModalVariacoesBobina}
        modalErrors={modalErrors}
        salvandoModal={salvandoModal}
        onFechar={fecharModalSecao}
        onSubmit={salvarModalSecao}
      />

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50">
          <div
            className={`flex items-center gap-2.5 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${
              toast.type === 'success' ? 'bg-emerald-600' : 'bg-rose-600'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <AlertTriangle className="h-4 w-4" />
            )}
            <span>{toast.text}</span>
          </div>
        </div>
      )}
    </div>
  )
}
