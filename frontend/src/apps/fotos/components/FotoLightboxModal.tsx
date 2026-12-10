import { useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight, Download, Star, X } from 'lucide-react'
import { fotosApi } from '../services/fotosApi'
import type { EtapaFoto, FotoOS, Fotografo } from '../types'

interface Props {
  fotos: FotoOS[]
  indice: number
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  onChangeIndice: (indice: number) => void
  onClose: () => void
  onUpdated: (foto: FotoOS) => void
  onDelete: (foto: FotoOS) => void
}

function bytes(value: number | null) {
  if (!value) return '?'
  return value > 1024 * 1024 ? (value / 1024 / 1024).toFixed(1) + ' MB' : Math.ceil(value / 1024) + ' KB'
}

export function FotoLightboxModal({ fotos, indice, fotografos, etapas, onChangeIndice, onClose, onUpdated, onDelete }: Props) {
  const foto = fotos[indice]
  const [legenda, setLegenda] = useState(foto?.legenda ?? '')
  const [etapa, setEtapa] = useState<EtapaFoto>(foto?.etapa ?? '')
  const [fotografoKey, setFotografoKey] = useState('__manter')
  const [destaque, setDestaque] = useState(foto?.destaque_relatorio ?? false)
  const [zoom, setZoom] = useState(1)
  const [erro, setErro] = useState('')
  const [salvando, setSalvando] = useState(false)
  const ehVideo = foto?.tipo_midia === 'video'

  useEffect(() => {
    setLegenda(foto?.legenda ?? '')
    setEtapa(foto?.etapa ?? '')
    setDestaque(foto?.destaque_relatorio ?? false)
    setFotografoKey('__manter')
    setZoom(1)
    setErro('')
  }, [foto])

  useEffect(() => {
    function teclado(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
      if (event.target instanceof HTMLVideoElement && (event.key === 'ArrowLeft' || event.key === 'ArrowRight')) return
      if (event.key === 'ArrowLeft') onChangeIndice(Math.max(0, indice - 1))
      if (event.key === 'ArrowRight') onChangeIndice(Math.min(fotos.length - 1, indice + 1))
    }
    window.addEventListener('keydown', teclado)
    return () => window.removeEventListener('keydown', teclado)
  }, [fotos.length, indice, onChangeIndice, onClose])

  if (!foto) return null

  async function salvar() {
    setSalvando(true)
    setErro('')
    try {
      const result = await fotosApi.editarFoto('/fotos/api/fotos/' + foto.id + '/', {
        legenda,
        etapa,
        destaque_relatorio: destaque,
        ...(fotografoKey !== '__manter' ? { fotografo_key: fotografoKey === '__limpar' ? '' : fotografoKey } : {}),
      })
      onUpdated(result.foto)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao atualizar os metadados.')
    } finally {
      setSalvando(false)
    }
  }

  function dataCompleta(value: string) {
    return new Intl.DateTimeFormat('pt-BR', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
  }

  return <div className="fixed inset-0 z-50 flex bg-slate-950/95 text-white" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
    <div className="relative flex min-w-0 flex-1 items-center justify-center overflow-hidden p-8">
      <button aria-label="Fechar" className="absolute right-4 top-4 rounded-full bg-white/10 p-2" onClick={onClose}><X /></button>
      <button aria-label="M?dia anterior" disabled={indice <= 0} className="absolute left-3 rounded-full bg-white/10 p-2 disabled:opacity-30" onClick={() => onChangeIndice(indice - 1)}><ChevronLeft /></button>
      {ehVideo
        ? <video className="max-h-full max-w-full" src={foto.original_url} controls playsInline preload="metadata" aria-label={foto.legenda || foto.nome_arquivo} />
        : <img className="max-h-full max-w-full object-contain transition-transform" style={{ transform: 'scale(' + zoom + ')' }} src={foto.original_url} alt={foto.legenda || foto.nome_arquivo} />}
      <button aria-label="Pr?xima m?dia" disabled={indice >= fotos.length - 1} className="absolute right-3 rounded-full bg-white/10 p-2 disabled:opacity-30" onClick={() => onChangeIndice(indice + 1)}><ChevronRight /></button>
      {!ehVideo && <div className="absolute bottom-4 left-1/2 flex -translate-x-1/2 items-center gap-2 rounded-full bg-black/60 px-3 py-2"><button onClick={() => setZoom(Math.max(0.5, zoom - 0.25))}>?</button><span className="min-w-12 text-center text-xs">{Math.round(zoom * 100)}%</span><button onClick={() => setZoom(Math.min(3, zoom + 0.25))}>+</button></div>}
    </div>
    <aside className="w-full max-w-sm space-y-4 overflow-y-auto bg-white p-5 text-slate-900">
      <div><p className="text-xs uppercase tracking-wide text-slate-500">{indice + 1} de {fotos.length}</p><h2 className="break-all font-semibold">{foto.nome_arquivo}</h2><p className="break-all text-xs text-slate-500">Original: {foto.nome_original || '?'}</p></div>
      <dl className="grid grid-cols-2 gap-2 text-xs">
        <dt className="text-slate-500">Tipo</dt><dd>{ehVideo ? 'V?deo MP4' : 'Imagem'}</dd>
        <dt className="text-slate-500">Data de refer?ncia</dt><dd>{new Intl.DateTimeFormat('pt-BR').format(new Date(foto.data_referencia + 'T12:00:00'))} ({foto.origem_data})</dd>
        <dt className="text-slate-500">Enviado em</dt><dd>{dataCompleta(foto.criado_em)}</dd>
        {!ehVideo && <><dt className="text-slate-500">Dimens?es</dt><dd>{foto.largura_px ?? '?'} ? {foto.altura_px ?? '?'} px</dd></>}
        <dt className="text-slate-500">Tamanho</dt><dd>{bytes(foto.tamanho_bytes)}</dd>
        <dt className="text-slate-500">Enviado por</dt><dd>{foto.enviado_por_nome || '?'}</dd>
      </dl>
      <label className="block text-sm font-medium">Quem registrou a m?dia
        <select className="mt-1 w-full rounded border px-2 py-2" value={fotografoKey} onChange={(event) => setFotografoKey(event.target.value)}>
          <option value="__manter">Manter atual ({foto.fotografo_nome || 'n?o informado'})</option>
          <option value="__limpar">Limpar atribui??o</option>
          {fotografos.map((item) => <option key={item.key} value={item.key}>{item.label}</option>)}
        </select>
      </label>
      <label className="block text-sm font-medium">Etapa
        <select className="mt-1 w-full rounded border px-2 py-2" value={etapa} onChange={(event) => setEtapa(event.target.value as EtapaFoto)}>
          {etapas.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
        </select>
      </label>
      <label className="block text-sm font-medium">Legenda<input maxLength={300} className="mt-1 w-full rounded border px-2 py-2" value={legenda} onChange={(event) => setLegenda(event.target.value)} /></label>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={destaque} onChange={(event) => setDestaque(event.target.checked)} /><Star size={16} /> Destaque para relat?rio</label>
      {erro && <p role="alert" className="text-sm text-red-700">{erro}</p>}
      <button disabled={salvando} className="w-full rounded bg-blue-700 px-3 py-2 font-semibold text-white disabled:opacity-50" onClick={salvar}>{salvando ? 'Salvando?' : 'Salvar altera??es'}</button>
      <a className="flex items-center justify-center gap-2 rounded border px-3 py-2 text-sm" href={foto.original_url + '?download=1'}><Download size={16} /> Baixar original</a>
      <button className="w-full text-sm text-red-700" onClick={() => onDelete(foto)}>Excluir m?dia</button>
      <p className="text-xs text-slate-500">Use as setas do teclado para navegar e Esc para fechar.</p>
    </aside>
  </div>
}
