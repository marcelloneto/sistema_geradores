import { useAvisoSaida } from '../../../utils/useAvisoSaida'
import {
  useEffect,
  useId,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type PointerEvent,
  type SyntheticEvent,
} from 'react'
import { ChevronLeft, ChevronRight, X } from 'lucide-react'
import type { MetaEdicaoFotoLightbox, MetaExclusaoFotoLightbox } from '../hooks/useLightboxPaginado'
import { fotosApi } from '../services/fotosApi'
import type { EtapaFoto, FotoOS, Fotografo, PermissoesFotos, RespostaEdicaoImagem } from '../types'
import { FotoEditorImagem } from './FotoEditorImagem'
import { FotoLightboxPainel } from './FotoLightboxPainel'
import { FotoLightboxPalco } from './FotoLightboxPalco'

interface Props {
  foto: FotoOS | null
  indiceGlobal: number
  total: number
  carregando?: boolean
  erroCarregamento?: string
  sessaoId: number
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  permissoes?: PermissoesFotos
  onNavegarDelta: (delta: -1 | 1) => void
  onTentarNovamente?: () => void
  onClose: () => void
  onUpdated: (foto: FotoOS, meta: MetaEdicaoFotoLightbox) => void
  onNovaFotoCriada: (foto: FotoOS, meta: { sessaoId: number }) => void
  onDelete: (foto: FotoOS, meta: MetaExclusaoFotoLightbox) => Promise<void>
  onErroExterno?: (mensagem: string) => void
  onRevalidarOrigem?: () => void
  onRestaurarFocoFallback?: () => void
}

function ehElementoEditavel(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  if (target.isContentEditable) return true
  const tag = target.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || tag === 'VIDEO'
}

function ehCliqueNoBackdrop(
  dialog: HTMLDialogElement,
  event: MouseEvent<HTMLDialogElement> | PointerEvent<HTMLDialogElement>,
): boolean {
  if (event.target !== dialog) return false
  const rect = dialog.getBoundingClientRect()
  return (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  )
}

