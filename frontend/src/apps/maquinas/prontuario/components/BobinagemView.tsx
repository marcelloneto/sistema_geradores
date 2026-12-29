import { PRONTUARIO_INPUT_BASE, PROTECTION_MATERIAL_CONFIGS, resolverOpcoesCampo } from '../helpers'
import type { BobinagemCalculos, BobinagemPositionData, FieldOption, ProntuarioTab } from '../types'
import { BobinagemSecaoSvg } from '../../../../components/BobinagemSecaoSvg'
import { SeletorMaterial } from '../../../../components/selecionarMaterial/SeletorMaterial'
import type { OpcaoMaterialSelecao } from '../../../../components/selecionarMaterial/types'

function mapearOpcoesProntuario(options: FieldOption[] | null): OpcaoMaterialSelecao[] {
  return (options || []).map((opt) => ({
    id: opt.id ?? Number(opt.value),
    codigo: opt.codigo || '',
    nome: opt.nome || opt.label,
    label: opt.label,
    tipo_material: opt.tipo_material,
    tipo_display: opt.tipo_display,
    categoria_codigo: opt.categoria_codigo,
    categoria_label: opt.categoria_label,
    ativo: opt.ativo,
    resumo_curto: opt.resumo_curto,
    referencia: opt.referencia,
    forma: opt.forma,
    adesivado: opt.adesivado,
    medidas: opt.medidas,
    propriedades: opt.propriedades,
    familia_id: opt.familia_id,
    familia_nome: opt.familia_nome,
  }))
}

type BobPosicao = 'unica' | 'topo' | 'fundo' | 'compartilhada'

interface BobinagemViewProps {
  activeTab: ProntuarioTab
  activeBobPosition: BobinagemPositionData
  bobPosAtiva: BobPosicao
  bobinagemByPos: Record<string, Record<string, string>>
  copiarTopoMap: Record<string, boolean>
  bobinagemCalculos: BobinagemCalculos
  catalogoMateriais?: Record<string, FieldOption[]>
  onSelecionarPosicao: (posicao: BobPosicao) => void
  onCampoChange: (posicao: BobPosicao, fieldName: string, newValue: string) => void
  onToggleCopiarTopo: (fieldName: string, checked: boolean) => void
}

