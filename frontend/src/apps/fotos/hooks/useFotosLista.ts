import { useEffect, useState } from 'react'
import { fotosApi, type FiltrosOS } from '../services/fotosApi'
import type { OrdemServicoFotos, Pagina } from '../types'

export function useFotosLista(apiUrl: string) {
  const [filtros, setFiltros] = useState<FiltrosOS>({ q: '', com_fotos: false, page: 1 })
  const [pagina, setPagina] = useState<Pagina<OrdemServicoFotos> | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')

  useEffect(() => {
    let ativo = true
    setCarregando(true)
    fotosApi.listarOS(apiUrl, filtros).then((dados) => {
      if (ativo) { setPagina(dados); setErro('') }
    }).catch((e: unknown) => {
      if (ativo) setErro(e instanceof Error ? e.message : 'Falha ao carregar as OSs.')
    }).finally(() => { if (ativo) setCarregando(false) })
    return () => { ativo = false }
  }, [apiUrl, filtros])

  function atualizar(chave: keyof FiltrosOS, valor: string | boolean | number) {
    setFiltros((atual) => ({ ...atual, [chave]: valor, ...(chave === 'page' ? {} : { page: 1 }) }))
  }

  return { filtros, pagina, carregando, erro, atualizar }
}