import React from 'react'
import { ExternalLink, FolderOpen, Loader2, Plus, Save, Trash2 } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../../gerenciar/types'
import type { NovoAdendoRow } from './types'

interface Props {
  ativa: boolean
  data: GerenciarDocumentoInitialData
  status: string
  setStatus: (v: string) => void
  responsavel: string
  setResponsavel: (v: string) => void
  revisao: string
  setRevisao: (v: string) => void
  caminhoModelo3d: string
  setCaminhoModelo3d: (v: string) => void
  caminhoDetalhamento2d: string
  setCaminhoDetalhamento2d: (v: string) => void
  pdfFile: File | null
  setPdfFile: (f: File | null) => void
  setEditavelFile: (f: File | null) => void
  novosAdendos: NovoAdendoRow[]
  setNovosAdendos: React.Dispatch<React.SetStateAction<NovoAdendoRow[]>>
  adicionarNovoAdendo: () => void
  carregandoExplorer: 'modelo_3d' | 'detalhamento_2d' | null
  abrirExplorerCad: (tipo: 'modelo_3d' | 'detalhamento_2d') => void
  abrirArquivoCad: (urlAbrir: string, caminhoFallback: string) => void
  salvando: boolean
  onSubmit: (e: React.FormEvent) => void
}

export const AbaAcoes: React.FC<Props> = ({
  ativa,
  data,
  status,
  setStatus,
  responsavel,
  setResponsavel,
  revisao,
  setRevisao,
  caminhoModelo3d,
  setCaminhoModelo3d,
  caminhoDetalhamento2d,
  setCaminhoDetalhamento2d,
  pdfFile,
  setPdfFile,
  setEditavelFile,
  novosAdendos,
  setNovosAdendos,
  adicionarNovoAdendo,
  carregandoExplorer,
  abrirExplorerCad,
  abrirArquivoCad,
  salvando,
  onSubmit,
}) => {
  return (
    <form onSubmit={onSubmit} className={ativa ? 'space-y-5' : 'hidden'}>
      <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-950">
        <div>
          <strong>PDF padrão:</strong>{' '}
          <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-rose-600">
            {data.doc.nome_arquivo_padrao}.pdf
          </code>
        </div>
        {data.doc.eh_desenho_tecnico ? (
          <div className="mt-1">
            <strong>SolidWorks 3D/2D:</strong> armazenados apenas como caminho de rede.{' '}
            <a
              href={data.urls.baixar_instalador_solidworks}
              className="font-semibold text-indigo-700 underline"
            >
              Baixar abridor SolidWorks (.bat)
            </a>
          </div>
        ) : (
          <div className="mt-1">
            <strong>Editável:</strong>{' '}
            <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
              {data.doc.codigo_completo}.ext
            </code>
          </div>
        )}
      </div>

      {/* Status / Responsável / Revisão */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3">
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-600">Status / Etapa</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            {data.opcoes_form.status.map((op) => (
              <option key={op.value} value={op.value}>
                {op.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-600">Responsável</label>
          <select
            value={responsavel}
            onChange={(e) => setResponsavel(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            {data.opcoes_form.responsavel.map((op) => (
              <option key={op.value} value={op.value}>
                {op.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs font-bold text-slate-600">Revisão (R00–R09)</label>
          <select
            value={revisao}
            onChange={(e) => setRevisao(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            {data.opcoes_form.revisao.map((op) => (
              <option key={op.value} value={op.value}>
                {op.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Uploads / CAD */}
      <div className="space-y-3 rounded-xl border border-slate-200 p-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
          Enviar / Substituir Arquivos Principais
        </h3>
        <div className={`grid grid-cols-1 gap-3 ${data.doc.eh_desenho_tecnico ? '' : 'sm:grid-cols-2'}`}>
          <div>
            <label className="mb-1 block text-xs font-semibold text-emerald-700">
              Arquivo PDF (.pdf)
            </label>
            <input
              type="file"
              accept=".pdf"
              onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
              className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold"
            />
            {pdfFile && (
              <div className="mt-1 text-[11px] font-semibold text-emerald-700">
                Selecionado: {pdfFile.name}
              </div>
            )}
          </div>

          {data.doc.eh_desenho_tecnico ? (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-blue-700">
                  Caminho Modelo 3D (.SLDPRT / .SLDASM)
                </label>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    disabled={carregandoExplorer === 'modelo_3d'}
                    onClick={() => abrirExplorerCad('modelo_3d')}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    {carregandoExplorer === 'modelo_3d' ? '...' : 'Explorer'}
                  </button>
                  <input
                    type="text"
                    value={caminhoModelo3d}
                    onChange={(e) => setCaminhoModelo3d(e.target.value)}
                    placeholder="K:\...\DT.2788.002.001.SLDPRT"
                    className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
                  />
                  {caminhoModelo3d && (
                    <button
                      type="button"
                      title="Abrir no SolidWorks"
                      onClick={() => abrirArquivoCad(data.urls.abrir_modelo_3d, caminhoModelo3d)}
                      className="rounded-xl bg-blue-600 px-2.5 text-white hover:bg-blue-700"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-blue-700">
                  Caminho Detalhamento 2D (.SLDDRW)
                </label>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    disabled={carregandoExplorer === 'detalhamento_2d'}
                    onClick={() => abrirExplorerCad('detalhamento_2d')}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    {carregandoExplorer === 'detalhamento_2d' ? '...' : 'Explorer'}
                  </button>
                  <input
                    type="text"
                    value={caminhoDetalhamento2d}
                    onChange={(e) => setCaminhoDetalhamento2d(e.target.value)}
                    placeholder="K:\...\DT.2788.002.001.SLDDRW"
                    className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs"
                  />
                  {caminhoDetalhamento2d && (
                    <button
                      type="button"
                      title="Abrir no SolidWorks"
                      onClick={() =>
                        abrirArquivoCad(data.urls.abrir_detalhamento_2d, caminhoDetalhamento2d)
                      }
                      className="rounded-xl bg-blue-600 px-2.5 text-white hover:bg-blue-700"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </>
          ) : (
            <div>
              <label className="mb-1 block text-xs font-semibold text-blue-700">
                Arquivo Editável ({data.doc.tipo_documento_display})
              </label>
              <input
                type="file"
                accept={data.opcoes_form.extensoes_editaveis.join(',')}
                onChange={(e) => setEditavelFile(e.target.files?.[0] || null)}
                className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold"
              />
            </div>
          )}
        </div>
      </div>

      {/* Novos Adendos */}
      <div className="space-y-2 rounded-xl border border-slate-200 p-4">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Adicionar Adendos (Finalidade Obrigatória)
          </h3>
          <button
            type="button"
            onClick={adicionarNovoAdendo}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
          >
            <Plus className="h-3.5 w-3.5" /> Adicionar Adendo
          </button>
        </div>
        {novosAdendos.map((ad) => (
          <div
            key={ad.idx}
            className="grid grid-cols-1 items-end gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-12"
          >
            <div className="sm:col-span-4">
              <label className="mb-1 block text-[11px] font-bold text-slate-600">Finalidade *</label>
              <select
                value={ad.finalidade}
                onChange={(e) =>
                  setNovosAdendos((prev) =>
                    prev.map((r) => (r.idx === ad.idx ? { ...r, finalidade: e.target.value } : r)),
                  )
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="">Selecione...</option>
                {data.opcoes_form.finalidades.map((f) => (
                  <option key={f.value} value={f.value}>
                    {f.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-5">
              <label className="mb-1 block text-[11px] font-bold text-slate-600">Arquivo</label>
              <input
                type="file"
                onChange={(e) =>
                  setNovosAdendos((prev) =>
                    prev.map((r) =>
                      r.idx === ad.idx ? { ...r, arquivo: e.target.files?.[0] || null } : r,
                    ),
                  )
                }
                className="block w-full rounded-lg border border-slate-300 bg-white text-xs file:mr-2 file:border-0 file:bg-slate-100 file:px-2 file:py-1"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block text-[11px] font-bold text-slate-600">Obs.</label>
              <input
                type="text"
                value={ad.descricao}
                onChange={(e) =>
                  setNovosAdendos((prev) =>
                    prev.map((r) => (r.idx === ad.idx ? { ...r, descricao: e.target.value } : r)),
                  )
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
              />
            </div>
            <div className="flex justify-end sm:col-span-1">
              <button
                type="button"
                onClick={() => setNovosAdendos((prev) => prev.filter((r) => r.idx !== ad.idx))}
                className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        ))}
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={salvando}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
        >
          {salvando ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          {salvando ? 'Salvando alterações...' : 'Salvar Alterações'}
        </button>
      </div>
    </form>
  )
}
