import React from 'react'
import { AlertTriangle, ChevronDown, ChevronRight, ExternalLink } from 'lucide-react'
import { CATEGORIAS_LM_CONFIG, type ItemLmConsolidado } from '../../gerenciar/types'

interface Props {
  itensConsolidados: ItemLmConsolidado[]
  pendentesSub: number
  chavesVisiveis: string[]
  catsRecolhidas: Record<string, boolean>
  todosRecolhidos: boolean
  toggleCardCat: (chave: string) => void
  toggleTodosCards: () => void
  onVerSubmontagens: () => void
  onNavegarDocumento?: (novaUrl: string) => void
  abrirDocumentoReferenciado: (novaUrl: string) => void
}

export const LmVisaoConsolidada: React.FC<Props> = ({
  itensConsolidados,
  pendentesSub,
  chavesVisiveis,
  catsRecolhidas,
  todosRecolhidos,
  toggleCardCat,
  toggleTodosCards,
  onVerSubmontagens,
  onNavegarDocumento,
  abrirDocumentoReferenciado,
}) => {
  return (
    <div className="space-y-3">
      {chavesVisiveis.length > 1 && (
        <div className="flex justify-end">
          <button
            type="button"
            onClick={toggleTodosCards}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
          >
            {todosRecolhidos ? (
              <>
                <ChevronDown className="h-3.5 w-3.5" /> Expandir todos
              </>
            ) : (
              <>
                <ChevronRight className="h-3.5 w-3.5" /> Recolher todos
              </>
            )}
          </button>
        </div>
      )}

      {pendentesSub > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
            <span>
              <strong>{pendentesSub}</strong> submontagem(ns) vinculada(s) ainda não possui(em) Lista de Materiais salva.
            </span>
          </div>
          <button
            type="button"
            onClick={onVerSubmontagens}
            className="rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-[11px] font-bold text-amber-800 hover:bg-amber-100"
          >
            Ver pendentes
          </button>
        </div>
      )}

      {itensConsolidados.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-8 text-center text-xs text-slate-500">
          Nenhum material consolidado encontrado (cadastre a LM das submontagens pendentes).
        </div>
      ) : (
        CATEGORIAS_LM_CONFIG.map((cat) => {
          const itensCat = itensConsolidados.filter((it) => it.categoria_item === cat.codigo)
          if (itensCat.length === 0) return null
          const cardKey = `consolidado:${cat.codigo}`
          const recolhido = Boolean(catsRecolhidas[cardKey])
          return (
            <div key={cat.codigo} className="overflow-hidden rounded-xl border border-slate-200">
              <button
                type="button"
                onClick={() => toggleCardCat(cardKey)}
                className={`flex w-full items-center justify-between bg-slate-50 px-3.5 py-2 text-left text-xs font-bold text-slate-700 transition hover:bg-slate-100 cursor-pointer ${
                  recolhido ? '' : 'border-b border-slate-200'
                }`}
              >
                <span className="inline-flex items-center gap-1.5">
                  {recolhido ? (
                    <ChevronRight className="h-3.5 w-3.5 text-slate-500" />
                  ) : (
                    <ChevronDown className="h-3.5 w-3.5 text-slate-500" />
                  )}
                  {cat.titulo} ({itensCat.length})
                </span>
                <span className="text-[10px] font-semibold text-slate-400">
                  {recolhido ? 'Expandir' : 'Recolher'}
                </span>
              </button>
              {!recolhido && (
                <div className="divide-y divide-slate-100">
                  {itensCat.map((it) => (
                    <div
                      key={it.chave}
                      className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
                    >
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <strong className="text-slate-800">
                            {it.descricao_exibicao || it.descricao}
                          </strong>
                          {it.codigo_interno && it.url_catalogo ? (
                            <a
                              href={it.url_catalogo}
                              target="_blank"
                              rel="noreferrer"
                              className="rounded-md bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-emerald-700"
                              title="Abrir material no Catálogo"
                            >
                              {it.codigo_interno}
                            </a>
                          ) : null}
                          {it.documento_referencia_codigo && it.documento_referencia_url ? (
                            <a
                              href={it.documento_referencia_url}
                              onClick={(e) => {
                                if (
                                  onNavegarDocumento &&
                                  !e.ctrlKey &&
                                  !e.metaKey &&
                                  !e.shiftKey &&
                                  e.button === 0
                                ) {
                                  e.preventDefault()
                                  abrirDocumentoReferenciado(it.documento_referencia_url!)
                                }
                              }}
                              className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-blue-700"
                            >
                              <ExternalLink className="h-2.5 w-2.5" />
                              {it.documento_referencia_codigo}
                            </a>
                          ) : null}
                          {it.material_catalogo_tipo_display && (
                            <span
                              className="rounded-md border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                              title="Família do material no Catálogo"
                            >
                              {it.material_catalogo_tipo_display}
                            </span>
                          )}
                          {it.dimensoes_mm && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                              {it.dimensoes_mm} mm
                            </span>
                          )}
                          {it.material && <span className="text-slate-500">• {it.material}</span>}
                        </div>
                        <div className="flex flex-wrap items-center gap-1">
                          {it.origens.map((orig) =>
                            orig.eh_direto ? (
                              <span
                                key={`dir-${orig.documento_id}`}
                                className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600"
                              >
                                Direto (qtd {orig.qtd_contribuida})
                              </span>
                            ) : (
                              <a
                                key={`sub-${orig.documento_id}`}
                                href={orig.url_gerenciar}
                                onClick={(e) => {
                                  if (
                                    onNavegarDocumento &&
                                    !e.ctrlKey &&
                                    !e.metaKey &&
                                    !e.shiftKey &&
                                    e.button === 0
                                  ) {
                                    e.preventDefault()
                                    abrirDocumentoReferenciado(orig.url_gerenciar)
                                  }
                                }}
                                title={`Vindo da submontagem ${orig.codigo_completo} (multiplicador ×${orig.multiplicador}, contribuição ${orig.qtd_contribuida})`}
                                className="inline-flex items-center gap-1 rounded border border-indigo-200 bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-indigo-700 hover:bg-indigo-100"
                              >
                                {orig.codigo_completo} × {orig.multiplicador}
                                <span className="font-sans text-indigo-500">
                                  (qtd {orig.qtd_contribuida})
                                </span>
                              </a>
                            ),
                          )}
                        </div>
                      </div>
                      <div className="flex shrink-0 flex-wrap items-center gap-2 text-[11px] text-slate-600">
                        <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono font-bold text-white">
                          Qtd: {it.qtd || '-'}
                        </span>
                        {it.area_total_m2 && (
                          <span className="font-mono text-emerald-700">{it.area_total_m2} m²</span>
                        )}
                        {it.comprimento_total_m && (
                          <span className="font-mono text-blue-700">{it.comprimento_total_m} m</span>
                        )}
                        {it.peso_kg && <span className="font-mono">Peso: {it.peso_kg} kg</span>}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        })
      )}
    </div>
  )
}
