import { useEffect, useRef, useState, type DragEvent } from 'react'
import { MoreHorizontal, Play, RefreshCw, Upload } from 'lucide-react'
import type { PermissoesFotos, ServicoFoto } from '../types'

interface Props {
  servico: ServicoFoto
  permissoes: PermissoesFotos
  onUpload: (files?: File[]) => void
  onVerTodas: () => void
  onAbrirFoto: (indice: number) => void
  onEditar: () => void
  onExcluir: () => void
  onSincronizar: () => void
}

function dataCurta(value?: string) {
  return value ? new Intl.DateTimeFormat('pt-BR').format(new Date(value)) : '—'
}

export function ServicoGaleriaCard({
  servico,
  permissoes,
  onUpload,
  onVerTodas,
  onAbrirFoto,
  onEditar,
  onExcluir,
  onSincronizar,
}: Props) {
  const [menu, setMenu] = useState(false)
  const [arrastando, setArrastando] = useState(false)
  const dragDepthRef = useRef(0)
  const menuRef = useRef<HTMLDivElement>(null)

  const temAcoesMenu =
    permissoes.editar_servico ||
    permissoes.enviar_midia ||
    permissoes.excluir_servico ||
    servico.total_fotos > 0

  useEffect(() => {
    if (!menu) return
    function onPointerDown(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenu(false)
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenu(false)
    }
    document.addEventListener('mousedown', onPointerDown)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('mousedown', onPointerDown)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [menu])

  function onDragEnter(event: DragEvent) {
    if (!permissoes.enviar_midia) return
    event.preventDefault()
    dragDepthRef.current += 1
    setArrastando(true)
  }

  function onDragOver(event: DragEvent) {
    if (!permissoes.enviar_midia) return
    event.preventDefault()
  }

  function onDragLeave(event: DragEvent) {
    if (!permissoes.enviar_midia) return
    event.preventDefault()
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1)
    if (dragDepthRef.current === 0) setArrastando(false)
  }

  function onDrop(event: DragEvent) {
    if (!permissoes.enviar_midia) return
    event.preventDefault()
    dragDepthRef.current = 0
    setArrastando(false)
    const arquivos = Array.from(event.dataTransfer.files)
    if (arquivos.length) onUpload(arquivos)
  }

  return (
    <article
      className={
        'rounded-xl border bg-white p-4 shadow-sm transition ' +
        (arrastando ? 'border-blue-500 bg-blue-50/40 ring-2 ring-blue-300' : 'border-slate-200')
      }
      onDragEnter={onDragEnter}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
    >
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-slate-900">{servico.nome}</h2>
            <span className="rounded-full bg-blue-50 px-2 py-1 text-xs text-blue-800">
              {servico.total_fotos} {servico.total_fotos === 1 ? 'mídia' : 'mídias'}
            </span>
          </div>
          {servico.descricao && <p className="mt-1 text-sm text-slate-600">{servico.descricao}</p>}
          <p className="mt-2 text-xs text-slate-500">
            Primeira alteração: {dataCurta(servico.primeira_alteracao_em)} · Última alteração:{' '}
            {dataCurta(servico.ultima_alteracao_em)}
          </p>
        </div>
        <div className="relative flex items-center gap-2" ref={menuRef}>
          {permissoes.enviar_midia && (
            <button
              className="rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white hover:bg-blue-800"
              onClick={() => onUpload()}
            >
              + Enviar mídia
            </button>
          )}
          {temAcoesMenu && (
            <button
              aria-label="Ações do serviço"
              aria-expanded={menu}
              className="rounded-lg border p-2 hover:bg-slate-50"
              onClick={() => setMenu((aberto) => !aberto)}
            >
              <MoreHorizontal size={18} />
            </button>
          )}
          {menu && (
            <div className="absolute right-0 top-full z-20 mt-2 w-48 rounded-lg border border-slate-200 bg-white p-1 shadow-lg">
              {permissoes.editar_servico && (
                <button
                  className="block w-full rounded px-3 py-2 text-left text-sm hover:bg-slate-50"
                  onClick={() => {
                    setMenu(false)
                    onEditar()
                  }}
                >
                  Renomear / editar
                </button>
              )}
              {permissoes.enviar_midia && (
                <button
                  className="flex w-full items-center gap-2 rounded px-3 py-2 text-left text-sm hover:bg-slate-50"
                  onClick={() => {
                    setMenu(false)
                    onSincronizar()
                  }}
                >
                  <RefreshCw size={14} /> Sincronizar pasta
                </button>
              )}
              {servico.total_fotos > 0 && (
                <a
                  className="block rounded px-3 py-2 text-sm hover:bg-slate-50"
                  href={'/fotos/servicos/' + servico.id + '/zip/'}
                  onClick={() => setMenu(false)}
                >
                  Baixar ZIP
                </a>
              )}
              {permissoes.excluir_servico && (
                <button
                  className="block w-full rounded px-3 py-2 text-left text-sm text-red-700 hover:bg-red-50"
                  onClick={() => {
                    setMenu(false)
                    onExcluir()
                  }}
                >
                  Excluir serviço
                </button>
              )}
            </div>
          )}
        </div>
      </header>

      {arrastando && (
        <div className="mt-3 rounded-lg border border-dashed border-blue-400 bg-blue-50 px-3 py-2 text-center text-xs font-medium text-blue-800">
          Solte aqui para enviar diretamente para “{servico.nome}”
        </div>
      )}

      {servico.fotos_preview?.length ? (
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-5">
          {servico.fotos_preview.map((midia, idx) => (
            <button
              key={midia.id}
              type="button"
              onClick={() => onAbrirFoto(idx)}
              className="group relative overflow-hidden rounded-lg bg-slate-100"
            >
              {midia.tipo_midia === 'video' ? (
                <div className="flex aspect-[4/3] w-full flex-col items-center justify-center bg-slate-900 text-white">
                  <Play size={24} />
                  <span className="mt-1 text-xs font-semibold">Vídeo MP4</span>
                </div>
              ) : (
                <img
                  className="aspect-[4/3] w-full object-cover transition group-hover:scale-105"
                  src={midia.thumb_url}
                  loading="lazy"
                  alt={midia.legenda || midia.nome_arquivo}
                />
              )}
              <span className="absolute inset-x-0 bottom-0 truncate bg-slate-950/65 px-2 py-1 text-left text-xs text-white">
                {midia.nome_arquivo}
                {midia.etapa ? ' · ' + midia.etapa : ''}
                {midia.fotografo_nome ? ' · ' + midia.fotografo_nome : ''}
              </span>
            </button>
          ))}
          {servico.total_fotos > 5 && (
            <button
              type="button"
              onClick={onVerTodas}
              className="col-span-2 rounded-lg bg-slate-100 p-3 text-sm font-semibold text-blue-800 hover:bg-slate-200 sm:col-span-5"
            >
              +{servico.total_fotos - 5} mídias · Ver todas
            </button>
          )}
        </div>
      ) : (
        <div className="mt-4 rounded-lg border border-dashed p-6 text-center text-sm text-slate-400">
          <Upload className="mx-auto mb-2" size={20} />
          {permissoes.enviar_midia
            ? 'Arraste fotos ou vídeos MP4 aqui ou use “Enviar mídia”.'
            : 'Nenhuma mídia cadastrada neste serviço.'}
        </div>
      )}

      <button type="button" onClick={onVerTodas} className="mt-3 text-sm font-semibold text-blue-700 hover:underline">
        Ver todas as mídias
      </button>
    </article>
  )
}
