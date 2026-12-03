import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowUp, FileText, Folder, Loader2, Search, X } from 'lucide-react'

interface ExplorerPasta {
  nome: string
  caminho: string
}

interface ExplorerArquivo {
  nome: string
  caminho: string
}

interface Props {
  aberto: boolean
  tipo: 'modelo_3d' | 'detalhamento_2d'
  pastaInicial: string
  urlExplorar: string
  onSelecionar: (caminho: string) => void
  onFechar: () => void
}

export function ExplorerCadModal({
  aberto,
  tipo,
  pastaInicial,
  urlExplorar,
  onSelecionar,
  onFechar,
}: Props) {
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [pastaAtual, setPastaAtual] = useState('')
  const [pastaPai, setPastaPai] = useState<string | null>(null)
  const [raizes, setRaizes] = useState<string[]>([])
  const [pastas, setPastas] = useState<ExplorerPasta[]>([])
  const [arquivos, setArquivos] = useState<ExplorerArquivo[]>([])
  const [busca, setBusca] = useState('')
  const buscaRef = useRef<HTMLInputElement>(null)

  async function carregarPasta(dirPath: string) {
    setCarregando(true)
    setErro(null)
    setBusca('')
    try {
      const qs = new URLSearchParams({ tipo, dir: dirPath || '' })
      const resp = await fetch(`${urlExplorar}?${qs.toString()}`, { credentials: 'same-origin' })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setErro(data.error || 'Erro ao listar pasta.')
        return
      }
      setPastaAtual(data.pasta_atual || '')
      setPastaPai(data.pasta_pai || null)
      setRaizes(data.raizes || [])
      setPastas(data.pastas || [])
      setArquivos(data.arquivos || [])
    } catch {
      setErro('Erro de comunicação ao listar pasta.')
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    if (!aberto) return
    carregarPasta(pastaInicial)
    const t = window.setTimeout(() => buscaRef.current?.focus(), 150)
    return () => window.clearTimeout(t)
  }, [aberto, tipo, pastaInicial])

  const pastasFiltradas = useMemo(() => {
    const t = busca.trim().toLowerCase()
    return pastas.filter((p) => !t || p.nome.toLowerCase().includes(t))
  }, [pastas, busca])

  const arquivosFiltrados = useMemo(() => {
    const t = busca.trim().toLowerCase()
    return arquivos.filter((a) => !t || a.nome.toLowerCase().includes(t))
  }, [arquivos, busca])

  if (!aberto) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
      onClick={onFechar}
    >
      <div
        className="flex max-h-[85vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 bg-blue-600 px-5 py-3.5 text-white">
          <div className="min-w-0">
            <h3 className="text-sm font-bold">
              {tipo === 'modelo_3d'
                ? 'Selecionar Modelo 3D (.SLDPRT / .SLDASM)'
                : 'Selecionar Detalhamento 2D (.SLDDRW)'}
            </h3>
            <p className="mt-0.5 truncate font-mono text-xs text-blue-100">{pastaAtual || '...'}</p>
          </div>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex flex-1 flex-col gap-3 overflow-hidden p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1.5">
              {raizes.map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => carregarPasta(r)}
                  className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                >
                  {r}
                </button>
              ))}
            </div>
            {pastaPai && (
              <button
                type="button"
                onClick={() => carregarPasta(pastaPai)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                <ArrowUp className="h-3.5 w-3.5" />
                Pasta anterior
              </button>
            )}
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              ref={buscaRef}
              type="text"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Filtrar arquivos ou subpastas nesta pasta (ex.: 2788.006.021)..."
              className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div className="flex-1 divide-y divide-slate-100 overflow-y-auto rounded-xl border border-slate-200">
            {carregando ? (
              <div className="flex items-center justify-center gap-2 p-8 text-sm text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
                Carregando pasta...
              </div>
            ) : erro ? (
              <div className="p-4 text-sm font-medium text-rose-600">{erro}</div>
            ) : pastasFiltradas.length === 0 && arquivosFiltrados.length === 0 ? (
              <div className="p-6 text-center text-xs italic text-slate-400">
                Nenhuma subpasta ou arquivo compatível encontrado.
              </div>
            ) : (
              <>
                {pastasFiltradas.map((p) => (
                  <button
                    key={p.caminho}
                    type="button"
                    onClick={() => carregarPasta(p.caminho)}
                    className="flex w-full items-center gap-2.5 px-3.5 py-2.5 text-left text-xs font-semibold text-slate-800 transition hover:bg-slate-50"
                  >
                    <Folder className="h-4 w-4 shrink-0 text-amber-500" />
                    <span className="truncate">{p.nome}</span>
                  </button>
                ))}
                {arquivosFiltrados.map((a) => (
                  <button
                    key={a.caminho}
                    type="button"
                    onClick={() => onSelecionar(a.caminho)}
                    className="flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left transition hover:bg-blue-50/70"
                  >
                    <span className="flex min-w-0 items-center gap-2 font-mono text-xs font-semibold text-blue-700">
                      <FileText className="h-4 w-4 shrink-0 text-blue-500" />
                      <span className="truncate">{a.nome}</span>
                    </span>
                    <span className="shrink-0 rounded-lg bg-blue-600 px-2.5 py-1 text-[11px] font-semibold text-white">
                      Selecionar caminho
                    </span>
                  </button>
                ))}
              </>
            )}
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-slate-100 bg-slate-50 px-5 py-2.5">
          <span className="text-xs text-slate-500">
            {pastasFiltradas.length} pasta(s) • {arquivosFiltrados.length} arquivo(s) compatível(is)
          </span>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-xl border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            Cancelar
          </button>
        </div>
      </div>
    </div>
  )
}
