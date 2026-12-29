import { useState, type Dispatch, type SetStateAction } from 'react'
import { Check, Loader2, X } from 'lucide-react'
import {
  PRONTUARIO_INPUT_BASE,
  PROTECTION_MATERIAL_CONFIGS,
  formatDecimalPlaces,
  isMultiespirasBobinado,
  mostrarCampoResinaImpregnacao,
  resolverOpcoesCampo,
  splitSectionFields,
} from '../helpers'
import { FixacaoCuraEditor } from './FixacaoCuraEditor'
import { ProcessoImpregnacaoSecao } from './ProcessoImpregnacaoSecao'
import { VariacoesBobinaEditor } from './VariacoesBobinaEditor'
import { SeletorMaterial } from '../../../../components/selecionarMaterial/SeletorMaterial'
import { SelecionarMaterialModal } from '../../../../components/selecionarMaterial/SelecionarMaterialModal'
import type { OpcaoMaterialSelecao } from '../../../../components/selecionarMaterial/types'
import type {
  FieldOption,
  FixacaoCura,
  BobinaVariacao,
  CableGroupKey,
  PerifericoCable,
  PerifericoShim,
  ProntuarioField,
  ProntuarioSection,
} from '../types'

function mapearOpcoesModal(options: FieldOption[] | null): OpcaoMaterialSelecao[] {
  return (options || []).map((opt) => ({
    id: opt.id ?? Number(opt.value),
    codigo: opt.codigo || '',
    nome: opt.nome || opt.label,
    label: opt.label,
    tipo_material: opt.tipo_material,
    tipo_display: opt.tipo_display,
    categoria_codigo: opt.categoria_codigo,
    categoria_label: opt.categoria_label,
    tipo_fita_isolante: opt.tipo_fita_isolante,
    tipo_fita_isolante_label: opt.tipo_fita_isolante_label,
    ativo: opt.ativo,
    resumo_curto: opt.resumo_curto,
    referencia: opt.referencia,
    forma: opt.forma,
    adesivado: opt.adesivado,
    medidas: opt.medidas,
    propriedades: opt.propriedades,
    familia_id: opt.familia_id,
    familia_nome: opt.familia_nome,
    aptidao_status: opt.aptidao_status,
    aptidao_motivo: opt.aptidao_motivo,
    aptidao_revisao_ficha: opt.aptidao_revisao_ficha,
  }))
}

interface EditarSecaoModalProps {
  editingSection: { tabId: string; section: ProntuarioSection } | null
  catalogoMateriais?: Record<string, FieldOption[]>
  modalValues: Record<string, string | boolean>
  setModalValues: Dispatch<SetStateAction<Record<string, string | boolean>>>
  modalBarrasIguais: boolean
  setModalBarrasIguais: Dispatch<SetStateAction<boolean>>
  modalCables: Record<CableGroupKey, PerifericoCable[]>
  setModalCables: Dispatch<SetStateAction<Record<CableGroupKey, PerifericoCable[]>>>
  modalShims: PerifericoShim[]
  setModalShims: Dispatch<SetStateAction<PerifericoShim[]>>
  modalFixacoes: FixacaoCura[]
  modalVariacoesBobina: BobinaVariacao[]
  setModalVariacoesBobina: Dispatch<SetStateAction<BobinaVariacao[]>>
  setModalFixacoes: Dispatch<SetStateAction<FixacaoCura[]>>
  modalErrors: Record<string, string[]>
  salvandoModal: boolean
  onFechar: () => void
  onSubmit: (e: React.FormEvent) => void
}

