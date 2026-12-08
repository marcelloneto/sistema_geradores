import React from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  FolderOpen,
  Layers,
  Users,
} from 'lucide-react'
import { EtapaDadosOs } from './EtapaDadosOs'
import { EtapaHierarquiaDocs } from './EtapaHierarquiaDocs'
import { EtapaResponsaveisDocs } from './EtapaResponsaveisDocs'
import { EtapaRevisaoOs } from './EtapaRevisaoOs'
import type { FormOsInitialData } from './types'
import { useFormOs } from './useFormOs'

interface Props {
  initialData: FormOsInitialData
}

export const OrganizadorFormOsApp: React.FC<Props> = ({ initialData }) => {
  const vm = useFormOs(initialData)

  const etapasMeta: Array<{ num: 1 | 2 | 3 | 4; titulo: string; icon: React.ReactNode }> = [
    { num: 1, titulo: 'Dados da OS', icon: <FolderOpen className="h-4 w-4" /> },
    { num: 2, titulo: 'Hierarquia & Docs', icon: <Layers className="h-4 w-4" /> },
    { num: 3, titulo: 'Responsáveis', icon: <Users className="h-4 w-4" /> },
    { num: 4, titulo: 'Revisão e Finalizar', icon: <ClipboardCheck className="h-4 w-4" /> },
  ]

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 pb-12">
      <header className="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white pt-8 pb-20 px-4">
        <div className="max-w-4xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-sky-400/15 border border-sky-400/35 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-200 mb-2">
              <FolderOpen className="h-3.5 w-3.5" /> Organizador de Projetos
            </div>
            <h1 className="text-2xl font-bold tracking-tight">{initialData.titulo}</h1>
            <p className="text-sm text-slate-300 mt-1">{initialData.subtitulo}</p>
          </div>
          <a
            href={initialData.voltar_url}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/25 bg-white/10 hover:bg-white/20 px-3.5 py-2 text-sm font-semibold text-white transition"
          >
            <ArrowLeft className="h-4 w-4" /> Voltar
          </a>
        </div>
      </header>

      <main className="max-w-4xl mx-auto -mt-12 px-4">
        <div className="bg-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
          <form
            ref={vm.formRef}
            method="post"
            action={initialData.post_url}
            onKeyDown={vm.handleFormKeyDown}
            onSubmit={vm.handleFormSubmit}
            className="p-6 md:p-8"
            noValidate
          >
            <input type="hidden" name="csrfmiddlewaretoken" value={initialData.csrf_token} />
            <input type="hidden" name="ordem_cadastros" value={vm.ordemCadastrosId} />
            <input type="hidden" name="usina" value={vm.usinaId} />
            <input type="hidden" name="modelo_codigo" value={vm.modeloCodigo} />
            <input type="hidden" name="descricao" value={vm.descricao} />
            <input type="hidden" name="criado_por" value={vm.criadoPor} />
            <input type="hidden" name="hierarquia_os_payload" value={vm.hierarquiaPayloadJson} />
            <input type="hidden" name="responsaveis_docs_payload" value={vm.responsaveisPayloadJson} />
            <input type="hidden" name="disciplinas_docs_payload" value={vm.disciplinasPayloadJson} />
            {vm.hierarquia.length === 0 &&
              vm.docsPadraoSemArvore.map((cod) => (
                <input key={cod} type="hidden" name="documentos_iniciais" value={cod} />
              ))}

            {(initialData.erros.length > 0 || vm.erroLocal) && (
              <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 space-y-1">
                <div className="flex items-center gap-2 font-semibold">
                  <AlertTriangle className="h-4 w-4 shrink-0" /> Verifique os dados antes de prosseguir:
                </div>
                {vm.erroLocal && <div>• {vm.erroLocal}</div>}
                {initialData.erros.map((err, i) => (
                  <div key={i}>• {err}</div>
                ))}
              </div>
            )}

            <nav className="grid grid-cols-2 md:grid-cols-4 gap-2 pb-5 mb-6 border-b border-slate-200">
              {etapasMeta.map((st) => {
                const active = vm.etapa === st.num
                const done = vm.etapa > st.num
                return (
                  <button
                    key={st.num}
                    type="button"
                    onClick={() => vm.irParaEtapa(st.num)}
                    className={`flex items-center gap-2 rounded-xl border px-3 py-2.5 text-left text-xs font-bold transition cursor-pointer ${
                      active
                        ? 'border-blue-600 bg-blue-600 text-white shadow-sm'
                        : done
                          ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                          : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-blue-50 hover:border-blue-300'
                    }`}
                  >
                    <span
                      className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-extrabold ${
                        active
                          ? 'bg-white/20 text-white'
                          : done
                            ? 'bg-emerald-200 text-emerald-900'
                            : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {st.num}
                    </span>
                    <span className="truncate">{st.titulo}</span>
                  </button>
                )
              })}
            </nav>

            {vm.etapa === 1 && (
              <EtapaDadosOs
                initialData={initialData}
                ordemCadastrosId={vm.ordemCadastrosId}
                osSelecionada={vm.osSelecionada}
                usinasEscopo={vm.usinasEscopo}
                usinaId={vm.usinaId}
                setUsinaId={vm.setUsinaId}
                modeloCodigo={vm.modeloCodigo}
                ehModelo2={vm.ehModelo2}
                descricao={vm.descricao}
                setDescricao={vm.setDescricao}
                criadoPor={vm.criadoPor}
                setCriadoPor={vm.setCriadoPor}
                onTrocarOs={vm.handleTrocarOs}
                onTrocarModelo={vm.handleTrocarModelo}
              />
            )}

            {vm.etapa === 2 && (
              <EtapaHierarquiaDocs
                initialData={initialData}
                ehModelo2={vm.ehModelo2}
                hierarquia={vm.hierarquia}
                totalItens={vm.totalItens}
                tiposLoteItens={vm.tiposLoteItens}
                setTiposLoteItens={vm.setTiposLoteItens}
                docsPadraoSemArvore={vm.docsPadraoSemArvore}
                setDocsPadraoSemArvore={vm.setDocsPadraoSemArvore}
                adicionarConjunto={vm.adicionarConjunto}
                removerConjunto={vm.removerConjunto}
                atualizarConjunto={vm.atualizarConjunto}
                adicionarSubconjunto={vm.adicionarSubconjunto}
                removerSubconjunto={vm.removerSubconjunto}
                atualizarSubconjunto={vm.atualizarSubconjunto}
                adicionarItemM2={vm.adicionarItemM2}
                removerItemM2={vm.removerItemM2}
                atualizarItemM2={vm.atualizarItemM2}
                adicionarItemM1={vm.adicionarItemM1}
                removerItemM1={vm.removerItemM1}
                atualizarItemM1={vm.atualizarItemM1}
                aplicarTiposATodosItens={vm.aplicarTiposATodosItens}
              />
            )}

            {vm.etapa === 3 && (
              <EtapaResponsaveisDocs
                initialData={initialData}
                ehModelo2={vm.ehModelo2}
                documentosPrevistos={vm.documentosPrevistos}
                documentosFiltrados={vm.documentosFiltrados}
                opcoesFiltroTipo={vm.opcoesFiltroTipo}
                opcoesFiltroEscopo={vm.opcoesFiltroEscopo}
                filtroTipoDoc={vm.filtroTipoDoc}
                setFiltroTipoDoc={vm.setFiltroTipoDoc}
                filtroEscopo={vm.filtroEscopo}
                setFiltroEscopo={vm.setFiltroEscopo}
                temFiltroAtivo={vm.temFiltroAtivo}
                todosVisiveisSelecionados={vm.todosVisiveisSelecionados}
                toggleSelecionarTodos={vm.toggleSelecionarTodos}
                discLoteSel={vm.discLoteSel}
                setDiscLoteSel={vm.setDiscLoteSel}
                respLoteSel={vm.respLoteSel}
                setRespLoteSel={vm.setRespLoteSel}
                aplicarResponsavelSelecionados={vm.aplicarResponsavelSelecionados}
                aplicarResponsavelTodos={vm.aplicarResponsavelTodos}
                aplicarResponsavelAoTipo={vm.aplicarResponsavelAoTipo}
                aplicarResponsavelAoEscopo={vm.aplicarResponsavelAoEscopo}
                docsSelecionadosLote={vm.docsSelecionadosLote}
                setDocsSelecionadosLote={vm.setDocsSelecionadosLote}
                disciplinasDocs={vm.disciplinasDocs}
                setDisciplinasDocs={vm.setDisciplinasDocs}
                responsaveisDocs={vm.responsaveisDocs}
                setResponsaveisDocs={vm.setResponsaveisDocs}
              />
            )}

            {vm.etapa === 4 && (
              <EtapaRevisaoOs
                osSelecionada={vm.osSelecionada}
                ehModelo2={vm.ehModelo2}
                totalConjuntos={vm.hierarquia.length}
                totalSubconjuntos={vm.totalSubconjuntos}
                totalItens={vm.totalItens}
                documentosPrevistos={vm.documentosPrevistos}
                totalComResponsavel={vm.totalComResponsavel}
                disciplinasDocs={vm.disciplinasDocs}
                responsaveisDocs={vm.responsaveisDocs}
              />
            )}

            <div className="mt-6 pt-4 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <a
                  href={initialData.voltar_url}
                  className="rounded-xl border border-slate-300 bg-white hover:bg-slate-50 px-4 py-2 text-sm font-semibold text-slate-700 transition"
                >
                  Cancelar
                </a>
                {vm.etapa > 1 && (
                  <button
                    type="button"
                    onClick={() => vm.irParaEtapa((vm.etapa - 1) as 1 | 2 | 3 | 4)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-blue-600 bg-white hover:bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 transition cursor-pointer"
                  >
                    <ArrowLeft className="h-4 w-4" /> Voltar
                  </button>
                )}
              </div>

              <div className="flex items-center gap-2">
                {vm.etapa < 4 ? (
                  <button
                    type="button"
                    onClick={() => vm.irParaEtapa((vm.etapa + 1) as 1 | 2 | 3 | 4)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 px-5 py-2 text-sm font-bold text-white shadow-sm transition cursor-pointer"
                  >
                    Avançar <ArrowRight className="h-4 w-4" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={vm.submitting}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 px-5 py-2 text-sm font-bold text-white shadow-sm transition cursor-pointer"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    {vm.submitting ? 'Criando OS...' : 'Finalizar e Criar OS'}
                  </button>
                )}
              </div>
            </div>
          </form>
        </div>
      </main>
    </div>
  )
}
