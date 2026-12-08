import React from 'react'
import { Copy, Download, ExternalLink, Eye, Trash2 } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../../gerenciar/types'

interface Props {
  ativa: boolean
  data: GerenciarDocumentoInitialData
  desanexandoPdf: boolean
  desanexandoEditavel: boolean
  abrirArquivoCad: (urlAbrir: string, caminhoFallback: string) => void
  copiarCaminho: (caminho: string) => void
  onDesanexarPdf: (nomeArquivo: string) => void
  onDesanexarEditavel: (nomeArquivo: string) => void
  onRemoverAdendo: (urlRemover: string, nomeArquivo: string) => void
}

export const AbaArquivosCadastrados: React.FC<Props> = ({
  ativa,
  data,
  desanexandoPdf,
  desanexandoEditavel,
  abrirArquivoCad,
  copiarCaminho,
  onDesanexarPdf,
  onDesanexarEditavel,
  onRemoverAdendo,
}) => {
  return (
    <div className={ativa ? 'space-y-5' : 'hidden'}>
      <div>
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
          Arquivos Principais
        </h3>
        <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
          <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
            <div>
              <strong>PDF:</strong>{' '}
              {data.doc.nome_arquivo_pdf_atual ? (
                <span className="font-semibold text-emerald-700">
                  {data.doc.nome_arquivo_pdf_atual}
                </span>
              ) : (
                <span className="italic text-slate-400">Não anexado</span>
              )}
            </div>
            {data.doc.nome_arquivo_pdf_atual && (
              <div className="flex items-center gap-1.5">
                <a
                  href={data.urls.visualizar_pdf}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
                >
                  <Eye className="h-3.5 w-3.5" /> Visualizar
                </a>
                <a
                  href={data.urls.baixar_pdf}
                  className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" /> Baixar
                </a>
                {data.urls.desanexar_pdf && (
                  <button
                    type="button"
                    disabled={desanexandoPdf}
                    onClick={() => onDesanexarPdf(data.doc.nome_arquivo_pdf_atual)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    {desanexandoPdf ? 'Desanexando...' : 'Desanexar'}
                  </button>
                )}
              </div>
            )}
          </div>

          {data.doc.eh_desenho_tecnico ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                <div className="min-w-0">
                  <strong>Modelo 3D:</strong>{' '}
                  {data.doc.caminho_modelo_3d ? (
                    <>
                      <span className="font-semibold text-blue-700">
                        {data.doc.nome_modelo_3d_atual}
                      </span>
                      <div className="break-all font-mono text-[11px] text-slate-400">
                        {data.doc.caminho_modelo_3d}
                      </div>
                    </>
                  ) : (
                    <span className="italic text-slate-400">Não informado</span>
                  )}
                </div>
                {data.doc.caminho_modelo_3d && (
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        abrirArquivoCad(data.urls.abrir_modelo_3d, data.doc.caminho_modelo_3d)
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                    >
                      <ExternalLink className="h-3.5 w-3.5" /> SolidWorks
                    </button>
                    <button
                      type="button"
                      onClick={() => copiarCaminho(data.doc.caminho_modelo_3d)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <Copy className="h-3.5 w-3.5" /> Copiar
                    </button>
                  </div>
                )}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
                <div className="min-w-0">
                  <strong>Detalhamento 2D:</strong>{' '}
                  {data.doc.caminho_detalhamento_2d ? (
                    <>
                      <span className="font-semibold text-blue-700">
                        {data.doc.nome_detalhamento_2d_atual}
                      </span>
                      <div className="break-all font-mono text-[11px] text-slate-400">
                        {data.doc.caminho_detalhamento_2d}
                      </div>
                    </>
                  ) : (
                    <span className="italic text-slate-400">Não informado</span>
                  )}
                </div>
                {data.doc.caminho_detalhamento_2d && (
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        abrirArquivoCad(
                          data.urls.abrir_detalhamento_2d,
                          data.doc.caminho_detalhamento_2d,
                        )
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                    >
                      <ExternalLink className="h-3.5 w-3.5" /> SolidWorks
                    </button>
                    <button
                      type="button"
                      onClick={() => copiarCaminho(data.doc.caminho_detalhamento_2d)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <Copy className="h-3.5 w-3.5" /> Copiar
                    </button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs">
              <div>
                <strong>Editável:</strong>{' '}
                {data.doc.nome_arquivo_editavel_atual ? (
                  <span className="font-semibold text-blue-700">
                    {data.doc.nome_arquivo_editavel_atual}
                  </span>
                ) : (
                  <span className="italic text-slate-400">Não anexado</span>
                )}
              </div>
              {data.doc.nome_arquivo_editavel_atual && (
                <div className="flex items-center gap-1.5">
                  <a
                    href={data.urls.baixar_editavel}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                  >
                    <Download className="h-3.5 w-3.5" /> Baixar
                  </a>
                  {data.urls.desanexar_editavel && (
                    <button
                      type="button"
                      disabled={desanexandoEditavel}
                      onClick={() => onDesanexarEditavel(data.doc.nome_arquivo_editavel_atual)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      {desanexandoEditavel ? 'Desanexando...' : 'Desanexar'}
                    </button>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <div>
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
          Adendos Salvos ({data.arquivos_adicionais.length})
        </h3>
        <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
          {data.arquivos_adicionais.length === 0 ? (
            <div className="py-5 text-center text-xs italic text-slate-400">
              Nenhum adendo salvo para este documento.
            </div>
          ) : (
            data.arquivos_adicionais.map((ad) => (
              <div
                key={ad.id}
                className="flex flex-wrap items-center justify-between gap-2 py-3 text-xs"
              >
                <div className="min-w-0">
                  <span className="mr-1.5 rounded border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-blue-700">
                    {ad.finalidade_display}
                  </span>
                  <strong className="text-slate-800">{ad.nome_arquivo}</strong>
                  {ad.descricao && <span className="ml-1 text-slate-500">— {ad.descricao}</span>}
                </div>
                <div className="flex items-center gap-1.5">
                  {ad.existe_no_disco && (
                    <a
                      href={ad.url_baixar}
                      className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
                    >
                      <Download className="h-3.5 w-3.5" /> Baixar
                    </a>
                  )}
                  <button
                    type="button"
                    onClick={() => onRemoverAdendo(ad.url_remover, ad.nome_arquivo)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Remover
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
