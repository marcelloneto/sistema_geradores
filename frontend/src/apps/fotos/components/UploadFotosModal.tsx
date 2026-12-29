import { useEffect, useMemo, useRef, useState, type DragEvent } from 'react'
import { AlertTriangle, CheckCircle2, FileVideo, Plus, RotateCcw, Upload, X } from 'lucide-react'
import { fotosApi } from '../services/fotosApi'
import { useAvisoSaida } from '../../../utils/useAvisoSaida'
import { ACEITE_UPLOAD_MIDIA, arquivoMidiaAceito, ehVideoMp4, formatarTamanho } from '../media'
import type { EtapaFoto, Fotografo, ServicoFoto } from '../types'

interface Props {
  osId: number
  servicos: ServicoFoto[]
  sugestoesServicos: string[]
  podeCriarServico: boolean
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  servicoInicialId?: number | null
  arquivosIniciais?: File[]
  hoje: string
  limiteVideoBytes: number
  onClose: () => void
  onDone: () => void
  onUploaded?: () => void
  onServicoCriado?: (servico: ServicoFoto) => void
}

type StatusUploadArquivo = 'pendente' | 'enviando' | 'sucesso' | 'duplicado' | 'erro'

interface RegistroUploadArquivo {
  id: string
  arquivo: File
  status: StatusUploadArquivo
  mensagem: string
}

const TAMANHO_SUBLOTE_IMAGENS = 8

let contadorArquivoLocal = 0
function proximoIdArquivo(): string {
  contadorArquivoLocal += 1
  return 'upload-' + Date.now() + '-' + contadorArquivoLocal
}

function validarArquivos(arquivos: File[], limiteVideoBytes: number) {
  const validos: File[] = []
  const rejeitados: { arquivo: string; mensagem: string }[] = []
  for (const arquivo of arquivos) {
    if (!arquivoMidiaAceito(arquivo)) {
      rejeitados.push({
        arquivo: arquivo.name,
        mensagem: 'Formato não aceito neste servidor. Envie imagem (JPG, PNG, WEBP, BMP, TIFF) ou vídeo MP4.',
      })
      continue
    }
    if (ehVideoMp4(arquivo) && arquivo.size > limiteVideoBytes) {
      rejeitados.push({
        arquivo: arquivo.name,
        mensagem: 'Vídeo excede o limite de ' + formatarTamanho(limiteVideoBytes) + '.',
      })
      continue
    }
    validos.push(arquivo)
  }
  return { validos, rejeitados }
}

function criarSublotes(itens: RegistroUploadArquivo[]): RegistroUploadArquivo[][] {
  const lotes: RegistroUploadArquivo[][] = []
  let loteImagens: RegistroUploadArquivo[] = []
  for (const item of itens) {
    if (ehVideoMp4(item.arquivo)) {
      if (loteImagens.length) {
        lotes.push(loteImagens)
        loteImagens = []
      }
      lotes.push([item])
    } else {
      loteImagens.push(item)
      if (loteImagens.length >= TAMANHO_SUBLOTE_IMAGENS) {
        lotes.push(loteImagens)
        loteImagens = []
      }
    }
  }
  if (loteImagens.length) lotes.push(loteImagens)
  return lotes
}

