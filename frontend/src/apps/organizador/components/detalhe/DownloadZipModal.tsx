import { useState } from 'react'
import { Archive, Download, X } from 'lucide-react'
import type { ConjuntoNode, OrganizadorDetalheInitialData } from '../../types'
import { toggleSetValue } from '../../utils/documentos'

interface Props {
  aberto: boolean
  numeroOs: string
  actionUrl: string
  csrfToken: string
  conjuntos: ConjuntoNode[]
  tiposDocumento: OrganizadorDetalheInitialData['opcoes']['tipos_documento']
  responsaveis: string[]
  onFechar: () => void
}

export function DownloadZipModal({
  aberto,
  numeroOs,
  actionUrl,
  csrfToken,
  conjuntos,
  tiposDocumento,
  responsaveis,
  onFechar,
}: Props) {
  const [zipConjuntos, setZipConjuntos] = useState<Set<number>>(() => new Set())
  const [zipSubconjuntos, setZipSubconjuntos] = useState<Set<number>>(() => new Set())
  const [zipExtensoes, setZipExtensoes] = useState<Set<string>>(
    () => new Set(['pdf', 'editavel', 'adicional']),
  )
  const [zipTipos, setZipTipos] = useState<Set<string>>(
    () => new Set(tiposDocumento.map((t) => t.codigo)),
  )
  const [zipResponsaveis, setZipResponsaveis] = useState<Set<string>>(() => new Set(responsaveis))

  if (!aberto) return null

  function toggleZipConjunto(conj: ConjuntoNode) {
    const marcando = !zipConjuntos.has(conj.id)
    setZipConjuntos((prev) => toggleSetValue(prev, conj.id))
    setZipSubconjuntos((prev) => {
      const next = new Set(prev)
      conj.subconjuntos.forEach((s) => {
        if (marcando) next.add(s.id)
        else next.delete(s.id)
      })
      return next
    })
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-[1px]"
      onClick={onFechar}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between bg-slate-900 px-5 py-3.5 text-white">
          <h3 className="flex items-center gap-2 text-sm font-bold">
            <Archive className="h-4 w-4 text-sky-400" />
            Download Avançado de Documentos (.ZIP) — OS {numeroOs}
          </h3>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-lg p-1 text-slate-400 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form method="POST" action={actionUrl} className="flex min-h-0 flex-1 flex-col">
          <input type="hidden" name="csrfmiddlewaretoken" value={csrfToken} />

          <div className="grid min-h-0 flex-1 grid-cols-1 divide-y divide-slate-200 overflow-y-auto md:grid-cols-12 md:divide-x md:divide-y-0">
            {/* Coluna Esquerda: Conjuntos e Subconjuntos */}
            <div className="space-y-3 p-5 md:col-span-7">
              <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                <h4 className="text-xs font-bold uppercase tracking-wider text-blue-700">
                  1. Estrutura (Conjuntos / Subconjuntos)
                </h4>
                <button
                  type="button"
                  onClick={() => {
                    if (zipConjuntos.size === conjuntos.length) {
                      setZipConjuntos(new Set())
                      setZipSubconjuntos(new Set())
                    } else {
                      setZipConjuntos(new Set(conjuntos.map((c) => c.id)))
                      const todosSubs = new Set<number>()
                      conjuntos.forEach((c) => c.subconjuntos.forEach((s) => todosSubs.add(s.id)))
                      setZipSubconjuntos(todosSubs)
                    }
                  }}
                  className="text-[11px] font-semibold text-blue-600 hover:underline"
                >
                  Alternar Todos
                </button>
              </div>

              {conjuntos.length === 0 ? (
                <p className="text-xs text-slate-400">Nenhum conjunto na OS.</p>
              ) : (
                <div className="space-y-2.5">
                  {conjuntos.map((conj) => (
                    <div
                      key={conj.id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3"
                    >
                      <label className="flex cursor-pointer items-center gap-2 text-xs font-bold text-slate-900">
                        <input
                          type="checkbox"
                          name="conjuntos"
                          value={conj.id}
                          checked={zipConjuntos.has(conj.id)}
                          onChange={() => toggleZipConjunto(conj)}
                          className="h-4 w-4 rounded border-slate-300 text-blue-600"
                        />
                        <span>
                          {conj.acronimo_vv} — {conj.titulo_1 || 'Sem título'}
                        </span>
                      </label>
                      {conj.modelo_codigo !== 'modelo_2' && conj.subconjuntos.length > 0 && (
                        <div className="mt-2 space-y-1 border-t border-slate-200/70 pl-6 pt-2">
                          {conj.subconjuntos.map((sub) => (
                            <label
                              key={sub.id}
                              className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                            >
                              <input
                                type="checkbox"
                                name="subconjuntos"
                                value={sub.id}
                                checked={zipSubconjuntos.has(sub.id)}
                                onChange={() =>
                                  setZipSubconjuntos((prev) => toggleSetValue(prev, sub.id))
                                }
                                className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600"
                              />
                              <span>
                                {sub.acronimo_uu} — {sub.titulo_2 || 'Sem título'}
                              </span>
                            </label>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Coluna Direita: Extensões, Tipos e Responsáveis */}
            <div className="space-y-4 bg-slate-50/50 p-5 md:col-span-5">
              <div>
                <h4 className="mb-2 border-b border-slate-200 pb-1 text-xs font-bold uppercase tracking-wider text-emerald-700">
                  2. Arquivos para Baixar
                </h4>
                <div className="flex flex-wrap gap-3 rounded-xl border border-slate-200 bg-white p-3">
                  {[
                    { id: 'pdf', label: 'PDF' },
                    { id: 'editavel', label: 'Editáveis' },
                    { id: 'adicional', label: 'Adicionais' },
                  ].map((ext) => (
                    <label
                      key={ext.id}
                      className="flex cursor-pointer items-center gap-1.5 text-xs font-semibold text-slate-800"
                    >
                      <input
                        type="checkbox"
                        name="extensoes"
                        value={ext.id}
                        checked={zipExtensoes.has(ext.id)}
                        onChange={() => setZipExtensoes((prev) => toggleSetValue(prev, ext.id))}
                        className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                      />
                      {ext.label}
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <div className="mb-2 flex items-center justify-between border-b border-slate-200 pb-1">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-sky-700">
                    3. Tipo de Documento
                  </h4>
                  <button
                    type="button"
                    onClick={() =>
                      setZipTipos((prev) =>
                        prev.size === tiposDocumento.length
                          ? new Set()
                          : new Set(tiposDocumento.map((t) => t.codigo)),
                      )
                    }
                    className="text-[11px] font-semibold text-sky-600 hover:underline"
                  >
                    Alternar Todos
                  </button>
                </div>
                <div className="max-h-40 space-y-1 overflow-y-auto rounded-xl border border-slate-200 bg-white p-3">
                  {tiposDocumento.map((t) => (
                    <label
                      key={t.codigo}
                      className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                    >
                      <input
                        type="checkbox"
                        name="tipos_docs"
                        value={t.codigo}
                        checked={zipTipos.has(t.codigo)}
                        onChange={() => setZipTipos((prev) => toggleSetValue(prev, t.codigo))}
                        className="h-3.5 w-3.5 rounded border-slate-300 text-sky-600"
                      />
                      <span>
                        <strong>{t.codigo}</strong> — {t.nome}
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              <div>
                <div className="mb-2 flex items-center justify-between border-b border-slate-200 pb-1">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-amber-700">
                    4. Responsável
                  </h4>
                  <button
                    type="button"
                    onClick={() =>
                      setZipResponsaveis((prev) =>
                        prev.size === responsaveis.length ? new Set() : new Set(responsaveis),
                      )
                    }
                    className="text-[11px] font-semibold text-amber-700 hover:underline"
                  >
                    Alternar Todos
                  </button>
                </div>
                <div className="max-h-36 space-y-1 overflow-y-auto rounded-xl border border-slate-200 bg-white p-3">
                  {responsaveis.map((r) => (
                    <label
                      key={r}
                      className="flex cursor-pointer items-center gap-2 text-xs text-slate-700"
                    >
                      <input
                        type="checkbox"
                        name="responsaveis"
                        value={r}
                        checked={zipResponsaveis.has(r)}
                        onChange={() => setZipResponsaveis((prev) => toggleSetValue(prev, r))}
                        className="h-3.5 w-3.5 rounded border-slate-300 text-amber-600"
                      />
                      <span>{r}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-5 py-3">
            <span className="text-xs text-slate-500">
              {zipConjuntos.size} conjunto(s) • {zipSubconjuntos.size} subconjunto(s)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={onFechar}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={zipConjuntos.size === 0 && zipSubconjuntos.size === 0}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Download className="h-3.5 w-3.5" />
                Gerar Arquivo .ZIP
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  )
}
