import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type MutableRefObject,
  type PointerEvent,
} from 'react'
import {
  AlertTriangle,
  Crop,
  Loader2,
  RefreshCw,
  RotateCcw,
  RotateCw,
  Save,
  CopyPlus,
  X,
} from 'lucide-react'
import { ErroApiFotos, fotosApi } from '../services/fotosApi'
import type {
  AnguloRotacaoImagem,
  DestinoEdicaoImagem,
  FotoOS,
  OperacaoEdicaoImagem,
  PayloadEdicaoImagem,
  PreviaEdicaoImagem,
  RespostaEdicaoImagem,
  RetanguloRecorteImagem,
} from '../types'

type HandleRecorte = 'nw' | 'n' | 'ne' | 'e' | 'se' | 's' | 'sw' | 'w'

type GestoRecorte =
  | {
      tipo: 'desenhar'
      pointerId: number
      origemX: number
      origemY: number
    }
  | {
      tipo: 'mover'
      pointerId: number
      inicioPxX: number
      inicioPxY: number
      retInicial: RetanguloRecorteImagem
    }
  | {
      tipo: 'redimensionar'
      pointerId: number
      handle: HandleRecorte
      retInicial: RetanguloRecorteImagem
    }

interface Props {
  foto: FotoOS
  sessaoId: number
  indiceOriginal: number
  podeSubstituir: boolean
  podeCriarCopia: boolean
  tituloId: string
  solicitarCancelarRef: MutableRefObject<(() => void) | null>
  onCancelar: () => void
  onSalvo: (
    resposta: RespostaEdicaoImagem,
    meta: { fotoAnterior: FotoOS; indiceOriginal: number; sessaoId: number },
  ) => void
  onRevalidarOrigem?: () => void
}

function normalizarRetangulo(
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  maxW: number,
  maxH: number,
): RetanguloRecorteImagem | null {
  const esq = Math.max(0, Math.min(maxW - 1, Math.floor(Math.min(x1, x2))))
  const topo = Math.max(0, Math.min(maxH - 1, Math.floor(Math.min(y1, y2))))
  const dir = Math.max(esq + 1, Math.min(maxW, Math.ceil(Math.max(x1, x2))))
  const base = Math.max(topo + 1, Math.min(maxH, Math.ceil(Math.max(y1, y2))))
  const largura = dir - esq
  const altura = base - topo
  if (largura < 1 || altura < 1) return null
  return { x: esq, y: topo, largura, altura }
}

function retanguloEhFotoInteira(ret: RetanguloRecorteImagem | null, maxW: number, maxH: number): boolean {
  if (!ret) return false
  return ret.x === 0 && ret.y === 0 && ret.largura === maxW && ret.altura === maxH
}

function retanguloValido(ret: RetanguloRecorteImagem | null, maxW: number, maxH: number): boolean {
  if (!ret || maxW < 1 || maxH < 1) return false
  if (ret.x < 0 || ret.y < 0 || ret.largura < 1 || ret.altura < 1) return false
  if (ret.x + ret.largura > maxW || ret.y + ret.altura > maxH) return false
  return !retanguloEhFotoInteira(ret, maxW, maxH)
}

