import { ChevronDown, Loader2, Plus, Save, X } from 'lucide-react'
import { CadastroRapidoMaterialModal } from './CadastroRapidoMaterialModal'
import { LmAutocompletePopover } from './lista_material/LmAutocompletePopover'
import { LmExtracaoMetaBar } from './lista_material/LmExtracaoMetaBar'
import { LmTabelaCategoria } from './lista_material/LmTabelaCategoria'
import { useListaMaterialModal } from './lista_material/useListaMaterialModal'
import { CATEGORIAS_LM_CONFIG, type ItemLm, type SelectOption } from './types'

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
  const vm = useListaMaterialModal({
    aberto,
    executarAoAbrir,
    lmSalva,
    urls,
    csrfToken,
    onToast,
    onFechar,
    onSalvo,
  })

  if (!aberto) return null

  return (
    <>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-5"
        onClick={() => {
          vm.fecharAutocomplete()
          if (!vm.salvando) onFechar()
        }}
      >
        <div
          className="flex max-h-[92vh] w-full max-w-7xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
          onClick={(e) => {
            e.stopPropagation()
            vm.setDropdownAddAberto(false)
          }}
        >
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

          <div className="flex-1 overflow-y-auto p-5" onScroll={() => vm.fecharAutocomplete()}>
            {vm.erro && (
              <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                {vm.erro}
              </div>
            )}

            {vm.carregando ? (
              <div className="flex flex-col items-center justify-center py-16 text-center">
                <Loader2 className="h-9 w-9 animate-spin text-indigo-600" />
                <p className="mt-3 text-sm font-bold text-slate-800">Analisando desenho técnico...</p>
                <p className="mt-1 text-xs text-slate-500">
                  Detectando formato (A3/A4), recortando a tabela acima da legenda e lendo com IA.
                </p>
              </div>
            ) : (
              <>
                <LmExtracaoMetaBar
                  formato={vm.formato}
                  setFormato={vm.setFormato}
                  tipoDesenho={vm.tipoDesenho}
                  setTipoDesenho={vm.setTipoDesenho}
                  modeloIa={vm.modeloIa}
                  setModeloIa={vm.setModeloIa}
                  pagina={vm.pagina}
                  setPagina={vm.setPagina}
                  totalPaginas={vm.totalPaginas}
                  metaStats={vm.metaStats}
                  execucaoIa={vm.execucaoIa}
                  mostrarDetalhesFallback={vm.mostrarDetalhesFallback}
                  setMostrarDetalhesFallback={vm.setMostrarDetalhesFallback}
                  previewUrl={vm.previewUrl}
                  mostrarPreview={vm.mostrarPreview}
                  setMostrarPreview={vm.setMostrarPreview}
                  observacao={vm.observacao}
                  onReanalisar={() => vm.executarExtracao(true)}
                />

                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    Itens Separados por Tipo — Digite 3+ letras na Descrição para buscar no catálogo
                  </span>
                  <div className="relative" onClick={(e) => e.stopPropagation()}>
                    <button
                      type="button"
                      onClick={() => vm.setDropdownAddAberto((v) => !v)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs hover:bg-indigo-700"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Adicionar Linha
                      <ChevronDown className="h-3.5 w-3.5" />
                    </button>
                    {vm.dropdownAddAberto && (
                      <div className="absolute right-0 z-20 mt-1.5 w-64 overflow-hidden rounded-xl border border-slate-200 bg-white py-1 shadow-lg">
                        {CATEGORIAS_LM_CONFIG.map((cfg) => (
                          <button
                            key={cfg.codigo}
                            type="button"
                            onClick={() => vm.adicionarLinha(cfg.codigo)}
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

                <LmTabelaCategoria
                  itens={vm.itens}
                  atualizarCampo={vm.atualizarCampo}
                  removerLinha={vm.removerLinha}
                  acionarAutocomplete={vm.acionarAutocomplete}
                  handleAutocompleteKeyDown={vm.handleAutocompleteKeyDown}
                  onAbrirCadastroRapido={(it) => vm.setItemAlvoCadRapido(it)}
                />
              </>
            )}
          </div>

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
                disabled={vm.carregando || vm.salvando}
                onClick={vm.salvarLm}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-50"
              >
                {vm.salvando ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Save className="h-3.5 w-3.5" />
                )}
                {vm.salvando ? 'Salvando...' : 'Salvar Lista de Materiais'}
              </button>
            </div>
          </div>
        </div>
      </div>

      <LmAutocompletePopover
        acUid={vm.acUid}
        acRect={vm.acRect}
        acItens={vm.acItens}
        acIdx={vm.acIdx}
        onSelecionar={vm.aplicarSugestao}
      />

      <CadastroRapidoMaterialModal
        aberto={Boolean(vm.itemAlvoCadRapido)}
        itemAlvo={vm.itemAlvoCadRapido}
        ligasChoices={ligasChoices}
        tiposFixadorChoices={tiposFixadorChoices}
        subtiposTransmissaoChoices={subtiposTransmissaoChoices}
        urlCriarMaterialRapido={urls.criar_material_rapido}
        csrfToken={csrfToken}
        onCriado={vm.handleMaterialRapidoCriado}
        onFechar={() => vm.setItemAlvoCadRapido(null)}
      />
    </>
  )
}
