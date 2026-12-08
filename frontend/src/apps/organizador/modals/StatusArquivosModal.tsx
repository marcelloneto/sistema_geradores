import React from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  FileCode2,
  Files,
  History,
  Layers,
  Loader2,
  Settings,
  X,
} from 'lucide-react'
import { ExplorerCadModal } from '../gerenciar/ExplorerCadModal'
import { ListaMaterialModal } from '../gerenciar/ListaMaterialModal'
import type { ConjuntoNode } from '../types'
import { AbaAcoes } from './status_arquivos/AbaAcoes'
import { AbaArquivosCadastrados } from './status_arquivos/AbaArquivosCadastrados'
import { AbaHistorico } from './status_arquivos/AbaHistorico'
import { AbaListaMateriais } from './status_arquivos/AbaListaMateriais'
import type { AbaModal } from './status_arquivos/types'
import { useStatusArquivos } from './status_arquivos/useStatusArquivos'

interface Props {
  gerenciarUrl: string | null
  csrfToken: string
  onFechar: () => void
  onAtualizarArvore: (conjuntos: ConjuntoNode[], toastMsg?: string) => void
  onNavegarDocumento?: (novaUrl: string) => void
}

export const StatusArquivosModal: React.FC<Props> = ({
  gerenciarUrl,
  csrfToken,
  onFechar,
  onAtualizarArvore,
  onNavegarDocumento,
}) => {
  const vm = useStatusArquivos({
    gerenciarUrl,
    csrfToken,
    onAtualizarArvore,
    onNavegarDocumento,
  })

  if (!gerenciarUrl) return null

  const { data } = vm

  const abas: Array<{ id: AbaModal; label: string; icon: React.ReactNode; badge?: number }> = [
    { id: 'acoes', label: 'Ações', icon: <Settings className="h-3.5 w-3.5" /> },
    {
      id: 'historico',
      label: 'Histórico',
      icon: <History className="h-3.5 w-3.5" />,
      badge: data?.historico.length,
    },
    {
      id: 'arquivos',
      label: 'Documentos cadastrados',
      icon: <Files className="h-3.5 w-3.5" />,
      badge: data
        ? (data.doc.nome_arquivo_pdf_atual ? 1 : 0) +
          (data.doc.eh_desenho_tecnico
            ? (data.doc.caminho_modelo_3d ? 1 : 0) + (data.doc.caminho_detalhamento_2d ? 1 : 0)
            : data.doc.nome_arquivo_editavel_atual
              ? 1
              : 0) +
          data.arquivos_adicionais.length
        : undefined,
    },
    ...(data?.doc.eh_desenho_tecnico
      ? [
          {
            id: 'lm' as AbaModal,
            label: 'Lista de materiais',
            icon: <Layers className="h-3.5 w-3.5" />,
            badge: data.lm_salva.itens.length,
          },
        ]
      : []),
  ]

  return (
    <>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/65 p-3 backdrop-blur-xs sm:p-5"
        onClick={() => !vm.salvando && onFechar()}
      >
        <div
          className="flex h-[88vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-2xl"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Barra superior estilo navegador */}
          <div className="bg-slate-900 px-5 pt-4 text-white">
            <div className="flex items-start justify-between gap-3 pb-3">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-indigo-300">
                  <span>Status &amp; Arquivos</span>
                  {data && (
                    <>
                      <span>•</span>
                      <span>{data.doc.tipo_documento_display}</span>
                      <span>•</span>
                      <span className="rounded bg-indigo-500/30 px-1.5 py-0.5 font-mono text-white">
                        {data.doc.revisao}
                      </span>
                    </>
                  )}
                </div>
                <h2 className="mt-1 flex items-center gap-2 truncate text-lg font-bold">
                  {vm.historicoNav.length > 0 && (
                    <button
                      type="button"
                      onClick={vm.voltarDocumentoAnterior}
                      title={`Voltar para ${vm.historicoNav[vm.historicoNav.length - 1].codigo}`}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-white/20 bg-white/10 px-2 py-1 text-xs font-semibold text-white hover:bg-white/20 cursor-pointer"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      {vm.historicoNav[vm.historicoNav.length - 1].codigo}
                    </button>
                  )}
                  <FileCode2 className="h-5 w-5 shrink-0 text-indigo-400" />
                  <span className="font-mono">{data?.doc.codigo_completo || 'Carregando...'}</span>
                </h2>
              </div>
              <button
                type="button"
                onClick={onFechar}
                className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="flex items-end gap-1 overflow-x-auto">
              {abas.map((aba) => {
                const ativa = vm.abaAtiva === aba.id
                return (
                  <button
                    key={aba.id}
                    type="button"
                    onClick={() => vm.setAbaAtiva(aba.id)}
                    className={`inline-flex shrink-0 items-center gap-2 rounded-t-xl px-4 py-2.5 text-xs font-bold transition cursor-pointer ${
                      ativa
                        ? 'bg-white text-slate-900 shadow-sm'
                        : 'bg-slate-800/80 text-slate-300 hover:bg-slate-700 hover:text-white'
                    }`}
                  >
                    {aba.icon}
                    <span>{aba.label}</span>
                    {aba.badge !== undefined && (
                      <span
                        className={`rounded-full px-1.5 py-0.2 text-[10px] font-extrabold ${
                          ativa ? 'bg-blue-100 text-blue-700' : 'bg-white/10 text-slate-200'
                        }`}
                      >
                        {aba.badge}
                      </span>
                    )}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Conteúdo das Abas (todas mantidas montadas para preservar estado ao alternar) */}
          <div className="flex-1 overflow-y-auto bg-white p-5">
            {vm.toastLocal && (
              <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
                {vm.toastLocal}
              </div>
            )}
            {vm.erro && (
              <div className="mb-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{vm.erro}</span>
              </div>
            )}

            {vm.carregando || !data ? (
              <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
                <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
                Carregando documento...
              </div>
            ) : (
              <>
                <AbaAcoes
                  ativa={vm.abaAtiva === 'acoes'}
                  data={data}
                  status={vm.status}
                  setStatus={vm.setStatus}
                  responsavel={vm.responsavel}
                  setResponsavel={vm.setResponsavel}
                  revisao={vm.revisao}
                  setRevisao={vm.setRevisao}
                  caminhoModelo3d={vm.caminhoModelo3d}
                  setCaminhoModelo3d={vm.setCaminhoModelo3d}
                  caminhoDetalhamento2d={vm.caminhoDetalhamento2d}
                  setCaminhoDetalhamento2d={vm.setCaminhoDetalhamento2d}
                  pdfFile={vm.pdfFile}
                  setPdfFile={vm.setPdfFile}
                  setEditavelFile={vm.setEditavelFile}
                  novosAdendos={vm.novosAdendos}
                  setNovosAdendos={vm.setNovosAdendos}
                  adicionarNovoAdendo={vm.adicionarNovoAdendo}
                  carregandoExplorer={vm.carregandoExplorer}
                  abrirExplorerCad={vm.abrirExplorerCad}
                  abrirArquivoCad={vm.abrirArquivoCad}
                  salvando={vm.salvando}
                  onSubmit={vm.handleSalvarAcoes}
                />

                <AbaHistorico ativa={vm.abaAtiva === 'historico'} historico={data.historico} />

                <AbaArquivosCadastrados
                  ativa={vm.abaAtiva === 'arquivos'}
                  data={data}
                  desanexandoPdf={vm.desanexandoPdf}
                  desanexandoEditavel={vm.desanexandoEditavel}
                  abrirArquivoCad={vm.abrirArquivoCad}
                  copiarCaminho={vm.copiarCaminho}
                  onDesanexarPdf={vm.handleDesanexarPdf}
                  onDesanexarEditavel={vm.handleDesanexarEditavel}
                  onRemoverAdendo={vm.handleRemoverAdendo}
                />

                <AbaListaMateriais
                  ativa={vm.abaAtiva === 'lm'}
                  data={data}
                  visaoLm={vm.visaoLm}
                  setVisaoLm={vm.setVisaoLm}
                  catsRecolhidas={vm.catsRecolhidas}
                  setCatsRecolhidas={vm.setCatsRecolhidas}
                  onExtrairPdf={() => {
                    vm.setLmExecutarAoAbrir(true)
                    vm.setLmModalAberto(true)
                  }}
                  onEditarLm={() => {
                    vm.setLmExecutarAoAbrir(false)
                    vm.setLmModalAberto(true)
                  }}
                  onNavegarDocumento={onNavegarDocumento}
                  abrirDocumentoReferenciado={vm.abrirDocumentoReferenciado}
                />
              </>
            )}
          </div>
        </div>
      </div>

      {data && (
        <ExplorerCadModal
          aberto={vm.explorerState.aberto}
          tipo={vm.explorerState.tipo}
          pastaInicial={vm.explorerState.pastaInicial}
          urlExplorar={data.urls.explorar_pasta_cad}
          onSelecionar={(caminho) => {
            if (vm.explorerState.tipo === 'modelo_3d') vm.setCaminhoModelo3d(caminho)
            else vm.setCaminhoDetalhamento2d(caminho)
          }}
          onFechar={() => vm.setExplorerState((prev) => ({ ...prev, aberto: false }))}
        />
      )}

      {data && data.doc.eh_desenho_tecnico && (
        <ListaMaterialModal
          aberto={vm.lmModalAberto}
          executarAoAbrir={vm.lmExecutarAoAbrir}
          codigoDocumento={data.doc.codigo_completo}
          lmSalva={{
            formato: data.lm_salva.formato,
            tipo_desenho: data.lm_salva.tipo_desenho,
            itens: data.lm_salva.itens,
          }}
          ligasChoices={data.opcoes_form.ligas_metalicas}
          tiposFixadorChoices={data.opcoes_form.tipos_fixador}
          subtiposTransmissaoChoices={data.opcoes_form.subtipos_transmissao}
          urls={{
            extrair_lm_pdf: data.urls.extrair_lm_pdf,
            salvar_lm_pdf: data.urls.salvar_lm_pdf,
            buscar_materiais_catalogo: data.urls.buscar_materiais_catalogo,
            criar_material_rapido: data.urls.criar_material_rapido,
          }}
          csrfToken={vm.token}
          onToast={(msg) => vm.setToastLocal(msg)}
          onFechar={() => vm.setLmModalAberto(false)}
          onSalvo={async () => {
            if (gerenciarUrl) await vm.carregarDados(gerenciarUrl, true)
            vm.setToastLocal('Lista de materiais salva com sucesso!')
          }}
        />
      )}
    </>
  )
}
