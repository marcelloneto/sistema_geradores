import React from 'react'
import { ArrowLeft, FolderOpen, Plus, Save, Trash2, X } from 'lucide-react'
import type { GerenciarDocumentoInitialData } from '../types'
import type { NovoAdendoRow } from './useGerenciarDocumento'

interface Props {
  doc: GerenciarDocumentoInitialData['doc']
  opcoesForm: GerenciarDocumentoInitialData['opcoes_form']
  urls: GerenciarDocumentoInitialData['urls']
  csrfToken: string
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
  carregandoExplorer: 'modelo_3d' | 'detalhamento_2d' | null
  abrirExplorerCad: (tipo: 'modelo_3d' | 'detalhamento_2d') => void
  novosAdendos: NovoAdendoRow[]
  setNovosAdendos: React.Dispatch<React.SetStateAction<NovoAdendoRow[]>>
  adicionarLinhaAdendo: () => void
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void
}

export const FormularioEnvioDocumento: React.FC<Props> = ({
  doc,
  opcoesForm,
  urls,
  csrfToken,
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
  carregandoExplorer,
  abrirExplorerCad,
  novosAdendos,
  setNovosAdendos,
  adicionarLinhaAdendo,
  onSubmit,
}) => {
  return (
    <form
      method="POST"
      action={urls.self_post}
      encType="multipart/form-data"
      onSubmit={onSubmit}
      className="space-y-5"
    >
      <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />

      <div>
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
          Metadados do Documento
        </h3>
        <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Status / Etapa</label>
            <select
              name="status"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
            >
              {opcoesForm.status.map((op) => (
                <option key={op.value} value={op.value}>
                  {op.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Responsável</label>
            <select
              name="responsavel"
              value={responsavel}
              onChange={(e) => setResponsavel(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
            >
              {opcoesForm.responsavel.map((op) => (
                <option key={op.value} value={op.value}>
                  {op.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">
              Revisão Atual (R00–R09)
            </label>
            <select
              name="revisao"
              value={revisao}
              onChange={(e) => setRevisao(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-600 focus:outline-none"
            >
              {opcoesForm.revisao.map((op) => (
                <option key={op.value} value={op.value}>
                  {op.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div>
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
          Enviar / Substituir Arquivos Principais
        </h3>
        <div className={`grid grid-cols-1 gap-3 ${doc.eh_desenho_tecnico ? '' : 'sm:grid-cols-2'}`}>
          <div>
            <label className="mb-1 block text-xs font-semibold text-emerald-700">
              Arquivo <strong>PDF</strong> (.pdf)
            </label>
            <input
              type="file"
              name="upload_pdf"
              accept=".pdf"
              className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-slate-700 hover:file:bg-slate-200"
            />
            <p className="mt-1 text-[11px] text-slate-400">
              Aceita <code>-RXX</code>, <code>=X</code> ou <code>-X</code> — salvo sempre como{' '}
              <code className="font-mono">{doc.nome_arquivo_padrao}.pdf</code>
            </p>
          </div>

          {doc.eh_desenho_tecnico ? (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-blue-700">
                  Caminho do <strong>Modelo 3D</strong> (SolidWorks — <code>.SLDPRT</code> /{' '}
                  <code>.SLDASM</code>)
                </label>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    disabled={carregandoExplorer === 'modelo_3d'}
                    onClick={() => abrirExplorerCad('modelo_3d')}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    {carregandoExplorer === 'modelo_3d'
                      ? 'Carregando...'
                      : 'Escolher no Explorer...'}
                  </button>
                  <input
                    type="text"
                    name="caminho_modelo_3d"
                    value={caminhoModelo3d}
                    onChange={(e) => setCaminhoModelo3d(e.target.value)}
                    placeholder="Ex.: K:\Engenharia\...\DT.2788.002.001.SLDPRT"
                    className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs focus:border-blue-600 focus:outline-none"
                  />
                  <button
                    type="button"
                    title="Limpar caminho"
                    onClick={() => setCaminhoModelo3d('')}
                    className="rounded-xl border border-slate-200 px-2.5 text-slate-500 hover:bg-slate-100"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-blue-700">
                  Caminho do <strong>Detalhamento 2D</strong> (SolidWorks — <code>.SLDDRW</code>)
                </label>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    disabled={carregandoExplorer === 'detalhamento_2d'}
                    onClick={() => abrirExplorerCad('detalhamento_2d')}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-blue-300 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    {carregandoExplorer === 'detalhamento_2d'
                      ? 'Carregando...'
                      : 'Escolher no Explorer...'}
                  </button>
                  <input
                    type="text"
                    name="caminho_detalhamento_2d"
                    value={caminhoDetalhamento2d}
                    onChange={(e) => setCaminhoDetalhamento2d(e.target.value)}
                    placeholder="Ex.: K:\Engenharia\...\DT.2788.002.001.SLDDRW"
                    className="min-w-0 flex-1 rounded-xl border border-slate-300 px-3 py-2 font-mono text-xs focus:border-blue-600 focus:outline-none"
                  />
                  <button
                    type="button"
                    title="Limpar caminho"
                    onClick={() => setCaminhoDetalhamento2d('')}
                    className="rounded-xl border border-slate-200 px-2.5 text-slate-500 hover:bg-slate-100"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div>
              <label className="mb-1 block text-xs font-semibold text-blue-700">
                Arquivo <strong>Editável</strong> ({doc.tipo_documento_display})
              </label>
              <input
                type="file"
                name="upload_editavel"
                accept={opcoesForm.extensoes_editaveis.join(',')}
                className="block w-full rounded-xl border border-slate-300 bg-white text-xs text-slate-600 file:mr-3 file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-slate-700 hover:file:bg-slate-200"
              />
              <p className="mt-1 text-[11px] text-slate-400">
                Padrão: <code className="font-mono">{doc.codigo_completo}.ext</code>
              </p>
            </div>
          )}
        </div>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between gap-2">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Adicionar Arquivos Adicionais (Adendos)
          </h3>
          <button
            type="button"
            onClick={adicionarLinhaAdendo}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-100"
          >
            <Plus className="h-3.5 w-3.5" />
            Adicionar Adendo
          </button>
        </div>
        <p className="mb-2.5 text-xs text-slate-500">
          Anexe quantos adendos precisar (DXF de corte, cotação, modelo STEP, etc.). É{' '}
          <strong>obrigatório</strong> indicar a finalidade — a subpasta será criada automaticamente
          em <code className="font-mono text-slate-700">{doc.nome_pasta_tipo_documento}\</code>.
        </p>

        <div className="space-y-2">
          {novosAdendos.map((ad) => {
            const pastaDest = ad.finalidade
              ? opcoesForm.pasta_por_finalidade[ad.finalidade] || ad.finalidade
              : ''
            return (
              <div key={ad.idx} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-12">
                  <div className="sm:col-span-4">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Finalidade *
                    </label>
                    <select
                      name={`adicional_finalidade_${ad.idx}`}
                      value={ad.finalidade}
                      onChange={(e) =>
                        setNovosAdendos((prev) =>
                          prev.map((r) =>
                            r.idx === ad.idx ? { ...r, finalidade: e.target.value } : r,
                          ),
                        )
                      }
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="">Selecione a finalidade *</option>
                      {opcoesForm.finalidades.map((f) => (
                        <option key={f.value} value={f.value}>
                          {f.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="sm:col-span-5">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Arquivo
                    </label>
                    <input
                      type="file"
                      name={`adicional_arquivo_${ad.idx}`}
                      onChange={(e) =>
                        setNovosAdendos((prev) =>
                          prev.map((r) =>
                            r.idx === ad.idx
                              ? { ...r, temArquivo: Boolean(e.target.files?.length) }
                              : r,
                          ),
                        )
                      }
                      className="block w-full rounded-lg border border-slate-300 bg-white text-xs text-slate-600 file:mr-2 file:border-0 file:bg-slate-100 file:px-2.5 file:py-1.5 file:text-xs file:font-semibold"
                    />
                  </div>
                  <div className="sm:col-span-2">
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      Observação
                    </label>
                    <input
                      type="text"
                      name={`adicional_descricao_${ad.idx}`}
                      value={ad.descricao}
                      placeholder="Opcional"
                      onChange={(e) =>
                        setNovosAdendos((prev) =>
                          prev.map((r) =>
                            r.idx === ad.idx ? { ...r, descricao: e.target.value } : r,
                          ),
                        )
                      }
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    />
                  </div>
                  <div className="flex justify-end sm:col-span-1">
                    <button
                      type="button"
                      onClick={() =>
                        setNovosAdendos((prev) => prev.filter((r) => r.idx !== ad.idx))
                      }
                      className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                      title="Remover linha"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                <div className="mt-1.5 text-[11px] text-slate-400">
                  Destino:{' '}
                  <code className="font-mono text-slate-600">
                    {doc.nome_pasta_tipo_documento}\{pastaDest || '<selecione a finalidade>'}\
                  </code>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
        <a
          href={urls.voltar_os}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-bold text-slate-700 hover:bg-slate-50"
        >
          <ArrowLeft className="h-4 w-4" />
          Voltar
        </a>
        <button
          type="submit"
          className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-blue-700"
        >
          <Save className="h-4 w-4" />
          Salvar Alterações
        </button>
      </div>
    </form>
  )
}
