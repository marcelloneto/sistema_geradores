import { useCallback, useEffect, useMemo, useState } from 'react'
import { CheckSquare, Download, Play, X } from 'lucide-react'
import { fotosApi } from '../services/fotosApi'
import type { EtapaFoto, FotoOS, Fotografo, Pagina, ServicoFoto } from '../types'
import { FotoLightboxModal } from './FotoLightboxModal'

interface Props { servico: ServicoFoto; servicos: ServicoFoto[]; osId: number; fotografos: Fotografo[]; etapas: { value: EtapaFoto; label: string }[]; onClose: () => void; onChanged: () => void }
function dia(value: string) { return new Intl.DateTimeFormat('pt-BR').format(new Date(value + 'T12:00:00')) }
export function ServicoTodasFotosModal({ servico, servicos, osId, fotografos, etapas, onClose, onChanged }: Props) {
  const [pagina, setPagina] = useState<Pagina<FotoOS> | null>(null)
  const [paginaNum, setPaginaNum] = useState(1)
  const [etapa, setEtapa] = useState<EtapaFoto>('')
  const [fotografo, setFotografo] = useState('')
  const [apenasDestaque, setApenasDestaque] = useState(false)
  const [busca, setBusca] = useState('')
  const [selecionadas, setSelecionadas] = useState<number[]>([])
  const [indiceLightbox, setIndiceLightbox] = useState<number | null>(null)
  const [erro, setErro] = useState('')
  const [acao, setAcao] = useState('')
  const [fotografoLote, setFotografoLote] = useState('')
  const [etapaLote, setEtapaLote] = useState<EtapaFoto>('')
  const [destino, setDestino] = useState<number>(0)
  const [aguardando, setAguardando] = useState(false)
  const carregar = useCallback(() => {
    fotosApi.listarFotos('/fotos/api/servicos/' + servico.id + '/fotos/', { etapa, fotografo, apenas_destaque: apenasDestaque, busca, page: paginaNum, ordem: 'recentes' })
      .then((result) => { setPagina(result); setErro('') }).catch((e: unknown) => setErro(e instanceof Error ? e.message : 'Falha ao carregar as fotos.'))
  }, [servico.id, etapa, fotografo, apenasDestaque, busca, paginaNum])
  useEffect(() => { carregar() }, [carregar])
  const fotos = pagina?.results ?? []
  const grupos = useMemo(() => {
    const resultado = new Map<string, FotoOS[]>()
    fotos.forEach((foto) => resultado.set(foto.data_referencia, [...(resultado.get(foto.data_referencia) ?? []), foto]))
    return Array.from(resultado.entries())
  }, [fotos])
  async function aplicarAcao() {
    if (!selecionadas.length || !acao) return
    const confirmacao = acao === 'excluir' ? window.confirm('Mover as fotos selecionadas para o backup e removê-las da galeria?') : true
    if (!confirmacao) return
    setAguardando(true); setErro('')
    const payload: Record<string, unknown> = { foto_ids: selecionadas, os_id: osId, acao }
    if (acao === 'definir_fotografo') payload.fotografo_key = fotografoLote
    if (acao === 'definir_etapa') payload.etapa = etapaLote
    if (acao === 'marcar_destaque') payload.destaque_relatorio = true
    if (acao === 'desmarcar_destaque') { payload.acao = 'marcar_destaque'; payload.destaque_relatorio = false }
    if (acao === 'mover_servico') payload.servico_destino_id = destino
    try {
      await fotosApi.acaoLote('/fotos/api/fotos/acao-lote/', payload)
      setSelecionadas([]); setAcao(''); carregar(); onChanged()
    } catch (e) { setErro(e instanceof Error ? e.message : 'Falha ao executar a ação em lote.') }
    finally { setAguardando(false) }
  }
  async function baixarSelecionadas() {
    try { await fotosApi.baixarZipSelecionadas('/fotos/os/' + osId + '/zip/', selecionadas, osId) } catch (e) { setErro(e instanceof Error ? e.message : 'Falha ao criar o ZIP.') }
  }
  function atualizarFoto(atualizada: FotoOS) { setPagina((current) => current ? { ...current, results: current.results.map((foto) => foto.id === atualizada.id ? atualizada : foto) } : current); onChanged() }
  async function excluirUma(foto: FotoOS) {
    if (!window.confirm('Mover esta foto para o backup?')) return
    try { await fotosApi.acaoLote('/fotos/api/fotos/acao-lote/', { foto_ids: [foto.id], os_id: osId, acao: 'excluir' }); setIndiceLightbox(null); carregar(); onChanged() } catch (e) { setErro(e instanceof Error ? e.message : 'Falha ao excluir a foto.') }
  }
  return <div className="fixed inset-0 z-40 overflow-y-auto bg-slate-950/60 p-3 md:p-8" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
    <section className="mx-auto max-w-7xl rounded-2xl bg-white p-4 shadow-2xl md:p-6">
      <header className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-2xl font-bold">{servico.nome}</h2><p className="text-sm text-slate-500">{pagina?.count ?? servico.total_fotos} fotos · agrupadas pela data de referência</p></div><button aria-label="Fechar" onClick={onClose}><X /></button></header>
      <div className="mt-4 grid gap-2 md:grid-cols-4"><input className="rounded border px-3 py-2" placeholder="Buscar nome, legenda ou fotógrafo" value={busca} onChange={(e) => { setBusca(e.target.value); setPaginaNum(1) }} /><select className="rounded border px-3 py-2" value={etapa} onChange={(e) => { setEtapa(e.target.value as EtapaFoto); setPaginaNum(1) }}>{etapas.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}</select><select className="rounded border px-3 py-2" value={fotografo} onChange={(e) => { setFotografo(e.target.value); setPaginaNum(1) }}><option value="">Todos os fotógrafos</option>{fotografos.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}</select><label className="flex items-center gap-2 rounded border px-3 py-2 text-sm"><input type="checkbox" checked={apenasDestaque} onChange={(e) => { setApenasDestaque(e.target.checked); setPaginaNum(1) }} /> Somente destaques</label></div>
      {selecionadas.length > 0 && <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg bg-blue-50 p-3 text-sm"><CheckSquare size={18} /><strong>{selecionadas.length} selecionadas</strong><button className="rounded border bg-white px-2 py-1" onClick={baixarSelecionadas}><Download size={14} className="mr-1 inline" />ZIP</button><select className="rounded border px-2 py-1" value={acao} onChange={(e) => setAcao(e.target.value)}><option value="">Ação em lote…</option><option value="definir_fotografo">Definir fotógrafo</option><option value="definir_etapa">Alterar etapa</option><option value="marcar_destaque">Marcar destaque</option><option value="desmarcar_destaque">Desmarcar destaque</option><option value="mover_servico">Mover para serviço</option><option value="excluir">Excluir (backup)</option></select>{acao === 'definir_fotografo' && <select className="rounded border px-2 py-1" value={fotografoLote} onChange={(e) => setFotografoLote(e.target.value)}><option value="">Não informado</option>{fotografos.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}</select>}{acao === 'definir_etapa' && <select className="rounded border px-2 py-1" value={etapaLote} onChange={(e) => setEtapaLote(e.target.value as EtapaFoto)}>{etapas.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}</select>}{acao === 'mover_servico' && <select className="rounded border px-2 py-1" value={destino} onChange={(e) => setDestino(Number(e.target.value))}><option value={0}>Escolha o serviço</option>{servicos.filter((item) => item.id !== servico.id).map((item) => <option key={item.id} value={item.id}>{item.nome}</option>)}</select>}{acao && <button disabled={aguardando || (acao === 'mover_servico' && !destino)} className="rounded bg-blue-700 px-3 py-1 text-white disabled:opacity-40" onClick={aplicarAcao}>{aguardando ? 'Aplicando…' : 'Aplicar'}</button>}<button className="ml-auto text-slate-500" onClick={() => setSelecionadas([])}>Limpar seleção</button></div>}
      {erro && <p role="alert" className="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{erro}</p>}
      {!pagina ? <p className="p-12 text-center text-slate-500">Carregando fotos…</p> : fotos.length ? <div className="mt-5 space-y-6">{grupos.map(([data, items]) => <section key={data}><h3 className="mb-2 border-b pb-2 font-semibold">{dia(data)}</h3><div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">{items.map((foto) => { const indice = fotos.findIndex((item) => item.id === foto.id); return <article key={foto.id} className="relative overflow-hidden rounded-lg border"><label className="absolute left-2 top-2 z-10 rounded bg-white/90 p-1"><input aria-label={'Selecionar ' + foto.nome_arquivo} type="checkbox" checked={selecionadas.includes(foto.id)} onChange={(e) => setSelecionadas((ids) => e.target.checked ? [...ids, foto.id] : ids.filter((id) => id !== foto.id))} /></label><button className="block w-full text-left" onClick={() => setIndiceLightbox(indice)}>{foto.tipo_midia === 'video' ? <div className="flex aspect-[4/3] w-full flex-col items-center justify-center bg-slate-900 text-white"><Play size={24} /><span className="mt-1 text-xs font-semibold">V?deo MP4</span></div> : <img className="aspect-[4/3] w-full object-cover" src={foto.thumb_url} loading="lazy" alt={foto.legenda || foto.nome_arquivo} />}<div className="p-2"><p className="truncate text-xs font-medium">{foto.nome_arquivo}</p><p className="truncate text-xs text-slate-500">{foto.legenda || foto.fotografo_nome || foto.etapa || 'Sem descrição'}</p></div></button></article> })}</div></section>)}</div> : <p className="p-12 text-center text-slate-500">Nenhuma m?dia encontrada.</p>}
      {pagina && pagina.pages > 1 && <nav className="mt-5 flex justify-center gap-3"><button className="rounded border px-3 py-2 disabled:opacity-40" disabled={!pagina.has_previous} onClick={() => setPaginaNum((n) => n - 1)}>Anterior</button><span className="py-2 text-sm">Página {pagina.page} de {pagina.pages}</span><button className="rounded border px-3 py-2 disabled:opacity-40" disabled={!pagina.has_next} onClick={() => setPaginaNum((n) => n + 1)}>Próxima</button></nav>}
    </section>
    {indiceLightbox !== null && <FotoLightboxModal fotos={fotos} indice={indiceLightbox} fotografos={fotografos} etapas={etapas} onChangeIndice={setIndiceLightbox} onClose={() => setIndiceLightbox(null)} onUpdated={atualizarFoto} onDelete={excluirUma} />}
  </div>
}