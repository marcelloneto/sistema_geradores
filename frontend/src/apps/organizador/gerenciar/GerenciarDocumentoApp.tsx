import { AlertTriangle, ArrowLeft, FileCode2 } from 'lucide-react'
import { ExplorerCadModal } from './ExplorerCadModal'
import { ListaMaterialModal } from './ListaMaterialModal'
import { ListaMaterialSidebar } from './ListaMaterialSidebar'
import { AdendosSalvosCard } from './documento/AdendosSalvosCard'
import { ArquivosPrincipaisCard } from './documento/ArquivosPrincipaisCard'
import { FormularioEnvioDocumento } from './documento/FormularioEnvioDocumento'
import { HistoricoLateral } from './documento/HistoricoLateral'
import { useGerenciarDocumento } from './documento/useGerenciarDocumento'
import type { GerenciarDocumentoInitialData } from './types'

interface Props {
  initialData: GerenciarDocumentoInitialData
}

export function GerenciarDocumentoApp({ initialData }: Props) {
  const { doc, opcoes_form, arquivos_adicionais, lm_salva, historico, urls } = initialData
  const vm = useGerenciarDocumento(initialData)

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <header className="bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 text-white">
        <div className="mx-auto max-w-[1760px] px-4 py-5 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="mb-1 inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-200">
                <span>OS {doc.os_numero}</span>
                <span>•</span>
                <span>{doc.tipo_documento_display}</span>
              </div>
              <h1 className="flex items-center gap-2.5 text-xl font-bold tracking-tight sm:text-2xl">
                <FileCode2 className="h-6 w-6 text-indigo-400" />
                Gerenciar Arquivos e Status:{' '}
                <span className="font-mono">{doc.codigo_completo}</span>
              </h1>
            </div>

            <a
              href={urls.voltar_os}
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
            >
              <ArrowLeft className="h-4 w-4" />
              {initialData.consulta_global ? 'Voltar à consulta' : `Voltar para OS ${doc.os_numero}`}
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1760px] px-4 py-6 sm:px-6">
        <div className="grid grid-cols-1 items-start gap-5 xl:grid-cols-12">
          {doc.eh_desenho_tecnico ? (
            <aside className="xl:col-span-3">
              <ListaMaterialSidebar
                formato={lm_salva.formato}
                tipoDisplay={lm_salva.tipo_display}
                itens={lm_salva.itens}
                temPdf={Boolean(doc.nome_arquivo_pdf_atual)}
                onAbrirModal={vm.abrirModalLm}
              />
            </aside>
          ) : (
            <div className="hidden xl:col-span-2 xl:block" />
          )}

          <section className={doc.eh_desenho_tecnico ? 'xl:col-span-6' : 'xl:col-span-7'}>
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-200 bg-slate-50/70 px-5 py-3.5">
                <h2 className="text-sm font-bold text-slate-800">
                  Arquivos, Metadados e Revisão — {doc.codigo_completo}
                </h2>
              </div>

              <div className="space-y-6 p-5">
                <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs leading-relaxed text-amber-950">
                  <div className="font-bold">Padrão de Armazenamento e Nomenclatura:</div>
                  <div className="mt-1">
                    • <strong>PDF (todo item):</strong>{' '}
                    <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-rose-600">
                      {doc.nome_arquivo_padrao}.pdf
                    </code>
                  </div>
                  {doc.eh_desenho_tecnico ? (
                    <div className="mt-1">
                      • <strong>Modelo 3D &amp; Detalhamento 2D (SolidWorks):</strong> armazenados{' '}
                      <strong>apenas como caminho</strong> da pasta original, preservando vínculos no SolidWorks.{' '}
                      <a
                        href={urls.baixar_instalador_solidworks}
                        className="font-semibold text-indigo-700 underline hover:text-indigo-900"
                      >
                        Baixar abridor SolidWorks (.bat)
                      </a>
                    </div>
                  ) : (
                    <div className="mt-1">
                      • <strong>Editável ({doc.tipo_documento_display}):</strong>{' '}
                      <code className="rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
                        {doc.codigo_completo}.ext
                      </code>
                      {opcoes_form.extensoes_editaveis.length > 0 && (
                        <span className="ml-1 text-slate-500">
                          (aceitos: {opcoes_form.extensoes_editaveis.join(', ')})
                        </span>
                      )}
                    </div>
                  )}
                  <div className="mt-1">
                    • <strong>Arquivos Adicionais (Adendos):</strong> salvos na subpasta da finalidade dentro de{' '}
                    <code className="break-all rounded border border-amber-200 bg-white px-1.5 py-0.5 font-mono text-slate-800">
                      {doc.caminho_pasta}\&lt;Finalidade&gt;\
                    </code>
                  </div>
                </div>

                {vm.erroForm && (
                  <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-700">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{vm.erroForm}</span>
                  </div>
                )}

                <ArquivosPrincipaisCard
                  doc={doc}
                  urls={urls}
                  onAbrirModalLm={vm.abrirModalLm}
                  onAbrirArquivoCad={vm.abrirArquivoCad}
                  onCopiarCaminho={vm.copiarCaminho}
                />

                <AdendosSalvosCard
                  nomePastaTipoDocumento={doc.nome_pasta_tipo_documento}
                  arquivosAdicionais={arquivos_adicionais}
                  csrfToken={vm.csrfToken}
                />

                <FormularioEnvioDocumento
                  doc={doc}
                  opcoesForm={opcoes_form}
                  urls={urls}
                  csrfToken={vm.csrfToken}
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
                  carregandoExplorer={vm.carregandoExplorer}
                  abrirExplorerCad={vm.abrirExplorerCad}
                  novosAdendos={vm.novosAdendos}
                  setNovosAdendos={vm.setNovosAdendos}
                  adicionarLinhaAdendo={vm.adicionarLinhaAdendo}
                  onSubmit={vm.handleSubmitForm}
                />
              </div>
            </div>
          </section>

          <aside className="xl:col-span-3">
            <HistoricoLateral
              historico={historico}
              aberto={vm.historicoAberto}
              onToggle={() => vm.setHistoricoAberto((v) => !v)}
            />
          </aside>
        </div>
      </main>

      <ExplorerCadModal
        aberto={vm.explorerState.aberto}
        tipo={vm.explorerState.tipo}
        pastaInicial={vm.explorerState.pastaInicial}
        urlExplorar={urls.explorar_pasta_cad}
        onSelecionar={(caminho) => {
          if (vm.explorerState.tipo === 'modelo_3d') vm.setCaminhoModelo3d(caminho)
          else vm.setCaminhoDetalhamento2d(caminho)
          vm.setExplorerState((prev) => ({ ...prev, aberto: false }))
          vm.setToast("Caminho coletado! Clique em 'Salvar Alterações' para gravar.")
        }}
        onFechar={() => vm.setExplorerState((prev) => ({ ...prev, aberto: false }))}
      />

      {doc.eh_desenho_tecnico && (
        <ListaMaterialModal
          aberto={vm.lmModalAberto}
          executarAoAbrir={vm.lmExecutarAoAbrir}
          codigoDocumento={doc.codigo_completo}
          lmSalva={{
            formato: lm_salva.formato,
            tipo_desenho: lm_salva.tipo_desenho,
            itens: lm_salva.itens,
          }}
          ligasChoices={opcoes_form.ligas_metalicas}
          tiposFixadorChoices={opcoes_form.tipos_fixador}
          subtiposTransmissaoChoices={opcoes_form.subtipos_transmissao}
          urls={{
            extrair_lm_pdf: urls.extrair_lm_pdf,
            salvar_lm_pdf: urls.salvar_lm_pdf,
            buscar_materiais_catalogo: urls.buscar_materiais_catalogo,
            criar_material_rapido: urls.criar_material_rapido,
          }}
          csrfToken={vm.csrfToken}
          onToast={(msg) => vm.setToast(msg)}
          onFechar={() => vm.setLmModalAberto(false)}
        />
      )}

      {vm.toast && (
        <div className="fixed bottom-5 right-5 z-[80]">
          <div className="rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-lg">
            {vm.toast}
          </div>
        </div>
      )}
    </div>
  )
}
