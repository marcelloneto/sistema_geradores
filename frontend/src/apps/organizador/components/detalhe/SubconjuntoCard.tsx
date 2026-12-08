import type React from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { AlvoProcessosModal } from '../../processos/ProcessosItemModal'
import type { ConjuntoNode, DocumentoItemNode, SubconjuntoNode } from '../../types'
import { BotaoProcessosNo, ItemCard } from './ItemCard'

interface Props {
  sub: SubconjuntoNode
  conj: ConjuntoNode
  numeroOs: string
  usuarioAtualNome: string
  noEstaAberto: (chave: string) => boolean
  docsSelecionados: Set<number>
  menuArquivosAbertoDocId: number | null
  onToggleNo: (chave: string) => void
  onToggleSelecaoDoc: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
  onAbrirProcessosModal: (alvo: AlvoProcessosModal) => void
}

export function SubconjuntoCard({
  sub,
  conj,
  numeroOs,
  usuarioAtualNome,
  noEstaAberto,
  docsSelecionados,
  menuArquivosAbertoDocId,
  onToggleNo,
  onToggleSelecaoDoc,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
  onAbrirProcessosModal,
}: Props) {
  const subOpen = noEstaAberto(`s-${sub.id}`)
  const contextoBase = `OS ${numeroOs} › Conjunto ${conj.acronimo_vv}${conj.titulo_1 ? ` (${conj.titulo_1})` : ''}`

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/50">
      <div
        onClick={() => onToggleNo(`s-${sub.id}`)}
        className="flex cursor-pointer flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 hover:bg-slate-100/70"
      >
        <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
          {subOpen ? (
            <ChevronDown className="h-4 w-4 text-slate-400" />
          ) : (
            <ChevronRight className="h-4 w-4 text-slate-400" />
          )}
          <span className="rounded bg-blue-100 px-1.5 py-0.5 font-mono text-[11px] text-blue-800">
            {sub.acronimo_uu}
          </span>
          <span className="uppercase">{sub.titulo_2 || 'Subconjunto'}</span>
        </div>

        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
          <BotaoProcessosNo
            url={sub.processos_url}
            resumo={sub.processos_resumo}
            alvo={{
              tipoLabel: 'Subconjunto',
              titulo: `Subconjunto ${sub.acronimo_uu}${sub.titulo_2 ? ` — ${sub.titulo_2}` : ''}`,
              subtitulo: contextoBase,
            }}
            compacto
            onAbrir={onAbrirProcessosModal}
          />
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'item',
                mode: 'create',
                url: sub.novo_item_url,
                title: `Novo Item (Subconjunto: ${sub.acronimo_uu})`,
                ehModelo2: false,
                subconjuntoId: sub.id,
              })
            }
            className="rounded-lg bg-emerald-600 px-2 py-0.5 text-[11px] font-semibold text-white hover:bg-emerald-500 cursor-pointer"
          >
            + Item
          </button>
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'subconjunto',
                mode: 'edit',
                url: sub.editar_url,
                title: `Editar Subconjunto: ${sub.acronimo_uu}`,
                conjuntoId: conj.id,
                initial: {
                  acronimo_uu: sub.acronimo_uu,
                  titulo_2: sub.titulo_2,
                  criado_por: sub.criado_por || usuarioAtualNome,
                },
              })
            }
            className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
          >
            Editar
          </button>
          <a
            href={sub.excluir_url}
            className="rounded-lg border border-rose-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
          >
            Excluir
          </a>
        </div>
      </div>

      {subOpen && (
        <div className="space-y-2 border-t border-slate-200/70 bg-white p-3">
          {sub.itens.length === 0 ? (
            <p className="text-xs text-slate-400">Nenhum item cadastrado neste subconjunto.</p>
          ) : (
            sub.itens.map((item) => (
              <ItemCard
                key={item.id}
                item={item}
                isModelo2={false}
                contextoHierarquia={`${contextoBase} › Subconjunto ${sub.acronimo_uu}${sub.titulo_2 ? ` (${sub.titulo_2})` : ''}`}
                aberto={noEstaAberto(`i-${item.id}`)}
                usuarioAtualNome={usuarioAtualNome}
                docsSelecionados={docsSelecionados}
                menuArquivosAbertoDocId={menuArquivosAbertoDocId}
                onToggleNo={onToggleNo}
                onToggleSelecaoDoc={onToggleSelecaoDoc}
                onAlternarMenuArquivos={onAlternarMenuArquivos}
                onAbrirStatusModal={onAbrirStatusModal}
                onAbrirArvoreModal={onAbrirArvoreModal}
                onAbrirProcessosModal={onAbrirProcessosModal}
              />
            ))
          )}
        </div>
      )}
    </div>
  )
}
