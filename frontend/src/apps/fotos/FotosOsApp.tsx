import { useMemo, useState } from 'react'
import { fotosApi } from './services/fotosApi'
import { useFotosOs } from './hooks/useFotosOs'
import type { FotosOSInitialData, ServicoFoto } from './types'
import { NovoServicoModal } from './components/NovoServicoModal'
import { OsFotosHeader } from './components/OsFotosHeader'
import { ServicoGaleriaCard } from './components/ServicoGaleriaCard'
import { ServicoTodasFotosModal } from './components/ServicoTodasFotosModal'
import { UploadFotosModal } from './components/UploadFotosModal'

interface Props { initialData: FotosOSInitialData }
export function FotosOsApp({ initialData }: Props) {
  const { dados, carregando, erro, recarregar } = useFotosOs(initialData.api_galeria)
  const [novoServico, setNovoServico] = useState(false)
  const [servicoEditando, setServicoEditando] = useState<ServicoFoto | null>(null)
  const [servicoFotos, setServicoFotos] = useState<ServicoFoto | null>(null)
  const [uploadAberto, setUploadAberto] = useState(false)
  const [servicoUploadId, setServicoUploadId] = useState<number | null>(null)
  const [arquivosUpload, setArquivosUpload] = useState<File[]>([])
  const [filtro, setFiltro] = useState('')
  const [mensagem, setMensagem] = useState('')
  const servicosFiltrados = useMemo(() => (dados?.servicos ?? []).filter((item) => !filtro || (item.nome + ' ' + item.descricao).toLocaleLowerCase().includes(filtro.toLocaleLowerCase())), [dados?.servicos, filtro])
  function abrirUpload(servicoId?: number, files: File[] = []) {
    setServicoUploadId(servicoId ?? dados?.servicos[0]?.id ?? null); setArquivosUpload(files); setUploadAberto(true)
  }
  async function sincronizar(servico: ServicoFoto) {
    if (!window.confirm('Indexar as imagens que já estão na pasta deste serviço?')) return
    try { const r = await fotosApi.sincronizar('/fotos/api/servicos/' + servico.id + '/sincronizar/'); setMensagem(r.adicionadas + ' adicionadas · ' + r.duplicadas + ' duplicadas · ' + r.erros.length + ' erros'); recarregar() }
    catch (e) { setMensagem(e instanceof Error ? e.message : 'Falha ao sincronizar a pasta.') }
  }
  async function excluir(servico: ServicoFoto) {
    if (!window.confirm('Excluir “' + servico.nome + '”? Os arquivos originais serão movidos para backup.')) return
    try { await fotosApi.excluirServico('/fotos/api/servicos/' + servico.id + '/'); setMensagem('Serviço removido e arquivos enviados ao backup.'); recarregar() }
    catch (e) { setMensagem(e instanceof Error ? e.message : 'Falha ao excluir o serviço.') }
  }
  if (carregando && !dados) return <main className="p-12 text-center text-slate-500">Carregando galeria…</main>
  if (erro && !dados) return <main className="mx-auto max-w-5xl p-8"><p role="alert" className="rounded bg-red-50 p-4 text-red-700">{erro}</p><a className="mt-4 inline-block text-blue-700" href="/fotos/">Voltar para as OSs</a></main>
  if (!dados) return null
  const os = dados.os
  return <main className="mx-auto max-w-7xl space-y-5 p-4 md:p-8">
    <OsFotosHeader os={os} totalServicos={os.total_servicos} totalFotos={os.total_fotos} filtro={filtro} onFiltroChange={setFiltro} onNovoServico={() => setNovoServico(true)} onUpload={() => abrirUpload()} />
    {mensagem && <div role="status" className="flex items-center justify-between rounded-lg bg-blue-50 p-3 text-sm text-blue-900">{mensagem}<button onClick={() => setMensagem('')}>Fechar</button></div>}
    {servicosFiltrados.length ? <div className="space-y-4">{servicosFiltrados.map((servico) => <ServicoGaleriaCard key={servico.id} servico={servico} onUpload={(files) => abrirUpload(servico.id, files)} onVerTodas={() => setServicoFotos(servico)} onEditar={() => setServicoEditando(servico)} onExcluir={() => excluir(servico)} onSincronizar={() => sincronizar(servico)} />)}</div> : <section className="rounded-xl border border-dashed bg-white p-12 text-center"><h2 className="font-semibold">{filtro ? 'Nenhum serviço corresponde à busca.' : 'Ainda não há serviços nesta OS.'}</h2><p className="mt-1 text-sm text-slate-500">Crie um serviço para começar a organizar as fotos.</p>{!filtro && <button className="mt-4 rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white" onClick={() => setNovoServico(true)}>Criar primeiro serviço</button>}</section>}
    {(novoServico || servicoEditando) && <NovoServicoModal apiUrl={'/fotos/api/os/' + os.id + '/servicos/'} sugestoes={dados.sugestoes_servicos} servico={servicoEditando} onClose={() => { setNovoServico(false); setServicoEditando(null) }} onSaved={() => { setNovoServico(false); setServicoEditando(null); recarregar() }} />}
    {uploadAberto && <UploadFotosModal servicos={dados.servicos} fotografos={dados.fotografos} etapas={dados.etapas} servicoInicialId={servicoUploadId} arquivosIniciais={arquivosUpload} hoje={dados.hoje} limiteVideoBytes={dados.limite_video_bytes} onClose={() => { setUploadAberto(false); setArquivosUpload([]) }} onDone={() => { setUploadAberto(false); setArquivosUpload([]); recarregar() }} onUploaded={recarregar} />}
    {servicoFotos && <ServicoTodasFotosModal servico={servicoFotos} servicos={dados.servicos} osId={os.id} fotografos={dados.fotografos} etapas={dados.etapas} onClose={() => setServicoFotos(null)} onChanged={recarregar} />}
  </main>
}