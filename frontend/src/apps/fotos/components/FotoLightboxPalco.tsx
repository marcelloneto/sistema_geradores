import { useCallback, useEffect, useRef, useState, type MouseEvent, type PointerEvent, type ReactNode } from 'react'
import { Loader2, RefreshCw } from 'lucide-react'
import type { FotoOS } from '../types'

const ZOOM_MIN = 0.5
const ZOOM_MAX = 3
const ZOOM_PASSO_BOTAO = 0.25
const ZOOM_PASSO_RODA_MAX = 0.14

interface MedidasPalco {
  palcoW: number
  palcoH: number
  imgW: number
  imgH: number
}

interface EstadoZoom {
  zoom: number
  x: number
  y: number
}

interface EstadoArraste {
  pointerId: number
  inicioX: number
  inicioY: number
  origemX: number
  origemY: number
}

interface Props {
  foto: FotoOS | null
  sessaoId: number
  carregando: boolean
  erroCarregamento: string
  onTentarNovamente?: () => void
  onSolicitarFechar: () => void
  botaoFechar: ReactNode
  controlesNavegacao: ReactNode
}

function limitarZoom(valor: number): number {
  const limitado = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, valor))
  return Math.round(limitado * 1000) / 1000
}

function limitarDeslocamento(
  dx: number,
  dy: number,
  escala: number,
  medidas: MedidasPalco,
): { x: number; y: number } {
  if (escala <= 1 || medidas.palcoW <= 0 || medidas.palcoH <= 0 || medidas.imgW <= 0 || medidas.imgH <= 0) {
    return { x: 0, y: 0 }
  }
  const excessoX = Math.max(0, (medidas.imgW * escala - medidas.palcoW) / 2)
  const excessoY = Math.max(0, (medidas.imgH * escala - medidas.palcoH) / 2)
  return {
    x: excessoX > 0 ? Math.min(excessoX, Math.max(-excessoX, dx)) : 0,
    y: excessoY > 0 ? Math.min(excessoY, Math.max(-excessoY, dy)) : 0,
  }
}

