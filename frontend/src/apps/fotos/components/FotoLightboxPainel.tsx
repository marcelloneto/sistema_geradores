import type { RefObject } from 'react'
import { Download, SlidersHorizontal, Star } from 'lucide-react'
import { formatarTamanho } from '../media'
import type { EtapaFoto, FotoOS, Fotografo } from '../types'

interface Props {
  tituloId: string
  foto: FotoOS | null
  indiceGlobal: number
  total: number
  erroCarregamento: string
  podeEditar: boolean
  podeExcluir: boolean
  podeEditarImagem: boolean
  bloqueadoEditarImagem: boolean
  botaoEditarImagemRef?: RefObject<HTMLButtonElement | null>
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  fotografoKey: string
  etapa: EtapaFoto
  legenda: string
  destaque: boolean
  erro: string
  salvoOk: boolean
  salvando: boolean
  excluindo: boolean
  onChangeFotografoKey: (valor: string) => void
  onChangeEtapa: (valor: EtapaFoto) => void
  onChangeLegenda: (valor: string) => void
  onChangeDestaque: (valor: boolean) => void
  onSalvar: () => void
  onExcluir: () => void
  onAbrirEditorImagem?: () => void
}

function montarUrlDownload(originalUrl: string): string {
  try {
    const url = new URL(originalUrl, window.location.origin)
    url.searchParams.set('download', '1')
    return url.pathname + url.search
  } catch {
    return originalUrl + (originalUrl.includes('?') ? '&download=1' : '?download=1')
  }
}

function tamanhoExibicao(value: number | null): string {
  if (!value || value <= 0) return '—'
  return formatarTamanho(value)
}

