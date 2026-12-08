import type React from 'react'
import { ChevronDown, ChevronRight, Wrench } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { AlvoProcessosModal } from '../../processos/ProcessosItemModal'
import type { ResumoProcessoArvore } from '../../processos/types'
import type { DocumentoItemNode, ItemNode } from '../../types'
import { DocumentoRow } from './DocumentoRow'

export function BotaoProcessosNo({
  url,
  resumo,
  alvo,
  compacto = false,
  onAbrir,
}: {
  url: string | undefined
  resumo: ResumoProcessoArvore | null | undefined
  alvo: Omit<AlvoProcessosModal, 'url'>
  compacto?: boolean
  onAbrir: (alvo: AlvoProcessosModal) => void
}) {
  if (!url) return null
  const temRota = Boolean(resumo?.tem_rota)
  const ehPronto = temRota && resumo?.modo_fornecimento === 'comprado_pronto'
  const qtdEtapas = temRota ? resumo?.total_etapas || 0 : 0

  return (
    <button
      type="button"
      onClick={() => onAbrir({ url, ...alvo })}
      title={
        ehPronto
          ? 'Processos: Comprado pronto'
          : temRota
            ? `Processos: ${qtdEtapas} etapa(s) • ${resumo?.tempo_total_formatado || ''}`
            : 'Abrir previsão de processos de fabricação'
      }
      className={`inline-flex items-center gap-1 rounded-lg border font-semibold transition cursor-pointer ${
        compacto ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-[11px]'
      } ${
        ehPronto
          ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
          : temRota
            ? 'border-indigo-300 bg-indigo-50 text-indigo-800 hover:bg-indigo-100'
            : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
      }`}
    >
      <Wrench className="h-3 w-3" />
      <span>Processos</span>
      {ehPronto ? (
        <span className="rounded bg-emerald-200/80 px-1 text-[10px] font-bold text-emerald-900">
          Pronto
        </span>
      ) : temRota && qtdEtapas > 0 ? (
        <span className="rounded bg-indigo-200/80 px-1 font-mono text-[10px] font-bold text-indigo-900">
          {qtdEtapas}
        </span>
      ) : null}
    </button>
  )
}

interface Props {
  item: ItemNode
  isModelo2: boolean
  contextoHierarquia: string
  aberto: boolean
  usuarioAtualNome: string
  docsSelecionados: Set<number>
  menuArquivosAbertoDocId: number | null
  onToggleNo: (chave: string) => void
  onToggleSelecaoDoc: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
  onAbrirProcessosModal: (alvo: AlvoProcessosModal) => void
}

export function ItemCard({
  item,
  isModelo2,
  contextoHierarquia,
  aberto,
  usuarioAtualNome,
  docsSelecionados,
  menuArquivosAbertoDocId,
  onToggleNo,
  onToggleSelecaoDoc,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
  onAbrirProcessosModal,
}: Props) {
  return (
    <div className="rounded-xl border border-slate-200/80">
      <div
        onClick={() => onToggleNo(`i-${item.id}`)}
        className="flex cursor-pointer flex-wrap items-center justify-between gap-2 bg-slate-50/70 px-3 py-2 hover:bg-slate-100/70"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
          {aberto ? (
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
          )}
          <span
            className={`rounded px-1.5 py-0.5 font-mono text-[11px] ${
              isModelo2 ? 'bg-indigo-100 text-indigo-800' : 'bg-slate-200 text-slate-700'
            }`}
          >
            {item.acronimo_tt}
          </span>
          <span className="uppercase">
            {item.titulo_3 ||
              (item.acronimo_tt === '001' || item.acronimo_tt === '01' ? 'GERAL' : 'Item')}
          </span>
          <span className="text-[11px] text-slate-400">
            ({item.documentos.length} doc{item.documentos.length === 1 ? '' : 's'})
          </span>
        </div>

        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
          <BotaoProcessosNo
            url={item.processos_url}
            resumo={item.processos_resumo}
            alvo={{
              tipoLabel: 'Item do Projeto',
              titulo: `Item ${item.acronimo_tt}${item.titulo_3 ? ` — ${item.titulo_3}` : ''}`,
              subtitulo: contextoHierarquia,
            }}
            compacto
            onAbrir={onAbrirProcessosModal}
          />
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'documento',
                mode: 'create',
                url: item.novo_documento_url,
                title: `Novo Documento — Item ${item.acronimo_tt}`,
                itemId: item.id,
                ehModelo2: isModelo2,
              })
            }
            className="rounded-lg bg-emerald-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-emerald-500 cursor-pointer"
          >
            + Documento
          </button>
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'item',
                mode: 'edit',
                url: item.editar_url,
                title: `Editar Item: ${item.acronimo_tt}`,
                ehModelo2: isModelo2,
                subconjuntoId: item.subconjunto_id,
                initial: {
                  subconjunto: item.subconjunto_id || 0,
                  acronimo_tt: item.acronimo_tt,
                  titulo_3: item.titulo_3,
                  criado_por: item.criado_por || usuarioAtualNome,
                },
              })
            }
            className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
          >
            Editar
          </button>
          <a
            href={item.excluir_url}
            className="rounded-lg border border-rose-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
          >
            Excluir
          </a>
        </div>
      </div>

      {aberto && (
        <div className="space-y-2 border-t border-slate-100 p-2.5">
          {item.documentos.length === 0 ? (
            <p className="px-1 text-xs text-slate-400">Nenhum documento cadastrado neste item.</p>
          ) : (
            item.documentos.map((doc) => (
              <DocumentoRow
                key={doc.id}
                doc={doc}
                itemId={item.id}
                isModelo2={isModelo2}
                usuarioAtualNome={usuarioAtualNome}
                marcado={docsSelecionados.has(doc.id)}
                menuArquivosAbertoDocId={menuArquivosAbertoDocId}
                onToggleSelecao={onToggleSelecaoDoc}
                onAlternarMenuArquivos={onAlternarMenuArquivos}
                onAbrirStatusModal={onAbrirStatusModal}
                onAbrirArvoreModal={onAbrirArvoreModal}
              />
            ))
          )}
        </div>
      )}
    </div>
  )
}
