import { useState } from 'react'
import { ChevronDown, ChevronRight, ExternalLink, Layers, Sparkles } from 'lucide-react'
import { CATEGORIAS_LM_CONFIG, type ItemLm } from './types'

interface Props {
  formato: string
  tipoDisplay: string
  itens: ItemLm[]
  temPdf: boolean
  onAbrirModal: (executarAgora: boolean) => void
}

export function ListaMaterialSidebar({
  formato,
  tipoDisplay,
  itens,
  temPdf,
  onAbrirModal,
}: Props) {
  const [aberto, setAberto] = useState(true)

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm xl:sticky xl:top-4">
      <button
        type="button"
        onClick={() => setAberto((v) => !v)}
        className="flex w-full items-center justify-between bg-indigo-600 px-4 py-3 text-left text-white transition hover:bg-indigo-700"
      >
        <div className="flex min-w-0 items-center gap-2">
          <Layers className="h-4 w-4 shrink-0 text-indigo-200" />
          <span className="truncate text-sm font-bold">Lista de Materiais</span>
          <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-bold text-slate-800">
            {itens.length}
          </span>
        </div>
        {aberto ? <ChevronDown className="h-4 w-4 shrink-0" /> : <ChevronRight className="h-4 w-4 shrink-0" />}
      </button>

      {aberto && (
        <div className="p-3.5">
          {itens.length > 0 ? (
            <>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  {formato && (
                    <span className="rounded-md bg-slate-600 px-2 py-0.5 text-[11px] font-semibold text-white">
                      {formato}
                    </span>
                  )}
                  {tipoDisplay && (
                    <span className="rounded-md border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700">
                      {tipoDisplay}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => onAbrirModal(false)}
                  className="rounded-lg border border-indigo-300 bg-white px-2.5 py-1 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-50"
                >
                  Editar / Expandir
                </button>
              </div>

              <div className="max-h-[620px] space-y-3 overflow-y-auto pr-1">
                {CATEGORIAS_LM_CONFIG.map((cfg) => {
                  const doGrupo = itens.filter((it) => (it.categoria_item || 'estrutural') === cfg.codigo)
                  if (doGrupo.length === 0) return null
                  return (
                    <div key={cfg.codigo}>
                      <div className="mb-1.5 flex items-center justify-between text-[10.5px] font-bold uppercase tracking-wider text-slate-500">
                        <span>{cfg.titulo}</span>
                        <span className="rounded-full border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] text-slate-600">
                          {doGrupo.length}
                        </span>
                      </div>
                      <div className="space-y-1.5">
                        {doGrupo.map((it, idx) => (
                          <div
                            key={it.id ?? `${cfg.codigo}-${idx}`}
                            className={`rounded-lg border border-slate-200 border-l-[3px] ${cfg.borderClass} bg-white px-2.5 py-2 transition hover:bg-slate-50`}
                          >
                            <div className="mb-1 flex items-center justify-between gap-1">
                              <div className="flex flex-wrap items-center gap-1">
                                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                                  POS {it.pos || '—'}
                                </span>
                                <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                                  {it.qtd || '—'}×
                                </span>
                                {it.codigo_interno ? (
                                  <a
                                    href={it.url_catalogo || '#'}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="rounded bg-emerald-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-emerald-700"
                                    title="Abrir material no Catálogo"
                                  >
                                    {it.codigo_interno}
                                  </a>
                                ) : it.material_catalogo_id ? (
                                  <a
                                    href={it.url_catalogo || '#'}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="rounded bg-emerald-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-emerald-700"
                                    title={`Vinculado ao Catálogo (${it.material_catalogo_nome || ''})`}
                                  >
                                    Catálogo ✓
                                  </a>
                                ) : null}
                              </div>
                              {it.peso_kg && (
                                <span className="shrink-0 font-mono text-[11px] font-semibold text-slate-500">
                                  {it.peso_kg} kg
                                </span>
                              )}
                            </div>

                            <div className="break-words text-xs font-semibold leading-snug text-slate-800">
                              {it.descricao_exibicao || it.descricao || '—'}
                            </div>

                            {cfg.codigo === 'estrutural' && it.dimensoes_mm && (
                              <div className="mt-1 text-[11px] text-slate-500">
                                <span className="font-mono font-semibold text-slate-700">{it.dimensoes_mm} mm</span>
                                {it.area_unitaria_m2 ? (
                                  <>
                                    {' · '}
                                    <span className="font-mono">{it.area_unitaria_m2} m²</span>
                                    {it.area_total_m2 && (
                                      <span className="text-slate-400"> (tot. {it.area_total_m2} m²)</span>
                                    )}
                                  </>
                                ) : it.comprimento_unitario_m ? (
                                  <>
                                    {' · '}
                                    <span className="font-mono">{it.comprimento_unitario_m} m</span>
                                  </>
                                ) : null}
                              </div>
                            )}

                            <div className="mt-1.5 flex flex-wrap items-center gap-1">
                              {it.documento_referencia_codigo ? (
                                <>
                                  <a
                                    href={it.documento_referencia_url || '#'}
                                    className="inline-flex items-center gap-0.5 rounded bg-blue-600 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white hover:bg-blue-700"
                                    title={`Abrir desenho ${it.documento_referencia_codigo}`}
                                  >
                                    <ExternalLink className="h-2.5 w-2.5" />
                                    {it.documento_referencia_codigo}
                                  </a>
                                  {it.documento_referencia_pdf_url && (
                                    <a
                                      href={it.documento_referencia_pdf_url}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="rounded bg-cyan-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-cyan-700"
                                    >
                                      PDF
                                    </a>
                                  )}
                                  {Boolean(it.ref_lm_count) && (
                                    <span className="rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                                      LM ({it.ref_lm_count})
                                    </span>
                                  )}
                                </>
                              ) : it.numero_peca && cfg.codigo !== 'estrutural' ? (
                                <span className="rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-blue-700">
                                  {it.numero_peca}
                                </span>
                              ) : null}

                              {it.material_catalogo_tipo_display && (
                                <span
                                  className="rounded border border-violet-200 bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700"
                                  title="Família do material no Catálogo"
                                >
                                  {it.material_catalogo_tipo_display}
                                </span>
                              )}

                              {it.material && cfg.codigo !== 'submontagem' && (
                                <span className="rounded border border-slate-200 bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-700">
                                  {it.material}
                                </span>
                              )}

                              {it.precisa_cadastro_catalogo && !it.material_catalogo_id && it.url_cadastro_catalogo && (
                                <a
                                  href={it.url_cadastro_catalogo}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800 hover:bg-amber-100"
                                  title={`Registrar como ${it.familia_sugerida_label} (${it.codigo_sugerido})`}
                                >
                                  + Registrar
                                </a>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>
            </>
          ) : (
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-5 text-center">
              <p className="text-xs text-slate-500">Nenhuma Lista de Materiais salva para este documento.</p>
              {temPdf ? (
                <button
                  type="button"
                  onClick={() => onAbrirModal(true)}
                  className="mt-3 inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-700"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Extrair do PDF (IA)
                </button>
              ) : (
                <p className="mt-2 text-[11px] italic text-slate-400">
                  Anexe um PDF de desenho técnico para extrair a tabela automaticamente.
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
