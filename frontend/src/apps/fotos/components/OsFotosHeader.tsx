import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, Camera, Download, FileText, Plus, Upload } from 'lucide-react'
import type { OrdemServicoFotos, PermissoesFotos } from '../types'

interface Props {
  os: OrdemServicoFotos
  listaOsUrl?: string
  totalServicos: number
  totalFotos: number
  filtro: string
  permissoes: PermissoesFotos
  urlRelatorioPdf?: string
  onFiltroChange: (value: string) => void
  onNovoServico: () => void
  onUpload: () => void
}

export function OsFotosHeader({
  os,
  listaOsUrl = '/fotos/',
  totalServicos,
  totalFotos,
  filtro,
  permissoes,
  urlRelatorioPdf,
  onFiltroChange,
  onNovoServico,
  onUpload,
}: Props) {
  const [menuPdf, setMenuPdf] = useState(false)
  const menuPdfRef = useRef<HTMLDivElement>(null)
  const podeAbrirUpload = permissoes.enviar_midia && (totalServicos > 0 || permissoes.criar_servico)
  const relatorioUrl = urlRelatorioPdf || '/fotos/os/' + os.id + '/relatorio-pdf/'

  useEffect(() => {
    if (!menuPdf) return
    function onPointerDown(event: MouseEvent) {
      if (menuPdfRef.current && !menuPdfRef.current.contains(event.target as Node)) {
        setMenuPdf(false)
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenuPdf(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [menuPdf])

  return (
    <>
      <a className="inline-flex items-center gap-2 text-sm font-medium text-blue-700 hover:underline" href={listaOsUrl}>
        <ArrowLeft size={16} /> Todas as OSs
      </a>
      <header className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm md:p-7">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase text-blue-700">Ordem de serviço {os.numero}</p>
            <h1 className="mt-1 text-2xl font-bold text-slate-900 md:text-3xl">{os.nome || 'Registro fotográfico'}</h1>
            <p className="mt-1 text-slate-600">{[os.cliente, ...os.usinas, os.unidade].filter(Boolean).join(' · ')}</p>
            <p className="mt-3 text-sm text-slate-500">
              {totalServicos} serviços · {totalFotos} mídias
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {permissoes.criar_servico && (
              <button className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50" onClick={onNovoServico}>
                <Plus size={16} /> Novo serviço
              </button>
            )}
            {permissoes.enviar_midia && (
              <button
                disabled={!podeAbrirUpload}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-40"
                onClick={onUpload}
              >
                <Upload size={16} /> Enviar fotos e vídeos
              </button>
            )}
            {totalFotos > 0 ? (
              <a
                className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50"
                href={'/fotos/os/' + os.id + '/zip/'}
              >
                <Download size={16} /> ZIP da OS
              </a>
            ) : (
              <button
                type="button"
                disabled
                title="Adicione mídias para baixar o ZIP da OS"
                className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm text-slate-400 opacity-50"
              >
                <Download size={16} /> ZIP da OS
              </button>
            )}
            <div className="relative" ref={menuPdfRef}>
              <button
                type="button"
                disabled={totalFotos === 0}
                title="Base do relatório fotográfico em PDF (layout sujeito à adequação da empresa)"
                className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50 disabled:opacity-40"
                onClick={() => setMenuPdf((aberto) => !aberto)}
              >
                <FileText size={16} /> Relatório PDF
              </button>
              {menuPdf && (
                <div className="absolute right-0 top-full z-20 mt-2 w-64 rounded-lg border border-slate-200 bg-white p-1 shadow-lg">
                  <p className="px-3 py-1.5 text-[11px] text-slate-500">
                    Rascunho preliminar (formato da empresa será ajustado depois)
                  </p>
                  <a
                    className="block rounded px-3 py-2 text-sm text-slate-800 hover:bg-slate-50"
                    href={relatorioUrl + '?apenas_destaques=1'}
                    onClick={() => setMenuPdf(false)}
                  >
                    Somente destaques (PDF)
                  </a>
                  <a
                    className="block rounded px-3 py-2 text-sm text-slate-800 hover:bg-slate-50"
                    href={relatorioUrl}
                    onClick={() => setMenuPdf(false)}
                  >
                    Todas as fotos da OS (PDF)
                  </a>
                </div>
              )}
            </div>
          </div>
        </div>
        <div className="mt-5 flex flex-wrap gap-2">
          <input
            className="min-w-64 flex-1 rounded-lg border px-3 py-2 text-sm"
            placeholder="Filtrar serviços desta OS"
            value={filtro}
            onChange={(e) => onFiltroChange(e.target.value)}
          />
          <span className="inline-flex items-center gap-2 self-center text-sm text-slate-500">
            <Camera size={16} /> Galeria por serviço
          </span>
        </div>
      </header>
    </>
  )
}
