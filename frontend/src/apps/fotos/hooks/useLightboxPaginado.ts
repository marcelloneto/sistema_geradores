import { useCallback, useEffect, useRef, useState } from 'react'
import { fotosApi, type FiltrosFotos } from '../services/fotosApi'
import type { EtapaFoto, FotoOS, Pagina } from '../types'

export const PAGE_SIZE_PADRAO_FOTOS = 60

export interface FiltrosLightboxFotos {
  etapa?: EtapaFoto
  fotografo?: string
  data_inicio?: string
  data_fim?: string
  apenas_destaque?: boolean
  busca?: string
  ordem: string
}

export interface AberturaLightboxParams {
  servicoId: number
  filtros: FiltrosLightboxFotos
  pageSize?: number
  totalInicial: number
  indiceInicial: number
  paginaInicialCompleta?: Pagina<FotoOS>
  previaParcial?: FotoOS[]
}

export interface MetaEdicaoFotoLightbox {
  fotoAnterior?: FotoOS
  indiceOriginal?: number
  fotografoKeyEnviado?: boolean
  sessaoId?: number
}

export interface MetaExclusaoFotoLightbox {
  indiceOriginal?: number
  sessaoId?: number
}

export interface ResumoFechamentoLightbox {
  servicoId: number
  chaveConsulta: string
  paginaAtual: number
  indiceGlobal: number
  total: number
  paginaCompleta: Pagina<FotoOS> | null
  houveMutacao: boolean
}

interface PedidoPendente {
  controller: AbortController
  geracao: number
  versaoMutacaoInicio: number
  tipo: 'ativa' | 'prefetch'
}

interface EdicaoRecenteFoto {
  foto: FotoOS
  versaoMutacao: number
}

interface SessaoLightbox {
  id: number
  servicoId: number
  filtros: FiltrosLightboxFotos
  chaveConsulta: string
  pageSize: number
  total: number
  indiceGlobal: number
  paginasCompletas: Map<number, FotoOS[]>
  previaParcial: FotoOS[] | null
  pendentes: Map<number, PedidoPendente>
  prefetchFalhas: Set<number>
  erroAtivo: { pagina: number; mensagem: string } | null
  geracao: number
  versaoMutacao: number
  edicoesRecentes: Map<number, EdicaoRecenteFoto>
  houveMutacao: boolean
}

export function normalizarFiltrosLightbox(filtros: FiltrosLightboxFotos): FiltrosLightboxFotos {
  return {
    etapa: filtros.etapa || '',
    fotografo: filtros.fotografo || '',
    data_inicio: filtros.data_inicio || '',
    data_fim: filtros.data_fim || '',
    apenas_destaque: Boolean(filtros.apenas_destaque),
    busca: filtros.busca || '',
    ordem: filtros.ordem || 'recentes',
  }
}

export function criarChaveConsultaLightbox(
  servicoId: number,
  filtros: FiltrosLightboxFotos,
  pageSize: number,
): string {
  const norm = normalizarFiltrosLightbox(filtros)
  return JSON.stringify([
    servicoId,
    pageSize,
    norm.etapa,
    norm.fotografo,
    norm.data_inicio,
    norm.data_fim,
    norm.apenas_destaque,
    norm.busca,
    norm.ordem,
  ])
}

function montarFiltrosApi(
  filtros: FiltrosLightboxFotos,
  page: number,
  pageSize: number,
): FiltrosFotos {
  const params: FiltrosFotos = {
    ordem: filtros.ordem || 'recentes',
    page,
    page_size: pageSize,
  }
  if (filtros.etapa) params.etapa = filtros.etapa
  if (filtros.fotografo) params.fotografo = filtros.fotografo
  if (filtros.data_inicio) params.data_inicio = filtros.data_inicio
  if (filtros.data_fim) params.data_fim = filtros.data_fim
  if (filtros.apenas_destaque) params.apenas_destaque = true
  if (filtros.busca) params.busca = filtros.busca
  return params
}

