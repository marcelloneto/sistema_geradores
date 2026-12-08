import type React from 'react'
import { ChevronDown, Folder, FolderOpen, Pencil, Settings, Trash2 } from 'lucide-react'
import type { ArvoreModalSpec } from '../../modals/ArvoreEntityModal'
import type { DocumentoItemNode } from '../../types'
import { contarArquivosDocumento, getPrazoStyles } from '../../utils/documentos'

interface Props {
  doc: DocumentoItemNode
  itemId: number
  isModelo2: boolean
  usuarioAtualNome: string
  marcado: boolean
  menuArquivosAbertoDocId: number | null
  onToggleSelecao: (docId: number) => void
  onAlternarMenuArquivos: (e: React.MouseEvent<HTMLButtonElement>, doc: DocumentoItemNode) => void
  onAbrirStatusModal: (url: string) => void
  onAbrirArvoreModal: (spec: ArvoreModalSpec) => void
}

export function DocumentoRow({
  doc,
  itemId,
  isModelo2,
  usuarioAtualNome,
  marcado,
  menuArquivosAbertoDocId,
  onToggleSelecao,
  onAlternarMenuArquivos,
  onAbrirStatusModal,
  onAbrirArvoreModal,
}: Props) {
  const prazoSt = getPrazoStyles(doc.alerta_prazo)
  const totalArquivos = contarArquivosDocumento(doc)
  const aberto = menuArquivosAbertoDocId === doc.id

  return (
    <div
      className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border border-l-4 p-3 shadow-2xs transition ${
        marcado ? 'border-amber-300 bg-amber-50/40' : 'border-slate-200 bg-white'
      } ${prazoSt.border}`}
    >
      <div className="flex min-w-0 flex-1 items-start gap-2.5">
        <input
          type="checkbox"
          checked={marcado}
          onChange={() => onToggleSelecao(doc.id)}
          aria-label={`Selecionar ${doc.codigo_completo}`}
          className="mt-1 h-4 w-4 cursor-pointer rounded border-slate-300 text-amber-600 focus:ring-amber-500"
        />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs font-bold text-slate-900">
              {doc.codigo_completo}
            </span>
            <span className="rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[11px] font-bold text-blue-700">
              {doc.revisao}
            </span>
            <span className="text-xs font-semibold text-slate-700">
              {doc.nome_completo_formatado}
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span>
              Status: <strong className="text-slate-700">{doc.status}</strong>
            </span>
            <span>•</span>
            <span>
              Resp:{' '}
              <strong className="text-slate-700">{doc.responsavel || 'Não definido'}</strong>
            </span>
            {doc.data_emissao_final_br && (
              <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${prazoSt.badge}`}>
                Prazo: {doc.data_emissao_final_br}
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-1.5">
        {totalArquivos === 0 ? (
          <span className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-400">
            <Folder className="h-3 w-3" /> Sem arquivos
          </span>
        ) : (
          <button
            type="button"
            onClick={(e) => onAlternarMenuArquivos(e, doc)}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
              aberto
                ? 'border-cyan-500 bg-cyan-600 text-white shadow-xs'
                : 'border-cyan-200 bg-cyan-50 text-cyan-800 hover:bg-cyan-100'
            }`}
          >
            <FolderOpen className="h-3 w-3" />
            <span>Arquivos</span>
            <span
              className={`rounded-full px-1.5 py-0 text-[10px] font-bold ${
                aberto ? 'bg-white/20 text-white' : 'bg-cyan-200/80 text-cyan-900'
              }`}
            >
              {totalArquivos}
            </span>
            <ChevronDown className="h-3 w-3" />
          </button>
        )}

        <button
          type="button"
          onClick={() => onAbrirStatusModal(doc.gerenciar_url)}
          className="inline-flex items-center gap-1 rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-blue-500 cursor-pointer"
        >
          <Settings className="h-3 w-3" /> Status &amp; Arquivos
        </button>

        <button
          type="button"
          onClick={() =>
            onAbrirArvoreModal({
              kind: 'documento',
              mode: 'edit',
              url: doc.editar_url,
              title: `Informações do Documento: ${doc.codigo_completo}`,
              itemId,
              ehModelo2: isModelo2,
              codigoAtual: doc.codigo_completo,
              initial: {
                tipo_documento: doc.tipo_documento,
                disciplina: doc.disciplina || 'MEC',
                responsavel: doc.responsavel || '',
                data_emissao_inicial: doc.data_emissao_inicial_iso || '',
                data_emissao_final: doc.data_emissao_final_iso || '',
                esconder_titulo_2: Boolean(doc.esconder_titulo_2),
                esconder_titulo_3: Boolean(doc.esconder_titulo_3),
                titulo_2_custom: doc.titulo_2_custom || '',
                titulo_3_custom: doc.titulo_3_custom || '',
                criado_por: doc.criado_por || usuarioAtualNome,
              },
            })
          }
          className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 cursor-pointer"
        >
          <Pencil className="h-3 w-3" /> Info
        </button>

        <a
          href={doc.excluir_url}
          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-white px-2 py-1 text-[11px] font-semibold text-rose-600 hover:bg-rose-600 hover:text-white"
          title="Excluir documento"
        >
          <Trash2 className="h-3 w-3" />
        </a>
      </div>
    </div>
  )
}
