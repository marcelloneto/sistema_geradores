import { useEffect, useMemo, useState } from 'react'
import { FileVideo, Upload, X } from 'lucide-react'
import { fotosApi } from '../services/fotosApi'
import { ACEITE_UPLOAD_MIDIA, arquivoMidiaAceito, ehVideoMp4, formatarTamanho } from '../media'
import type { EtapaFoto, Fotografo, ServicoFoto } from '../types'

interface Props {
  servicos: ServicoFoto[]
  fotografos: Fotografo[]
  etapas: { value: EtapaFoto; label: string }[]
  servicoInicialId?: number | null
  arquivosIniciais?: File[]
  hoje: string
  limiteVideoBytes: number
  onClose: () => void
  onDone: () => void
  onUploaded?: () => void
}

function validarArquivos(arquivos: File[], limiteVideoBytes: number) {
  const validos: File[] = []
  let formatoInvalido = false
  let excedidos = false
  for (const arquivo of arquivos) {
    if (!arquivoMidiaAceito(arquivo)) {
      formatoInvalido = true
      continue
    }
    if (ehVideoMp4(arquivo) && arquivo.size > limiteVideoBytes) {
      excedidos = true
      continue
    }
    validos.push(arquivo)
  }
  const mensagens = []
  if (formatoInvalido) mensagens.push('V?deos de outros formatos n?o s?o convertidos neste servidor. Envie MP4.')
  if (excedidos) mensagens.push('Cada v?deo pode ter no m?ximo ' + formatarTamanho(limiteVideoBytes) + '.')
  return { validos, mensagem: mensagens.join(' ') }
}