function edicaoPodeAlterarFiltro(
  filtros: FiltrosLightboxFotos,
  anterior: FotoOS | undefined,
  atualizada: FotoOS,
  fotografoKeyEnviado?: boolean,
): boolean {
  if (filtros.etapa && (!anterior || anterior.etapa !== atualizada.etapa)) return true
  if (
    filtros.fotografo &&
    (fotografoKeyEnviado || !anterior || anterior.fotografo_nome !== atualizada.fotografo_nome)
  ) {
    return true
  }
  if (
    filtros.apenas_destaque &&
    (!anterior || anterior.destaque_relatorio !== atualizada.destaque_relatorio)
  ) {
    return true
  }
  if (
    filtros.busca &&
    (!anterior ||
      anterior.legenda !== atualizada.legenda ||
      anterior.fotografo_nome !== atualizada.fotografo_nome ||
      fotografoKeyEnviado)
  ) {
    return true
  }
  return false
}

function obterFotoNaPosicao(sessao: SessaoLightbox, indiceGlobal: number): FotoOS | null {
  if (sessao.total <= 0 || indiceGlobal < 0 || indiceGlobal >= sessao.total) return null
  const paginaAlvo = Math.floor(indiceGlobal / sessao.pageSize) + 1
  const offset = indiceGlobal % sessao.pageSize
  const completa = sessao.paginasCompletas.get(paginaAlvo)
  if (completa) {
    return completa[offset] ?? null
  }
  if (paginaAlvo === 1 && sessao.previaParcial && offset < sessao.previaParcial.length) {
    return sessao.previaParcial[offset] ?? null
  }
  return null
}

function localizarPaginaDaFoto(sessao: SessaoLightbox, fotoId: number): number | null {
  for (const [paginaNum, itens] of sessao.paginasCompletas.entries()) {
    if (itens.some((f) => f.id === fotoId)) return paginaNum
  }
  if (sessao.previaParcial?.some((f) => f.id === fotoId)) return 1
  return null
}

function localizarIndiceDaFoto(sessao: SessaoLightbox, fotoId: number): number | null {
  for (const [paginaNum, itens] of sessao.paginasCompletas.entries()) {
    const idx = itens.findIndex((f) => f.id === fotoId)
    if (idx >= 0) return (paginaNum - 1) * sessao.pageSize + idx
  }
  if (sessao.previaParcial) {
    const idx = sessao.previaParcial.findIndex((f) => f.id === fotoId)
    if (idx >= 0) return idx
  }
  return null
}

function montarPaginaCompletaCache(sessao: SessaoLightbox, paginaNum: number): Pagina<FotoOS> | null {
  const results = sessao.paginasCompletas.get(paginaNum)
  if (!results) return null
  const pages = Math.max(1, Math.ceil(sessao.total / sessao.pageSize))
  return {
    results: [...results],
    count: sessao.total,
    page: paginaNum,
    page_size: sessao.pageSize,
    pages,
    has_next: paginaNum < pages,
    has_previous: paginaNum > 1,
  }
}

