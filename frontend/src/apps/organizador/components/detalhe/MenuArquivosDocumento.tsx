import { Box, Copy, Download, ExternalLink, Eye, Paperclip, Ruler, X } from 'lucide-react'
import type { DocumentoItemNode } from '../../types'

export interface MenuArquivosState {
  doc: DocumentoItemNode
  top: number
  left: number
}

interface Props {
  menu: MenuArquivosState | null
  onFechar: () => void
  onAbrirCad: (
    urlAbrir: string | undefined,
    atalhoUrl: string | undefined,
    caminho: string | undefined,
    rotulo: string,
  ) => void
  onCopiarCaminho: (caminho: string, rotulo: string) => void
}

export function MenuArquivosDocumento({ menu, onFechar, onAbrirCad, onCopiarCaminho }: Props) {
  if (!menu) return null
  const { doc } = menu

  return (
    <div
      onClick={(e) => e.stopPropagation()}
      style={{ top: menu.top, left: menu.left }}
      className="fixed z-50 w-[304px] rounded-xl border border-slate-200 bg-white p-2 shadow-xl ring-1 ring-slate-900/5"
    >
      <div className="mb-1.5 flex items-center justify-between border-b border-slate-100 px-2 pb-1.5">
        <div className="min-w-0">
          <div className="truncate font-mono text-[11px] font-bold text-slate-900">
            {doc.codigo_completo}
          </div>
          <div className="text-[10px] text-slate-400">Revisão {doc.revisao}</div>
        </div>
        <button
          type="button"
          onClick={onFechar}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          title="Fechar"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="max-h-72 space-y-1 overflow-y-auto">
        {doc.tem_pdf && (
          <>
            <div className="px-2 pt-0.5 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              PDF
            </div>
            <a
              href={doc.visualizar_pdf_url}
              target="_blank"
              rel="noreferrer"
              onClick={onFechar}
              className="flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs font-semibold text-cyan-800 hover:bg-cyan-50"
            >
              <span className="inline-flex items-center gap-2">
                <Eye className="h-3.5 w-3.5 text-cyan-600" /> Ver PDF
              </span>
              <ExternalLink className="h-3 w-3 text-cyan-500" />
            </a>
            <a
              href={doc.baixar_pdf_url}
              onClick={onFechar}
              className="flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <span className="inline-flex items-center gap-2">
                <Download className="h-3.5 w-3.5 text-slate-500" /> Baixar PDF
              </span>
            </a>
          </>
        )}

        {doc.eh_desenho_tecnico ? (
          (doc.tem_modelo_3d || doc.tem_detalhamento_2d) && (
            <>
              <div className="border-t border-slate-100 px-2 pt-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                SolidWorks
              </div>
              {doc.tem_modelo_3d && (
                <div className="rounded-lg border border-indigo-100 bg-indigo-50/40 p-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-900">
                    <Box className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                    <span>Modelo 3D</span>
                  </div>
                  {doc.modelo_3d_nome && (
                    <div
                      className="mt-0.5 truncate font-mono text-[10px] text-slate-500"
                      title={doc.modelo_3d_caminho}
                    >
                      {doc.modelo_3d_nome}
                    </div>
                  )}
                  <div className="mt-1.5 flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        onAbrirCad(
                          doc.abrir_modelo_3d_url,
                          doc.atalho_modelo_3d_url,
                          doc.modelo_3d_caminho,
                          'Modelo 3D',
                        )
                      }
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-indigo-700"
                    >
                      <ExternalLink className="h-3 w-3" /> Abrir no SolidWorks
                    </button>
                    <button
                      type="button"
                      onClick={() => onCopiarCaminho(doc.modelo_3d_caminho || '', 'Modelo 3D')}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-slate-600 transition hover:bg-slate-100"
                      title="Copiar caminho do Modelo 3D"
                    >
                      <Copy className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              )}

              {doc.tem_detalhamento_2d && (
                <div className="rounded-lg border border-indigo-100 bg-indigo-50/40 p-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-indigo-900">
                    <Ruler className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                    <span>Detalhamento 2D</span>
                  </div>
                  {doc.detalhamento_2d_nome && (
                    <div
                      className="mt-0.5 truncate font-mono text-[10px] text-slate-500"
                      title={doc.detalhamento_2d_caminho}
                    >
                      {doc.detalhamento_2d_nome}
                    </div>
                  )}
                  <div className="mt-1.5 flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        onAbrirCad(
                          doc.abrir_detalhamento_2d_url,
                          doc.atalho_detalhamento_2d_url,
                          doc.detalhamento_2d_caminho,
                          'Detalhamento 2D',
                        )
                      }
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white transition hover:bg-indigo-700"
                    >
                      <ExternalLink className="h-3 w-3" /> Abrir no SolidWorks
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        onCopiarCaminho(doc.detalhamento_2d_caminho || '', 'Detalhamento 2D')
                      }
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-slate-600 transition hover:bg-slate-100"
                      title="Copiar caminho do Detalhamento 2D"
                    >
                      <Copy className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              )}
              <div className="px-1 pt-0.5 text-right">
                <a
                  href="/organizador/baixar-instalador-solidworks/"
                  className="text-[10px] font-medium text-slate-400 underline hover:text-indigo-600"
                >
                  1ª vez neste PC? Baixar instalador (.bat)
                </a>
              </div>
            </>
          )
        ) : (
          doc.tem_editavel && (
            <>
              <div className="border-t border-slate-100 px-2 pt-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                Editável
              </div>
              <a
                href={doc.baixar_editavel_url}
                onClick={onFechar}
                className="flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-50"
              >
                <span className="inline-flex items-center gap-2">
                  <Download className="h-3.5 w-3.5 text-emerald-600" /> Baixar Editável
                </span>
              </a>
            </>
          )
        )}

        {doc.adicionais && doc.adicionais.length > 0 ? (
          <>
            <div className="border-t border-slate-100 px-2 pt-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Adendos ({doc.adicionais.length})
            </div>
            {doc.adicionais.map((ad) => (
              <a
                key={ad.id}
                href={ad.baixar_url}
                onClick={onFechar}
                className="flex items-start justify-between gap-2 rounded-lg px-2.5 py-1.5 text-xs hover:bg-slate-50"
              >
                <div className="min-w-0">
                  <span className="inline-block rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700">
                    {ad.finalidade_display}
                  </span>
                  <div className="mt-0.5 truncate font-medium text-slate-800" title={ad.nome_arquivo}>
                    {ad.nome_arquivo}
                  </div>
                  {ad.descricao && (
                    <div className="truncate text-[10px] text-slate-400">{ad.descricao}</div>
                  )}
                </div>
                <Download className="mt-1 h-3.5 w-3.5 shrink-0 text-slate-400" />
              </a>
            ))}
          </>
        ) : doc.tem_adicional ? (
          <>
            <div className="border-t border-slate-100 px-2 pt-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Adicional
            </div>
            <a
              href={doc.baixar_adicional_url}
              onClick={onFechar}
              className="flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <span className="inline-flex items-center gap-2">
                <Paperclip className="h-3.5 w-3.5 text-slate-500" /> Baixar Adicional
              </span>
            </a>
          </>
        ) : null}
      </div>
    </div>
  )
}
