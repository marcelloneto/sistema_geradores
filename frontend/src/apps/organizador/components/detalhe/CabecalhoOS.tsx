import {
  Archive,
  ArrowLeft,
  Camera,
  ChevronDown,
  FileSpreadsheet,
  FileText,
  Pencil,
  UploadCloud,
} from 'lucide-react'
import type { OrganizadorDetalheInitialData } from '../../types'

interface Props {
  os: OrganizadorDetalheInitialData['os']
  urls: OrganizadorDetalheInitialData['urls']
  menuHeaderAberto: 'relatorios' | 'lote' | null
  onAlternarMenuHeader: (menu: 'relatorios' | 'lote' | null) => void
  onAbrirModalZip: () => void
}

export function CabecalhoOS({
  os,
  urls,
  menuHeaderAberto,
  onAlternarMenuHeader,
  onAbrirModalZip,
}: Props) {
  return (
    <header className="relative bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white">
      <div className="mx-auto max-w-[1440px] px-4 pb-16 pt-7 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-500/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-200">
              <span className="h-2 w-2 rounded-full bg-sky-400" />
              Árvore Documental • React
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
                {os.numero_os} {os.nome_os || os.descricao ? `— ${os.nome_os || os.descricao}` : ''}
              </h1>
              <a
                href={urls.editar_os}
                className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300/30 bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-100 transition hover:bg-amber-500/30"
                title="Editar dados da OS"
              >
                <Pencil className="h-3.5 w-3.5" />
                Editar OS
              </a>
              {os.fotos_url && (
                <a
                  href={os.fotos_url}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-violet-300/30 bg-violet-500/20 px-3 py-1.5 text-xs font-semibold text-violet-100 transition hover:bg-violet-500/30"
                  title="Abrir galeria de fotos da OS"
                >
                  <Camera className="h-3.5 w-3.5" />
                  Fotos da OS
                  <span className="rounded-full bg-white/15 px-1.5 py-0.5 text-[10px]">{os.total_fotos ?? 0}</span>
                </a>
              )}
            </div>
            <p className="mt-1 text-sm text-slate-300">
              {os.cliente ? `${os.cliente} • ` : ''}
              {os.usina_pasta ? `Pasta Usina: ${os.usina_pasta} • ` : ''}
              Criado por: <strong className="text-white">{os.criado_por || '—'}</strong>
              {os.titulo_documentos &&
                os.nome_os &&
                os.titulo_documentos.trim().toUpperCase() !== os.nome_os.trim().toUpperCase() && (
                  <>
                    {' • '}
                    Título nos docs:{' '}
                    <strong className="text-amber-200">{os.titulo_documentos}</strong>
                  </>
                )}
            </p>
            {((os.usinas && os.usinas.length > 0) ||
              (os.maquinas && os.maquinas.length > 0) ||
              (os.tipos_servico && os.tipos_servico.length > 0)) && (
              <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]">
                {(os.usinas || []).map((u) => (
                  <span
                    key={u}
                    className="rounded-md border border-sky-400/30 bg-sky-500/20 px-2 py-0.5 font-semibold text-sky-100"
                  >
                    Usina: {u}
                  </span>
                ))}
                {(os.maquinas || []).map((m) => (
                  <span
                    key={m}
                    className="rounded-md border border-white/20 bg-white/10 px-2 py-0.5 font-mono font-semibold text-slate-100"
                  >
                    Máq: {m}
                  </span>
                ))}
                {(os.tipos_servico || []).map((t) => (
                  <span
                    key={t}
                    className="rounded-md border border-emerald-400/30 bg-emerald-500/20 px-2 py-0.5 font-semibold text-emerald-100"
                  >
                    {t}
                  </span>
                ))}
              </div>
            )}

            {/* Ações agrupadas em dropdowns abaixo dos metadados */}
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {/* Dropdown: Relatórios (Excel + Relatório PDF) */}
              <div className="relative" onClick={(e) => e.stopPropagation()}>
                <button
                  type="button"
                  onClick={() =>
                    onAlternarMenuHeader(menuHeaderAberto === 'relatorios' ? null : 'relatorios')
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-300/30 bg-emerald-500/20 px-3.5 py-2 text-xs font-semibold text-emerald-100 transition hover:bg-emerald-500/30"
                >
                  <FileSpreadsheet className="h-3.5 w-3.5" />
                  Relatórios
                  <ChevronDown className="h-3.5 w-3.5 opacity-80" />
                </button>
                {menuHeaderAberto === 'relatorios' && (
                  <div className="absolute left-0 z-50 mt-1.5 w-52 overflow-hidden rounded-xl border border-slate-200 bg-white py-1 text-slate-800 shadow-xl">
                    <a
                      href={urls.exportar_excel}
                      onClick={() => onAlternarMenuHeader(null)}
                      className="flex items-center gap-2.5 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-emerald-50 hover:text-emerald-700"
                    >
                      <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
                      Exportar Excel
                    </a>
                    <a
                      href={urls.exportar_pdf}
                      onClick={() => onAlternarMenuHeader(null)}
                      className="flex items-center gap-2.5 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-rose-50 hover:text-rose-700"
                    >
                      <FileText className="h-4 w-4 text-rose-600" />
                      Relatório PDF
                    </a>
                  </div>
                )}
              </div>

              {/* Dropdown: Arquivos / Lote (Importar Excel + Baixar ZIP + Upload em Lote) */}
              <div className="relative" onClick={(e) => e.stopPropagation()}>
                <button
                  type="button"
                  onClick={() =>
                    onAlternarMenuHeader(menuHeaderAberto === 'lote' ? null : 'lote')
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-blue-500"
                >
                  <UploadCloud className="h-3.5 w-3.5" />
                  Arquivos / Lote
                  <ChevronDown className="h-3.5 w-3.5 opacity-80" />
                </button>
                {menuHeaderAberto === 'lote' && (
                  <div className="absolute left-0 z-50 mt-1.5 w-56 overflow-hidden rounded-xl border border-slate-200 bg-white py-1 text-slate-800 shadow-xl">
                    {urls.importar_excel && (
                      <a
                        href={urls.importar_excel}
                        onClick={() => onAlternarMenuHeader(null)}
                        className="flex items-center gap-2.5 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-teal-50 hover:text-teal-700"
                      >
                        <FileSpreadsheet className="h-4 w-4 text-teal-600" />
                        Importar Excel
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        onAlternarMenuHeader(null)
                        onAbrirModalZip()
                      }}
                      className="flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-xs font-semibold text-slate-700 hover:bg-sky-50 hover:text-sky-700"
                    >
                      <Archive className="h-4 w-4 text-sky-600" />
                      Baixar ZIP
                    </button>
                    <a
                      href={urls.upload_lote}
                      onClick={() => onAlternarMenuHeader(null)}
                      className="flex items-center gap-2.5 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-blue-50 hover:text-blue-700"
                    >
                      <UploadCloud className="h-4 w-4 text-blue-600" />
                      Upload em Lote
                    </a>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Canto direito centralizado verticalmente: Voltar para Lista de OS */}
          <div className="flex shrink-0 items-center self-center">
            <a
              href={urls.lista_os}
              className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-white/20"
            >
              <ArrowLeft className="h-4 w-4" />
              Lista de OS
            </a>
          </div>
        </div>
      </div>
    </header>
  )
}
