import React from 'react'
import { GitBranch, Layers, Package, Sparkles } from 'lucide-react'
import { CATEGORIAS_LM_CONFIG, type GerenciarDocumentoInitialData } from '../../gerenciar/types'
import { LmVisaoConsolidada } from './LmVisaoConsolidada'
import { LmVisaoDireta } from './LmVisaoDireta'
import { LmVisaoSubmontagens } from './LmVisaoSubmontagens'
import type { VisaoLm } from './types'

interface Props {
  ativa: boolean
  data: GerenciarDocumentoInitialData
  visaoLm: VisaoLm
  setVisaoLm: (v: VisaoLm) => void
  catsRecolhidas: Record<string, boolean>
  setCatsRecolhidas: React.Dispatch<React.SetStateAction<Record<string, boolean>>>
  onExtrairPdf: () => void
  onEditarLm: () => void
  onNavegarDocumento?: (novaUrl: string) => void
  abrirDocumentoReferenciado: (novaUrl: string) => void
}

export const AbaListaMateriais: React.FC<Props> = ({
  ativa,
  data,
  visaoLm,
  setVisaoLm,
  catsRecolhidas,
  setCatsRecolhidas,
  onExtrairPdf,
  onEditarLm,
  onNavegarDocumento,
  abrirDocumentoReferenciado,
}) => {
  if (!data.doc.eh_desenho_tecnico) return null

  const itensDiretos = data.lm_salva.itens_diretos ?? data.lm_salva.itens
  const itensConsolidados = data.lm_salva.itens_consolidados ?? []
  const submontagensArvore = data.lm_salva.submontagens_arvore ?? []
  const resumo = data.lm_salva.resumo_explosao
  const pendentesSub =
    resumo?.submontagens_pendentes ?? submontagensArvore.filter((s) => !s.tem_lm).length

  const toggleCardCat = (chave: string) => {
    setCatsRecolhidas((prev) => ({ ...prev, [chave]: !prev[chave] }))
  }

  const chavesVisiveis =
    visaoLm === 'consolidado'
      ? CATEGORIAS_LM_CONFIG.filter((c) =>
          itensConsolidados.some((it) => it.categoria_item === c.codigo),
        ).map((c) => `consolidado:${c.codigo}`)
      : visaoLm === 'direto'
        ? CATEGORIAS_LM_CONFIG.filter((c) =>
            itensDiretos.some((it) => it.categoria_item === c.codigo),
          ).map((c) => `direto:${c.codigo}`)
        : submontagensArvore.length > 0
          ? ['submontagens:arvore']
          : []

  const todosRecolhidos =
    chavesVisiveis.length > 0 && chavesVisiveis.every((k) => Boolean(catsRecolhidas[k]))

  const toggleTodosCards = () => {
    const proximoEstado = !todosRecolhidos
    setCatsRecolhidas((prev) => {
      const next = { ...prev }
      chavesVisiveis.forEach((k) => {
        next[k] = proximoEstado
      })
      return next
    })
  }

  return (
    <div className={ativa ? 'space-y-4' : 'hidden'}>
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3.5">
        <div className="text-xs text-indigo-950">
          <div className="font-bold">
            Lista de Materiais ({itensDiretos.length} direto(s)
            {submontagensArvore.length > 0 ? ` • ${itensConsolidados.length} consolidado(s)` : ''})
          </div>
          {data.lm_salva.formato && (
            <div className="mt-0.5 text-[11px] text-indigo-700">
              Formato: {data.lm_salva.formato} • {data.lm_salva.tipo_display}
            </div>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {data.doc.nome_arquivo_pdf_atual && (
            <button
              type="button"
              onClick={onExtrairPdf}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-700"
            >
              <Sparkles className="h-3.5 w-3.5" /> Extrair do PDF (IA)
            </button>
          )}
          <button
            type="button"
            onClick={onEditarLm}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-600 bg-white px-3 py-1.5 text-xs font-bold text-indigo-700 hover:bg-indigo-50"
          >
            Editar / Salvar LM
          </button>
        </div>
      </div>

      {itensDiretos.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-10 text-center text-xs text-slate-500">
          Nenhum item de Lista de Materiais salvo ainda. Use os botões acima para extrair do PDF ou cadastrar manualmente.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
            <button
              type="button"
              onClick={() => setVisaoLm('consolidado')}
              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                visaoLm === 'consolidado'
                  ? 'border-indigo-600 bg-indigo-50/80 ring-2 ring-indigo-500/20'
                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <Package className="h-3.5 w-3.5 text-indigo-600" />
                  Todos os Materiais
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                    visaoLm === 'consolidado'
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {itensConsolidados.length}
                </span>
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Montagem + Submontagens (explodido)
                {resumo?.peso_total_consolidado_kg
                  ? ` • ${resumo.peso_total_consolidado_kg} kg`
                  : ''}
              </div>
            </button>

            <button
              type="button"
              onClick={() => setVisaoLm('direto')}
              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                visaoLm === 'direto'
                  ? 'border-blue-600 bg-blue-50/80 ring-2 ring-blue-500/20'
                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <Layers className="h-3.5 w-3.5 text-blue-600" />
                  Somente esta Montagem
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                    visaoLm === 'direto' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {itensDiretos.length}
                </span>
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Itens cadastrados diretamente neste desenho
              </div>
            </button>

            <button
              type="button"
              onClick={() => setVisaoLm('submontagens')}
              className={`flex flex-col items-start rounded-xl border p-3 text-left transition cursor-pointer ${
                visaoLm === 'submontagens'
                  ? 'border-emerald-600 bg-emerald-50/80 ring-2 ring-emerald-500/20'
                  : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <GitBranch className="h-3.5 w-3.5 text-emerald-600" />
                  Submontagens (Árvore)
                </span>
                <div className="flex items-center gap-1">
                  {pendentesSub > 0 && (
                    <span className="rounded-full bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                      {pendentesSub} pend.
                    </span>
                  )}
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                      visaoLm === 'submontagens'
                        ? 'bg-emerald-600 text-white'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {submontagensArvore.length}
                  </span>
                </div>
              </div>
              <div className="mt-1 text-[11px] text-slate-500">
                Dependências em cascata e multiplicadores
              </div>
            </button>
          </div>

          {visaoLm === 'consolidado' && (
            <LmVisaoConsolidada
              itensConsolidados={itensConsolidados}
              pendentesSub={pendentesSub}
              chavesVisiveis={chavesVisiveis}
              catsRecolhidas={catsRecolhidas}
              todosRecolhidos={todosRecolhidos}
              toggleCardCat={toggleCardCat}
              toggleTodosCards={toggleTodosCards}
              onVerSubmontagens={() => setVisaoLm('submontagens')}
              onNavegarDocumento={onNavegarDocumento}
              abrirDocumentoReferenciado={abrirDocumentoReferenciado}
            />
          )}

          {visaoLm === 'direto' && (
            <LmVisaoDireta
              itensDiretos={itensDiretos}
              chavesVisiveis={chavesVisiveis}
              catsRecolhidas={catsRecolhidas}
              todosRecolhidos={todosRecolhidos}
              toggleCardCat={toggleCardCat}
              toggleTodosCards={toggleTodosCards}
              onNavegarDocumento={onNavegarDocumento}
              abrirDocumentoReferenciado={abrirDocumentoReferenciado}
            />
          )}

          {visaoLm === 'submontagens' && (
            <LmVisaoSubmontagens
              submontagensArvore={submontagensArvore}
              recolhido={Boolean(catsRecolhidas['submontagens:arvore'])}
              toggleRecolhido={() => toggleCardCat('submontagens:arvore')}
              onNavegarDocumento={onNavegarDocumento}
              abrirDocumentoReferenciado={abrirDocumentoReferenciado}
            />
          )}
        </>
      )}
    </div>
  )
}
