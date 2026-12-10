import { useCallback, useEffect, useState } from 'react'
import { fotosApi } from '../services/fotosApi'
import type { GaleriaOSData } from '../types'

export function useFotosOs(apiUrl: string) {
  const [dados, setDados] = useState<GaleriaOSData | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState('')
  const recarregar = useCallback(() => {
    setCarregando(true)
    fotosApi.galeria(apiUrl).then((resultado) => { setDados(resultado); setErro('') })
      .catch((e: unknown) => setErro(e instanceof Error ? e.message : 'Falha ao carregar a galeria.'))
      .finally(() => setCarregando(false))
  }, [apiUrl])
  useEffect(() => { recarregar() }, [recarregar])
  return { dados, setDados, carregando, erro, recarregar }
}