function dataCompleta(value: string): string {
  return new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

export function FotoLightboxPainel({
  tituloId,
  foto,
  indiceGlobal,
  total,
  erroCarregamento,
  podeEditar,
  podeExcluir,
  podeEditarImagem,
  bloqueadoEditarImagem,
  botaoEditarImagemRef,
  fotografos,
  etapas,
  fotografoKey,
  etapa,
  legenda,
  destaque,
  erro,
  salvoOk,
  salvando,
  excluindo,
  onChangeFotografoKey,
  onChangeEtapa,
  onChangeLegenda,
  onChangeDestaque,
  onSalvar,
  onExcluir,
  onAbrirEditorImagem,
}: Props) {
  const ehVideo = foto?.tipo_midia === 'video'

  return (
    <aside className="min-h-0 w-full space-y-4 overflow-y-auto overscroll-contain border-t border-slate-200 bg-white p-5 text-slate-900 md:border-l md:border-t-0">
      <div>
        <p className="text-xs uppercase tracking-wide text-slate-500 tabular-nums">
          {indiceGlobal + 1} de {total}
        </p>
        {foto ? (
          <>
            <h2 id={tituloId} className="break-all font-semibold text-slate-900">
              {foto.nome_arquivo}
            </h2>
            <p className="break-all text-xs text-slate-500">Original: {foto.nome_original || '—'}</p>
          </>
        ) : erroCarregamento ? (
          <h2 id={tituloId} className="font-semibold text-red-700">
            Falha ao carregar mídia
          </h2>
        ) : (
          <h2 id={tituloId} className="font-semibold text-slate-400">
            Carregando detalhes…
          </h2>
        )}
      </div>

      {foto && (
        <>
          <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2 text-xs">
            <dt className="text-slate-500">Tipo</dt>
            <dd className="break-words">{ehVideo ? 'Vídeo MP4' : 'Imagem'}</dd>
            <dt className="text-slate-500">Data de referência</dt>
            <dd className="break-words">
              {new Intl.DateTimeFormat('pt-BR').format(new Date(foto.data_referencia + 'T12:00:00'))} ({foto.origem_data})
            </dd>
            <dt className="text-slate-500">Enviado em</dt>
            <dd className="break-words">{dataCompleta(foto.criado_em)}</dd>
            {!ehVideo && (
              <>
                <dt className="text-slate-500">Dimensões</dt>
                <dd className="break-words">
                  {foto.largura_px ?? '—'} × {foto.altura_px ?? '—'} px
                </dd>
              </>
            )}
            <dt className="text-slate-500">Tamanho</dt>
            <dd className="break-words">{tamanhoExibicao(foto.tamanho_bytes)}</dd>
            <dt className="text-slate-500">Enviado por</dt>
            <dd className="break-words">{foto.enviado_por_nome || '—'}</dd>
          </dl>

          <label className="block text-sm font-medium">
            Quem registrou a mídia
            <select
              disabled={!podeEditar}
              className="mt-1 w-full rounded border px-2 py-2 text-sm disabled:bg-slate-100"
              value={fotografoKey}
              onChange={(event) => onChangeFotografoKey(event.target.value)}
            >
              <option value="__manter">Manter atual ({foto.fotografo_nome || 'não informado'})</option>
              <option value="__limpar">Limpar atribuição</option>
              {fotografos.map((item) => (
                <option key={item.key} value={item.key}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-sm font-medium">
            Etapa
            <select
              disabled={!podeEditar}
              className="mt-1 w-full rounded border px-2 py-2 text-sm disabled:bg-slate-100"
              value={etapa}
              onChange={(event) => onChangeEtapa(event.target.value as EtapaFoto)}
            >
              {etapas.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-sm font-medium">
            <span className="flex items-center justify-between">
              <span>Legenda</span>
              <span className="text-xs font-normal text-slate-400">{legenda.length}/300</span>
            </span>
            <textarea
              disabled={!podeEditar}
              maxLength={300}
              rows={3}
              placeholder="Descreva o detalhe técnico para facilitar buscas futuras…"
              className="mt-1 w-full rounded border px-2 py-2 text-sm disabled:bg-slate-100"
              value={legenda}
              onChange={(event) => onChangeLegenda(event.target.value)}
              onKeyDown={(event) => {
                if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
                  event.preventDefault()
                  onSalvar()
                }
              }}
            />
          </label>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              disabled={!podeEditar}
              checked={destaque}
              onChange={(event) => onChangeDestaque(event.target.checked)}
            />
            <Star size={16} /> Destaque para relatório
          </label>

          {erro && (
            <p role="alert" className="text-sm text-red-700">
              {erro}
            </p>
          )}

          {salvoOk && (
            <p role="status" className="rounded bg-emerald-50 px-2 py-1.5 text-xs font-medium text-emerald-700">
              Alterações salvas com sucesso.
            </p>
          )}

          {podeEditar && (
            <button
              type="button"
              disabled={salvando || excluindo}
              className="w-full rounded bg-blue-700 px-3 py-2 font-semibold text-white hover:bg-blue-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-50"
              onClick={onSalvar}
            >
              {salvando ? 'Salvando…' : 'Salvar alterações'}
            </button>
          )}

          {!ehVideo && podeEditarImagem && onAbrirEditorImagem && (
            <button
              ref={botaoEditarImagemRef}
              type="button"
              disabled={bloqueadoEditarImagem}
              onClick={onAbrirEditorImagem}
              className="flex w-full items-center justify-center gap-2 rounded border border-blue-200 bg-blue-50 px-3 py-2 text-sm font-semibold text-blue-800 hover:bg-blue-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-50"
            >
              <SlidersHorizontal size={16} /> Editar imagem
            </button>
          )}

          <a
            className="flex items-center justify-center gap-2 rounded border px-3 py-2 text-sm hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
            href={montarUrlDownload(foto.original_url)}
          >
            <Download size={16} /> Baixar original
          </a>

          {podeExcluir && (
            <button
              type="button"
              disabled={excluindo || salvando}
              className="w-full rounded py-1 text-sm text-red-700 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600 disabled:opacity-50"
              onClick={onExcluir}
            >
              {excluindo ? 'Excluindo…' : 'Excluir mídia'}
            </button>
          )}
        </>
      )}

      <p className="text-xs text-slate-500">Use as setas do teclado para navegar e Esc para fechar.</p>
    </aside>
  )
}
