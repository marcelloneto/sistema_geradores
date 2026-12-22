import { useEffect, useState } from 'react'
import { fotosApi, type FiltrosOS } from '../services/fotosApi'
import type { OrdemServicoFotos, Pagina } from '../types'

export function useFotosLista(apiUrl: string) {
  const [filtros, setFiltros] = useState<FiltrosOS>({ q: '', com_fotos: false, page: 1 })
  const [termoDebounced, setTermoDebounced] = useState('')
  const [pagina, setPagina] = useState<Pagina<OrdemServicoFotos> | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  useEffect(() => {
    const timer = window.setTimeout(() => setTermoDebounced(filtros.q), 250)
    return () => window.clearTimeout(timer)
  }, [filtros.q])

  useEffect(() => {
    const controller = new AbortController()
    setCarregando(true)
    fotosApi
      .listarOS(apiUrl, { q: termoDebounced, com_fotos: filtros.com_fotos, page: filtros.page }, controller.signal)
      .then((dados) => {
        if (!controller.signal.aborted) {
          setPagina(dados)
          setErro('')
        }
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) return
        setErro(e instanceof Error ? e.message : 'Falha ao carregar as OSs.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregando(false)
      })
    return () => controller.abort()
  }, [apiUrl, termoDebounced, filtros.com_fotos, filtros.page])

  function atualizar(chave: keyof FiltrosOS, valor: string | boolean | number) {
    setFiltros((atual) => ({ ...atual, [chave]: valor, ...(chave === 'page' ? {} : { page: 1 }) }))
  }

  return { filtros, pagina, carregando, erro, atualizar }
}