export function FotoEditorImagem({
  foto,
  sessaoId,
  indiceOriginal,
  podeSubstituir,
  podeCriarCopia,
  tituloId,
  solicitarCancelarRef,
  onCancelar,
  onSalvo,
  onRevalidarOrigem,
}: Props) {
  const [modo, setModo] = useState<OperacaoEdicaoImagem>(() => (podeCriarCopia ? 'recortar' : 'girar'))
  const [previa, setPrevia] = useState<PreviaEdicaoImagem | null>(null)
  const [carregandoPrevia, setCarregandoPrevia] = useState(true)
  const [erroPrevia, setErroPrevia] = useState('')
  const [recarregarToken, setRecarregarToken] = useState(0)

  const [retangulo, setRetangulo] = useState<RetanguloRecorteImagem | null>(null)
  const [angulo, setAngulo] = useState<0 | 90 | 180 | 270>(0)
  const [confirmandoSubstituicao, setConfirmandoSubstituicao] = useState(false)

  const [salvando, setSalvando] = useState(false)
  const [erroSalvar, setErroSalvar] = useState('')
  const [conflitoVersao, setConflitoVersao] = useState(false)
  const [medidaPalco, setMedidaPalco] = useState<{ w: number; h: number }>({ w: 0, h: 0 })

  const palcoRef = useRef<HTMLDivElement>(null)
  const wrapperCropRef = useRef<HTMLDivElement>(null)
  const gestoRef = useRef<GestoRecorte | null>(null)
  const botaoCancelarRef = useRef<HTMLButtonElement>(null)
  const salvandoRef = useRef(false)
  const montadoRef = useRef(true)

  salvandoRef.current = salvando

  useEffect(() => {
    montadoRef.current = true
    botaoCancelarRef.current?.focus({ preventScroll: true })
    return () => {
      montadoRef.current = false
    }
  }, [])

  // Carrega a prévia PNG orientada sob demanda e revoga a URL de objeto ao trocar ou desmontar.
  useEffect(() => {
    const controller = new AbortController()
    let urlCriada = ''
    setCarregandoPrevia(true)
    setErroPrevia('')
    setConflitoVersao(false)
    setPrevia((anterior) => {
      if (anterior?.blobUrl) URL.revokeObjectURL(anterior.blobUrl)
      return null
    })

    fotosApi
      .obterPreviaEdicaoImagem(foto.id, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) {
          URL.revokeObjectURL(res.blobUrl)
          return
        }
        urlCriada = res.blobUrl
        setPrevia(res)
        setCarregandoPrevia(false)
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted || (e instanceof DOMException && e.name === 'AbortError')) return
        setCarregandoPrevia(false)
        setErroPrevia(e instanceof Error ? e.message : 'Não foi possível carregar a prévia de edição.')
      })

    return () => {
      controller.abort()
      if (urlCriada) URL.revokeObjectURL(urlCriada)
    }
  }, [foto.id, recarregarToken])

  // Observa o espaço disponível do palco para reenquadrar a prévia rotacionada sem cortes.
  useEffect(() => {
    const palco = palcoRef.current
    if (!palco || typeof ResizeObserver === 'undefined') return
    const atualizar = () => {
      const estilo = window.getComputedStyle(palco)
      const padX = (parseFloat(estilo.paddingLeft) || 0) + (parseFloat(estilo.paddingRight) || 0)
      const padY = (parseFloat(estilo.paddingTop) || 0) + (parseFloat(estilo.paddingBottom) || 0)
      setMedidaPalco({
        w: Math.max(0, palco.clientWidth - padX),
        h: Math.max(0, palco.clientHeight - padY),
      })
    }
    atualizar()
    const observer = new ResizeObserver(atualizar)
    observer.observe(palco)
    return () => observer.disconnect()
  }, [])

  const temAlteracoes = useMemo(() => {
    if (angulo !== 0) return true
    if (previa && retanguloValido(retangulo, previa.largura, previa.altura)) return true
    return false
  }, [angulo, previa, retangulo])

  const solicitarCancelar = useCallback(() => {
    if (salvandoRef.current) return
    if (temAlteracoes && !window.confirm('Descartar as alterações da edição de imagem?')) return
    onCancelar()
  }, [onCancelar, temAlteracoes])

  useEffect(() => {
    solicitarCancelarRef.current = solicitarCancelar
    return () => {
      solicitarCancelarRef.current = null
    }
  }, [solicitarCancelar, solicitarCancelarRef])

  function recarregarPreviaPorConflito() {
    if (salvando) return
    if (temAlteracoes && !window.confirm('Recarregar a imagem vai descartar o rascunho atual. Continuar?')) {
      return
    }
    setRetangulo(null)
    setAngulo(0)
    setConfirmandoSubstituicao(false)
    setErroSalvar('')
    setConflitoVersao(false)
    onRevalidarOrigem?.()
    setRecarregarToken((v) => v + 1)
  }

  function coordenadasNaImagem(clientX: number, clientY: number): { x: number; y: number } | null {
    const wrapper = wrapperCropRef.current
    if (!wrapper || !previa) return null
    const rect = wrapper.getBoundingClientRect()
    if (rect.width <= 0 || rect.height <= 0) return null
    const relX = Math.max(0, Math.min(rect.width, clientX - rect.left))
    const relY = Math.max(0, Math.min(rect.height, clientY - rect.top))
    return {
      x: (relX / rect.width) * previa.largura,
      y: (relY / rect.height) * previa.altura,
    }
  }

  function iniciarDesenho(event: PointerEvent<HTMLDivElement>) {
    if (salvando || !previa || event.button !== 0) return
    const pos = coordenadasNaImagem(event.clientX, event.clientY)
    if (!pos) return
    event.preventDefault()
    event.stopPropagation()
    event.currentTarget.setPointerCapture(event.pointerId)
    gestoRef.current = {
      tipo: 'desenhar',
      pointerId: event.pointerId,
      origemX: pos.x,
      origemY: pos.y,
    }
    setErroSalvar('')
  }

  function iniciarMover(event: PointerEvent<HTMLDivElement>) {
    if (salvando || !previa || !retangulo || event.button !== 0) return
    const pos = coordenadasNaImagem(event.clientX, event.clientY)
    if (!pos) return
    event.preventDefault()
    event.stopPropagation()
    wrapperCropRef.current?.setPointerCapture(event.pointerId)
    gestoRef.current = {
      tipo: 'mover',
      pointerId: event.pointerId,
      inicioPxX: pos.x,
      inicioPxY: pos.y,
      retInicial: retangulo,
    }
    setErroSalvar('')
  }

  function iniciarRedimensionar(handle: HandleRecorte, event: PointerEvent<HTMLButtonElement>) {
    if (salvando || !previa || !retangulo || event.button !== 0) return
    event.preventDefault()
    event.stopPropagation()
    wrapperCropRef.current?.setPointerCapture(event.pointerId)
    gestoRef.current = {
      tipo: 'redimensionar',
      pointerId: event.pointerId,
      handle,
      retInicial: retangulo,
    }
    setErroSalvar('')
  }

  function moverGesto(event: PointerEvent<HTMLDivElement>) {
    const gesto = gestoRef.current
    if (!gesto || gesto.pointerId !== event.pointerId || !previa) return
    const pos = coordenadasNaImagem(event.clientX, event.clientY)
    if (!pos) return

    if (gesto.tipo === 'desenhar') {
      const novo = normalizarRetangulo(gesto.origemX, gesto.origemY, pos.x, pos.y, previa.largura, previa.altura)
      if (novo) setRetangulo(novo)
      return
    }

    if (gesto.tipo === 'mover') {
      const dx = Math.round(pos.x - gesto.inicioPxX)
      const dy = Math.round(pos.y - gesto.inicioPxY)
      const novoX = Math.max(0, Math.min(previa.largura - gesto.retInicial.largura, gesto.retInicial.x + dx))
      const novoY = Math.max(0, Math.min(previa.altura - gesto.retInicial.altura, gesto.retInicial.y + dy))
      setRetangulo({ ...gesto.retInicial, x: novoX, y: novoY })
      return
    }

    const r = gesto.retInicial
    let esq = r.x
    let topo = r.y
    let dir = r.x + r.largura
    let base = r.y + r.altura

    if (gesto.handle.includes('w')) esq = Math.min(dir - 1, Math.max(0, Math.floor(pos.x)))
    if (gesto.handle.includes('e')) dir = Math.max(esq + 1, Math.min(previa.largura, Math.ceil(pos.x)))
    if (gesto.handle.includes('n')) topo = Math.min(base - 1, Math.max(0, Math.floor(pos.y)))
    if (gesto.handle.includes('s')) base = Math.max(topo + 1, Math.min(previa.altura, Math.ceil(pos.y)))

    setRetangulo({ x: esq, y: topo, largura: dir - esq, altura: base - topo })
  }

  function finalizarGesto(event: PointerEvent<HTMLDivElement>) {
    const gesto = gestoRef.current
    if (!gesto || gesto.pointerId !== event.pointerId) return
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId)
    }
    gestoRef.current = null
  }

  function alterarCampoRecorte(campo: keyof RetanguloRecorteImagem, bruto: string) {
    if (!previa) return
    const valor = Number.parseInt(bruto, 10)
    if (Number.isNaN(valor)) return
    const base: RetanguloRecorteImagem = retangulo ?? {
      x: 0,
      y: 0,
      largura: Math.max(1, Math.floor(previa.largura / 2)),
      altura: Math.max(1, Math.floor(previa.altura / 2)),
    }
    let { x, y, largura, altura } = base
    if (campo === 'x') {
      x = Math.max(0, Math.min(previa.largura - 1, valor))
      largura = Math.min(largura, previa.largura - x)
    } else if (campo === 'y') {
      y = Math.max(0, Math.min(previa.altura - 1, valor))
      altura = Math.min(altura, previa.altura - y)
    } else if (campo === 'largura') {
      largura = Math.max(1, Math.min(previa.largura - x, valor))
    } else if (campo === 'altura') {
      altura = Math.max(1, Math.min(previa.altura - y, valor))
    }
    setRetangulo({ x, y, largura, altura })
    setErroSalvar('')
  }

  const podeSalvarRecorte = Boolean(
    previa && podeCriarCopia && !salvando && retanguloValido(retangulo, previa.largura, previa.altura),
  )
  const podeSalvarRotacao = Boolean(previa && !salvando && angulo !== 0)

  async function enviarEdicao(destino: DestinoEdicaoImagem) {
    if (!previa || salvandoRef.current) return

    let payload: PayloadEdicaoImagem
    if (modo === 'recortar') {
      if (!retangulo || !retanguloValido(retangulo, previa.largura, previa.altura)) return
      payload = {
        operacao: 'recortar',
        destino: 'nova',
        versao: previa.versao,
        retangulo,
      }
    } else {
      if (angulo === 0) return
      payload = {
        operacao: 'girar',
        destino,
        versao: previa.versao,
        graus: angulo as AnguloRotacaoImagem,
      }
    }

    const fotoCapturada = foto
    const indiceCapturado = indiceOriginal
    const sessaoCapturada = sessaoId

    salvandoRef.current = true
    setSalvando(true)
    setErroSalvar('')
    setConflitoVersao(false)
    setConfirmandoSubstituicao(false)

    try {
      const resposta = await fotosApi.salvarEdicaoImagem(fotoCapturada.id, payload)
      onSalvo(resposta, {
        fotoAnterior: fotoCapturada,
        indiceOriginal: indiceCapturado,
        sessaoId: sessaoCapturada,
      })
    } catch (e) {
      if (!montadoRef.current) return
      if (e instanceof ErroApiFotos) {
        setErroSalvar(e.message)
        if (e.status === 409 && e.codigo === 'imagem_alterada') {
          setConflitoVersao(true)
        }
      } else {
        setErroSalvar(e instanceof Error ? e.message : 'Não foi possível salvar a edição da imagem.')
      }
    } finally {
      salvandoRef.current = false
      if (montadoRef.current) setSalvando(false)
    }
  }

  const trocado = angulo === 90 || angulo === 270
  const dimensaoRotacao = useMemo(() => {
    if (!previa || medidaPalco.w <= 0 || medidaPalco.h <= 0) return null
    const efW = trocado ? previa.altura : previa.largura
    const efH = trocado ? previa.largura : previa.altura
    const escala = Math.min(medidaPalco.w / efW, medidaPalco.h / efH)
    return {
      width: Math.max(1, Math.floor(previa.largura * escala)),
      height: Math.max(1, Math.floor(previa.altura * escala)),
    }
  }, [previa, medidaPalco, trocado])

  const dimensaoSaidaTexto = useMemo(() => {
    if (!previa) return '—'
    if (modo === 'recortar') {
      return retangulo ? `${retangulo.largura} × ${retangulo.altura} px` : `${previa.largura} × ${previa.altura} px`
    }
    return trocado ? `${previa.altura} × ${previa.largura} px` : `${previa.largura} × ${previa.altura} px`
  }, [modo, previa, retangulo, trocado])

  const handles: { id: HandleRecorte; label: string; classe: string }[] = [
    { id: 'nw', label: 'Redimensionar canto superior esquerdo', classe: '-left-1.5 -top-1.5 cursor-nwse-resize' },
    { id: 'n', label: 'Redimensionar borda superior', classe: 'left-1/2 -top-1.5 -translate-x-1/2 cursor-ns-resize' },
    { id: 'ne', label: 'Redimensionar canto superior direito', classe: '-right-1.5 -top-1.5 cursor-nesw-resize' },
    { id: 'e', label: 'Redimensionar borda direita', classe: '-right-1.5 top-1/2 -translate-y-1/2 cursor-ew-resize' },
    { id: 'se', label: 'Redimensionar canto inferior direito', classe: '-right-1.5 -bottom-1.5 cursor-nwse-resize' },
    { id: 's', label: 'Redimensionar borda inferior', classe: 'left-1/2 -bottom-1.5 -translate-x-1/2 cursor-ns-resize' },
    { id: 'sw', label: 'Redimensionar canto inferior esquerdo', classe: '-left-1.5 -bottom-1.5 cursor-nesw-resize' },
    { id: 'w', label: 'Redimensionar borda esquerda', classe: '-left-1.5 top-1/2 -translate-y-1/2 cursor-ew-resize' },
  ]

  return (
    <div className="grid h-full w-full grid-cols-1 grid-rows-[minmax(0,1fr)_minmax(0,1fr)] overflow-hidden md:grid-cols-[minmax(0,1fr)_minmax(18rem,22rem)] md:grid-rows-1">
      {/* Palco do editor */}
      <div
        ref={palcoRef}
        className="relative flex h-full w-full min-h-0 min-w-0 items-center justify-center overflow-hidden bg-slate-950 p-4 select-none md:p-6"
      >
        <button
          ref={botaoCancelarRef}
          type="button"
          aria-label="Voltar ao visualizador"
          disabled={salvando}
          onClick={solicitarCancelar}
          className="absolute right-3 top-3 z-30 flex h-10 w-10 items-center justify-center rounded-full bg-slate-950/75 text-white shadow-lg ring-1 ring-white/25 transition hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:opacity-40"
        >
          <X size={20} />
        </button>

        {erroPrevia ? (
          <div role="alert" className="max-w-md rounded-xl border border-red-400/40 bg-red-950/70 p-6 text-center">
            <p className="text-sm font-medium text-red-100">{erroPrevia}</p>
            <button
              type="button"
              onClick={() => setRecarregarToken((v) => v + 1)}
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-slate-900 hover:bg-slate-100"
            >
              <RefreshCw size={15} /> Tentar novamente
            </button>
          </div>
        ) : carregandoPrevia || !previa ? (
          <div role="status" aria-live="polite" className="flex flex-col items-center gap-3 text-slate-300">
            <Loader2 className="h-8 w-8 animate-spin" />
            <p className="text-sm">Preparando prévia para edição…</p>
          </div>
        ) : modo === 'recortar' ? (
          <div
            ref={wrapperCropRef}
            onPointerDown={iniciarDesenho}
            onPointerMove={moverGesto}
            onPointerUp={finalizarGesto}
            onPointerCancel={finalizarGesto}
            className="relative inline-block max-h-full max-w-full cursor-crosshair overflow-hidden touch-none"
          >
            <img
              draggable={false}
              src={previa.blobUrl}
              alt={'Prévia de recorte de ' + foto.nome_arquivo}
              className="block h-auto w-auto max-h-[calc(90dvh-3rem)] max-w-full select-none"
            />
            {retangulo && (
              <div
                onPointerDown={iniciarMover}
                style={{
                  left: `${(retangulo.x / previa.largura) * 100}%`,
                  top: `${(retangulo.y / previa.altura) * 100}%`,
                  width: `${(retangulo.largura / previa.largura) * 100}%`,
                  height: `${(retangulo.altura / previa.altura) * 100}%`,
                  boxShadow: '0 0 0 9999px rgba(2, 6, 23, 0.68)',
                }}
                className="absolute cursor-move border-2 border-white touch-none"
              >
                {handles.map((h) => (
                  <button
                    key={h.id}
                    type="button"
                    aria-label={h.label}
                    onPointerDown={(event) => iniciarRedimensionar(h.id, event)}
                    className={`absolute h-3.5 w-3.5 rounded-full border border-slate-900 bg-white shadow ${h.classe}`}
                  />
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="flex h-full w-full items-center justify-center overflow-hidden">
            <img
              draggable={false}
              src={previa.blobUrl}
              alt={'Prévia de rotação de ' + foto.nome_arquivo}
              style={{
                width: dimensaoRotacao ? `${dimensaoRotacao.width}px` : undefined,
                height: dimensaoRotacao ? `${dimensaoRotacao.height}px` : undefined,
                transform: `rotate(${angulo}deg)`,
                transformOrigin: 'center center',
              }}
              className="block max-h-none max-w-none select-none transition-transform duration-150"
            />
          </div>
        )}
      </div>

      {/* Painel lateral do editor */}
      <aside className="min-h-0 w-full space-y-4 overflow-y-auto overscroll-contain border-t border-slate-200 bg-white p-5 text-slate-900 md:border-l md:border-t-0">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-blue-700">Editar imagem</p>
          <h2 id={tituloId} className="break-all font-semibold text-slate-900">
            {foto.nome_arquivo}
          </h2>
          {previa && (
            <p className="text-xs text-slate-500">
              Original orientada: {previa.largura} × {previa.altura} px
            </p>
          )}
        </div>

        {/* Seletor de ferramenta (modos independentes) */}
        <div role="tablist" aria-label="Ferramentas de edição" className="grid grid-cols-2 gap-2">
          {podeCriarCopia && (
            <button
              type="button"
              role="tab"
              aria-selected={modo === 'recortar'}
              disabled={salvando}
              onClick={() => {
                setModo('recortar')
                setConfirmandoSubstituicao(false)
                setErroSalvar('')
              }}
              className={
                'flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ' +
                (modo === 'recortar'
                  ? 'border-blue-700 bg-blue-700 text-white'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50')
              }
            >
              <Crop size={16} /> Recortar
            </button>
          )}
          <button
            type="button"
            role="tab"
            aria-selected={modo === 'girar'}
            disabled={salvando}
            onClick={() => {
              setModo('girar')
              setConfirmandoSubstituicao(false)
              setErroSalvar('')
            }}
            className={
              'flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ' +
              (modo === 'girar'
                ? 'border-blue-700 bg-blue-700 text-white'
                : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50') +
              (!podeCriarCopia ? ' col-span-2' : '')
            }
          >
            <RotateCw size={16} /> Girar
          </button>
        </div>

        {previa && modo === 'recortar' && (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs text-slate-600">
              Arraste sobre a imagem para selecionar a área de recorte ou ajuste as coordenadas em pixels. O recorte sempre cria uma nova foto.
            </p>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <label className="block font-medium text-slate-700">
                X (px)
                <input
                  type="number"
                  min={0}
                  max={Math.max(0, previa.largura - 1)}
                  disabled={salvando}
                  value={retangulo?.x ?? 0}
                  onChange={(e) => alterarCampoRecorte('x', e.target.value)}
                  className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-sm"
                />
              </label>
              <label className="block font-medium text-slate-700">
                Y (px)
                <input
                  type="number"
                  min={0}
                  max={Math.max(0, previa.altura - 1)}
                  disabled={salvando}
                  value={retangulo?.y ?? 0}
                  onChange={(e) => alterarCampoRecorte('y', e.target.value)}
                  className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-sm"
                />
              </label>
              <label className="block font-medium text-slate-700">
                Largura (px)
                <input
                  type="number"
                  min={1}
                  max={previa.largura}
                  disabled={salvando}
                  value={retangulo?.largura ?? previa.largura}
                  onChange={(e) => alterarCampoRecorte('largura', e.target.value)}
                  className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-sm"
                />
              </label>
              <label className="block font-medium text-slate-700">
                Altura (px)
                <input
                  type="number"
                  min={1}
                  max={previa.altura}
                  disabled={salvando}
                  value={retangulo?.altura ?? previa.altura}
                  onChange={(e) => alterarCampoRecorte('altura', e.target.value)}
                  className="mt-1 w-full rounded border bg-white px-2 py-1.5 text-sm"
                />
              </label>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-600">
                Saída: <strong>{dimensaoSaidaTexto}</strong>
              </span>
              <button
                type="button"
                disabled={salvando || !retangulo}
                onClick={() => setRetangulo(null)}
                className="font-medium text-blue-700 hover:underline disabled:opacity-40"
              >
                Redefinir seleção
              </button>
            </div>
            {retangulo && retanguloEhFotoInteira(retangulo, previa.largura, previa.altura) && (
              <p className="text-xs text-amber-700">Selecione uma área menor que a foto inteira.</p>
            )}
          </div>
        )}

        {previa && modo === 'girar' && (
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={salvando}
                onClick={() => {
                  setAngulo((atual) => ((atual + 270) % 360) as 0 | 90 | 180 | 270)
                  setConfirmandoSubstituicao(false)
                  setErroSalvar('')
                }}
                className="flex items-center justify-center gap-1.5 rounded-lg border bg-white px-3 py-2 text-sm font-medium hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-40"
              >
                <RotateCcw size={16} /> Girar à esquerda
              </button>
              <button
                type="button"
                disabled={salvando}
                onClick={() => {
                  setAngulo((atual) => ((atual + 90) % 360) as 0 | 90 | 180 | 270)
                  setConfirmandoSubstituicao(false)
                  setErroSalvar('')
                }}
                className="flex items-center justify-center gap-1.5 rounded-lg border bg-white px-3 py-2 text-sm font-medium hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-40"
              >
                <RotateCw size={16} /> Girar à direita
              </button>
            </div>
            <div className="flex items-center justify-between text-xs text-slate-600">
              <span>
                Rotação: <strong>{angulo}°</strong>
              </span>
              <span>
                Saída: <strong>{dimensaoSaidaTexto}</strong>
              </span>
            </div>
          </div>
        )}

        {erroSalvar && (
          <div role="alert" className="space-y-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800">
            <p className="font-medium">{erroSalvar}</p>
            {conflitoVersao && (
              <button
                type="button"
                disabled={salvando}
                onClick={recarregarPreviaPorConflito}
                className="inline-flex items-center gap-1.5 rounded bg-red-700 px-3 py-1.5 font-semibold text-white hover:bg-red-800"
              >
                <RefreshCw size={14} /> Recarregar imagem
              </button>
            )}
          </div>
        )}

        {confirmandoSubstituicao && modo === 'girar' && podeSubstituir && (
          <div className="space-y-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
            <div className="flex items-start gap-2">
              <AlertTriangle size={16} className="mt-0.5 shrink-0 text-amber-700" />
              <p>
                A foto atual (<strong>{foto.nome_arquivo}</strong>) será substituída no arquivo e a versão anterior será copiada para o backup.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={salvando}
                onClick={() => enviarEdicao('arquivo')}
                className="flex-1 rounded-lg bg-amber-700 px-3 py-2 font-semibold text-white hover:bg-amber-800 disabled:opacity-50"
              >
                {salvando ? 'Substituindo…' : 'Confirmar substituição'}
              </button>
              <button
                type="button"
                disabled={salvando}
                onClick={() => setConfirmandoSubstituicao(false)}
                className="rounded-lg border border-amber-300 bg-white px-3 py-2 font-medium text-amber-950 hover:bg-amber-100"
              >
                Voltar
              </button>
            </div>
          </div>
        )}

        <div className="space-y-2 pt-1">
          {modo === 'girar' && podeSubstituir && !confirmandoSubstituicao && (
            <button
              type="button"
              disabled={!podeSalvarRotacao}
              onClick={() => setConfirmandoSubstituicao(true)}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-700 px-3 py-2 text-sm font-semibold text-white hover:bg-blue-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-40"
            >
              <Save size={16} /> {salvando ? 'Salvando…' : 'Salvar no arquivo'}
            </button>
          )}

          {podeCriarCopia && (
            <button
              type="button"
              disabled={modo === 'recortar' ? !podeSalvarRecorte : !podeSalvarRotacao}
              onClick={() => enviarEdicao('nova')}
              className={
                'flex w-full items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-40 ' +
                (modo === 'recortar' || !podeSubstituir
                  ? 'bg-blue-700 text-white hover:bg-blue-800'
                  : 'border border-blue-700 bg-white text-blue-700 hover:bg-blue-50')
              }
            >
              <CopyPlus size={16} /> {salvando ? 'Salvando…' : 'Salvar como nova foto'}
            </button>
          )}

          <button
            type="button"
            disabled={salvando}
            onClick={solicitarCancelar}
            className="w-full rounded-lg border px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:opacity-40"
          >
            Cancelar
          </button>
        </div>

        <p className="text-xs text-slate-500">
          A edição de imagem altera apenas os pixels no servidor. Clique fora preserva o rascunho; use Cancelar ou Esc para voltar ao visualizador.
        </p>
      </aside>
    </div>
  )
}
