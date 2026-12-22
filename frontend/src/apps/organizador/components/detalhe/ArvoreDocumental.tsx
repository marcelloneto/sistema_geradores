import type React from 'react'
import { Folder } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { AlvoProcessosModal } from '../../processos/ProcessosItemModal'
import type { ConjuntoNode, DocumentoItemNode, OrganizadorDetalheInitialData } from '../../types'
import { ConjuntoCard } from './ConjuntoCard'

interface Props {
  os: OrganizadorDetalheInitialData['os']
  usuarioAtualNome: string
  arvoreFiltrada: ConjuntoNode[]
  temAlgumFiltro: boolean
  docsSelecionados: Set<number>
  menuArquivosAbertoDocId: number | null
  noEstaAberto: (chave: string) => boolean
  onToggleNo: (chave: string) => void
  onLimparFiltros: () => void
  onToggleSelecaoDoc: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
  onAbrirProcessosModal: (alvo: AlvoProcessosModal) => void
}

export function ArvoreDocumental({
  os,
  usuarioAtualNome,
  arvoreFiltrada,
  temAlgumFiltro,
  docsSelecionados,
  menuArquivosAbertoDocId,
  noEstaAberto,
  onToggleNo,
  onLimparFiltros,
  onToggleSelecaoDoc,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
  onAbrirProcessosModal,
}: Props) {
  if (arvoreFiltrada.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center shadow-sm">
        <Folder className="mx-auto h-10 w-10 text-slate-300" />
        <p className="mt-3 text-sm font-semibold text-slate-700">
          Nenhum registro encontrado para os filtros aplicados.
        </p>
        {temAlgumFiltro && (
          <button
            type="button"
            onClick={onLimparFiltros}
            className="mt-3 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 cursor-pointer"
          >
            Limpar filtros
          </button>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {arvoreFiltrada.map((conj) => (
        <ConjuntoCard
          key={conj.id}
          conj={conj}
          os={os}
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
      ))}
    </div>
  )
}
