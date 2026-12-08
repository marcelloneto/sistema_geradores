import React from 'react'
import { Download, Trash2 } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../types'

interface Props {
  nomePastaTipoDocumento: string
  arquivosAdicionais: GerenciarDocumentoInitialData['arquivos_adicionais']
  csrfToken: string
}

export const AdendosSalvosCard: React.FC<Props> = ({
  nomePastaTipoDocumento,
  arquivosAdicionais,
  csrfToken,
}) => {
  return (
    <div>
      <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
        Arquivos Adicionais / Adendos ({arquivosAdicionais.length})
      </h3>
      <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
        {arquivosAdicionais.length > 0 ? (
          arquivosAdicionais.map((ad) => (
            <div key={ad.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0 text-xs">
                <span className="mr-1.5 rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-700">
                  {ad.finalidade_display}
                </span>
                <strong className="text-slate-800">{ad.nome_arquivo}</strong>
                {ad.descricao && <span className="ml-1 text-slate-500">— {ad.descricao}</span>}
                <div className="mt-1 text-[11px] text-slate-400">
                  Pasta:{' '}
                  <code className="font-mono text-slate-600">
                    {nomePastaTipoDocumento}\{ad.pasta_finalidade_nome}\
                  </code>
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-1.5">
                {ad.existe_no_disco ? (
                  <a
                    href={ad.url_baixar}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Baixar
                  </a>
                ) : (
                  <span className="rounded-md bg-amber-100 px-2 py-1 text-[11px] font-semibold text-amber-800">
                    Ausente no disco
                  </span>
                )}
                <form
                  method="POST"
                  action={ad.url_remover}
                  onSubmit={(ev) => {
                    if (
                      !window.confirm(
                        `Mover o adendo ${ad.nome_arquivo} para OBSOLETO e remover da lista?`,
                      )
                    ) {
                      ev.preventDefault()
                    }
                  }}
                >
                  <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Remover
                  </button>
                </form>
              </div>
            </div>
          ))
        ) : (
          <div className="py-4 text-center text-xs italic text-slate-400">
            Nenhum arquivo adicional (adendo) anexado a este documento.
          </div>
        )}
      </div>
    </div>
  )
}
