import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { CheckSquare, Download, Play, X } from 'lucide-react'
import {
  criarChaveConsultaLightbox,
  normalizarFiltrosLightbox,
  PAGE_SIZE_PADRAO_FOTOS,
  useLightboxPaginado,
  type FiltrosLightboxFotos,
  type MetaEdicaoFotoLightbox,
  type MetaExclusaoFotoLightbox,
  type ResumoFechamentoLightbox,
} from '../hooks/useLightboxPaginado'
import { fotosApi } from '../services/fotosApi'
import type { EtapaFoto, FotoOS, Fotografo, Pagina, PermissoesFotos, ServicoFoto } from '../types'
import { FotoLightboxModal } from './FotoLightboxModal'

interface Props {
  servico: ServicoFoto
  servicos: ServicoFoto[]
  osId: number
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  permissoes: PermissoesFotos
  onClose: () => void
  onChanged: () => void
}

interface SnapshotPaginaGrid {
  pagina: Pagina<FotoOS>
  filtros: FiltrosLightboxFotos
  chaveConsulta: string
}

function dia(value: string) {
  return new Intl.DateTimeFormat('pt-BR').format(new Date(value + 'T12:00:00'))
}

export function ServicoTodasFotosModal({
  servico,
  servicos,
  osId,
  fotografos,
  etapas,
  permissoes,
  onClose,
  onChanged,
}: Props) {
  const [snapshot, setSnapshot] = useState<SnapshotPaginaGrid | null>(null)
  const [carregandoGrid, setCarregandoGrid] = useState(true)
  const [paginaNum, setPaginaNum] = useState(1)
  const [etapa, setEtapa] = useState<EtapaFoto>('')
  const [fotografo, setFotografo] = useState('')
  const [apenasDestaque, setApenasDestaque] = useState(false)
  const [busca, setBusca] = useState('')
  const [buscaDebounced, setBuscaDebounced] = useState('')
  const [selecionadas, setSelecionadas] = useState<number[]>([])
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')
  const [acao, setAcao] = useState('')
  const [fotografoLote, setFotografoLote] = useState('')
  const [etapaLote, setEtapaLote] = useState<EtapaFoto>('')
  const [destino, setDestino] = useState<number>(0)
  const [aguardando, setAguardando] = useState(false)
  const [recarregarToken, setRecarregarToken] = useState(0)

  const pularProximaCargaRef = useRef<{ pagina: number; chaveConsulta: string } | null>(null)
  const botaoFecharGridRef = useRef<HTMLButtonElement>(null)
  const paginaNumRef = useRef(paginaNum)
  paginaNumRef.current = paginaNum

  const filtrosAtuais = useMemo<FiltrosLightboxFotos>(
    () =>
      normalizarFiltrosLightbox({
        etapa,
        fotografo,
        apenas_destaque: apenasDestaque,
        busca: buscaDebounced,
        ordem: 'recentes',
      }),
    [etapa, fotografo, apenasDestaque, buscaDebounced],
  )

  const chaveConsultaAtual = useMemo(
    () => criarChaveConsultaLightbox(servico.id, filtrosAtuais, PAGE_SIZE_PADRAO_FOTOS),
    [servico.id, filtrosAtuais],
  )
  const chaveConsultaAtualRef = useRef(chaveConsultaAtual)
  chaveConsultaAtualRef.current = chaveConsultaAtual
  const filtrosAtuaisRef = useRef(filtrosAtuais)
  filtrosAtuaisRef.current = filtrosAtuais

  const dispararRecarga = useCallback(() => {
    pularProximaCargaRef.current = null
    setRecarregarToken((atual) => atual + 1)
  }, [])

  const sincronizarGradeAoFechar = useCallback(
    (resumo: ResumoFechamentoLightbox | null) => {
      if (!resumo) return
      if (resumo.total <= 0) {
        pularProximaCargaRef.current = null
        if (paginaNumRef.current !== 1) {
          setPaginaNum(1)
        } else {
          dispararRecarga()
        }
        return
      }

      const mesmaConsulta = resumo.chaveConsulta === chaveConsultaAtualRef.current
      if (mesmaConsulta && resumo.paginaCompleta) {
        setSnapshot({
          pagina: resumo.paginaCompleta,
          filtros: filtrosAtuaisRef.current,
          chaveConsulta: resumo.chaveConsulta,
        })
        setCarregandoGrid(false)
        setErro('')
        if (paginaNumRef.current !== resumo.paginaAtual) {
          pularProximaCargaRef.current = {
            pagina: resumo.paginaAtual,
            chaveConsulta: resumo.chaveConsulta,
          }
          setPaginaNum(resumo.paginaAtual)
        }
        return
      }

      if (paginaNumRef.current !== resumo.paginaAtual) {
        setPaginaNum(resumo.paginaAtual)
      } else if (resumo.houveMutacao) {
        dispararRecarga()
      }
    },
    [dispararRecarga],
  )

  const lightbox = useLightboxPaginado(sincronizarGradeAoFechar)
  const lightboxAbertoRef = useRef(lightbox.aberto)
  lightboxAbertoRef.current = lightbox.aberto

  useEffect(() => {
    const timer = window.setTimeout(() => setBuscaDebounced(busca), 250)
    return () => window.clearTimeout(timer)
  }, [busca])

  useEffect(() => {
    const pular = pularProximaCargaRef.current
    if (pular && pular.pagina === paginaNum && pular.chaveConsulta === chaveConsultaAtual) {
      pularProximaCargaRef.current = null
      return
    }

    const controller = new AbortController()
    const filtrosDaRequisicao = filtrosAtuais
    const chaveDaRequisicao = chaveConsultaAtual
    setCarregandoGrid(true)

    fotosApi
      .listarFotos(
        '/fotos/api/servicos/' + servico.id + '/fotos/',
        {
          etapa: filtrosDaRequisicao.etapa,
          fotografo: filtrosDaRequisicao.fotografo,
          apenas_destaque: filtrosDaRequisicao.apenas_destaque,
          busca: filtrosDaRequisicao.busca,
          page: paginaNum,
          page_size: PAGE_SIZE_PADRAO_FOTOS,
          ordem: filtrosDaRequisicao.ordem,
        },
        controller.signal,
      )
      .then((result) => {
        if (!controller.signal.aborted) {
          setSnapshot({
            pagina: result,
            filtros: filtrosDaRequisicao,
            chaveConsulta: chaveDaRequisicao,
          })
          setCarregandoGrid(false)
          setErro('')
        }
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) return
        setCarregandoGrid(false)
        setErro(e instanceof Error ? e.message : 'Falha ao carregar as mídias.')
      })
    return () => controller.abort()
  }, [servico.id, filtrosAtuais, chaveConsultaAtual, paginaNum, recarregarToken])

  const pagina = snapshot?.pagina ?? null
  const fotos = pagina?.results ?? []
  const gridAlinhado = Boolean(
    snapshot &&
      !carregandoGrid &&
      snapshot.chaveConsulta === chaveConsultaAtual &&
      busca === buscaDebounced,
  )

  const grupos = useMemo(() => {
    const resultado = new Map<string, FotoOS[]>()
    fotos.forEach((foto) => resultado.set(foto.data_referencia, [...(resultado.get(foto.data_referencia) ?? []), foto]))
    return Array.from(resultado.entries())
  }, [fotos])

  const temAcoesLote = permissoes.editar_midia || permissoes.excluir_midia

  function abrirNoLightbox(foto: FotoOS) {
    if (!snapshot || !gridAlinhado) return
    const indiceLocal = snapshot.pagina.results.findIndex((item) => item.id === foto.id)
    if (indiceLocal < 0) return
    const indiceGlobal = (snapshot.pagina.page - 1) * snapshot.pagina.page_size + indiceLocal
    lightbox.abrir({
      servicoId: servico.id,
      filtros: snapshot.filtros,
      pageSize: snapshot.pagina.page_size,
      totalInicial: snapshot.pagina.count,
      indiceInicial: indiceGlobal,
      paginaInicialCompleta: snapshot.pagina,
    })
  }

  function fecharLightbox() {
    const resumo = lightbox.fechar()
    sincronizarGradeAoFechar(resumo)
  }

  async function aplicarAcao() {
    if (!selecionadas.length || !acao) return
    const confirmacao =
      acao === 'excluir'
        ? window.confirm('Mover as mídias selecionadas para o backup e removê-las da galeria?')
        : true
    if (!confirmacao) return
    setAguardando(true)
    setErro('')
    const payload: Record<string, unknown> = { foto_ids: selecionadas, os_id: osId, acao }
    if (acao === 'definir_fotografo') payload.fotografo_key = fotografoLote
    if (acao === 'definir_etapa') payload.etapa = etapaLote
    if (acao === 'marcar_destaque') payload.destaque_relatorio = true
    if (acao === 'desmarcar_destaque') {
      payload.acao = 'marcar_destaque'
      payload.destaque_relatorio = false
    }
    if (acao === 'mover_servico') payload.servico_destino_id = destino
    try {
      await fotosApi.acaoLote('/fotos/api/fotos/acao-lote/', payload)
      setSelecionadas([])
      setAcao('')
      dispararRecarga()
      onChanged()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao executar a ação em lote.')
    } finally {
      setAguardando(false)
    }
  }

  async function baixarSelecionadas() {
    try {
      await fotosApi.baixarZipSelecionadas('/fotos/os/' + osId + '/zip/', selecionadas, osId)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Falha ao criar o ZIP.')
    }
  }

  function atualizarFoto(atualizada: FotoOS, meta: MetaEdicaoFotoLightbox) {
    lightbox.atualizarFotoNoCache(atualizada, meta)
    setSnapshot((atual) =>
      atual
        ? {
            ...atual,
            pagina: {
              ...atual.pagina,
              results: atual.pagina.results.map((foto) => (foto.id === atualizada.id ? atualizada : foto)),
            },
          }
        : atual,
    )
    if (!lightboxAbertoRef.current) {
      dispararRecarga()
    }
    onChanged()
  }

  function tratarNovaFotoCriada(novaFoto: FotoOS, meta: { sessaoId: number }) {
    const filtrosAtivosNoGrid = Boolean(etapa || fotografo || apenasDestaque || buscaDebounced)
    setAviso(
      filtrosAtivosNoGrid
        ? 'Nova foto “' +
            novaFoto.nome_arquivo +
            '” salva no serviço (pode ficar oculta enquanto os filtros atuais estiverem ativos).'
        : 'Nova foto “' + novaFoto.nome_arquivo + '” salva no serviço.',
    )
    if (lightbox.sessaoId === meta.sessaoId) {
      const resumo = lightbox.fechar()
      pularProximaCargaRef.current = null
      const paginaAlvo = resumo && resumo.paginaAtual > 0 ? resumo.paginaAtual : paginaNumRef.current
      if (paginaNumRef.current !== paginaAlvo) {
        setPaginaNum(paginaAlvo)
      } else {
        dispararRecarga()
      }
    } else {
      dispararRecarga()
    }
    onChanged()
  }

  async function excluirUma(foto: FotoOS, meta: MetaExclusaoFotoLightbox) {
    await fotosApi.excluirFoto(foto.id, osId)
    setSelecionadas((ids) => ids.filter((id) => id !== foto.id))
    lightbox.removerFotoNoCache(foto.id, meta)
    if (!lightboxAbertoRef.current) {
      dispararRecarga()
    }
    onChanged()
  }

  return (
    <div
      className="fixed inset-0 z-40 overflow-y-auto bg-slate-950/60 p-3 md:p-8"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <section className="mx-auto max-w-7xl rounded-2xl bg-white p-4 shadow-2xl md:p-6">
        <header className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-2xl font-bold">{servico.nome}</h2>
            <p className="text-sm text-slate-500">
              {pagina?.count ?? servico.total_fotos} mídias · agrupadas pela data de referência
            </p>
          </div>
          <button ref={botaoFecharGridRef} type="button" aria-label="Fechar" onClick={onClose}>
            <X />
          </button>
        </header>

        <div className="mt-4 grid gap-2 md:grid-cols-4">
          <input
            className="rounded border px-3 py-2"
            placeholder="Buscar nome, legenda ou fotógrafo"
            value={busca}
            onChange={(e) => {
              setBusca(e.target.value)
              setPaginaNum(1)
            }}
          />
          <select
            className="rounded border px-3 py-2"
            value={etapa}
            onChange={(e) => {
              setEtapa(e.target.value as EtapaFoto)
              setPaginaNum(1)
            }}
          >
            {etapas.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          <select
            className="rounded border px-3 py-2"
            value={fotografo}
            onChange={(e) => {
              setFotografo(e.target.value)
              setPaginaNum(1)
            }}
          >
            <option value="">Todos os fotógrafos</option>
            {fotografos.map((f) => (
              <option key={f.key} value={f.key}>
                {f.label}
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2 rounded border px-3 py-2 text-sm">
            <input
              type="checkbox"
              checked={apenasDestaque}
              onChange={(e) => {
                setApenasDestaque(e.target.checked)
                setPaginaNum(1)
              }}
            />
            Somente destaques
          </label>
        </div>

        {selecionadas.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg bg-blue-50 p-3 text-sm">
            <CheckSquare size={18} />
            <strong>{selecionadas.length} selecionadas</strong>
            <button className="rounded border bg-white px-2 py-1 hover:bg-slate-50" onClick={baixarSelecionadas}>
              <Download size={14} className="mr-1 inline" />
              ZIP
            </button>
            {temAcoesLote && (
              <>
                <select className="rounded border px-2 py-1" value={acao} onChange={(e) => setAcao(e.target.value)}>
                  <option value="">Ação em lote…</option>
                  {permissoes.editar_midia && <option value="definir_fotografo">Definir fotógrafo</option>}
                  {permissoes.editar_midia && <option value="definir_etapa">Alterar etapa</option>}
                  {permissoes.editar_midia && <option value="marcar_destaque">Marcar destaque</option>}
                  {permissoes.editar_midia && <option value="desmarcar_destaque">Desmarcar destaque</option>}
                  {permissoes.editar_midia && <option value="mover_servico">Mover para serviço</option>}
                  {permissoes.excluir_midia && <option value="excluir">Excluir (backup)</option>}
                </select>
                {acao === 'definir_fotografo' && (
                  <select className="rounded border px-2 py-1" value={fotografoLote} onChange={(e) => setFotografoLote(e.target.value)}>
                    <option value="">Não informado</option>
                    {fotografos.map((f) => (
                      <option key={f.key} value={f.key}>
                        {f.label}
                      </option>
                    ))}
                  </select>
                )}
                {acao === 'definir_etapa' && (
                  <select className="rounded border px-2 py-1" value={etapaLote} onChange={(e) => setEtapaLote(e.target.value as EtapaFoto)}>
                    {etapas.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                )}
                {acao === 'mover_servico' && (
                  <select className="rounded border px-2 py-1" value={destino} onChange={(e) => setDestino(Number(e.target.value))}>
                    <option value={0}>Escolha o serviço</option>
                    {servicos
                      .filter((item) => item.id !== servico.id)
                      .map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.nome}
                        </option>
                      ))}
                  </select>
                )}
                {acao && (
                  <button
                    disabled={aguardando || (acao === 'mover_servico' && !destino)}
                    className="rounded bg-blue-700 px-3 py-1 text-white disabled:opacity-40"
                    onClick={aplicarAcao}
                  >
                    {aguardando ? 'Aplicando…' : 'Aplicar'}
                  </button>
                )}
              </>
            )}
            <button className="ml-auto text-slate-500 hover:underline" onClick={() => setSelecionadas([])}>
              Limpar seleção
            </button>
          </div>
        )}

        {erro && (
          <p role="alert" className="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">
            {erro}
          </p>
        )}

        {aviso && (
          <div role="status" className="mt-3 flex items-center justify-between rounded bg-emerald-50 p-2.5 text-sm text-emerald-900">
            <span>{aviso}</span>
            <button type="button" className="ml-3 text-xs font-semibold hover:underline" onClick={() => setAviso('')}>
              Fechar
            </button>
          </div>
        )}

        {!pagina ? (
          <p className="p-12 text-center text-slate-500">Carregando mídias…</p>
        ) : fotos.length ? (
          <div className={'mt-5 space-y-6' + (carregandoGrid ? ' opacity-60 transition-opacity' : '')}>
            {grupos.map(([data, items]) => (
              <section key={data}>
                <h3 className="mb-2 border-b pb-2 font-semibold">{dia(data)}</h3>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                  {items.map((foto) => (
                    <article key={foto.id} className="relative overflow-hidden rounded-lg border">
                      <label className="absolute left-2 top-2 z-10 rounded bg-white/90 p-1">
                        <input
                          aria-label={'Selecionar ' + foto.nome_arquivo}
                          type="checkbox"
                          checked={selecionadas.includes(foto.id)}
                          onChange={(e) =>
                            setSelecionadas((ids) =>
                              e.target.checked ? [...ids, foto.id] : ids.filter((id) => id !== foto.id),
                            )
                          }
                        />
                      </label>
                      <button
                        type="button"
                        disabled={!gridAlinhado}
                        className="block w-full text-left disabled:cursor-wait"
                        onClick={() => abrirNoLightbox(foto)}
                      >
                        {foto.tipo_midia === 'video' ? (
                          <div className="flex aspect-[4/3] w-full flex-col items-center justify-center bg-slate-900 text-white">
                            <Play size={24} />
                            <span className="mt-1 text-xs font-semibold">Vídeo MP4</span>
                          </div>
                        ) : (
                          <img
                            className="aspect-[4/3] w-full object-cover"
                            src={foto.thumb_url}
                            loading="lazy"
                            alt={foto.legenda || foto.nome_arquivo}
                          />
                        )}
                        <div className="p-2">
                          <p className="truncate text-xs font-medium">{foto.nome_arquivo}</p>
                          <p className="truncate text-xs text-slate-500">
                            {foto.legenda || foto.fotografo_nome || foto.etapa || 'Sem descrição'}
                          </p>
                        </div>
                      </button>
                    </article>
                  ))}
                </div>
              </section>
            ))}
          </div>
        ) : (
          <p className="p-12 text-center text-slate-500">Nenhuma mídia encontrada.</p>
        )}

        {pagina && pagina.pages > 1 && (
          <nav className="mt-5 flex justify-center gap-3">
            <button
              className="rounded border px-3 py-2 disabled:opacity-40"
              disabled={!pagina.has_previous || carregandoGrid}
              onClick={() => setPaginaNum((n) => n - 1)}
            >
              Anterior
            </button>
            <span className="py-2 text-sm">
              Página {pagina.page} de {pagina.pages}
            </span>
            <button
              className="rounded border px-3 py-2 disabled:opacity-40"
              disabled={!pagina.has_next || carregandoGrid}
              onClick={() => setPaginaNum((n) => n + 1)}
            >
              Próxima
            </button>
          </nav>
        )}
      </section>

      {lightbox.aberto && (
        <FotoLightboxModal
          foto={lightbox.fotoAtual}
          indiceGlobal={lightbox.indiceGlobal}
          total={lightbox.total}
          carregando={lightbox.carregando}
          erroCarregamento={lightbox.erroCarregamento}
          sessaoId={lightbox.sessaoId}
          fotografos={fotografos}
          etapas={etapas}
          permissoes={permissoes}
          onNavegarDelta={lightbox.navegarDelta}
          onTentarNovamente={lightbox.tentarNovamente}
          onClose={fecharLightbox}
          onUpdated={atualizarFoto}
          onNovaFotoCriada={tratarNovaFotoCriada}
          onDelete={excluirUma}
          onErroExterno={setErro}
          onRevalidarOrigem={() => {
            dispararRecarga()
            onChanged()
          }}
          onRestaurarFocoFallback={() => botaoFecharGridRef.current?.focus({ preventScroll: true })}
        />
      )}
    </div>
  )
}