export function useLightboxPaginado(onAutoFechar?: (resumo: ResumoFechamentoLightbox) => void) {
  const sessaoRef = useRef<SessaoLightbox | null>(null)
  const seqSessaoRef = useRef(0)
  const onAutoFecharRef = useRef(onAutoFechar)
  onAutoFecharRef.current = onAutoFechar

  const [, setVersao] = useState(0)
  const notificar = useCallback(() => {
    setVersao((v) => v + 1)
  }, [])

  const abortarTodosPendentes = useCallback((sessao: SessaoLightbox | null) => {
    if (!sessao) return
    for (const pedido of sessao.pendentes.values()) {
      pedido.controller.abort()
    }
    sessao.pendentes.clear()
  }, [])

  const invalidarAPartirDe = useCallback((sessao: SessaoLightbox, paginaInicial: number) => {
    sessao.geracao += 1
    for (const paginaNum of Array.from(sessao.paginasCompletas.keys())) {
      if (paginaNum >= paginaInicial) {
        sessao.paginasCompletas.delete(paginaNum)
      }
    }
    if (paginaInicial <= 1) {
      sessao.previaParcial = null
    }
    for (const [paginaNum, pedido] of Array.from(sessao.pendentes.entries())) {
      if (paginaNum >= paginaInicial) {
        pedido.controller.abort()
        sessao.pendentes.delete(paginaNum)
      }
    }
    for (const paginaNum of Array.from(sessao.prefetchFalhas.values())) {
      if (paginaNum >= paginaInicial) {
        sessao.prefetchFalhas.delete(paginaNum)
      }
    }
    if (sessao.erroAtivo && sessao.erroAtivo.pagina >= paginaInicial) {
      sessao.erroAtivo = null
    }
  }, [])

  const montarResumoSessao = useCallback((sessao: SessaoLightbox): ResumoFechamentoLightbox => {
    const paginaAtual =
      sessao.total > 0 ? Math.floor(sessao.indiceGlobal / sessao.pageSize) + 1 : 1
    return {
      servicoId: sessao.servicoId,
      chaveConsulta: sessao.chaveConsulta,
      paginaAtual,
      indiceGlobal: sessao.indiceGlobal,
      total: sessao.total,
      paginaCompleta: montarPaginaCompletaCache(sessao, paginaAtual),
      houveMutacao: sessao.houveMutacao,
    }
  }, [])

  const encerrarPorConjuntoVazio = useCallback(
    (sessao: SessaoLightbox) => {
      const resumo: ResumoFechamentoLightbox = {
        servicoId: sessao.servicoId,
        chaveConsulta: sessao.chaveConsulta,
        paginaAtual: 1,
        indiceGlobal: 0,
        total: 0,
        paginaCompleta: null,
        houveMutacao: sessao.houveMutacao,
      }
      abortarTodosPendentes(sessao)
      sessaoRef.current = null
      notificar()
      onAutoFecharRef.current?.(resumo)
    },
    [abortarTodosPendentes, notificar],
  )

  const buscarPaginaRef = useRef<
    (sessao: SessaoLightbox, paginaNum: number, tipo: 'ativa' | 'prefetch') => void
  >(() => {})

  const agendarPrefetch = useCallback((sessao: SessaoLightbox) => {
    if (sessao.total <= 0) return
    const paginaAlvo = Math.floor(sessao.indiceGlobal / sessao.pageSize) + 1
    const offset = sessao.indiceGlobal % sessao.pageSize
    const totalPaginas = Math.max(1, Math.ceil(sessao.total / sessao.pageSize))

    // Prévia parcial dos cards cobre apenas parte da página 1; ao chegar perto do fim da prévia, pré-carrega página 1 completa.
    if (
      paginaAlvo === 1 &&
      !sessao.paginasCompletas.has(1) &&
      sessao.previaParcial &&
      sessao.total > sessao.previaParcial.length &&
      offset >= Math.max(0, sessao.previaParcial.length - 3) &&
      !sessao.prefetchFalhas.has(1)
    ) {
      buscarPaginaRef.current(sessao, 1, 'prefetch')
    }

    // Últimas 3 posições da página atual → pré-carrega próxima página
    if (
      paginaAlvo < totalPaginas &&
      offset >= sessao.pageSize - 3 &&
      !sessao.paginasCompletas.has(paginaAlvo + 1) &&
      !sessao.prefetchFalhas.has(paginaAlvo + 1)
    ) {
      buscarPaginaRef.current(sessao, paginaAlvo + 1, 'prefetch')
    }

    // Primeiras 3 posições da página atual → pré-carrega página anterior
    if (
      paginaAlvo > 1 &&
      offset <= 2 &&
      !sessao.paginasCompletas.has(paginaAlvo - 1) &&
      !sessao.prefetchFalhas.has(paginaAlvo - 1)
    ) {
      buscarPaginaRef.current(sessao, paginaAlvo - 1, 'prefetch')
    }
  }, [])

  const garantirPosicaoAtual = useCallback(
    (sessao: SessaoLightbox, forcarRetry = false) => {
      if (sessao.total <= 0) {
        encerrarPorConjuntoVazio(sessao)
        return
      }
      const paginaAlvo = Math.floor(sessao.indiceGlobal / sessao.pageSize) + 1
      const offset = sessao.indiceGlobal % sessao.pageSize
      const temCompleta = sessao.paginasCompletas.has(paginaAlvo)
      const cobertoPorPrevia =
        !temCompleta &&
        paginaAlvo === 1 &&
        Boolean(sessao.previaParcial && offset < sessao.previaParcial.length)

      if (!temCompleta && !cobertoPorPrevia) {
        if (forcarRetry || sessao.erroAtivo?.pagina !== paginaAlvo) {
          sessao.erroAtivo = null
          buscarPaginaRef.current(sessao, paginaAlvo, 'ativa')
        }
      } else if (sessao.erroAtivo && sessao.erroAtivo.pagina !== paginaAlvo) {
        sessao.erroAtivo = null
      }

      agendarPrefetch(sessao)
    },
    [agendarPrefetch, encerrarPorConjuntoVazio],
  )

  buscarPaginaRef.current = (sessao: SessaoLightbox, paginaNum: number, tipo: 'ativa' | 'prefetch') => {
    if (paginaNum < 1) return
    if (sessao.paginasCompletas.has(paginaNum)) return

    const existente = sessao.pendentes.get(paginaNum)
    if (existente) {
      if (tipo === 'ativa' && existente.tipo === 'prefetch') {
        existente.tipo = 'ativa'
        sessao.erroAtivo = null
        notificar()
      }
      return
    }

    if (tipo === 'ativa') {
      sessao.prefetchFalhas.delete(paginaNum)
      sessao.erroAtivo = null
    }

    const controller = new AbortController()
    const geracaoPedido = sessao.geracao
    const versaoMutacaoInicio = sessao.versaoMutacao
    const sessionId = sessao.id
    const pedido: PedidoPendente = { controller, geracao: geracaoPedido, versaoMutacaoInicio, tipo }
    sessao.pendentes.set(paginaNum, pedido)
    if (tipo === 'ativa') {
      notificar()
    }

    const url = '/fotos/api/servicos/' + sessao.servicoId + '/fotos/'
    const params = montarFiltrosApi(sessao.filtros, paginaNum, sessao.pageSize)

    fotosApi
      .listarFotos(url, params, controller.signal)
      .then((resp) => {
        if (controller.signal.aborted) return
        const atual = sessaoRef.current
        if (!atual || atual.id !== sessionId) return
        const pendenteAtual = atual.pendentes.get(paginaNum)
        if (!pendenteAtual || pendenteAtual.controller !== controller) return
        atual.pendentes.delete(paginaNum)
        if (pendenteAtual.geracao !== atual.geracao) return

        const pageRecebida = resp.page
        const resultadosMesclados = resp.results.map((item) => {
          const recente = atual.edicoesRecentes.get(item.id)
          if (recente && recente.versaoMutacao > pendenteAtual.versaoMutacaoInicio) {
            return recente.foto
          }
          return item
        })
        atual.paginasCompletas.set(pageRecebida, resultadosMesclados)
        if (pageRecebida === 1) {
          atual.previaParcial = null
        }
        atual.prefetchFalhas.delete(pageRecebida)
        atual.prefetchFalhas.delete(paginaNum)
        if (atual.erroAtivo && (atual.erroAtivo.pagina === paginaNum || atual.erroAtivo.pagina === pageRecebida)) {
          atual.erroAtivo = null
        }

        atual.total = resp.count
        if (atual.total <= 0) {
          encerrarPorConjuntoVazio(atual)
          return
        }

        if (atual.indiceGlobal >= atual.total) {
          atual.indiceGlobal = atual.total - 1
        }

        const paginaAtivaAgora = Math.floor(atual.indiceGlobal / atual.pageSize) + 1
        if (
          !atual.paginasCompletas.has(paginaAtivaAgora) &&
          paginaAtivaAgora <= Math.max(1, resp.pages) &&
          !(paginaAtivaAgora === 1 && atual.previaParcial && (atual.indiceGlobal % atual.pageSize) < atual.previaParcial.length)
        ) {
          buscarPaginaRef.current(atual, paginaAtivaAgora, 'ativa')
        } else {
          agendarPrefetch(atual)
        }

        notificar()
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) return
        const atual = sessaoRef.current
        if (!atual || atual.id !== sessionId) return
        const pendenteAtual = atual.pendentes.get(paginaNum)
        if (!pendenteAtual || pendenteAtual.controller !== controller) return
        atual.pendentes.delete(paginaNum)
        if (pendenteAtual.geracao !== atual.geracao) return

        const paginaAtivaAgora =
          atual.total > 0 ? Math.floor(atual.indiceGlobal / atual.pageSize) + 1 : 1
        if (paginaAtivaAgora === paginaNum) {
          atual.erroAtivo = {
            pagina: paginaNum,
            mensagem: e instanceof Error ? e.message : 'Não foi possível carregar as mídias desta página.',
          }
          notificar()
        } else {
          atual.prefetchFalhas.add(paginaNum)
        }
      })
  }

  useEffect(() => {
    return () => {
      abortarTodosPendentes(sessaoRef.current)
      sessaoRef.current = null
    }
  }, [abortarTodosPendentes])

  const abrir = useCallback(
    (params: AberturaLightboxParams) => {
      abortarTodosPendentes(sessaoRef.current)
      const filtrosNorm = normalizarFiltrosLightbox(params.filtros)
      const pageSize = Math.max(1, params.paginaInicialCompleta?.page_size || params.pageSize || PAGE_SIZE_PADRAO_FOTOS)
      const total = Math.max(0, params.paginaInicialCompleta?.count ?? params.totalInicial)
      if (total <= 0) {
        sessaoRef.current = null
        notificar()
        return
      }

      seqSessaoRef.current += 1
      const indiceInicial = Math.min(Math.max(0, params.indiceInicial), total - 1)
      const paginasCompletas = new Map<number, FotoOS[]>()
      if (params.paginaInicialCompleta) {
        paginasCompletas.set(params.paginaInicialCompleta.page, [...params.paginaInicialCompleta.results])
      }

      const previaParcial =
        !params.paginaInicialCompleta && params.previaParcial?.length
          ? [...params.previaParcial]
          : null

      const novaSessao: SessaoLightbox = {
        id: seqSessaoRef.current,
        servicoId: params.servicoId,
        filtros: filtrosNorm,
        chaveConsulta: criarChaveConsultaLightbox(params.servicoId, filtrosNorm, pageSize),
        pageSize,
        total,
        indiceGlobal: indiceInicial,
        paginasCompletas,
        previaParcial,
        pendentes: new Map(),
        prefetchFalhas: new Set(),
        erroAtivo: null,
        geracao: 0,
        versaoMutacao: 0,
        edicoesRecentes: new Map(),
        houveMutacao: false,
      }

      sessaoRef.current = novaSessao
      garantirPosicaoAtual(novaSessao)
      notificar()
    },
    [abortarTodosPendentes, garantirPosicaoAtual, notificar],
  )

  const fechar = useCallback((): ResumoFechamentoLightbox | null => {
    const atual = sessaoRef.current
    if (!atual) return null
    const resumo = montarResumoSessao(atual)
    abortarTodosPendentes(atual)
    sessaoRef.current = null
    notificar()
    return resumo
  }, [abortarTodosPendentes, montarResumoSessao, notificar])

  const navegar = useCallback(
    (novoIndice: number) => {
      const atual = sessaoRef.current
      if (!atual || atual.total <= 0) return
      const limitado = Math.min(Math.max(0, novoIndice), atual.total - 1)
      if (limitado === atual.indiceGlobal) return
      atual.indiceGlobal = limitado
      garantirPosicaoAtual(atual)
      notificar()
    },
    [garantirPosicaoAtual, notificar],
  )

  const navegarDelta = useCallback(
    (delta: number) => {
      const atual = sessaoRef.current
      if (!atual || atual.total <= 0) return
      navegar(atual.indiceGlobal + delta)
    },
    [navegar],
  )

  const tentarNovamente = useCallback(() => {
    const atual = sessaoRef.current
    if (!atual) return
    garantirPosicaoAtual(atual, true)
    notificar()
  }, [garantirPosicaoAtual, notificar])

  const atualizarFotoNoCache = useCallback(
    (fotoAtualizada: FotoOS, meta?: MetaEdicaoFotoLightbox) => {
      const atual = sessaoRef.current
      if (!atual) return
      if (meta?.sessaoId !== undefined && atual.id !== meta.sessaoId) return

      atual.houveMutacao = true
      const afetaFiltro = edicaoPodeAlterarFiltro(
        atual.filtros,
        meta?.fotoAnterior,
        fotoAtualizada,
        meta?.fotografoKeyEnviado,
      )

      if (!afetaFiltro) {
        atual.versaoMutacao += 1
        atual.edicoesRecentes.set(fotoAtualizada.id, {
          foto: fotoAtualizada,
          versaoMutacao: atual.versaoMutacao,
        })
        for (const [paginaNum, itens] of atual.paginasCompletas.entries()) {
          const idx = itens.findIndex((f) => f.id === fotoAtualizada.id)
          if (idx >= 0) {
            const copia = [...itens]
            copia[idx] = fotoAtualizada
            atual.paginasCompletas.set(paginaNum, copia)
          }
        }
        if (atual.previaParcial) {
          const idx = atual.previaParcial.findIndex((f) => f.id === fotoAtualizada.id)
          if (idx >= 0) {
            const copia = [...atual.previaParcial]
            copia[idx] = fotoAtualizada
            atual.previaParcial = copia
          }
        }
        notificar()
        return
      }

      const paginaOriginal =
        meta?.indiceOriginal !== undefined
          ? Math.floor(meta.indiceOriginal / atual.pageSize) + 1
          : (localizarPaginaDaFoto(atual, fotoAtualizada.id) ?? 1)

      invalidarAPartirDe(atual, paginaOriginal)
      garantirPosicaoAtual(atual, true)
      notificar()
    },
    [garantirPosicaoAtual, invalidarAPartirDe, notificar],
  )

  const removerFotoNoCache = useCallback(
    (fotoId: number, meta?: MetaExclusaoFotoLightbox): { fechou: boolean } => {
      const atual = sessaoRef.current
      if (!atual) return { fechou: false }
      if (meta?.sessaoId !== undefined && atual.id !== meta.sessaoId) return { fechou: false }

      atual.houveMutacao = true
      const indiceExcluido = meta?.indiceOriginal ?? localizarIndiceDaFoto(atual, fotoId)
      const paginaAfetada =
        indiceExcluido !== null ? Math.floor(indiceExcluido / atual.pageSize) + 1 : 1

      invalidarAPartirDe(atual, paginaAfetada)
      atual.total = Math.max(0, atual.total - 1)

      if (atual.total <= 0) {
        encerrarPorConjuntoVazio(atual)
        return { fechou: true }
      }

      if (indiceExcluido !== null && atual.indiceGlobal > indiceExcluido) {
        atual.indiceGlobal = Math.max(0, atual.indiceGlobal - 1)
      }
      if (atual.indiceGlobal >= atual.total) {
        atual.indiceGlobal = atual.total - 1
      }

      garantirPosicaoAtual(atual, true)
      notificar()
      return { fechou: false }
    },
    [encerrarPorConjuntoVazio, garantirPosicaoAtual, invalidarAPartirDe, notificar],
  )

  const obterPaginaCompleta = useCallback((paginaNum: number): Pagina<FotoOS> | null => {
    const atual = sessaoRef.current
    if (!atual) return null
    return montarPaginaCompletaCache(atual, paginaNum)
  }, [])

  const sessao = sessaoRef.current
  const aberto = sessao !== null && sessao.total > 0
  const indiceGlobal = sessao ? sessao.indiceGlobal : 0
  const total = sessao ? sessao.total : 0
  const paginaAtual = sessao ? Math.floor(sessao.indiceGlobal / sessao.pageSize) + 1 : 1
  const fotoAtual = sessao ? obterFotoNaPosicao(sessao, sessao.indiceGlobal) : null
  const erroCarregamento =
    sessao && sessao.erroAtivo && sessao.erroAtivo.pagina === paginaAtual
      ? sessao.erroAtivo.mensagem
      : ''
  const carregando = Boolean(
    sessao &&
      !fotoAtual &&
      !erroCarregamento &&
      sessao.pendentes.has(paginaAtual),
  )

  return {
    aberto,
    sessaoId: sessao?.id ?? 0,
    servicoId: sessao?.servicoId ?? null,
    chaveConsulta: sessao?.chaveConsulta ?? '',
    fotoAtual,
    indiceGlobal,
    total,
    paginaAtual,
    carregando,
    erroCarregamento,
    abrir,
    fechar,
    navegar,
    navegarDelta,
    tentarNovamente,
    atualizarFotoNoCache,
    removerFotoNoCache,
    obterPaginaCompleta,
  }
}
