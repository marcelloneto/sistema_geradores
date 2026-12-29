import { useCallback, useEffect, useRef, useState } from 'react'
import type {
  CriterioMedidaState,
  OpcaoMaterialSelecao,
  RespostaSelecaoApi,
} from './types'

interface UseSelecaoMaterialParams {
  ativo: boolean
  apiUrl: string
  contexto: string
  atualId?: number | string | null
  q: string
  categoria: string
  adesivado: string
  tipoFitaIsolante?: string
  aplicacao?: string
  processo?: string
  familiaId: string
  criteriosMedidas: Record<string, CriterioMedidaState>
  modo: 'sugestoes' | 'outras'
}

export function useSelecaoMaterial({
  ativo,
  apiUrl,
  contexto,
  atualId,
  q,
  categoria,
  adesivado,
  tipoFitaIsolante = '',
  aplicacao = '',
  processo = '',
  familiaId,
  criteriosMedidas,
  modo,
}: UseSelecaoMaterialParams) {
  const [dados, setDados] = useState<RespostaSelecaoApi | null>(null)
  const [itens, setItens] = useState<OpcaoMaterialSelecao[]>([])
  const [carregando, setCarregando] = useState(false)
  const [carregandoMais, setCarregandoMais] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [errosCampos, setErrosCampos] = useState<Record<string, string>>({})

  const seqRef = useRef(0)
  const abortRef = useRef<AbortController | null>(null)

  const montarUrl = useCallback(
    (pagina: number) => {
      const params = new URLSearchParams()
      params.set('contexto', contexto)
      params.set('page', String(pagina))
      params.set('page_size', '25')
      params.set('modo', modo)
      if (q.trim()) params.set('q', q.trim())
      if (categoria) params.set('categoria', categoria)
      if (adesivado) params.set('adesivado', adesivado)
      if (tipoFitaIsolante) params.set('tipo_fita_isolante', tipoFitaIsolante)
      if (aplicacao) params.set('aplicacao', aplicacao)
      if (processo) params.set('processo', processo)
      if (familiaId) params.set('familia_id', familiaId)
      if (atualId !== null && atualId !== undefined && String(atualId).trim() !== '' && String(atualId) !== '-1') {
        params.set('atual_id', String(atualId))
      }
      Object.entries(criteriosMedidas).forEach(([campo, crit]) => {
        const val = (crit?.valor || '').trim()
        if (val) {
          params.set(campo, val)
          params.set(`${campo}_op`, crit.operador || 'igual')
        }
      })
      return `${apiUrl}?${params.toString()}`
    },
    [apiUrl, contexto, atualId, q, categoria, adesivado, tipoFitaIsolante, aplicacao, processo, familiaId, criteriosMedidas, modo],
  )

  const executarConsulta = useCallback(
    async (pagina: number, anexar: boolean) => {
      if (!ativo || !apiUrl || !contexto) return
      abortRef.current?.abort()
      const controller = new AbortController()
      abortRef.current = controller
      const seq = ++seqRef.current

      if (anexar) setCarregandoMais(true)
      else setCarregando(true)
      setErro(null)
      setErrosCampos({})

      try {
        const resp = await fetch(montarUrl(pagina), {
          method: 'GET',
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
          signal: controller.signal,
        })
        if (seq !== seqRef.current) return

        const texto = await resp.text()
        let json: Record<string, unknown> | null = null
        try {
          json = texto ? (JSON.parse(texto) as Record<string, unknown>) : null
        } catch {
          json = null
        }

        if (!resp.ok || !json) {
          if (resp.status === 400 && json) {
            setErro(typeof json.erro === 'string' ? json.erro : 'Verifique os filtros informados.')
            if (json.erros_campos && typeof json.erros_campos === 'object') {
              setErrosCampos(json.erros_campos as Record<string, string>)
            }
          } else if (resp.status === 401 || resp.status === 403) {
            setErro('Sessão expirada ou sem permissão para consultar o catálogo.')
          } else {
            setErro('Não foi possível consultar os materiais agora.')
          }
          if (!anexar) setItens([])
          return
        }

        const resposta = json as unknown as RespostaSelecaoApi
        setDados(resposta)
        if (anexar) {
          setItens((prev) => {
            const vistos = new Set(prev.map((p) => p.id))
            const novos = resposta.itens.filter((it) => !vistos.has(it.id))
            return [...prev, ...novos]
          })
        } else {
          setItens(resposta.itens)
        }
      } catch (err) {
        if (seq !== seqRef.current) return
        if (err instanceof DOMException && err.name === 'AbortError') return
        setErro('Falha de rede ao consultar materiais.')
      } finally {
        if (seq === seqRef.current) {
          setCarregando(false)
          setCarregandoMais(false)
        }
      }
    },
    [ativo, apiUrl, contexto, montarUrl],
  )

  const criteriosKey = JSON.stringify(criteriosMedidas)

  useEffect(() => {
    if (!ativo) return
    const timer = window.setTimeout(() => {
      executarConsulta(1, false)
    }, 220)
    return () => {
      window.clearTimeout(timer)
      abortRef.current?.abort()
    }
  }, [ativo, contexto, q, categoria, adesivado, tipoFitaIsolante, aplicacao, processo, familiaId, modo, criteriosKey, executarConsulta])

  const carregarMais = useCallback(() => {
    if (!dados?.has_more || carregandoMais || carregando) return
    executarConsulta((dados.page || 1) + 1, true)
  }, [dados, carregandoMais, carregando, executarConsulta])

  return {
    dados,
    itens,
    carregando,
    carregandoMais,
    erro,
    errosCampos,
    carregarMais,
    recarregar: () => executarConsulta(1, false),
  }
}
