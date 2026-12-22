import { useCallback, useState } from 'react'
import type {
  CampoOrdenacaoLista,
  DirecaoOrdenacaoLista,
  ModoVisualizacaoEstrutura,
  PreferenciasVisualizacao,
} from '../types'
import { getCookie, setCookie } from '../utils/documentos'

const MODOS_VALIDOS = new Set<ModoVisualizacaoEstrutura>(['hierarquia', 'lista'])
const CAMPOS_VALIDOS = new Set<CampoOrdenacaoLista>(['codigo', 'titulo', 'responsavel', 'data'])
const DIRECOES_VALIDAS = new Set<DirecaoOrdenacaoLista>(['asc', 'desc'])

const PREFERENCIA_PADRAO: PreferenciasVisualizacao = {
  modo: 'hierarquia',
  ordenar_por: 'codigo',
  direcao: 'asc',
}

function sanitizarPreferencia(raw: Partial<PreferenciasVisualizacao> | null | undefined): PreferenciasVisualizacao {
  if (!raw || typeof raw !== 'object') return PREFERENCIA_PADRAO
  const modo = raw.modo && MODOS_VALIDOS.has(raw.modo) ? raw.modo : PREFERENCIA_PADRAO.modo
  const ordenar_por =
    raw.ordenar_por && CAMPOS_VALIDOS.has(raw.ordenar_por)
      ? raw.ordenar_por
      : PREFERENCIA_PADRAO.ordenar_por
  const direcao =
    raw.direcao && DIRECOES_VALIDAS.has(raw.direcao) ? raw.direcao : PREFERENCIA_PADRAO.direcao
  return { modo, ordenar_por, direcao }
}

function resolverNomeCookie(cookieNome?: string, usuarioAtualId?: number | null): string {
  if (cookieNome) return cookieNome
  if (usuarioAtualId) return `organizador_vis_u${usuarioAtualId}`
  return 'organizador_vis_anon'
}

function lerPreferenciaInicial(
  cookieNome: string,
  preferenciaServidor?: PreferenciasVisualizacao,
): PreferenciasVisualizacao {
  if (typeof document !== 'undefined') {
    const salvoCookie = getCookie(cookieNome)
    if (salvoCookie) {
      try {
        return sanitizarPreferencia(JSON.parse(salvoCookie))
      } catch {
        // Ignora cookie corrompido e usa fallback
      }
    }
  }
  return sanitizarPreferencia(preferenciaServidor)
}

export function usePreferenciasVisualizacao(
  cookieNomeServidor?: string,
  usuarioAtualId?: number | null,
  preferenciaServidor?: PreferenciasVisualizacao,
) {
  const cookieNome = resolverNomeCookie(cookieNomeServidor, usuarioAtualId)

  const [pref, setPref] = useState<PreferenciasVisualizacao>(() =>
    lerPreferenciaInicial(cookieNome, preferenciaServidor),
  )

  const atualizarPreferencia = useCallback(
    (updater: (atual: PreferenciasVisualizacao) => PreferenciasVisualizacao) => {
      setPref((atual) => {
        const proximo = sanitizarPreferencia(updater(atual))
        setCookie(cookieNome, JSON.stringify(proximo))
        return proximo
      })
    },
    [cookieNome],
  )

  const setModo = useCallback(
    (modo: ModoVisualizacaoEstrutura) => {
      atualizarPreferencia((atual) => ({ ...atual, modo }))
    },
    [atualizarPreferencia],
  )

  const setOrdenarPor = useCallback(
    (ordenar_por: CampoOrdenacaoLista) => {
      atualizarPreferencia((atual) => ({ ...atual, ordenar_por }))
    },
    [atualizarPreferencia],
  )

  const alternarDirecao = useCallback(() => {
    atualizarPreferencia((atual) => ({
      ...atual,
      direcao: atual.direcao === 'asc' ? 'desc' : 'asc',
    }))
  }, [atualizarPreferencia])

  const alternarOrdenacaoColuna = useCallback(
    (campo: CampoOrdenacaoLista) => {
      atualizarPreferencia((atual) => {
        if (atual.ordenar_por === campo) {
          return { ...atual, direcao: atual.direcao === 'asc' ? 'desc' : 'asc' }
        }
        return { ...atual, ordenar_por: campo, direcao: 'asc' }
      })
    },
    [atualizarPreferencia],
  )

  return {
    modo: pref.modo,
    ordenarPor: pref.ordenar_por,
    direcao: pref.direcao,
    setModo,
    setOrdenarPor,
    alternarDirecao,
    alternarOrdenacaoColuna,
  }
}
