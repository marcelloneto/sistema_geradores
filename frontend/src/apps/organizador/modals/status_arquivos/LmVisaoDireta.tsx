import React from 'react'
import { ChevronDown, ChevronRight, ExternalLink, Eye } from 'lucide-react'
import { CATEGORIAS_LM_CONFIG, type ItemLm } from '../../gerenciar/types'

interface Props {
  itensDiretos: ItemLm[]
  chavesVisiveis: string[]
  catsRecolhidas: Record<string, boolean>
  todosRecolhidos: boolean
  toggleCardCat: (chave: string) => void
  toggleTodosCards: () => void
  onNavegarDocumento?: (novaUrl: string) => void
  abrirDocumentoReferenciado: (novaUrl: string) => void
}

export const LmVisaoDireta: React.FC<Props> = ({
  itensDiretos,
  chavesVisiveis,
  catsRecolhidas,
  todosRecolhidos,
  toggleCardCat,
  toggleTodosCards,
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
      {CATEGORIAS_LM_CONFIG.map((cat) => {
        const itensCat = itensDiretos.filter((it) => it.categoria_item === cat.codigo)
        if (itensCat.length === 0) return null
        const cardKey = `direto:${cat.codigo}`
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
                {itensCat.map((it, idx) => (
                  <div
                    key={it.id || idx}
                    className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
                  >
                    <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                        {it.pos || '-'}
                      </span>
                      <strong className="text-slate-800">
                        {it.descricao_exibicao || it.descricao}
                      </strong>

                      {it.documento_referencia_codigo && it.documento_referencia_url ? (
                        <>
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
                            title={`Abrir ${it.documento_referencia_codigo} (Ctrl+clique para nova aba)`}
                            className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white transition hover:bg-blue-700"
                          >
                            <ExternalLink className="h-3 w-3" />
                            {it.documento_referencia_codigo}
                          </a>
                          {it.documento_referencia_pdf_url && (
                            <a
                              href={it.documento_referencia_pdf_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-0.5 rounded-md bg-cyan-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-cyan-700"
                            >
                              <Eye className="h-2.5 w-2.5" /> PDF
                            </a>
                          )}
                          {Boolean(it.ref_lm_count) && (
                            <span className="rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                              LM ({it.ref_lm_count})
                            </span>
                          )}
                        </>
                      ) : it.numero_peca && cat.codigo !== 'estrutural' ? (
                        <span className="rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-blue-700">
                          {it.numero_peca}
                        </span>
                      ) : null}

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

                      {it.material_catalogo_tipo_display && (
                        <span
                          className="rounded-md border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                          title="Família do material no Catálogo"
                        >
                          {it.material_catalogo_tipo_display}
                        </span>
                      )}

                      {it.material && cat.codigo !== 'submontagem' && (
                        <span className="text-slate-500">• {it.material}</span>
                      )}
                    </div>
                    <div className="flex shrink-0 items-center gap-2 text-[11px] text-slate-600">
                      <span>Qtd: {it.qtd || '-'}</span>
                      {it.peso_kg && <span>Peso: {it.peso_kg} kg</span>}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