export function FotoLightboxModal({
  foto,
  indiceGlobal,
  total,
  carregando = false,
  erroCarregamento = '',
  sessaoId,
  fotografos,
  etapas,
  permissoes,
  onNavegarDelta,
  onTentarNovamente,
  onClose,
  onUpdated,
  onNovaFotoCriada,
  onDelete,
  onErroExterno,
  onRevalidarOrigem,
  onRestaurarFocoFallback,
}: Props) {
  const tituloId = useId()
  const podeEditar = permissoes?.editar_midia ?? true
  const podeEnviar = permissoes?.enviar_midia ?? true
  const podeExcluir = permissoes?.excluir_midia ?? true
  const podeEditarImagem = podeEditar || podeEnviar
  const fotoId = foto?.id ?? null

  const [legenda, setLegenda] = useState(foto?.legenda ?? '')
  const [etapa, setEtapa] = useState<EtapaFoto>(foto?.etapa ?? '')
  const [fotografoKey, setFotografoKey] = useState('__manter')
  const [destaque, setDestaque] = useState(foto?.destaque_relatorio ?? false)
  const [erro, setErro] = useState('')
  const [salvoOk, setSalvoOk] = useState(false)
  const [salvandoIds, setSalvandoIds] = useState<Set<number>>(() => new Set())
  const [excluindoIds, setExcluindoIds] = useState<Set<number>>(() => new Set())
  const [editorAlvo, setEditorAlvo] = useState<{ foto: FotoOS; sessaoId: number; indiceOriginal: number } | null>(null)

  useAvisoSaida(Boolean(editorAlvo) || salvandoIds.size > 0 || excluindoIds.size > 0 || Boolean(foto && (
    legenda !== (foto.legenda ?? '') || etapa !== (foto.etapa ?? '') || fotografoKey !== '__manter' ||
    destaque !== Boolean(foto.destaque_relatorio)
  )))

  const dialogRef = useRef<HTMLDialogElement>(null)
  const botaoFecharRef = useRef<HTMLButtonElement>(null)
  const botaoEditarImagemRef = useRef<HTMLButtonElement>(null)
  const solicitarCancelarEditorRef = useRef<(() => void) | null>(null)
  const devolverFocoEditarRef = useRef(false)
  const elementoOrigemFocoRef = useRef<HTMLElement | null>(null)
  const onRestaurarFocoFallbackRef = useRef(onRestaurarFocoFallback)
  onRestaurarFocoFallbackRef.current = onRestaurarFocoFallback

  const pointerDownBackdropRef = useRef(false)
  const montadoRef = useRef(true)
  const fotoIdAtualRef = useRef<number | null>(fotoId)
  const salvandoRef = useRef<Set<number>>(new Set())
  const excluindoRef = useRef<Set<number>>(new Set())

  fotoIdAtualRef.current = fotoId

  useEffect(() => {
    montadoRef.current = true
    const dialog = dialogRef.current
    if (!dialog) {
      return () => {
        montadoRef.current = false
      }
    }

    elementoOrigemFocoRef.current =
      document.activeElement instanceof HTMLElement ? document.activeElement : null

    const overflowHtmlAnterior = document.documentElement.style.overflow
    const overflowBodyAnterior = document.body.style.overflow
    document.documentElement.style.overflow = 'hidden'
    document.body.style.overflow = 'hidden'

    if (!dialog.open) {
      dialog.showModal()
    }
    botaoFecharRef.current?.focus({ preventScroll: true })

    return () => {
      montadoRef.current = false
      document.documentElement.style.overflow = overflowHtmlAnterior
      document.body.style.overflow = overflowBodyAnterior
      if (dialog.open) {
        dialog.close()
      }
      const alvoFoco = elementoOrigemFocoRef.current
      if (alvoFoco && alvoFoco.isConnected && !alvoFoco.hasAttribute('disabled')) {
        alvoFoco.focus({ preventScroll: true })
      } else {
        onRestaurarFocoFallbackRef.current?.()
      }
    }
  }, [])

  // Vincula o estado do formulário ao ID da mídia exibida; respostas de prefetch não resetam edições em andamento.
  useEffect(() => {
    setLegenda(foto?.legenda ?? '')
    setEtapa(foto?.etapa ?? '')
    setDestaque(foto?.destaque_relatorio ?? false)
    setFotografoKey('__manter')
    setErro('')
    setSalvoOk(false)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fotoId, sessaoId])

  // Se a sessão mudar, encerra qualquer editor vinculado à sessão anterior.
  useEffect(() => {
    setEditorAlvo((atual) => (atual && atual.sessaoId === sessaoId ? atual : null))
  }, [sessaoId])

  // Devolve o foco ao botão Editar imagem quando o editor fecha retornando ao Lightbox.
  useEffect(() => {
    if (!editorAlvo && devolverFocoEditarRef.current) {
      devolverFocoEditarRef.current = false
      botaoEditarImagemRef.current?.focus({ preventScroll: true })
    }
  }, [editorAlvo])

  if (total <= 0) return null

  const editandoImagem = Boolean(editorAlvo && editorAlvo.sessaoId === sessaoId)
  const salvandoAtual = fotoId !== null && salvandoIds.has(fotoId)
  const excluindoAtual = fotoId !== null && excluindoIds.has(fotoId)
  const podeVoltar = indiceGlobal > 0
  const podeAvancar = indiceGlobal < total - 1

  function onCancelDialog(event: SyntheticEvent<HTMLDialogElement>) {
    event.preventDefault()
    event.stopPropagation()
    if (editandoImagem) {
      solicitarCancelarEditorRef.current?.()
      return
    }
    onClose()
  }

  function onKeyDownDialog(event: KeyboardEvent<HTMLDialogElement>) {
    if (editandoImagem) return
    if (ehElementoEditavel(event.target)) return
    if (event.key === 'ArrowLeft') {
      event.preventDefault()
      onNavegarDelta(-1)
    } else if (event.key === 'ArrowRight') {
      event.preventDefault()
      onNavegarDelta(1)
    }
  }

  function onPointerDownDialog(event: PointerEvent<HTMLDialogElement>) {
    if (editandoImagem) {
      pointerDownBackdropRef.current = false
      return
    }
    const dialog = dialogRef.current
    pointerDownBackdropRef.current = Boolean(
      dialog && event.button === 0 && ehCliqueNoBackdrop(dialog, event),
    )
  }

  function onPointerCancelDialog() {
    pointerDownBackdropRef.current = false
  }

  function onClickDialog(event: MouseEvent<HTMLDialogElement>) {
    if (editandoImagem) {
      pointerDownBackdropRef.current = false
      return
    }
    const dialog = dialogRef.current
    const clicouBackdrop = Boolean(
      dialog && event.button === 0 && pointerDownBackdropRef.current && ehCliqueNoBackdrop(dialog, event),
    )
    pointerDownBackdropRef.current = false
    if (!clicouBackdrop) return
    event.stopPropagation()
    onClose()
  }

  function abrirEditorImagem() {
    if (!foto || foto.tipo_midia !== 'imagem' || !podeEditarImagem) return
    if (carregando || salvandoAtual || excluindoAtual) return
    setEditorAlvo({
      foto,
      sessaoId,
      indiceOriginal: indiceGlobal,
    })
  }

  function fecharEditorImagem() {
    devolverFocoEditarRef.current = true
    setEditorAlvo(null)
  }

  function tratarEdicaoImagemSalva(
    resposta: RespostaEdicaoImagem,
    meta: { fotoAnterior: FotoOS; indiceOriginal: number; sessaoId: number },
  ) {
    if (resposta.destino === 'arquivo') {
      devolverFocoEditarRef.current = true
      setEditorAlvo(null)
      onUpdated(resposta.foto, {
        fotoAnterior: meta.fotoAnterior,
        indiceOriginal: meta.indiceOriginal,
        fotografoKeyEnviado: false,
        sessaoId: meta.sessaoId,
      })
      return
    }
    setEditorAlvo(null)
    onNovaFotoCriada(resposta.foto, { sessaoId: meta.sessaoId })
  }

  async function salvar() {
    if (!podeEditar || !foto) return
    const fotoAlvo = foto
    const alvoId = fotoAlvo.id
    if (salvandoRef.current.has(alvoId) || excluindoRef.current.has(alvoId)) return

    const indiceAlvo = indiceGlobal
    const sessaoAlvo = sessaoId
    const fotografoKeyEnviado = fotografoKey !== '__manter'
    const payload = {
      legenda,
      etapa,
      destaque_relatorio: destaque,
      ...(fotografoKeyEnviado ? { fotografo_key: fotografoKey === '__limpar' ? '' : fotografoKey } : {}),
    }

    salvandoRef.current.add(alvoId)
    setSalvandoIds(new Set(salvandoRef.current))
    setErro('')
    setSalvoOk(false)

    try {
      const result = await fotosApi.editarFoto('/fotos/api/fotos/' + alvoId + '/', payload)
      onUpdated(result.foto, {
        fotoAnterior: fotoAlvo,
        indiceOriginal: indiceAlvo,
        fotografoKeyEnviado,
        sessaoId: sessaoAlvo,
      })
      if (montadoRef.current && fotoIdAtualRef.current === alvoId) {
        setLegenda(result.foto.legenda)
        setEtapa(result.foto.etapa)
        setDestaque(result.foto.destaque_relatorio)
        setFotografoKey('__manter')
        setSalvoOk(true)
      }
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Falha ao atualizar os metadados.'
      if (montadoRef.current && fotoIdAtualRef.current === alvoId) {
        setErro(msg)
      } else {
        onErroExterno?.(msg)
      }
    } finally {
      salvandoRef.current.delete(alvoId)
      if (montadoRef.current) {
        setSalvandoIds(new Set(salvandoRef.current))
      }
    }
  }

  async function excluir() {
    if (!podeExcluir || !foto) return
    const fotoAlvo = foto
    const alvoId = fotoAlvo.id
    if (excluindoRef.current.has(alvoId) || salvandoRef.current.has(alvoId)) return
    if (!window.confirm('Mover esta mídia para o backup?')) return

    const indiceAlvo = indiceGlobal
    const sessaoAlvo = sessaoId

    excluindoRef.current.add(alvoId)
    setExcluindoIds(new Set(excluindoRef.current))
    setErro('')
    setSalvoOk(false)

    try {
      await onDelete(fotoAlvo, {
        indiceOriginal: indiceAlvo,
        sessaoId: sessaoAlvo,
      })
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Falha ao excluir a mídia.'
      if (montadoRef.current && fotoIdAtualRef.current === alvoId) {
        setErro(msg)
      } else {
        onErroExterno?.(msg)
      }
    } finally {
      excluindoRef.current.delete(alvoId)
      if (montadoRef.current) {
        setExcluindoIds(new Set(excluindoRef.current))
      }
    }
  }

  const botaoFechar = (
    <button
      ref={botaoFecharRef}
      type="button"
      aria-label="Fechar"
      onClick={(event) => {
        event.stopPropagation()
        onClose()
      }}
      className="pointer-events-auto flex h-10 w-10 items-center justify-center rounded-full bg-slate-950/75 text-white shadow-lg ring-1 ring-white/25 transition hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400"
    >
      <X size={20} />
    </button>
  )

  const controlesNavegacao = (
    <>
      <button
        type="button"
        aria-label="Mídia anterior"
        disabled={!podeVoltar}
        onClick={(event) => {
          event.stopPropagation()
          onNavegarDelta(-1)
        }}
        className="pointer-events-auto flex h-11 w-11 items-center justify-center rounded-full bg-slate-950/75 text-white shadow-lg ring-1 ring-white/25 transition hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:opacity-35"
      >
        <ChevronLeft size={22} />
      </button>
      <button
        type="button"
        aria-label="Próxima mídia"
        disabled={!podeAvancar}
        onClick={(event) => {
          event.stopPropagation()
          onNavegarDelta(1)
        }}
        className="pointer-events-auto flex h-11 w-11 items-center justify-center rounded-full bg-slate-950/75 text-white shadow-lg ring-1 ring-white/25 transition hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-400 disabled:opacity-35"
      >
        <ChevronRight size={22} />
      </button>
    </>
  )

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={tituloId}
      onCancel={onCancelDialog}
      onKeyDown={onKeyDownDialog}
      onPointerDown={onPointerDownDialog}
      onPointerCancel={onPointerCancelDialog}
      onClick={onClickDialog}
      className="m-auto h-[90vh] max-h-[90vh] w-[90vw] max-w-[90vw] overflow-hidden rounded-2xl border border-slate-700/60 bg-slate-950 p-0 text-white shadow-2xl supports-[height:90dvh]:h-[90dvh] supports-[height:90dvh]:max-h-[90dvh] backdrop:bg-slate-950/80 backdrop:backdrop-blur-[2px]"
    >
      {editandoImagem && editorAlvo ? (
        <FotoEditorImagem
          foto={editorAlvo.foto}
          sessaoId={editorAlvo.sessaoId}
          indiceOriginal={editorAlvo.indiceOriginal}
          podeSubstituir={podeEditar}
          podeCriarCopia={podeEnviar}
          tituloId={tituloId}
          solicitarCancelarRef={solicitarCancelarEditorRef}
          onCancelar={fecharEditorImagem}
          onSalvo={tratarEdicaoImagemSalva}
          onRevalidarOrigem={onRevalidarOrigem}
        />
      ) : (
        <div className="grid h-full w-full grid-cols-1 grid-rows-[minmax(0,1fr)_minmax(0,1fr)] overflow-hidden md:grid-cols-[minmax(0,1fr)_minmax(18rem,22rem)] md:grid-rows-1">
          <FotoLightboxPalco
            foto={foto}
            sessaoId={sessaoId}
            carregando={carregando}
            erroCarregamento={erroCarregamento}
            onTentarNovamente={onTentarNovamente}
            onSolicitarFechar={onClose}
            botaoFechar={botaoFechar}
            controlesNavegacao={controlesNavegacao}
          />

          <FotoLightboxPainel
            tituloId={tituloId}
            foto={foto}
            indiceGlobal={indiceGlobal}
            total={total}
            erroCarregamento={erroCarregamento}
            podeEditar={podeEditar}
            podeExcluir={podeExcluir}
            podeEditarImagem={podeEditarImagem}
            bloqueadoEditarImagem={carregando || salvandoAtual || excluindoAtual}
            botaoEditarImagemRef={botaoEditarImagemRef}
            fotografos={fotografos}
            etapas={etapas}
            fotografoKey={fotografoKey}
            etapa={etapa}
            legenda={legenda}
            destaque={destaque}
            erro={erro}
            salvoOk={salvoOk}
            salvando={salvandoAtual}
            excluindo={excluindoAtual}
            onChangeFotografoKey={(valor) => {
              setFotografoKey(valor)
              setSalvoOk(false)
            }}
            onChangeEtapa={(valor) => {
              setEtapa(valor)
              setSalvoOk(false)
            }}
            onChangeLegenda={(valor) => {
              setLegenda(valor)
              setSalvoOk(false)
            }}
            onChangeDestaque={(valor) => {
              setDestaque(valor)
              setSalvoOk(false)
            }}
            onSalvar={salvar}
            onExcluir={excluir}
            onAbrirEditorImagem={abrirEditorImagem}
          />
        </div>
      )}
    </dialog>
  )
}
