import React from 'react'
import { Copy, Download, ExternalLink, Eye, Sparkles } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../types'

interface Props {
  doc: GerenciarDocumentoInitialData['doc']
  urls: GerenciarDocumentoInitialData['urls']
  onAbrirModalLm: (executarAgora: boolean) => void
  onAbrirArquivoCad: (urlAbrir: string, caminhoFallback: string) => void
  onCopiarCaminho: (caminho: string) => void
}

export const ArquivosPrincipaisCard: React.FC<Props> = ({
  doc,
  urls,
  onAbrirModalLm,
  onAbrirArquivoCad,
  onCopiarCaminho,
}) => {
  return (
    <div>
      <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
        Arquivos Principais Atualmente Salvos
      </h3>
      <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white px-4">
        <div className="flex flex-wrap items-center justify-between gap-2 py-3">
          <div className="text-xs">
            <strong className="text-slate-700">PDF:</strong>{' '}
            {doc.nome_arquivo_pdf_atual ? (
              <span className="font-semibold text-emerald-700">{doc.nome_arquivo_pdf_atual}</span>
            ) : (
              <span className="italic text-slate-400">Não anexado</span>
            )}
          </div>
          {doc.nome_arquivo_pdf_atual && (
            <div className="flex flex-wrap items-center gap-1.5">
              <a
                href={urls.visualizar_pdf}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-700"
              >
                <Eye className="h-3.5 w-3.5" />
                Visualizar
              </a>
              <a
                href={urls.baixar_pdf}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                Baixar
              </a>
              {doc.eh_desenho_tecnico && (
                <button
                  type="button"
                  onClick={() => onAbrirModalLm(true)}
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-xs font-bold text-white hover:bg-indigo-700"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Extrair Lista de Materiais (IA)
                </button>
              )}
            </div>
          )}
        </div>

        {doc.eh_desenho_tecnico ? (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0 text-xs">
                <strong className="text-slate-700">Modelo 3D:</strong>{' '}
                {doc.caminho_modelo_3d ? (
                  <>
                    <span className="font-semibold text-blue-700">{doc.nome_modelo_3d_atual}</span>
                    <div className="mt-0.5 break-all font-mono text-[11px] text-slate-400">
                      {doc.caminho_modelo_3d}
                    </div>
                  </>
                ) : (
                  <span className="italic text-slate-400">Caminho não informado</span>
                )}
              </div>
              {doc.caminho_modelo_3d && (
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => onAbrirArquivoCad(urls.abrir_modelo_3d, doc.caminho_modelo_3d)}
                    className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Abrir no SolidWorks
                  </button>
                  <button
                    type="button"
                    onClick={() => onCopiarCaminho(doc.caminho_modelo_3d)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Copiar
                  </button>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0 text-xs">
                <strong className="text-slate-700">Detalhamento 2D:</strong>{' '}
                {doc.caminho_detalhamento_2d ? (
                  <>
                    <span className="font-semibold text-blue-700">
                      {doc.nome_detalhamento_2d_atual}
                    </span>
                    <div className="mt-0.5 break-all font-mono text-[11px] text-slate-400">
                      {doc.caminho_detalhamento_2d}
                    </div>
                  </>
                ) : (
                  <span className="italic text-slate-400">Caminho não informado</span>
                )}
              </div>
              {doc.caminho_detalhamento_2d && (
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() =>
                      onAbrirArquivoCad(urls.abrir_detalhamento_2d, doc.caminho_detalhamento_2d)
                    }
                    className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Abrir no SolidWorks
                  </button>
                  <button
                    type="button"
                    onClick={() => onCopiarCaminho(doc.caminho_detalhamento_2d)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    Copiar
                  </button>
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <div className="text-xs">
              <strong className="text-slate-700">Editável:</strong>{' '}
              {doc.nome_arquivo_editavel_atual ? (
                <span className="font-semibold text-blue-700">
                  {doc.nome_arquivo_editavel_atual}
                </span>
              ) : (
                <span className="italic text-slate-400">Não anexado</span>
              )}
            </div>
            {doc.nome_arquivo_editavel_atual && (
              <a
                href={urls.baixar_editavel}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
              >
                <Download className="h-3.5 w-3.5" />
                Baixar
              </a>
            )}
          </div>
        )}

        {doc.nome_arquivo_adicional_atual && (
          <div className="flex flex-wrap items-center justify-between gap-2 py-3">
            <div className="text-xs">
              <strong className="text-slate-700">Adicional (legado):</strong>{' '}
              <span className="text-slate-800">{doc.nome_arquivo_adicional_atual}</span>
            </div>
            <a
              href={urls.baixar_adicional}
              className="inline-flex items-center gap-1 rounded-lg bg-slate-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
            >
              <Download className="h-3.5 w-3.5" />
              Baixar
            </a>
          </div>
        )}
      </div>
    </div>
  )
}