export function FotoLightboxPalco({
  foto,
  sessaoId,
  carregando,
  erroCarregamento,
  onTentarNovamente,
  onSolicitarFechar,
  botaoFechar,
  controlesNavegacao,
}: Props) {
  const ehVideo = foto?.tipo_midia === 'video'
  const fotoId = foto?.id ?? null
  const fotoOriginalUrl = foto?.original_url ?? ''
  const exibindoImagem = Boolean(foto && !carregando && !erroCarregamento && !ehVideo)

  const [estadoZoom, setEstadoZoom] = useState<EstadoZoom>({ zoom: 1, x: 0, y: 0 })
  const [arrastando, setArrastando] = useState(false)
  const estadoZoomRef = useRef<EstadoZoom>(estadoZoom)
  estadoZoomRef.current = estadoZoom

  const palcoRef = useRef<HTMLDivElement>(null)
  const imgRef = useRef<HTMLImageElement>(null)
  const medidasRef = useRef<MedidasPalco>({ palcoW: 0, palcoH: 0, imgW: 0, imgH: 0 })
  const pointerDownNoVazioRef = useRef(false)
  const arrasteRef = useRef<EstadoArraste | null>(null)

  const podePan = exibindoImagem && estadoZoom.zoom > 1

  const encerrarArraste = useCallback((alvo?: Element | null, pointerId?: number) => {
    if (alvo && pointerId !== undefined && alvo.hasPointerCapture(pointerId)) {
      alvo.releasePointerCapture(pointerId)
    }
    arrasteRef.current = null
    setArrastando(false)
  }, [])

  const atualizarMedidas = useCallback(() => {
    const palco = palcoRef.current
    const img = imgRef.current
    const proximas: MedidasPalco = {
      palcoW: palco?.clientWidth ?? 0,
      palcoH: palco?.clientHeight ?? 0,
      imgW: img?.offsetWidth ?? 0,
      imgH: img?.offsetHeight ?? 0,
    }
    medidasRef.current = proximas

    const atual = estadoZoomRef.current
    const clamped = limitarDeslocamento(atual.x, atual.y, atual.zoom, proximas)
    if (clamped.x !== atual.x || clamped.y !== atual.y) {
      const novo = { zoom: atual.zoom, x: clamped.x, y: clamped.y }
      estadoZoomRef.current = novo
      setEstadoZoom(novo)
    }
  }, [])

  const aplicarZoom = useCallback((novoZoomBruto: number, pontoAncora: { x: number; y: number }) => {
    const atual = estadoZoomRef.current
    const s = atual.zoom
    const s2 = limitarZoom(novoZoomBruto)
    if (s2 === s) return

    let nextX = 0
    let nextY = 0
    if (s2 > 1) {
      const rawX = pontoAncora.x - ((pontoAncora.x - atual.x) * s2) / s
      const rawY = pontoAncora.y - ((pontoAncora.y - atual.y) * s2) / s
      const clamped = limitarDeslocamento(rawX, rawY, s2, medidasRef.current)
      nextX = clamped.x
      nextY = clamped.y
    } else if (arrasteRef.current) {
      arrasteRef.current = null
      setArrastando(false)
    }

    const proximo: EstadoZoom = { zoom: s2, x: nextX, y: nextY }
    estadoZoomRef.current = proximo
    setEstadoZoom(proximo)
  }, [])

  // Zera zoom, deslocamento e arraste ao trocar de mídia, versão do conteúdo ou sessão.
  useEffect(() => {
    const inicial: EstadoZoom = { zoom: 1, x: 0, y: 0 }
    estadoZoomRef.current = inicial
    setEstadoZoom(inicial)
    pointerDownNoVazioRef.current = false
    arrasteRef.current = null
    setArrastando(false)
  }, [fotoId, fotoOriginalUrl, sessaoId])

  // Observa redimensionamento do palco para atualizar limites sem medir o elemento transformado em cada wheel.
  useEffect(() => {
    const palco = palcoRef.current
    if (!palco || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => {
      atualizarMedidas()
    })
    observer.observe(palco)
    return () => observer.disconnect()
  }, [atualizarMedidas])

  // Listener nativo de wheel com passive: false restrito ao elemento de imagem exibida.
  useEffect(() => {
    if (!exibindoImagem) return
    const img = imgRef.current
    if (!img) return

    atualizarMedidas()

    function onWheel(event: WheelEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return
      if (event.deltaY === 0) return

      event.preventDefault()

      let deltaPx = event.deltaY
      if (event.deltaMode === 1) deltaPx *= 16
      else if (event.deltaMode === 2) deltaPx *= 120

      const passo = Math.max(
        -ZOOM_PASSO_RODA_MAX,
        Math.min(ZOOM_PASSO_RODA_MAX, -deltaPx * 0.0012),
      )
      if (passo === 0) return

      const palco = palcoRef.current
      let ponto = { x: 0, y: 0 }
      if (palco) {
        const rect = palco.getBoundingClientRect()
        ponto = {
          x: event.clientX - (rect.left + rect.width / 2),
          y: event.clientY - (rect.top + rect.height / 2),
        }
      }

      aplicarZoom(estadoZoomRef.current.zoom + passo, ponto)
    }

    img.addEventListener('wheel', onWheel, { passive: false })
    return () => img.removeEventListener('wheel', onWheel)
  }, [exibindoImagem, fotoId, sessaoId, aplicarZoom, atualizarMedidas])

  function iniciarPan(event: PointerEvent<HTMLElement>) {
    if (!exibindoImagem || estadoZoomRef.current.zoom <= 1) return
    if (event.button !== 0 && event.button !== 1) return

    event.preventDefault()
    event.stopPropagation()
    pointerDownNoVazioRef.current = false
    atualizarMedidas()

    event.currentTarget.setPointerCapture(event.pointerId)
    arrasteRef.current = {
      pointerId: event.pointerId,
      inicioX: event.clientX,
      inicioY: event.clientY,
      origemX: estadoZoomRef.current.x,
      origemY: estadoZoomRef.current.y,
    }
    setArrastando(true)
  }

  function moverPan(event: PointerEvent<HTMLElement>) {
    const arraste = arrasteRef.current
    if (!arraste || arraste.pointerId !== event.pointerId) return

    const atual = estadoZoomRef.current
    const dx = arraste.origemX + (event.clientX - arraste.inicioX)
    const dy = arraste.origemY + (event.clientY - arraste.inicioY)
    const clamped = limitarDeslocamento(dx, dy, atual.zoom, medidasRef.current)

    if (clamped.x !== atual.x || clamped.y !== atual.y) {
      const proximo: EstadoZoom = { zoom: atual.zoom, x: clamped.x, y: clamped.y }
      estadoZoomRef.current = proximo
      setEstadoZoom(proximo)
    }
  }

  function finalizarPan(event: PointerEvent<HTMLElement>) {
    const arraste = arrasteRef.current
    if (!arraste || arraste.pointerId !== event.pointerId) return
    encerrarArraste(event.currentTarget, event.pointerId)
  }

  function onPointerDownPalco(event: PointerEvent<HTMLDivElement>) {
    // Botão do meio (scroll) inicia PAN em qualquer ponto do palco quando a imagem está ampliada.
    if (event.button === 1 && exibindoImagem) {
      event.preventDefault()
      if (estadoZoomRef.current.zoom > 1) {
        iniciarPan(event)
      }
      return
    }
    pointerDownNoVazioRef.current = event.button === 0 && event.target === palcoRef.current
  }

  function onPointerCancelPalco(event: PointerEvent<HTMLDivElement>) {
    pointerDownNoVazioRef.current = false
    finalizarPan(event)
  }

  function onClickPalco(event: MouseEvent<HTMLDivElement>) {
    const clicouNoVazio =
      event.button === 0 && event.target === palcoRef.current && pointerDownNoVazioRef.current
    pointerDownNoVazioRef.current = false
    if (!clicouNoVazio) return
    event.stopPropagation()
    onSolicitarFechar()
  }

  function bloquearAutoscrollBotaoMeio(event: MouseEvent<HTMLElement>) {
    if (event.button === 1 && exibindoImagem) {
      event.preventDefault()
    }
  }

  return (
    <div className="relative h-full w-full min-h-0 min-w-0 overflow-hidden bg-slate-950">
      {/* Superfície de recorte e espaço vazio clicável para fechamento */}
      <div
        ref={palcoRef}
        onPointerDown={onPointerDownPalco}
        onPointerMove={moverPan}
        onPointerUp={finalizarPan}
        onPointerCancel={onPointerCancelPalco}
        onLostPointerCapture={() => encerrarArraste()}
        onMouseDown={bloquearAutoscrollBotaoMeio}
        onAuxClick={bloquearAutoscrollBotaoMeio}
        onClick={onClickPalco}
        className={
          'flex h-full w-full items-center justify-center overflow-hidden p-4 select-none md:p-6' +
          (arrastando ? ' cursor-grabbing' : '')
        }
      >
        {erroCarregamento ? (
          <div role="alert" className="max-w-md rounded-xl border border-red-400/40 bg-red-950/70 p-6 text-center">
            <p className="text-sm font-medium text-red-100">{erroCarregamento}</p>
            {onTentarNovamente && (
              <button
                type="button"
                onClick={onTentarNovamente}
                className="mt-4 inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400"
              >
                <RefreshCw size={15} /> Tentar novamente
              </button>
            )}
          </div>
        ) : !foto || carregando ? (
          <div role="status" aria-live="polite" className="flex flex-col items-center gap-3 text-slate-300">
            <Loader2 className="h-8 w-8 animate-spin" />
            <p className="text-sm">Carregando mídia…</p>
          </div>
        ) : ehVideo ? (
          <video
            key={foto.id}
            className="block max-h-full max-w-full"
            src={foto.original_url}
            controls
            playsInline
            preload="metadata"
            aria-label={foto.legenda || foto.nome_arquivo}
          />
        ) : (
          <img
            ref={imgRef}
            key={foto.id}
            draggable={false}
            onLoad={atualizarMedidas}
            onPointerDown={iniciarPan}
            onPointerMove={moverPan}
            onPointerUp={finalizarPan}
            onPointerCancel={finalizarPan}
            onLostPointerCapture={() => encerrarArraste()}
            onMouseDown={bloquearAutoscrollBotaoMeio}
            onAuxClick={bloquearAutoscrollBotaoMeio}
            className={
              'block h-auto w-auto max-h-full max-w-full select-none' +
              (podePan ? (arrastando ? ' cursor-grabbing touch-none' : ' cursor-grab touch-none') : '')
            }
            style={{
              transform: `translate3d(${estadoZoom.x}px, ${estadoZoom.y}px, 0) scale(${estadoZoom.zoom})`,
              transformOrigin: 'center center',
            }}
            src={foto.original_url}
            alt={foto.legenda || foto.nome_arquivo}
          />
        )}
      </div>

      {/* Camada de controles de zoom (tamanho fixo, acima da imagem ampliada) */}
      {exibindoImagem && (
        <div className="absolute bottom-4 left-1/2 z-20 flex -translate-x-1/2 items-center gap-2 rounded-full bg-slate-950/80 px-3 py-1.5 text-white shadow-lg ring-1 ring-white/20">
          <button
            type="button"
            aria-label="Diminuir zoom"
            disabled={estadoZoom.zoom <= ZOOM_MIN}
            className="flex h-7 w-7 items-center justify-center rounded-full hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:opacity-40"
            onClick={() => aplicarZoom(estadoZoomRef.current.zoom - ZOOM_PASSO_BOTAO, { x: 0, y: 0 })}
          >
            −
          </button>
          <button
            type="button"
            aria-label="Redefinir zoom para 100%"
            title={estadoZoom.zoom !== 1 ? 'Clique para voltar a 100%' : undefined}
            disabled={estadoZoom.zoom === 1}
            className="min-w-12 rounded px-1 text-center text-xs font-medium tabular-nums enabled:hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400"
            onClick={() => aplicarZoom(1, { x: 0, y: 0 })}
          >
            {Math.round(estadoZoom.zoom * 100)}%
          </button>
          <button
            type="button"
            aria-label="Aumentar zoom"
            disabled={estadoZoom.zoom >= ZOOM_MAX}
            className="flex h-7 w-7 items-center justify-center rounded-full hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:opacity-40"
            onClick={() => aplicarZoom(estadoZoomRef.current.zoom + ZOOM_PASSO_BOTAO, { x: 0, y: 0 })}
          >
            +
          </button>
        </div>
      )}

      {/* Camada superior reservada aos controles do modal (Fechar e setas Anterior/Próxima) */}
      <div className="pointer-events-none absolute inset-0 z-30">
        <div className="absolute right-3 top-3">{botaoFechar}</div>
        <div className="flex h-full items-center justify-between px-3">{controlesNavegacao}</div>
      </div>
    </div>
  )
}
