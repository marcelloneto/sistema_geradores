import { useMemo, useRef, useState } from 'react'
import { fotosApi } from './services/fotosApi'
import { useFotosOs } from './hooks/useFotosOs'
import {
  PAGE_SIZE_PADRAO_FOTOS,
  useLightboxPaginado,
  type MetaEdicaoFotoLightbox,
  type MetaExclusaoFotoLightbox,
} from './hooks/useLightboxPaginado'
import type { FotoOS, FotosOSInitialData, PermissoesFotos, ServicoFoto } from './types'
import { FotoLightboxModal } from './components/FotoLightboxModal'
import { NovoServicoModal } from './components/NovoServicoModal'
import { OsFotosHeader } from './components/OsFotosHeader'
import { ServicoGaleriaCard } from './components/ServicoGaleriaCard'
import { ServicoTodasFotosModal } from './components/ServicoTodasFotosModal'
import { UploadFotosModal } from './components/UploadFotosModal'

interface Props {
  initialData: FotosOSInitialData
}

const PERMISSOES_FALLBACK: PermissoesFotos = {
  criar_servico: true,
  editar_servico: true,
  excluir_servico: true,
  enviar_midia: true,
  editar_midia: true,
  excluir_midia: true,
}

export function FotosOsApp({ initialData }: Props) {
  const { dados, setDados, carregando, erro, recarregar } = useFotosOs(initialData.api_galeria)
  const [novoServico, setNovoServico] = useState(false)
  const [servicoEditando, setServicoEditando] = useState<ServicoFoto | null>(null)
  const [servicoFotos, setServicoFotos] = useState<ServicoFoto | null>(null)
  const [uploadAberto, setUploadAberto] = useState(false)
  const [servicoUploadId, setServicoUploadId] = useState<number | null>(null)
  const [arquivosUpload, setArquivosUpload] = useState<File[]>([])
  const [filtro, setFiltro] = useState('')
  const [mensagem, setMensagem] = useState('')
  const mainRef = useRef<HTMLElement>(null)

  const lightbox = useLightboxPaginado()

  const permissoes: PermissoesFotos = dados?.permissoes ?? PERMISSOES_FALLBACK

  const servicosFiltrados = useMemo(
    () =>
      (dados?.servicos ?? []).filter(
        (item) => !filtro || (item.nome + ' ' + item.descricao).toLocaleLowerCase().includes(filtro.toLocaleLowerCase()),
      ),
    [dados?.servicos, filtro],
  )

  function abrirUpload(servicoId?: number, files: File[] = []) {
    if (!permissoes.enviar_midia) return
    setServicoUploadId(servicoId ?? dados?.servicos[0]?.id ?? null)
    setArquivosUpload(files)
    setUploadAberto(true)
  }

  function abrirFotoDoCard(servico: ServicoFoto, indice: number) {
    if (servico.total_fotos <= 0) return
    lightbox.abrir({
      servicoId: servico.id,
      filtros: { ordem: 'recentes' },
      pageSize: PAGE_SIZE_PADRAO_FOTOS,
      totalInicial: servico.total_fotos,
      indiceInicial: indice,
      previaParcial: servico.fotos_preview ?? [],
    })
  }

  async function sincronizar(servico: ServicoFoto) {
    if (!window.confirm('Indexar as mídias novas que estão na pasta deste serviço?')) return
    try {
      const r = await fotosApi.sincronizar('/fotos/api/servicos/' + servico.id + '/sincronizar/')
      const ignoradas = r.ignoradas_cadastradas ? ' · ' + r.ignoradas_cadastradas + ' já cadastradas' : ''
      setMensagem(r.adicionadas + ' adicionadas · ' + r.duplicadas + ' duplicadas' + ignoradas + ' · ' + r.erros.length + ' erros')
      recarregar()
    } catch (e) {
      setMensagem(e instanceof Error ? e.message : 'Falha ao sincronizar a pasta.')
    }
  }

  async function excluir(servico: ServicoFoto) {
    if (!window.confirm('Excluir “' + servico.nome + '”? Os arquivos originais serão movidos para backup.')) return
    try {
      await fotosApi.excluirServico('/fotos/api/servicos/' + servico.id + '/')
      setMensagem('Serviço removido e arquivos enviados ao backup.')
      recarregar()
    } catch (e) {
      setMensagem(e instanceof Error ? e.message : 'Falha ao excluir o serviço.')
    }
  }

  function atualizarFotoPreview(atualizada: FotoOS, meta: MetaEdicaoFotoLightbox) {
    lightbox.atualizarFotoNoCache(atualizada, meta)
    setDados((atual) => {
      if (!atual) return atual
      return {
        ...atual,
        servicos: atual.servicos.map((serv) => ({
          ...serv,
          fotos_preview: serv.fotos_preview?.map((f) => (f.id === atualizada.id ? atualizada : f)),
        })),
      }
    })
    recarregar()
  }

  function tratarNovaFotoCriada(novaFoto: FotoOS, meta: { sessaoId: number }) {
    if (lightbox.sessaoId === meta.sessaoId) {
      lightbox.fechar()
    }
    setMensagem('Nova foto “' + novaFoto.nome_arquivo + '” salva no serviço.')
    recarregar()
  }

  async function excluirFotoPreview(foto: FotoOS, meta: MetaExclusaoFotoLightbox) {
    if (!dados) return
    await fotosApi.excluirFoto(foto.id, dados.os.id)
    lightbox.removerFotoNoCache(foto.id, meta)
    recarregar()
  }

  if (carregando && !dados) return <main className="p-12 text-center text-slate-500">Carregando galeria…</main>
  if (erro && !dados) {
    return (
      <main className="mx-auto max-w-5xl p-8">
        <p role="alert" className="rounded bg-red-50 p-4 text-red-700">
          {erro}
        </p>
        <a className="mt-4 inline-block text-blue-700" href={initialData.lista_os_url || '/fotos/'}>
          Voltar para as OSs
        </a>
      </main>
    )
  }
  if (!dados) return null
  const os = dados.os

  return (
    <main ref={mainRef} tabIndex={-1} className="mx-auto max-w-7xl space-y-5 p-4 outline-none md:p-8">
      <OsFotosHeader
        os={os}
        listaOsUrl={initialData.lista_os_url}
        totalServicos={os.total_servicos}
        totalFotos={os.total_fotos}
        filtro={filtro}
        permissoes={permissoes}
        urlRelatorioPdf={dados.url_relatorio_pdf}
        onFiltroChange={setFiltro}
        onNovoServico={() => setNovoServico(true)}
        onUpload={() => abrirUpload()}
      />

      {mensagem && (
        <div role="status" className="flex items-center justify-between rounded-lg bg-blue-50 p-3 text-sm text-blue-900">
          {mensagem}
          <button onClick={() => setMensagem('')}>Fechar</button>
        </div>
      )}

      {servicosFiltrados.length ? (
        <div className="space-y-4">
          {servicosFiltrados.map((servico) => (
            <ServicoGaleriaCard
              key={servico.id}
              servico={servico}
              permissoes={permissoes}
              onUpload={(files) => abrirUpload(servico.id, files)}
              onVerTodas={() => setServicoFotos(servico)}
              onAbrirFoto={(indice) => abrirFotoDoCard(servico, indice)}
              onEditar={() => setServicoEditando(servico)}
              onExcluir={() => excluir(servico)}
              onSincronizar={() => sincronizar(servico)}
            />
          ))}
        </div>
      ) : (
        <section className="rounded-xl border border-dashed bg-white p-12 text-center">
          <h2 className="font-semibold">
            {filtro ? 'Nenhum serviço corresponde à busca.' : 'Ainda não há serviços nesta OS.'}
          </h2>
          <p className="mt-1 text-sm text-slate-500">Crie um serviço para começar a organizar as fotos.</p>
          {!filtro && permissoes.criar_servico && (
            <button
              className="mt-4 rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800"
              onClick={() => setNovoServico(true)}
            >
              Criar primeiro serviço
            </button>
          )}
        </section>
      )}

      {(novoServico || servicoEditando) && (
        <NovoServicoModal
          apiUrl={'/fotos/api/os/' + os.id + '/servicos/'}
          sugestoes={dados.sugestoes_servicos}
          servico={servicoEditando}
          onClose={() => {
            setNovoServico(false)
            setServicoEditando(null)
          }}
          onSaved={() => {
            setNovoServico(false)
            setServicoEditando(null)
            recarregar()
          }}
        />
      )}

      {uploadAberto && (
        <UploadFotosModal
          osId={os.id}
          servicos={dados.servicos}
          sugestoesServicos={dados.sugestoes_servicos}
          podeCriarServico={permissoes.criar_servico}
          fotografos={dados.fotografos}
          etapas={dados.etapas}
          servicoInicialId={servicoUploadId}
          arquivosIniciais={arquivosUpload}
          hoje={dados.hoje}
          limiteVideoBytes={dados.limite_video_bytes}
          onClose={() => {
            setUploadAberto(false)
            setArquivosUpload([])
          }}
          onDone={() => {
            setUploadAberto(false)
            setArquivosUpload([])
            recarregar()
          }}
          onUploaded={recarregar}
          onServicoCriado={() => recarregar()}
        />
      )}

      {servicoFotos && (
        <ServicoTodasFotosModal
          servico={servicoFotos}
          servicos={dados.servicos}
          osId={os.id}
          fotografos={dados.fotografos}
          etapas={dados.etapas}
          permissoes={permissoes}
          onClose={() => setServicoFotos(null)}
          onChanged={recarregar}
        />
      )}

      {lightbox.aberto && (
        <FotoLightboxModal
          foto={lightbox.fotoAtual}
          indiceGlobal={lightbox.indiceGlobal}
          total={lightbox.total}
          carregando={lightbox.carregando}
          erroCarregamento={lightbox.erroCarregamento}
          sessaoId={lightbox.sessaoId}
          fotografos={dados.fotografos}
          etapas={dados.etapas}
          permissoes={permissoes}
          onNavegarDelta={lightbox.navegarDelta}
          onTentarNovamente={lightbox.tentarNovamente}
          onClose={() => lightbox.fechar()}
          onUpdated={atualizarFotoPreview}
          onNovaFotoCriada={tratarNovaFotoCriada}
          onDelete={excluirFotoPreview}
          onErroExterno={setMensagem}
          onRevalidarOrigem={recarregar}
          onRestaurarFocoFallback={() => mainRef.current?.focus({ preventScroll: true })}
        />
      )}
    </main>
  )
}