export function EditarSecaoModal({
  editingSection,
  catalogoMateriais,
  modalValues,
  setModalValues,
  modalBarrasIguais,
  setModalBarrasIguais,
  modalCables,
  setModalCables,
  modalShims,
  setModalShims,
  modalFixacoes,
  setModalFixacoes,
  modalVariacoesBobina,
  setModalVariacoesBobina,
  modalErrors,
  salvandoModal,
  onFechar,
  onSubmit,
}: EditarSecaoModalProps) {
  const [seletorMedidasCampo, setSeletorMedidasCampo] = useState<{
    fieldName: string
    contexto: string
    aplicacao?: string
    processo?: string
    apiUrl: string
    rotulo: string
    tipoFitaIsolante?: string
  } | null>(null)

  const [materiaisEscolhidos, setMateriaisEscolhidos] = useState<Record<string, OpcaoMaterialSelecao>>({})

  if (!editingSection) return null

  const secaoPassosCavalete = editingSection.section.id === "passos_cavalete"
  const selectorField = editingSection.section.image_selector_field
  const selectorValue = selectorField ? String(modalValues[selectorField] ?? '') : ''
  const dynamicLabels = selectorValue
    ? editingSection.section.field_labels_by_selector?.[selectorValue]
    : undefined
  const dynamicHiddenFields = new Set(
    selectorValue
      ? editingSection.section.hidden_fields_by_selector?.[selectorValue] || []
      : []
  )
  const usarVariacoesPassos = editingSection.tabId === "estator" && Boolean(modalValues.possui_varios_tamanhos_bobina) && (
    secaoPassosCavalete || (editingSection.section.id === "bobinado" &&
      modalValues.tipo_bobina === "multiespiras" && modalValues.tipo_bobinado !== "cavalete")
  )
  const usarVariacoesMedidas = editingSection.tabId === "construtivos" && editingSection.section.id === "croqui" && Boolean(editingSection.section.variacoes_bobina_ativas)

  function atualizarSelect(fieldName: string, value: string) {
    const config = Object.values(PROTECTION_MATERIAL_CONFIGS).find(
      (item) => item.typeField === fieldName
    )
    setModalValues((prev) => {
      const next = { ...prev, [fieldName]: value }
      if (config) {
        if (value === 'verniz') {
          next[config.tapeField] = ''
        } else if (value === 'fita') {
          next[config.varnishField] = ''
        } else {
          next[config.varnishField] = ''
          next[config.tapeField] = ''
        }
      }
      return next
    })
  }

  function atualizarCabo(tipo: CableGroupKey, index: number, values: Partial<PerifericoCable>) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: prev[tipo].map((cabo, i) => (i === index ? { ...cabo, ...values } : cabo)),
    }))
  }

  function adicionarCabo(tipo: CableGroupKey) {
    setModalCables((prev) => ({
      ...prev,
      [tipo]: [...prev[tipo], { numero: null, descricao: '', comprimento: '', quantidade: '' }],
    }))
  }

  function atualizarCalco(index: number, values: Partial<PerifericoShim>) {
    setModalShims((prev) => prev.map((item, i) => (i === index ? { ...item, ...values } : item)))
  }

  function adicionarCalco() {
    setModalShims((prev) => [
      ...prev,
      { posicao: "fundo", espessura_mm: "", quantidade: "1" },
    ])
  }

  function moverCalco(posicao: PerifericoShim["posicao"], index: number, direcao: -1 | 1) {
    setModalShims((prev) => {
      const indices = prev.map((item, i) => (item.posicao === posicao ? i : -1)).filter((i) => i >= 0)
      const atual = indices.indexOf(index)
      const destino = indices[atual + direcao]
      if (destino === undefined) return prev
      const proximo = [...prev]
      ;[proximo[index], proximo[destino]] = [proximo[destino], proximo[index]]
      return proximo
    })
  }

  function renderModalInput(field: ProntuarioField & { effectiveLabel: string }) {
    if (dynamicHiddenFields.has(field.name)) return null
    if (editingSection?.section.id === "bobinado" && modalValues.tipo_bobina === "multiespiras" &&
        modalValues.tipo_bobinado === "cavalete" && ["possui_varios_tamanhos_bobina", "passo", "numero_bobinas"].includes(field.name)) return null
    if (usarVariacoesPassos && field.name === "passo") return null
    if (usarVariacoesMedidas && ["croqui_j", "croqui_k", "croqui_l", "croqui_ponta"].includes(field.name)) return null
    if (editingSection?.section.id === 'supressao_corona') {
      const materialConfig = Object.values(PROTECTION_MATERIAL_CONFIGS).find(
        (item) => item.varnishField === field.name || item.tapeField === field.name
      )
      if (materialConfig) {
        const tipoSelecionado = String(modalValues[materialConfig.typeField] ?? '')
        if (
          (field.name === materialConfig.varnishField && tipoSelecionado !== 'verniz') ||
          (field.name === materialConfig.tapeField && tipoSelecionado !== 'fita')
        ) {
          return null
        }
      }
    }
    const formaCalco = String(modalValues.tipo_calco || "trapezoidal")
    if (editingSection?.section.id === "calco_geo" && formaCalco === "retangular" && field.name === "calco_c") {
      return null
    }
    const rotulosCalco: Record<string, Record<string, string>> = {
      trapezoidal: { calco_a: "Largura da base", calco_b: "Largura do topo", calco_c: "Altura" },
      hexagonal: { calco_a: "Largura máxima", calco_b: "Largura das faces planas", calco_c: "Altura" },
      retangular: { calco_a: "Largura", calco_b: "Altura" },
      oblongo: { calco_a: "Largura total", calco_b: "Altura", calco_c: "Raio dos extremos" },
    }
    const rotuloCalco = rotulosCalco[formaCalco]?.[field.name]
    const rotulo = editingSection?.section.id === "calco_geo" && field.name === "calco_d"
      ? "L (comprimento da cunha)"
      : rotuloCalco || dynamicLabels?.[field.name] || field.effectiveLabel
    const rawVal = modalValues[field.name]
    const strVal = typeof rawVal === 'boolean' ? (rawVal ? 'true' : '') : String(rawVal ?? '')
    const fieldErr = modalErrors[field.name]
    const formatGeometricDecimal =
      editingSection?.tabId === 'geometricos' && field.type === 'number'

    return (
      <div
        key={field.name}
        className={
          (field.type === 'select' && field.material_selecao) ||
          (field.type === 'textarea' && !field.name.startsWith('obs_calco_')) ? 'sm:col-span-2' : ''
        }
      >
        <label className="mb-1 block text-xs font-semibold text-slate-700">
          {rotulo}
          {field.required ? ' *' : ''}
        </label>

        {field.type === 'select' && field.material_selecao ? (
          <>
            <SeletorMaterial
              exibirSelecaoCompleta
              valorAtualExtra={materiaisEscolhidos[field.name]}
              valor={strVal}
              valorVazio=""
              aplicacaoLabel={rotulo}
              ladoLabel={editingSection?.section.title}
              opcoes={mapearOpcoesModal(resolverOpcoesCampo(field, catalogoMateriais))}
              contexto={field.material_selecao.contexto}
              aplicacao={field.material_selecao.aplicacao}
              processo={field.material_selecao.processo}
              apiSelecaoUrl={field.material_selecao.api_url}
              suportaBuscaMedidas={field.material_selecao.suporta_busca_medidas}
              onChange={(novoValor) => atualizarSelect(field.name, novoValor)}
              onAbrirBuscaMedidas={() =>
                field.material_selecao &&
                setSeletorMedidasCampo({
                  fieldName: field.name,
                  contexto: field.material_selecao.contexto,
                  aplicacao: field.material_selecao.aplicacao,
                  processo: field.material_selecao.processo,
                  apiUrl: field.material_selecao.api_url,
                  rotulo,
                })
              }
            />
            {field.selecao_legada && strVal === field.selecao_legada.value && (
              <p className="mt-1 text-xs font-medium text-amber-700">
                {field.selecao_legada.mensagem}
              </p>
            )}
          </>
        ) : field.type === 'select' ? (() => {
          const isLegacyValue = Boolean(
            field.selecao_legada && strVal === field.selecao_legada.value
          )
          const fieldOptions = resolverOpcoesCampo(field, catalogoMateriais)
          const hasMatchingOption =
            !strVal || Boolean(fieldOptions.some((opt) => opt.value === strVal))
          return (
            <>
              <select
                value={strVal}
                required={field.required}
                onChange={(e) => atualizarSelect(field.name, e.target.value)}
                className={PRONTUARIO_INPUT_BASE}
              >
                <option value="">
                  {field.required ? '— Selecione —' : '— Nenhum (não preencher) —'}
                </option>
                {isLegacyValue && field.selecao_legada && (
                  <option value={field.selecao_legada.value}>
                    [Seleção legada incompatível] {field.selecao_legada.label}
                  </option>
                )}
                {!hasMatchingOption && !isLegacyValue && strVal && (
                  <option value={strVal}>{field.display || strVal}</option>
                )}
                {fieldOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
              {isLegacyValue && field.selecao_legada && (
                <p className="mt-1 text-xs font-medium text-amber-700">
                  {field.selecao_legada.mensagem} Selecione um material compatível ou escolha
                  &ldquo;Nenhum (não preencher)&rdquo;.
                </p>
              )}
            </>
          )
        })() : field.type === 'textarea' ? (
          <textarea
            rows={field.name.startsWith('obs_calco_') ? 2 : 3}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            className={PRONTUARIO_INPUT_BASE}
          />
        ) : field.type === 'checkbox' ? (
          <input
            type="checkbox"
            checked={Boolean(rawVal)}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.checked }))
            }
            className="h-4 w-4 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
          />
        ) : (
          <input
            type={
              field.type === 'number' && !formatGeometricDecimal
                ? 'number'
                : field.type === 'date'
                ? 'date'
                : 'text'
            }
            inputMode={formatGeometricDecimal || field.name === 'potencia_valor' || field.name === 'fator_potencia' ? 'decimal' : undefined}
            placeholder={field.name === 'numero_elementos' ? 'Ex.: 4, 5' : undefined}
            maxLength={field.name === 'numero_elementos' ? 120 : undefined}
            step={formatGeometricDecimal ? undefined : field.step || undefined}
            value={strVal}
            required={field.required}
            onChange={(e) =>
              setModalValues((prev) => ({ ...prev, [field.name]: e.target.value }))
            }
            onBlur={
              formatGeometricDecimal
                ? (e) =>
                    setModalValues((prev) => ({
                      ...prev,
                      [field.name]: formatDecimalPlaces(e.target.value),
                    }))
                : undefined
            }
            className={PRONTUARIO_INPUT_BASE}
          />
        )}

        {field.name === 'numero_elementos' && (
          <p className="mt-1 text-xs text-slate-500">Separe os valores por vírgula.</p>
        )}
        {field.name === 'fator_potencia' && modalValues.potencia_unidade === 'kW' && (
          <p className="mt-1 text-xs text-slate-500">Informe o fator para calcular o equivalente em kVA.</p>
        )}
        {fieldErr && <p className="mt-1 text-xs text-rose-600">{fieldErr.join(' ')}</p>}
      </div>
    )
  }

  const sec = editingSection.section
  const temSeletoresMaterial = sec.fields.some((field) => field.material_selecao)
  let modalImgUrl = sec.image_url
  if (sec.image_selector_field && sec.image_map) {
    const selVal = String(modalValues[sec.image_selector_field] ?? '')
    if (selVal && sec.image_map[selVal]) {
      modalImgUrl = sec.image_map[selVal]
    }
  }

  const modalTipoBobina =
    sec.id === 'bobinado' ? String(modalValues['tipo_bobina'] ?? '') : undefined
  const split = splitSectionFields(
    sec,
    sec.barras_toggle ? modalBarrasIguais : undefined,
    modalTipoBobina
  )
  const mostrarToggle =
    Boolean(sec.barras_toggle) &&
    !sec.barras_toggle?.readonly_toggle &&
    !isMultiespirasBobinado(sec, modalTipoBobina)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-[1px]"
    >
      <div
        className={`flex max-h-[90vh] w-full flex-col overflow-hidden rounded-2xl bg-white shadow-2xl ${
          seletorMedidasCampo ? 'max-w-4xl' : temSeletoresMaterial ? 'max-w-3xl' : 'max-w-2xl'
        }`}
      >
        {seletorMedidasCampo ? (
          <SelecionarMaterialModal
            aberto
            embutido
            apiUrl={seletorMedidasCampo.apiUrl}
            contexto={seletorMedidasCampo.contexto}
            aplicacao={seletorMedidasCampo.aplicacao}
            processo={seletorMedidasCampo.processo}
            aplicacaoLabel={seletorMedidasCampo.rotulo}
            ladoLabel={sec.title}
            atualId={String(modalValues[seletorMedidasCampo.fieldName] ?? '') || null}
            tipoFitaIsolante={seletorMedidasCampo.tipoFitaIsolante}
            onConfirmar={(op) => {
              const campo = seletorMedidasCampo.fieldName
              setMateriaisEscolhidos((anteriores) => ({ ...anteriores, [campo]: op }))
              atualizarSelect(campo, String(op.id))
              setSeletorMedidasCampo(null)
            }}
            onFechar={() => setSeletorMedidasCampo(null)}
          />
        ) : (
        <>
        <div className="flex items-center justify-between bg-emerald-700 px-5 py-3.5 text-white">
          <div>
            <span className="block text-[11px] font-semibold uppercase tracking-wider text-emerald-200">
              Editar Seção
            </span>
            <h3 className="text-base font-bold">{sec.title}</h3>
          </div>
          <button
            type="button"
            disabled={salvandoModal}
            aria-label="Fechar edição"
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={onSubmit} className="space-y-4 overflow-y-auto p-5">
          {modalImgUrl && (
            <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <img
                src={modalImgUrl}
                alt={sec.image_alt || sec.title}
                className="max-h-52 w-auto rounded-lg object-contain"
              />
            </div>
          )}

          {mostrarToggle && (
            <label className="flex cursor-pointer items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs font-semibold text-emerald-900">
              <span>Barras de fundo e topo iguais</span>
              <input
                type="checkbox"
                checked={modalBarrasIguais}
                onChange={(e) => setModalBarrasIguais(e.target.checked)}
                className="h-4 w-4 rounded border-emerald-300 text-emerald-600 focus:ring-emerald-500"
              />
            </label>
          )}

          {sec.id === 'isolacao_barras' && sec.impregnacao_info ? (() => {
            const campoIso = sec.fields.find((f) => f.name === 'isolacao_principal')
            const campoRef = campoIso || sec.campo_iso_principal_ref || null
            const opcoesIso = mapearOpcoesModal(resolverOpcoesCampo(campoRef, catalogoMateriais))
            const campoCabeceiras = sec.fields.find((f) => f.name === 'isolacao_principal_cabeceira')
            const campoResina = sec.fields.find((f) => f.name === 'resina_impregnacao')
            const mostrarResina = mostrarCampoResinaImpregnacao(sec, String(modalValues.processo_impregnacao ?? ''))
            return (
              <>
                <ProcessoImpregnacaoSecao
                  info={sec.impregnacao_info}
                  posicaoAtual={sec.posicao}
                  campoIsoPrincipal={campoIso}
                  campoIsoPrincipalRef={sec.campo_iso_principal_ref}
                  opcoesIsoPrincipal={opcoesIso}
                  materiaisEscolhidos={materiaisEscolhidos}
                  modalValues={modalValues}
                  modalErrors={modalErrors}
                  onAtualizarValor={(fname, val) => atualizarSelect(fname, val)}
                  onAbrirBuscaMedidas={(fname, rot, tipoFita) => {
                    const matSel = campoRef?.material_selecao
                    if (!matSel) return
                    setSeletorMedidasCampo({
                      fieldName: fname,
                      contexto: matSel.contexto,
                      apiUrl: matSel.api_url,
                      rotulo: rot,
                      tipoFitaIsolante: tipoFita || undefined,
                    })
                  }}
                />
                {campoCabeceiras?.material_selecao && (
                  <div>
                    <SeletorMaterial
                      exibirSelecaoCompleta
                      valorAtualExtra={materiaisEscolhidos[campoCabeceiras.name]}
                      label={campoCabeceiras.label}
                      aplicacaoLabel={campoCabeceiras.label}
                      valor={String(modalValues[campoCabeceiras.name] ?? '')}
                      placeholder="Mesma fita da parte reta"
                      opcoes={mapearOpcoesModal(resolverOpcoesCampo(campoCabeceiras, catalogoMateriais))}
                      contexto={campoCabeceiras.material_selecao.contexto}
                      apiSelecaoUrl={campoCabeceiras.material_selecao.api_url}
                      suportaBuscaMedidas={campoCabeceiras.material_selecao.suporta_busca_medidas}
                      onChange={(value) => atualizarSelect(campoCabeceiras.name, value)}
                      onAbrirBuscaMedidas={() => {
                        const selecao = campoCabeceiras.material_selecao
                        if (!selecao) return
                        setSeletorMedidasCampo({
                          fieldName: campoCabeceiras.name,
                          contexto: selecao.contexto,
                          apiUrl: selecao.api_url,
                          rotulo: campoCabeceiras.label,
                        })
                      }}
                    />
                    <p className="mt-1 text-[11px] text-slate-500">
                      Deixe vazio para usar a fita da parte reta. A fita de cabeceira usa 65% de compactação para Prepreg e cálculo nominal para mica seca.
                    </p>
                    {modalErrors[campoCabeceiras.name] && (
                      <p className="mt-1 text-xs font-medium text-rose-600">
                        {modalErrors[campoCabeceiras.name].join(' ')}
                      </p>
                    )}
                  </div>
                )}
                {campoResina && mostrarResina && renderModalInput({ ...campoResina, effectiveLabel: campoResina.label })}
              </>
            )
          })() : split.beforeBarFields.length > 0 && (
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {split.beforeBarFields.map(renderModalInput)}
            </div>
          )}

          {split.hasDualBarGroup && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4">
              {(split.beforeBarFields.length > 0 || split.afterBarFields.length > 0) && (
                <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-600">
                  {split.groupTitle}
                </h4>
              )}

              {split.barrasIguais ? (
                <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
                  {split.singleBarFields.map(renderModalInput)}
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div className="space-y-3 rounded-xl border border-emerald-200/80 bg-white p-3.5">
                    <div className="border-b border-emerald-100 pb-1.5 text-xs font-bold text-emerald-800">
                      Barra de Topo
                    </div>
                    {split.topoFields.map(renderModalInput)}
                  </div>

                  <div className="space-y-3 rounded-xl border border-sky-200/80 bg-white p-3.5">
                    <div className="border-b border-sky-100 pb-1.5 text-xs font-bold text-sky-800">
                      Barra de Fundo
                    </div>
                    {split.fundoFields.map(renderModalInput)}
                  </div>
                </div>
              )}
            </div>
          )}

          {usarVariacoesPassos && (
            <VariacoesBobinaEditor
              value={modalVariacoesBobina}
              onChange={setModalVariacoesBobina}
              modo="passos"
              totalBobinas={String(modalValues.numero_bobinas ?? "")}
              tipoBobinado={editingSection.section.tipo_bobinado || String(modalValues.tipo_bobinado ?? "")}
              erros={modalErrors}
            />
          )}
          {usarVariacoesMedidas && (
            <VariacoesBobinaEditor
              value={modalVariacoesBobina}
              onChange={setModalVariacoesBobina}
              modo="medidas"
              totalBobinas={editingSection.section.total_bobinas || ""}
              tipoBobinado={editingSection.section.tipo_bobinado || ""}
              erros={modalErrors}
            />
          )}

          {split.afterBarFields.length > 0 && (
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {split.afterBarFields.map(renderModalInput)}
            </div>
          )}

          {editingSection.tabId === 'perifericos' && sec.id === 'inferior' && (
            <div className="space-y-4">
              {(
                [
                  ['barra_terminal', 'Barra à terminal'],
                  ['fora_carcaca', 'Cabo fora da carcaça'],
                ] as const
              ).map(([tipo, titulo]) => {
                const current = modalCables[tipo]
                const nextNumber = Math.max(0, ...current.map((c) => c.numero || 0))
                return (
                  <section key={tipo} className="rounded-xl border border-slate-200 p-4">
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <h4 className="text-xs font-bold text-slate-800">{titulo}</h4>
                      <button
                        type="button"
                        onClick={() => adicionarCabo(tipo)}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Adicionar cabo
                      </button>
                    </div>
                    {current.length === 0 && (
                      <p className="text-xs text-slate-400">Nenhum cabo cadastrado.</p>
                    )}
                    <div className="space-y-3">
                      {current.map((cabo, index) => (
                        <div
                          key={tipo + '-' + index}
                          className="grid grid-cols-1 gap-3 rounded-lg bg-slate-50 p-3 sm:grid-cols-12 sm:items-end"
                        >
                          <div className="sm:col-span-1">
                            <span className="block text-[10px] font-semibold text-slate-500">
                              Nº
                            </span>
                            <strong className="text-sm">
                              {cabo.numero ??
                                nextNumber +
                                  current.slice(0, index).filter((item) => item.numero === null)
                                    .length}
                            </strong>
                          </div>
                          <label className="sm:col-span-5">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Descrição
                            </span>
                            <input
                              value={cabo.descricao}
                              maxLength={150}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { descricao: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <label className="sm:col-span-3">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Comprimento (m)
                            </span>
                            <input
                              type="number"
                              min="0"
                              step="0.01"
                              value={cabo.comprimento}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { comprimento: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <label className="sm:col-span-2">
                            <span className="mb-1 block text-[10px] font-semibold text-slate-600">
                              Quantidade
                            </span>
                            <input
                              type="number"
                              min="1"
                              step="1"
                              value={cabo.quantidade}
                              onChange={(e) =>
                                atualizarCabo(tipo, index, { quantidade: e.target.value })
                              }
                              className={PRONTUARIO_INPUT_BASE}
                            />
                          </label>
                          <button
                            type="button"
                            onClick={() =>
                              setModalCables((prev) => ({
                                ...prev,
                                [tipo]: prev[tipo].filter((_, i) => i !== index),
                              }))
                            }
                            className="rounded-lg p-2 text-rose-600 hover:bg-rose-50 sm:col-span-1"
                            aria-label={'Remover registro ' + (cabo.numero ?? index + 1)}
                          >
                            <X className="h-4 w-4" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </section>
                )
              })}
            </div>
          )}

          {editingSection.tabId === 'fabricacao' && sec.id === 'fixacoes_cura_isolacao' && (
            <div>
              <FixacaoCuraEditor value={modalFixacoes} onChange={setModalFixacoes} />
              {Object.entries(modalErrors).filter(([key]) => key.startsWith('fixacoes_cura_isolacao'))
                .flatMap(([, messages]) => messages).map((message, index) => (
                  <p key={index} className="mt-2 text-xs text-rose-700" role="alert">{message}</p>
                ))}
            </div>
          )}

          {editingSection.tabId === "perifericos" && sec.id === "calcos_ranhura" && (
            <section className="space-y-4 rounded-xl border border-slate-200 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h4 className="text-xs font-bold text-slate-800">Calços da ranhura</h4>
                  <p className="mt-1 text-[11px] text-slate-500">A quantidade empilha calços da mesma espessura.</p>
                </div>
                <button
                  type="button"
                  onClick={adicionarCalco}
                  className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                >
                  Adicionar calço
                </button>
              </div>
              {Object.entries(modalErrors)
                .filter(([key]) => key.startsWith("calcos_ranhura"))
                .flatMap(([, mensagens]) => mensagens)
                .map((mensagem, index) => (
                  <p key={index} className="text-xs text-rose-700" role="alert">{mensagem}</p>
                ))}
              {([
                ["fundo", "Fundo"],
                ["meio", "Meio"],
                ["topo", "Topo"],
              ] as const).map(([posicao, titulo]) => {
                const indices = modalShims.map((item, index) => item.posicao === posicao ? index : -1).filter((index) => index >= 0)
                return (
                  <div key={posicao} className="rounded-lg border border-slate-200 bg-slate-50/60 p-3">
                    <h5 className="mb-2 text-[11px] font-bold uppercase tracking-wide text-slate-600">{titulo}</h5>
                    {indices.length === 0 ? (
                      <p className="text-xs text-slate-400">Nenhum calço nesta posição.</p>
                    ) : (
                      <div className="space-y-2">
                        {indices.map((index, posicaoGrupo) => {
                          const item = modalShims[index]
                          return (
                            <div key={item.id ?? posicao + "-" + index} className="grid grid-cols-1 gap-2 rounded-lg bg-white p-3 sm:grid-cols-12 sm:items-end">
                              <div className="sm:col-span-1">
                                <span className="block text-[10px] font-semibold text-slate-500">Ordem</span>
                                <strong className="text-sm">{posicaoGrupo + 1}</strong>
                              </div>
                              <label className="sm:col-span-3">
                                <span className="mb-1 block text-[10px] font-semibold text-slate-600">Posição</span>
                                <select
                                  value={item.posicao}
                                  onChange={(e) => atualizarCalco(index, { posicao: e.target.value as PerifericoShim["posicao"] })}
                                  className={PRONTUARIO_INPUT_BASE}
                                >
                                  <option value="fundo">Fundo</option>
                                  <option value="meio">Meio</option>
                                  <option value="topo">Topo</option>
                                </select>
                              </label>
                              <label className="sm:col-span-3">
                                <span className="mb-1 block text-[10px] font-semibold text-slate-600">Espessura (mm)</span>
                                <input
                                  type="number"
                                  min="0.001"
                                  step="0.001"
                                  value={item.espessura_mm}
                                  onChange={(e) => atualizarCalco(index, { espessura_mm: e.target.value })}
                                  className={PRONTUARIO_INPUT_BASE}
                                />
                              </label>
                              <label className="sm:col-span-3">
                                <span className="mb-1 block text-[10px] font-semibold text-slate-600">Quantidade</span>
                                <input
                                  type="number"
                                  min="1"
                                  step="1"
                                  value={item.quantidade}
                                  onChange={(e) => atualizarCalco(index, { quantidade: e.target.value })}
                                  className={PRONTUARIO_INPUT_BASE}
                                />
                              </label>
                              <div className="flex gap-1 sm:col-span-2">
                                <button type="button" disabled={posicaoGrupo === 0} onClick={() => moverCalco(posicao, index, -1)} className="rounded-lg border border-slate-200 px-2 py-1 text-xs disabled:opacity-40" aria-label="Mover calço para cima">↑</button>
                                <button type="button" disabled={posicaoGrupo === indices.length - 1} onClick={() => moverCalco(posicao, index, 1)} className="rounded-lg border border-slate-200 px-2 py-1 text-xs disabled:opacity-40" aria-label="Mover calço para baixo">↓</button>
                                <button type="button" onClick={() => setModalShims((prev) => prev.filter((_, i) => i !== index))} className="rounded-lg px-2 py-1 text-xs text-rose-600 hover:bg-rose-50">Remover</button>
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </div>
                )
              })}
            </section>
          )}

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
            <button
              type="button"
              disabled={salvandoModal}
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvandoModal}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-60"
            >
              {salvandoModal ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
              Salvar Alterações
            </button>
          </div>
        </form>
        </>
        )}
      </div>
    </div>
  )
}
