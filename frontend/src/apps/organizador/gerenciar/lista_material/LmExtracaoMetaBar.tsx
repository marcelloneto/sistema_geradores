import React from 'react'
import { Eye, EyeOff, RefreshCw } from 'lucide-react'
import type { ExecucaoIaInfo } from './lmUtils'

interface Props {
  formato: string
  setFormato: (v: string) => void
  tipoDesenho: string
  setTipoDesenho: (v: string) => void
  modeloIa: string
  setModeloIa: (v: string) => void
  pagina: number
  setPagina: (v: number) => void
  totalPaginas: number
  metaStats: string[]
  execucaoIa: ExecucaoIaInfo | null
  mostrarDetalhesFallback: boolean
  setMostrarDetalhesFallback: React.Dispatch<React.SetStateAction<boolean>>
  previewUrl: string
  mostrarPreview: boolean
  setMostrarPreview: React.Dispatch<React.SetStateAction<boolean>>
  observacao: string
  onReanalisar: () => void
}

export const LmExtracaoMetaBar: React.FC<Props> = ({
  formato,
  setFormato,
  tipoDesenho,
  setTipoDesenho,
  modeloIa,
  setModeloIa,
  pagina,
  setPagina,
  totalPaginas,
  metaStats,
  execucaoIa,
  mostrarDetalhesFallback,
  setMostrarDetalhesFallback,
  previewUrl,
  mostrarPreview,
  setMostrarPreview,
  observacao,
  onReanalisar,
}) => {
  return (
    <>
      <div className="mb-4 grid grid-cols-2 items-end gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 md:grid-cols-12">
        <div className="md:col-span-2">
          <label className="mb-1 block text-xs font-semibold text-slate-600">Formato</label>
          <select
            value={formato}
            onChange={(e) => setFormato(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="A3">A3 (Paisagem)</option>
            <option value="A4">A4 (Retrato)</option>
          </select>
        </div>
        <div className="md:col-span-2">
          <label className="mb-1 block text-xs font-semibold text-slate-600">Tipo</label>
          <select
            value={tipoDesenho}
            onChange={(e) => setTipoDesenho(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="peca">Peça (5 col.)</option>
            <option value="montagem">Montagem (6 col.)</option>
          </select>
        </div>
        <div className="col-span-2 md:col-span-3">
          <label className="mb-1 block text-xs font-semibold text-slate-600">Modelo IA</label>
          <select
            value={modeloIa}
            onChange={(e) => setModeloIa(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="">Auto (Gemma 26B → 31B → Hydrogen low)</option>
            <option value="gemma-4-26b-a4b-it">Gemma 4 26B (mais leve)</option>
            <option value="gemma-4-31b-it">Gemma 4 31B</option>
            <option value="gemini-4-hydrogen">Gemini 4 Hydrogen (low)</option>
          </select>
        </div>
        <div className="md:col-span-1">
          <label className="mb-1 block text-xs font-semibold text-slate-600">Pág.</label>
          <select
            value={pagina}
            onChange={(e) => setPagina(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
          >
            {Array.from({ length: totalPaginas }, (_, i) => i + 1).map((p) => (
              <option key={p} value={p}>
                {p}/{totalPaginas}
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2">
          <button
            type="button"
            onClick={onReanalisar}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Reanalisar
          </button>
        </div>
        <div className="col-span-2 flex flex-wrap justify-end gap-1 md:col-span-2">
          {execucaoIa && (
            <span
              className={`rounded-md px-2 py-0.5 text-[10px] font-bold ${
                execucaoIa.executouFallback
                  ? 'bg-amber-500 text-slate-950'
                  : execucaoIa.modoCascata
                    ? 'bg-emerald-600 text-white'
                    : 'bg-indigo-600 text-white'
              }`}
              title={
                execucaoIa.executouFallback
                  ? `Fallback acionado — concluído em ${execucaoIa.modeloLabel}`
                  : execucaoIa.modoCascata
                    ? `Executado direto no modelo primário (${execucaoIa.modeloLabel}), sem fallback`
                    : `Modelo selecionado manualmente (${execucaoIa.modeloLabel})`
              }
            >
              {execucaoIa.executouFallback
                ? `Fallback → ${execucaoIa.modelo}`
                : execucaoIa.modoCascata
                  ? `Primário: ${execucaoIa.modelo}`
                  : `Manual: ${execucaoIa.modelo}`}
            </span>
          )}
          {metaStats.map((st, i) => (
            <span
              key={i}
              className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-white"
            >
              {st}
            </span>
          ))}
        </div>
      </div>

      {execucaoIa && execucaoIa.tentativas.length > 0 && (
        <div
          className={`mb-4 rounded-xl border px-3.5 py-2.5 text-xs ${
            execucaoIa.executouFallback
              ? 'border-amber-200 bg-amber-50/80 text-amber-950'
              : 'border-emerald-200 bg-emerald-50/70 text-emerald-950'
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="font-bold">
                {execucaoIa.executouFallback
                  ? `Fallback acionado (${execucaoIa.tentativas.length} tentativa(s)):`
                  : execucaoIa.modoCascata
                    ? 'Cascata sem fallback (1ª tentativa):'
                    : 'Execução em modelo manual:'}
              </span>
              {execucaoIa.tentativas.map((t, idx) => (
                <span key={`${t.model}-${t.ordem}`} className="inline-flex items-center gap-1">
                  {idx > 0 && <span className="text-slate-400">→</span>}
                  <span
                    className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 font-mono text-[10.5px] font-semibold ${
                      t.status === 'sucesso'
                        ? 'bg-emerald-600 text-white'
                        : 'border border-rose-200 bg-rose-100 text-rose-800'
                    }`}
                    title={t.motivo ? `Motivo da falha: ${t.motivo}` : 'Concluído com sucesso'}
                  >
                    {t.status === 'sucesso' ? '✓' : '✗'} {t.model}
                    {t.duracao_ms > 0 && (
                      <span className="opacity-80">({(t.duracao_ms / 1000).toFixed(1)}s)</span>
                    )}
                  </span>
                </span>
              ))}
            </div>
            {execucaoIa.executouFallback && (
              <button
                type="button"
                onClick={() => setMostrarDetalhesFallback((v) => !v)}
                className="text-[11px] font-semibold text-amber-800 underline hover:text-amber-950"
              >
                {mostrarDetalhesFallback ? 'Ocultar motivos' : 'Ver motivos do fallback'}
              </button>
            )}
          </div>
          {execucaoIa.executouFallback && mostrarDetalhesFallback && (
            <ul className="mt-2 space-y-1 border-t border-amber-200/80 pt-2 text-[11px] text-amber-900">
              {execucaoIa.tentativas
                .filter((t) => t.status === 'falha')
                .map((t) => (
                  <li key={`err-${t.model}-${t.ordem}`} className="font-mono">
                    <strong className="text-rose-800">
                      {t.ordem}º {t.label}:
                    </strong>{' '}
                    {t.motivo || 'falha sem detalhe'}
                  </li>
                ))}
            </ul>
          )}
        </div>
      )}

      {previewUrl && (
        <div className="mb-4">
          <div className="mb-1 flex items-center justify-between">
            <span className="text-xs font-bold text-slate-600">
              Recorte enviado ao modelo (para conferência):
            </span>
            <button
              type="button"
              onClick={() => setMostrarPreview((v) => !v)}
              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
            >
              {mostrarPreview ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
              {mostrarPreview ? 'Ocultar recorte' : 'Mostrar recorte'}
            </button>
          </div>
          {mostrarPreview && (
            <div className="max-h-64 overflow-auto rounded-xl border border-slate-200 bg-white p-2 text-center">
              <img src={previewUrl} alt="Recorte da tabela" className="mx-auto max-w-full" />
            </div>
          )}
        </div>
      )}

      {observacao && (
        <div className="mb-4 rounded-xl border border-sky-200 bg-sky-50 px-3.5 py-2 text-xs text-sky-800">
          {observacao}
        </div>
      )}
    </>
  )
}
