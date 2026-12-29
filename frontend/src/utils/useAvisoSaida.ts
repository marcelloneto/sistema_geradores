import { useEffect } from 'react'

export function useAvisoSaida(temEdicaoPendente: boolean) {
  useEffect(() => {
    if (!temEdicaoPendente) return
    function confirmarSaida(event: BeforeUnloadEvent) {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', confirmarSaida)
    return () => window.removeEventListener('beforeunload', confirmarSaida)
  }, [temEdicaoPendente])
}
