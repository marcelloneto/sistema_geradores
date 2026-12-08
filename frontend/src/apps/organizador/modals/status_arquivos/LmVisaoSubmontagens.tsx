import React from 'react'
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronRight, ExternalLink, Eye } from 'lucide-react'
import type { SubmontagemArvoreItem } from '../../gerenciar/types'

interface Props {
  submontagensArvore: SubmontagemArvoreItem[]
  recolhido: boolean
  toggleRecolhido: () => void
  onNavegarDocumento?: (novaUrl: string) => void
  abrirDocumentoReferenciado: (novaUrl: string) => void
}

export const LmVisaoSubmontagens: React.FC<Props> = ({
  submontagensArvore,
  recolhido,
  toggleRecolhido,
  onNavegarDocumento,
  abrirDocumentoReferenciado,
}) => {
  return (
    <div className="space-y-2.5">
      {submontagensArvore.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
          Este desenho não possui submontagens filhas vinculadas.
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200">
          <button
            type="button"
            onClick={toggleRecolhido}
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
              Árvore de Submontagens ({submontagensArvore.length})
            </span>
            <span className="text-[10px] font-semibold text-slate-400">
              {recolhido ? 'Expandir' : 'Recolher'}
            </span>
          </button>
          {!recolhido && (
            <div className="divide-y divide-slate-100">
              {submontagensArvore.map((sub, idx) => (
                <div
                  key={`${sub.documento_id}-${sub.nivel}-${idx}`}
                  style={{ paddingLeft: `${14 + Math.max(0, sub.nivel - 1) * 22}px` }}
                  className="flex flex-wrap items-center justify-between gap-2 py-2.5 pr-3.5 text-xs hover:bg-slate-50/80"
                >
                  <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                    {sub.nivel > 1 && <span className="font-mono text-slate-400">↳</span>}
                    <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                      N{sub.nivel}
                    </span>
                    <a
                      href={sub.url_gerenciar}
                      onClick={(e) => {
                        if (
                          onNavegarDocumento &&
                          !e.ctrlKey &&
                          !e.metaKey &&
                          !e.shiftKey &&
                          e.button === 0
                        ) {
                          e.preventDefault()
                          abrirDocumentoReferenciado(sub.url_gerenciar)
                        }
                      }}
                      title={`Abrir ${sub.codigo_completo} (Ctrl+clique para nova aba)`}
                      className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white hover:bg-blue-700"
                    >
                      <ExternalLink className="h-3 w-3" />
                      {sub.codigo_completo}
                    </a>
                    {sub.url_pdf && (
                      <a
                        href={sub.url_pdf}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-0.5 rounded-md bg-cyan-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-cyan-700"
                      >
                        <Eye className="h-2.5 w-2.5" /> PDF
                      </a>
                    )}
                    <strong className="text-slate-800">{sub.descricao}</strong>
                    <span className="text-[11px] text-slate-400">em {sub.pai_codigo}</span>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2 text-[11px]">
                    <span
                      className="rounded-md border border-indigo-200 bg-indigo-50 px-2 py-0.5 font-mono font-bold text-indigo-700"
                      title={`Qtd no pai: ${sub.qtd_no_pai} • Multiplicador acumulado: ×${sub.multiplicador_acumulado}`}
                    >
                      × {sub.multiplicador_acumulado}
                    </span>
                    {sub.ciclo_detectado ? (
                      <span className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2 py-0.5 font-semibold text-rose-700">
                        <AlertTriangle className="h-3 w-3" /> Ciclo bloqueado
                      </span>
                    ) : sub.tem_lm ? (
                      <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                        <CheckCircle2 className="h-3 w-3" /> LM ({sub.qtd_itens_lm} itens)
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 font-semibold text-amber-800">
                        <AlertTriangle className="h-3 w-3" /> LM pendente
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
