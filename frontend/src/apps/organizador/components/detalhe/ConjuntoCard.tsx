import type React from 'react'
import { ChevronDown, ChevronRight, Plus } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { AlvoProcessosModal } from '../../processos/ProcessosItemModal'
import type { ConjuntoNode, DocumentoItemNode, OrganizadorDetalheInitialData } from '../../types'
import { BotaoProcessosNo, ItemCard } from './ItemCard'
import { SubconjuntoCard } from './SubconjuntoCard'

interface Props {
  conj: ConjuntoNode
  os: OrganizadorDetalheInitialData['os']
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

export function ConjuntoCard({
  conj,
  os,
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
  const conjOpen = noEstaAberto(`c-${conj.id}`)
  const ehModelo2 = conj.modelo_codigo === 'modelo_2'

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      {/* Cabeçalho Conjunto / Componente */}
      <div
        onClick={() => onToggleNo(`c-${conj.id}`)}
        className="flex cursor-pointer flex-wrap items-center justify-between gap-2 bg-slate-50 px-4 py-3 transition hover:bg-slate-100/80"
      >
        <div className="flex flex-wrap items-center gap-2 font-bold text-slate-900">
          {conjOpen ? (
            <ChevronDown className="h-4 w-4 text-slate-500" />
          ) : (
            <ChevronRight className="h-4 w-4 text-slate-500" />
          )}
          <span
            className={`rounded px-1.5 py-0.5 font-mono text-xs text-white ${
              ehModelo2 ? 'bg-indigo-700' : 'bg-slate-900'
            }`}
          >
            {conj.acronimo_vv}
          </span>
          <span className="text-sm uppercase">
            {conj.titulo_1 ||
              (conj.acronimo_vv === '001' || conj.acronimo_vv === '01'
                ? 'GERAL DO PROJETO'
                : ehModelo2
                  ? 'Componente sem título'
                  : 'Conjunto sem título')}
          </span>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
              ehModelo2
                ? 'bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200'
                : 'bg-slate-200/70 text-slate-600'
            }`}
          >
            {ehModelo2 ? 'Modelo 2 • VVV.TTT' : 'Modelo 1 • VV.UU.TT'}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
          <BotaoProcessosNo
            url={conj.processos_url}
            resumo={conj.processos_resumo}
            alvo={{
              tipoLabel: ehModelo2 ? 'Componente' : 'Conjunto',
              titulo: `${ehModelo2 ? 'Componente' : 'Conjunto'} ${conj.acronimo_vv}${conj.titulo_1 ? ` — ${conj.titulo_1}` : ''}`,
              subtitulo: `OS ${os.numero_os}${os.nome_os ? ` — ${os.nome_os}` : ''}`,
            }}
            onAbrir={onAbrirProcessosModal}
          />
          {ehModelo2 && conj.novo_item_url ? (
            <button
              type="button"
              onClick={() => {
                const sub000 = conj.subconjuntos.find((s) => s.acronimo_uu === '000')
                onAbrirArvoreModal({
                  kind: 'item',
                  mode: 'create',
                  url: conj.novo_item_url!,
                  title: `Novo Item (TTT) — Componente ${conj.acronimo_vv}`,
                  ehModelo2: true,
                  conjuntoId: conj.id,
                  subconjuntoId: sub000?.id,
                })
              }}
              className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-indigo-500 cursor-pointer"
            >
              <Plus className="h-3 w-3" /> Item (TTT)
            </button>
          ) : (
            <button
              type="button"
              onClick={() =>
                onAbrirArvoreModal({
                  kind: 'subconjunto',
                  mode: 'create',
                  url: conj.novo_subconjunto_url,
                  title: `Novo Subconjunto (Conjunto: ${conj.acronimo_vv})`,
                  conjuntoId: conj.id,
                })
              }
              className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500 cursor-pointer"
            >
              <Plus className="h-3 w-3" /> Subconjunto
            </button>
          )}
          <button
            type="button"
            onClick={() =>
              onAbrirArvoreModal({
                kind: 'conjunto',
                mode: 'edit',
                url: conj.editar_url,
                title: `Editar ${ehModelo2 ? 'Componente' : 'Conjunto'}: ${conj.acronimo_vv}`,
                osId: os.id,
                ehModelo2,
                numeroDoc: os.numero_doc || 'YYYY',
                nomeOs: os.titulo_documentos || os.nome_os || os.descricao || 'OS',
                modeloDisplay: os.modelo_codigo_display || '',
                initial: {
                  acronimo_vv: conj.acronimo_vv,
                  titulo_1: conj.titulo_1,
                  criado_por: conj.criado_por || usuarioAtualNome,
                },
              })
            }
            className="rounded-lg border border-amber-200 bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
          >
            Editar
          </button>
          <a
            href={conj.excluir_url}
            className="rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
          >
            Excluir
          </a>
        </div>
      </div>

      {/* Modelo 2: Itens diretamente sob o Componente */}
      {conjOpen && ehModelo2 && (
        <div className="space-y-2 border-t border-slate-100 p-4">
          {conj.subconjuntos.flatMap((s) => s.itens).length === 0 ? (
            <p className="text-xs text-slate-400">
              Nenhum item (TTT) cadastrado neste componente. Clique em &quot;+ Item (TTT)&quot; acima para adicionar.
            </p>
          ) : (
            conj.subconjuntos
              .flatMap((s) => s.itens)
              .map((item) => (
                <ItemCard
                  key={item.id}
                  item={item}
                  isModelo2={true}
                  contextoHierarquia={`OS ${os.numero_os} › Componente ${conj.acronimo_vv}${conj.titulo_1 ? ` (${conj.titulo_1})` : ''}`}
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

      {/* Modelo 1: Subconjuntos -> Itens */}
      {conjOpen && !ehModelo2 && (
        <div className="space-y-2.5 border-t border-slate-100 p-4">
          {conj.subconjuntos.length === 0 ? (
            <p className="text-xs text-slate-400">Nenhum subconjunto cadastrado neste conjunto.</p>
          ) : (
            conj.subconjuntos.map((sub) => (
              <SubconjuntoCard
                key={sub.id}
                sub={sub}
                conj={conj}
                numeroOs={os.numero_os}
                usuarioAtualNome={usuarioAtualNome}
                noEstaAberto={noEstaAberto}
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