export function UploadFotosModal({ servicos, fotografos, etapas, servicoInicialId, arquivosIniciais = [], hoje, limiteVideoBytes, onClose, onDone, onUploaded }: Props) {
  const iniciaisValidados = useMemo(() => validarArquivos(arquivosIniciais, limiteVideoBytes), [arquivosIniciais, limiteVideoBytes])
  const [servicoId, setServicoId] = useState(servicoInicialId ?? servicos[0]?.id ?? 0)
  const [arquivos, setArquivos] = useState<File[]>(iniciaisValidados.validos)
  const [fotografoKey, setFotografoKey] = useState('')
  const [etapa, setEtapa] = useState<EtapaFoto>('')
  const [dataManual, setDataManual] = useState('')
  const [legenda, setLegenda] = useState('')
  const [destaque, setDestaque] = useState(false)
  const [progresso, setProgresso] = useState(0)
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState(iniciaisValidados.mensagem)
  const [resumo, setResumo] = useState<{ adicionadas: number; duplicadas: number; erros: { arquivo: string; mensagem: string }[] } | null>(null)
  const previews = useMemo(() => arquivos.map((arquivo) => ({ arquivo, url: URL.createObjectURL(arquivo) })), [arquivos])

  useEffect(() => () => previews.forEach((item) => URL.revokeObjectURL(item.url)), [previews])
  useEffect(() => {
    function paste(event: ClipboardEvent) {
      const imagens = Array.from(event.clipboardData?.items ?? [])
        .filter((item) => item.type.startsWith('image/'))
        .map((item) => item.getAsFile())
        .filter((item): item is File => Boolean(item))
        .map((file, index) => new File([file], file.name || 'imagem-colada-' + Date.now() + '-' + index + '.png', { type: file.type }))
      if (imagens.length) {
        event.preventDefault()
        setArquivos((current) => [...current, ...imagens])
      }
    }
    window.addEventListener('paste', paste)
    return () => window.removeEventListener('paste', paste)
  }, [])

  function adicionar(files: FileList | File[]) {
    const validacao = validarArquivos(Array.from(files), limiteVideoBytes)
    if (validacao.mensagem) setErro(validacao.mensagem)
    if (validacao.validos.length) setArquivos((current) => [...current, ...validacao.validos])
  }

  async function enviar() {
    if (!servicoId || !arquivos.length) {
      setErro('Selecione o servi?o e pelo menos uma imagem ou v?deo MP4.')
      return
    }
    setErro('')
    setEnviando(true)
    setProgresso(0)
    const form = new FormData()
    arquivos.forEach((file) => form.append('arquivos[]', file))
    form.append('fotografo_key', fotografoKey)
    form.append('etapa', etapa)
    form.append('data_manual', dataManual)
    form.append('legenda', legenda)
    form.append('destaque_relatorio', String(destaque))
    try {
      const result = await fotosApi.upload('/fotos/api/servicos/' + servicoId + '/upload/', form, setProgresso)
      setResumo(result)
      onUploaded?.()
      if (!result.erros.length) onDone()
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'N?o foi poss?vel enviar os arquivos.')
    } finally {
      setEnviando(false)
    }
  }

  return <div className="fixed inset-0 z-40 grid place-items-center bg-slate-950/60 p-3" onMouseDown={(event) => { if (event.target === event.currentTarget && !enviando) onClose() }}>
    <section className="max-h-[95vh] w-full max-w-3xl space-y-4 overflow-auto rounded-2xl bg-white p-5 shadow-2xl md:p-6">
      <header className="flex items-start justify-between">
        <div>
          <h2 className="text-xl font-bold">Enviar fotos e v?deos</h2>
          <p className="text-sm text-slate-500">Adicione imagens ou v?deos MP4 de at? {formatarTamanho(limiteVideoBytes)}. Outros formatos de v?deo n?o s?o convertidos.</p>
        </div>
        <button aria-label="Fechar" onClick={onClose}><X /></button>
      </header>
      <label className="block text-sm font-medium">Servi?o
        <select className="mt-1 w-full rounded-lg border px-3 py-2" value={servicoId} onChange={(event) => setServicoId(Number(event.target.value))}>
          {servicos.map((servico) => <option key={servico.id} value={servico.id}>{servico.nome}</option>)}
        </select>
      </label>
      <label className="flex min-h-28 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-blue-300 bg-blue-50 p-4 text-center text-sm text-blue-800">
        <Upload className="mb-2" />
        <span>Escolher ou arrastar imagens e v?deos MP4</span>
        <input className="sr-only" type="file" accept={ACEITE_UPLOAD_MIDIA} multiple onChange={(event) => { if (event.target.files) adicionar(event.target.files); event.target.value = '' }} />
      </label>
      {previews.length > 0 && <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
        {previews.map(({ arquivo, url }, index) => <div className="relative min-w-0" key={index}>
          {ehVideoMp4(arquivo)
            ? <div className="flex aspect-square flex-col items-center justify-center rounded-lg bg-slate-900 p-2 text-center text-white"><FileVideo size={28} /><span className="mt-2 text-xs font-semibold">V?deo MP4</span><span className="text-[10px] text-slate-300">{formatarTamanho(arquivo.size)}</span></div>
            : <img className="aspect-square w-full rounded-lg object-cover" src={url} alt={arquivo.name} />}
          <button aria-label="Remover arquivo" className="absolute right-1 top-1 rounded-full bg-white p-1" onClick={() => setArquivos((items) => items.filter((_, itemIndex) => itemIndex !== index))}><X size={14} /></button>
          <p className="truncate text-xs">{arquivo.name}</p>
        </div>)}
      </div>}
      <div className="grid gap-3 md:grid-cols-2">
        <label className="text-sm font-medium">Quem registrou a m?dia
          <select className="mt-1 w-full rounded-lg border px-3 py-2" value={fotografoKey} onChange={(event) => setFotografoKey(event.target.value)}>
            <option value="">N?o informado</option>
            {fotografos.map((fotografo) => <option key={fotografo.key} value={fotografo.key}>{fotografo.label}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium">Etapa
          <select className="mt-1 w-full rounded-lg border px-3 py-2" value={etapa} onChange={(event) => setEtapa(event.target.value as EtapaFoto)}>
            {etapas.map((item) => <option key={item.value} value={item.value}>{item.label}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium">Data manual (opcional)
          <input type="date" max={hoje} className="mt-1 w-full rounded-lg border px-3 py-2" value={dataManual} onChange={(event) => setDataManual(event.target.value)} />
          <span className="text-xs font-normal text-slate-500">Vazio: imagens usam EXIF; v?deos e imagens sem EXIF usam a data de hoje.</span>
        </label>
        <label className="text-sm font-medium">Legenda comum (opcional)
          <input maxLength={300} className="mt-1 w-full rounded-lg border px-3 py-2" value={legenda} onChange={(event) => setLegenda(event.target.value)} />
        </label>
      </div>
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={destaque} onChange={(event) => setDestaque(event.target.checked)} /> Destacar para relat?rio</label>
      {enviando && <div><div className="h-2 overflow-hidden rounded bg-slate-200"><div className="h-full bg-blue-600 transition-all" style={{ width: progresso + '%' }} /></div><p className="text-xs text-slate-500">Enviando {progresso}%</p></div>}
      {erro && <p role="alert" className="text-sm text-red-700">{erro}</p>}
      {resumo && <div className="rounded-lg bg-slate-50 p-3 text-sm"><p>{resumo.adicionadas} adicionados ? {resumo.duplicadas} duplicados ignorados ? {resumo.erros.length} erros</p>{resumo.erros.map((item, index) => <p className="text-red-700" key={index}>{item.arquivo}: {item.mensagem}</p>)}</div>}
      <footer className="flex justify-end gap-2">
        <button className="rounded-lg border px-4 py-2" onClick={onClose}>Fechar</button>
        <button disabled={enviando || !arquivos.length} className="rounded-lg bg-blue-700 px-4 py-2 font-semibold text-white disabled:opacity-50" onClick={enviar}>{enviando ? 'Enviando?' : 'Enviar ' + arquivos.length + ' arquivos'}</button>
      </footer>
    </section>
  </div>
}