export function BobinagemView({
  activeTab,
  activeBobPosition,
  bobPosAtiva,
  bobinagemByPos,
  copiarTopoMap,
  bobinagemCalculos,
  catalogoMateriais,
  onSelecionarPosicao,
  onCampoChange,
  onToggleCopiarTopo,
}: BobinagemViewProps) {
  return (
    <>
      {activeTab.bobinagem_mode === 'separadas' && activeTab.bobinagem_positions && (
        <div className="mb-5 flex items-center gap-2 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-xs">
          {activeTab.bobinagem_positions.map((pos) => {
            const selecionada = pos.posicao === bobPosAtiva
            return (
              <button
                key={pos.posicao}
                type="button"
                onClick={() => onSelecionarPosicao(pos.posicao)}
                className={`flex-1 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  selecionada
                    ? 'bg-emerald-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                {pos.title}
              </button>
            )
          })}
        </div>
      )}

      <div className="space-y-5">
        {activeBobPosition.sections.map((section) => {
          const ehFundoSeparado =
            activeTab.bobinagem_mode === 'separadas' && activeBobPosition.posicao === 'fundo'
          const posVals = bobinagemByPos[activeBobPosition.posicao] || {}
          const topoVals = bobinagemByPos['topo'] || {}
          const protectionConfig = PROTECTION_MATERIAL_CONFIGS[section.id]
          const selectedProtectionType = protectionConfig
            ? ehFundoSeparado && copiarTopoMap[protectionConfig.typeField]
              ? topoVals[protectionConfig.typeField] ?? ''
              : posVals[protectionConfig.typeField] ?? ''
            : ''
          const fieldsToRender = section.fields.filter((field) => {
            if (!protectionConfig) return true
            if (field.name === protectionConfig.varnishField) {
              return selectedProtectionType === 'verniz'
            }
            if (field.name === protectionConfig.tapeField) {
              return selectedProtectionType === 'fita'
            }
            return true
          })

          return (
            <section
              key={`${activeBobPosition.posicao}-${section.id}`}
              className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs"
            >
              <div className="border-b border-slate-100 bg-slate-50/80 px-5 py-3.5">
                <h3 className="text-sm font-bold text-slate-900">{section.title}</h3>
                {section.subtitle && (
                  <p className="mt-0.5 text-xs text-slate-500">{section.subtitle}</p>
                )}
              </div>

              <div className="divide-y divide-slate-100">
                {fieldsToRender.map((field) => {
                  const copiarDoTopo = ehFundoSeparado && Boolean(copiarTopoMap[field.name])
                  const val = copiarDoTopo
                    ? topoVals[field.name] ?? ''
                    : posVals[field.name] ?? ''
                  const calcInfo = bobinagemCalculos.campos?.[field.name]

                  return (
                    <div
                      key={field.name}
                      className="grid grid-cols-1 gap-3 px-5 py-3.5 md:grid-cols-12 md:items-center"
                    >
                      {ehFundoSeparado && (
                        <div className="md:col-span-3">
                          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-600">
                            <input
                              type="checkbox"
                              checked={copiarDoTopo}
                              onChange={(e) => onToggleCopiarTopo(field.name, e.target.checked)}
                              className="h-3.5 w-3.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                            />
                            <span>Copiar barra de topo</span>
                          </label>
                        </div>
                      )}

                      <div className={ehFundoSeparado ? 'md:col-span-2' : 'md:col-span-3'}>
                        <label className="block text-xs font-semibold text-slate-700">
                          {field.label}
                        </label>
                      </div>

                      <div className={ehFundoSeparado ? 'md:col-span-4' : 'md:col-span-5'}>
                        {field.type === 'select' && field.material_selecao ? (
                          <SeletorMaterial
                            valor={val}
                            valorVazio=""
                            aplicacaoLabel={field.label}
                            ladoLabel={activeBobPosition.title}
                            placeholder={
                              field.divergente && !val
                                ? 'Valores divergentes — busque o valor comum...'
                                : 'Buscar por nome, código ou medidas...'
                            }
                            opcoes={mapearOpcoesProntuario(resolverOpcoesCampo(field, catalogoMateriais))}
                            contexto={field.material_selecao.contexto}
                            apiSelecaoUrl={field.material_selecao.api_url}
                            suportaBuscaMedidas={field.material_selecao.suporta_busca_medidas}
                            disabled={copiarDoTopo}
                            onChange={(novoValor) =>
                              onCampoChange(activeBobPosition.posicao, field.name, novoValor)
                            }
                          />
                        ) : field.type === 'select' ? (
                          <select
                            value={val}
                            disabled={copiarDoTopo}
                            onChange={(e) =>
                              onCampoChange(activeBobPosition.posicao, field.name, e.target.value)
                            }
                            className={PRONTUARIO_INPUT_BASE}
                          >
                            <option value="">
                              {field.divergente && !val
                                ? '— Valores divergentes (selecione o valor comum) —'
                                : '— Nenhum (não preencher) —'}
                            </option>
                            {field.selecao_legada && val === field.selecao_legada.value && (
                              <option value={field.selecao_legada.value}>
                                [Seleção legada incompatível] {field.selecao_legada.label}
                              </option>
                            )}
                            {resolverOpcoesCampo(field, catalogoMateriais).map((opt) => (
                              <option key={opt.value} value={opt.value}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input
                            type={field.type === 'number' ? 'number' : 'text'}
                            step={field.step || 'any'}
                            min={field.name.startsWith('sobressalente_barras') ? 0 : undefined}
                            value={val}
                            disabled={copiarDoTopo}
                            onChange={(e) =>
                              onCampoChange(activeBobPosition.posicao, field.name, e.target.value)
                            }
                            placeholder={
                              field.divergente && !val
                                ? 'Valores divergentes — informe valor comum'
                                : undefined
                            }
                            className={PRONTUARIO_INPUT_BASE}
                          />
                        )}
                        {field.selecao_legada && val === field.selecao_legada.value && (
                          <p className="mt-1 text-[11px] font-medium text-amber-700">
                            {field.selecao_legada.mensagem}
                          </p>
                        )}
                        {field.divergente && !val && field.divergencia_msg && (
                          <p className="mt-1 text-[11px] font-medium text-amber-700">
                            {field.divergencia_msg}
                          </p>
                        )}
                      </div>

                      <div className={ehFundoSeparado ? 'md:col-span-3' : 'md:col-span-4'}>
                        {calcInfo && calcInfo.calculavel && calcInfo.metricas.length > 0 ? (
                          <div className="flex flex-wrap items-center gap-1.5">
                            {calcInfo.metricas.map((m, idx) => (
                              <span
                                key={idx}
                                className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 ring-1 ring-emerald-200/80"
                              >
                                <span className="text-emerald-600">{m.label}:</span>
                                <strong className="font-mono">{m.valor}</strong>
                              </span>
                            ))}
                          </div>
                        ) : calcInfo?.aviso ? (
                          <span className="inline-flex items-center gap-1 rounded-lg bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-800 ring-1 ring-amber-200/80">
                            {calcInfo.aviso}
                          </span>
                        ) : field.type === 'select' && val ? (
                          <span className="text-[11px] text-slate-400">Material selecionado</span>
                        ) : null}
                      </div>
                    </div>
                  )
                })}
              </div>
            </section>
          )
        })}
      </div>

      <BobinagemSecaoSvg visualizacao={bobinagemCalculos.visualizacao} />
    </>
  )
}