export function UploadFotosModal({
  osId,
  servicos,
  sugestoesServicos,
  podeCriarServico,
  fotografos,
  etapas,
  servicoInicialId,
  arquivosIniciais = [],
  hoje,
  limiteVideoBytes,
  onClose,
  onDone,
  onUploaded,
  onServicoCriado,
}: Props) {
  const iniciaisValidados = useMemo(
    () => validarArquivos(arquivosIniciais, limiteVideoBytes),
    [arquivosIniciais, limiteVideoBytes],
  )
  const [servicosLocais, setServicosLocais] = useState<ServicoFoto[]>(servicos)
  const [servicoId, setServicoId] = useState<number>(servicoInicialId ?? servicos[0]?.id ?? 0)
  const [criandoServico, setCriandoServico] = useState(servicos.length === 0 && podeCriarServico)
  const [novoServicoNome, setNovoServicoNome] = useState('')
  const [novoServicoDesc, setNovoServicoDesc] = useState('')
  const [salvandoServico, setSalvandoServico] = useState(false)
  const [erroServico, setErroServico] = useState('')

  const [itens, setItens] = useState<RegistroUploadArquivo[]>(() =>
    iniciaisValidados.validos.map((arquivo) => ({
      id: proximoIdArquivo(),
      arquivo,
      status: 'pendente',
      mensagem: '',
    })),
  )
  const [rejeitadosLocais, setRejeitadosLocais] = useState<{ arquivo: string; mensagem: string }[]>(
    iniciaisValidados.rejeitados,
  )
  const [fotografoKey, setFotografoKey] = useState('')
  const [etapa, setEtapa] = useState<EtapaFoto>('')
  const [dataManual, setDataManual] = useState('')
  const [legenda, setLegenda] = useState('')
  const [destaque, setDestaque] = useState(false)
  const [progresso, setProgresso] = useState(0)
  const [loteAtualInfo, setLoteAtualInfo] = useState('')
  const [enviando, setEnviando] = useState(false)
  useAvisoSaida(enviando || salvandoServico || itens.some((item) => item.status === 'pendente' || item.status === 'erro'))
  const [arrastando, setArrastando] = useState(false)
  const [erro, setErro] = useState('')
  const [jaEnviouAlgum, setJaEnviouAlgum] = useState(false)
  const dragDepthRef = useRef(0)

  useEffect(() => {
    setServicosLocais((atuais) => {
      const ids = new Set(servicos.map((s) => s.id))
      const extras = atuais.filter((s) => !ids.has(s.id))
      return [...servicos, ...extras]
    })
    if (!servicoId && servicos[0]?.id) setServicoId(servicos[0].id)
  }, [servicos, servicoId])

  const previews = useMemo(
    () => itens.map((item) => ({ ...item, url: ehVideoMp4(item.arquivo) ? '' : URL.createObjectURL(item.arquivo) })),
    [itens],
  )

  useEffect(
    () => () => {
      previews.forEach((item) => {
        if (item.url) URL.revokeObjectURL(item.url)
      })
    },
    [previews],
  )

  useEffect(() => {
    function paste(event: ClipboardEvent) {
      if (enviando) return
      const imagens = Array.from(event.clipboardData?.items ?? [])
        .filter((item) => item.type.startsWith('image/'))
        .map((item) => item.getAsFile())
        .filter((item): item is File => Boolean(item))
        .map(
          (file, index) =>
            new File([file], file.name || 'imagem-colada-' + Date.now() + '-' + index + '.png', {
              type: file.type,
            }),
        )
      if (imagens.length) {
        event.preventDefault()
        setItens((atuais) => [
          ...atuais,
          ...imagens.map((arquivo) => ({
            id: proximoIdArquivo(),
            arquivo,
            status: 'pendente' as const,
            mensagem: '',
          })),
        ])
      }
    }
    window.addEventListener('paste', paste)
    return () => window.removeEventListener('paste', paste)
  }, [enviando])

  function adicionar(files: FileList | File[]) {
    const validacao = validarArquivos(Array.from(files), limiteVideoBytes)
    if (validacao.rejeitados.length) {
      setRejeitadosLocais((atuais) => [...atuais, ...validacao.rejeitados])
    }
    if (validacao.validos.length) {
      setItens((atuais) => [
        ...atuais,
        ...validacao.validos.map((arquivo) => ({
          id: proximoIdArquivo(),
          arquivo,
          status: 'pendente' as const,
          mensagem: '',
        })),
      ])
    }
  }

  function onDragEnter(event: DragEvent) {
    event.preventDefault()
    if (enviando) return
    dragDepthRef.current += 1
    setArrastando(true)
  }

  function onDragOver(event: DragEvent) {
    event.preventDefault()
  }

  function onDragLeave(event: DragEvent) {
    event.preventDefault()
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1)
    if (dragDepthRef.current === 0) setArrastando(false)
  }

  function onDrop(event: DragEvent) {
    event.preventDefault()
    dragDepthRef.current = 0
    setArrastando(false)
    if (enviando) return
    const arquivos = Array.from(event.dataTransfer.files)
    if (arquivos.length) adicionar(arquivos)
  }

  async function criarServicoInline() {
    const nome = novoServicoNome.trim()
    if (!nome) {
      setErroServico('Informe o nome do serviço.')
      return
    }
    setSalvandoServico(true)
    setErroServico('')
    try {
      const resposta = await fotosApi.criarServico('/fotos/api/os/' + osId + '/servicos/', nome, novoServicoDesc)
      const criado = resposta.servico
      setServicosLocais((atuais) => [...atuais, criado])
      setServicoId(criado.id)
      setNovoServicoNome('')
      setNovoServicoDesc('')
      setCriandoServico(false)
      onServicoCriado?.(criado)
    } catch (e) {
      setErroServico(e instanceof Error ? e.message : 'Não foi possível criar o serviço.')
    } finally {
      setSalvandoServico(false)
    }
  }

  async function executarEnvio(somenteFalhas: boolean) {
    const alvo = itens.filter((item) => (somenteFalhas ? item.status === 'erro' : item.status === 'pendente' || item.status === 'erro'))
    if (!servicoId) {
      setErro('Selecione ou crie um serviço antes de enviar.')
      return
    }
    if (!alvo.length) {
      setErro('Selecione pelo menos uma imagem ou vídeo MP4 para enviar.')
      return
    }

    setErro('')
    setEnviando(true)
    setProgresso(0)
    setJaEnviouAlgum(true)

    const sublotes = criarSublotes(alvo)
    const totalArquivos = alvo.length
    let concluidosAntes = 0
    let totalAdicionados = 0
    let houveFalha = rejeitadosLocais.length > 0

    for (let idx = 0; idx < sublotes.length; idx += 1) {
      const lote = sublotes[idx]
      const loteIds = new Set(lote.map((item) => item.id))
      setLoteAtualInfo('Sublote ' + (idx + 1) + ' de ' + sublotes.length + ' (' + lote.length + ' ' + (lote.length === 1 ? 'arquivo' : 'arquivos') + ')')
      setItens((atuais) =>
        atuais.map((item) => (loteIds.has(item.id) ? { ...item, status: 'enviando', mensagem: '' } : item)),
      )

      const form = new FormData()
      lote.forEach((item) => form.append('arquivos[]', item.arquivo))
      form.append('fotografo_key', fotografoKey)
      form.append('etapa', etapa)
      form.append('data_manual', dataManual)
      form.append('legenda', legenda)
      form.append('destaque_relatorio', String(destaque))

      try {
        const result = await fotosApi.upload('/fotos/api/servicos/' + servicoId + '/upload/', form, (pctLote) => {
          const fracao = (concluidosAntes + (lote.length * pctLote) / 100) / totalArquivos
          setProgresso(Math.min(100, Math.round(fracao * 100)))
        })

        totalAdicionados += result.adicionadas
        const errosPorNome = new Map<string, string[]>()
        result.erros.forEach((err) => {
          const lista = errosPorNome.get(err.arquivo) ?? []
          lista.push(err.mensagem)
          errosPorNome.set(err.arquivo, lista)
        })
        const sucessoPorNome = new Map<string, number>()
        result.fotos.forEach((foto) => {
          const nomeOrig = foto.nome_original || foto.nome_arquivo
          sucessoPorNome.set(nomeOrig, (sucessoPorNome.get(nomeOrig) ?? 0) + 1)
        })

        if (result.erros.length > 0) houveFalha = true

        setItens((atuais) =>
          atuais.map((item) => {
            if (!loteIds.has(item.id)) return item
            const nome = item.arquivo.name
            const filaErros = errosPorNome.get(nome)
            if (filaErros && filaErros.length > 0) {
              const msg = filaErros.shift() || 'Falha ao processar o arquivo.'
              return { ...item, status: 'erro', mensagem: msg }
            }
            const qtdSucesso = sucessoPorNome.get(nome) ?? 0
            if (qtdSucesso > 0) {
              sucessoPorNome.set(nome, qtdSucesso - 1)
              return { ...item, status: 'sucesso', mensagem: 'Enviado com sucesso' }
            }
            if (result.duplicadas > 0) {
              return { ...item, status: 'duplicado', mensagem: 'Duplicado ignorado neste serviço' }
            }
            return { ...item, status: 'sucesso', mensagem: 'Enviado com sucesso' }
          }),
        )
      } catch (e) {
        houveFalha = true
        const msg = e instanceof Error ? e.message : 'Falha de conexão ao enviar o sublote.'
        setItens((atuais) =>
          atuais.map((item) => (loteIds.has(item.id) ? { ...item, status: 'erro', mensagem: msg } : item)),
        )
      }

      concluidosAntes += lote.length
      setProgresso(Math.round((concluidosAntes / totalArquivos) * 100))
    }

    setEnviando(false)
    setLoteAtualInfo('')
    if (totalAdicionados > 0) onUploaded?.()
    if (!houveFalha) onDone()
  }

  const contagem = useMemo(() => {
    let pendentes = 0
    let sucesso = 0
    let duplicados = 0
    let falhas = 0
    itens.forEach((item) => {
      if (item.status === 'sucesso') sucesso += 1
      else if (item.status === 'duplicado') duplicados += 1
      else if (item.status === 'erro') falhas += 1
      else pendentes += 1
    })
    return { pendentes, sucesso, duplicados, falhas }
  }, [itens])

  const falhasItens = useMemo(() => itens.filter((item) => item.status === 'erro'), [itens])
  const pendentesOuFalhas = contagem.pendentes + contagem.falhas

  return (
    <div
      className="fixed inset-0 z-40 grid place-items-center bg-slate-950/60 p-3"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !enviando) onClose()
      }}
    >
      <section className="max-h-[95vh] w-full max-w-3xl space-y-4 overflow-auto rounded-2xl bg-white p-5 shadow-2xl md:p-6">
        <header className="flex items-start justify-between">
          <div>
            <h2 className="text-xl font-bold">Enviar fotos e vídeos</h2>
            <p className="text-sm text-slate-500">
              Adicione imagens ou vídeos MP4 de até {formatarTamanho(limiteVideoBytes)}. Envios grandes são divididos em
              sublotes com registro individual de falhas.
            </p>
          </div>
          <button aria-label="Fechar" disabled={enviando} onClick={onClose}>
            <X />
          </button>
        </header>

        <div className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <label className="text-sm font-medium" htmlFor="upload-servico-select">
              Serviço
            </label>
            {podeCriarServico && (
              <button
                type="button"
                disabled={enviando}
                className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:underline disabled:opacity-40"
                onClick={() => {
                  setCriandoServico((aberto) => !aberto)
                  setErroServico('')
                }}
              >
                <Plus size={14} /> {criandoServico ? 'Cancelar novo serviço' : 'Novo serviço'}
              </button>
            )}
          </div>

          {servicosLocais.length > 0 && (
            <select
              id="upload-servico-select"
              disabled={enviando}
              className="w-full rounded-lg border px-3 py-2"
              value={servicoId}
              onChange={(event) => setServicoId(Number(event.target.value))}
            >
              {servicosLocais.map((servico) => (
                <option key={servico.id} value={servico.id}>
                  {servico.nome}
                </option>
              ))}
            </select>
          )}

          {criandoServico && podeCriarServico && (
            <div className="space-y-2 rounded-xl border border-blue-200 bg-blue-50/60 p-3">
              <p className="text-xs font-semibold text-blue-900">Criar serviço sem sair do envio</p>
              <div className="grid gap-2 md:grid-cols-2">
                <input
                  maxLength={150}
                  list="sugestoes-servicos-upload"
                  className="rounded-lg border bg-white px-3 py-2 text-sm"
                  placeholder="Nome do serviço (ex.: Reforma do estator)"
                  value={novoServicoNome}
                  onChange={(e) => setNovoServicoNome(e.target.value)}
                />
                <datalist id="sugestoes-servicos-upload">
                  {sugestoesServicos.map((sug) => (
                    <option key={sug} value={sug} />
                  ))}
                </datalist>
                <input
                  maxLength={300}
                  className="rounded-lg border bg-white px-3 py-2 text-sm"
                  placeholder="Descrição opcional"
                  value={novoServicoDesc}
                  onChange={(e) => setNovoServicoDesc(e.target.value)}
                />
              </div>
              {erroServico && <p className="text-xs text-red-700">{erroServico}</p>}
              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={salvandoServico}
                  className="rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                  onClick={criarServicoInline}
                >
                  {salvandoServico ? 'Criando…' : 'Criar e selecionar serviço'}
                </button>
              </div>
            </div>
          )}
        </div>

        <label
          onDragEnter={onDragEnter}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
          className={
            'flex min-h-28 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-4 text-center text-sm transition ' +
            (arrastando
              ? 'border-blue-600 bg-blue-100 text-blue-950 ring-2 ring-blue-300'
              : 'border-blue-300 bg-blue-50 text-blue-800 hover:bg-blue-100/70')
          }
        >
          <Upload className="mb-2" />
          <span>
            {arrastando
              ? 'Solte os arquivos aqui para adicionar à fila'
              : 'Escolher, arrastar ou colar (Ctrl+V) imagens e vídeos MP4'}
          </span>
          <input
            className="sr-only"
            type="file"
            accept={ACEITE_UPLOAD_MIDIA}
            multiple
            disabled={enviando}
            onChange={(event) => {
              if (event.target.files) adicionar(event.target.files)
              event.target.value = ''
            }}
          />
        </label>

        {previews.length > 0 && (
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
            {previews.map((item) => (
              <div className="relative min-w-0" key={item.id}>
                {ehVideoMp4(item.arquivo) ? (
                  <div className="flex aspect-square flex-col items-center justify-center rounded-lg bg-slate-900 p-2 text-center text-white">
                    <FileVideo size={28} />
                    <span className="mt-2 text-xs font-semibold">Vídeo MP4</span>
                    <span className="text-[10px] text-slate-300">{formatarTamanho(item.arquivo.size)}</span>
                  </div>
                ) : (
                  <img className="aspect-square w-full rounded-lg object-cover" src={item.url} alt={item.arquivo.name} />
                )}

                {item.status === 'sucesso' && (
                  <span
                    title="Enviado com sucesso"
                    className="absolute left-1 top-1 rounded-full bg-emerald-600 p-0.5 text-white"
                  >
                    <CheckCircle2 size={14} />
                  </span>
                )}
                {item.status === 'erro' && (
                  <span
                    title={item.mensagem}
                    className="absolute left-1 top-1 rounded-full bg-red-600 p-0.5 text-white"
                  >
                    <AlertTriangle size={14} />
                  </span>
                )}
                {item.status === 'duplicado' && (
                  <span className="absolute left-1 top-1 rounded bg-amber-500 px-1 text-[10px] font-semibold text-white">
                    Duplicado
                  </span>
                )}
                {item.status === 'enviando' && (
                  <span className="absolute inset-0 flex items-center justify-center rounded-lg bg-slate-950/50 text-[11px] font-semibold text-white">
                    Enviando…
                  </span>
                )}

                {!enviando && (
                  <button
                    type="button"
                    aria-label="Remover arquivo"
                    className="absolute right-1 top-1 rounded-full bg-white p-1 shadow"
                    onClick={() => setItens((atuais) => atuais.filter((reg) => reg.id !== item.id))}
                  >
                    <X size={14} />
                  </button>
                )}
                <p className="truncate text-xs">{item.arquivo.name}</p>
                {item.status === 'erro' && (
                  <p className="truncate text-[11px] text-red-700" title={item.mensagem}>
                    {item.mensagem}
                  </p>
                )}
              </div>
            ))}
          </div>
        )}

        <div className="grid gap-3 md:grid-cols-2">
          <label className="text-sm font-medium">
            Quem registrou a mídia
            <select
              disabled={enviando}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              value={fotografoKey}
              onChange={(event) => setFotografoKey(event.target.value)}
            >
              <option value="">Não informado</option>
              {fotografos.map((fotografo) => (
                <option key={fotografo.key} value={fotografo.key}>
                  {fotografo.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium">
            Etapa
            <select
              disabled={enviando}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              value={etapa}
              onChange={(event) => setEtapa(event.target.value as EtapaFoto)}
            >
              {etapas.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium">
            Data manual (opcional)
            <input
              type="date"
              max={hoje}
              disabled={enviando}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              value={dataManual}
              onChange={(event) => setDataManual(event.target.value)}
            />
            <span className="text-xs font-normal text-slate-500">
              Vazio: imagens usam EXIF; vídeos e imagens sem EXIF usam a data de hoje.
            </span>
          </label>
          <label className="text-sm font-medium">
            Legenda comum (opcional)
            <input
              maxLength={300}
              disabled={enviando}
              className="mt-1 w-full rounded-lg border px-3 py-2"
              value={legenda}
              onChange={(event) => setLegenda(event.target.value)}
            />
          </label>
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            disabled={enviando}
            checked={destaque}
            onChange={(event) => setDestaque(event.target.checked)}
          />
          Destacar para relatório
        </label>

        {enviando && (
          <div className="space-y-1">
            <div className="h-2 overflow-hidden rounded bg-slate-200">
              <div className="h-full bg-blue-600 transition-all" style={{ width: progresso + '%' }} />
            </div>
            <p className="text-xs text-slate-600">
              Enviando {progresso}% {loteAtualInfo ? '· ' + loteAtualInfo : ''}
            </p>
          </div>
        )}

        {erro && (
          <p role="alert" className="rounded-lg bg-red-50 p-2 text-sm text-red-700">
            {erro}
          </p>
        )}

        {(jaEnviouAlgum || rejeitadosLocais.length > 0) && (
          <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-slate-800">
                Registro do envio: {contagem.sucesso} enviados · {contagem.duplicados} duplicados ·{' '}
                <span className={falhasItens.length + rejeitadosLocais.length > 0 ? 'text-red-700' : ''}>
                  {falhasItens.length + rejeitadosLocais.length} sem sucesso
                </span>
              </p>
              {falhasItens.length > 0 && !enviando && (
                <button
                  type="button"
                  className="inline-flex items-center gap-1 rounded-lg border border-red-300 bg-white px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-50"
                  onClick={() => executarEnvio(true)}
                >
                  <RotateCcw size={13} /> Reenviar apenas falhas ({falhasItens.length})
                </button>
              )}
            </div>

            {(falhasItens.length > 0 || rejeitadosLocais.length > 0) && (
              <div className="max-h-40 space-y-1 overflow-y-auto rounded-lg border border-red-200 bg-red-50/70 p-2 text-xs text-red-800">
                <p className="font-semibold">Arquivos não enviados:</p>
                {rejeitadosLocais.map((item, idx) => (
                  <p key={'rej-' + idx}>
                    <strong>{item.arquivo}:</strong> {item.mensagem}
                  </p>
                ))}
                {falhasItens.map((item) => (
                  <p key={item.id}>
                    <strong>{item.arquivo.name}:</strong> {item.mensagem}
                  </p>
                ))}
              </div>
            )}
          </div>
        )}

        <footer className="flex justify-end gap-2">
          <button type="button" disabled={enviando} className="rounded-lg border px-4 py-2 hover:bg-slate-50 disabled:opacity-50" onClick={onClose}>
            Fechar
          </button>
          <button
            type="button"
            disabled={enviando || pendentesOuFalhas === 0 || !servicoId}
            className="rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
            onClick={() => executarEnvio(false)}
          >
            {enviando
              ? 'Enviando…'
              : 'Enviar ' + pendentesOuFalhas + (pendentesOuFalhas === 1 ? ' arquivo' : ' arquivos')}
          </button>
        </footer>
      </section>
    </div>
  )
}
