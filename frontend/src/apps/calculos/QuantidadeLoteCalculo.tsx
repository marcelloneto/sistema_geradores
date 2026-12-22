import { useEffect, useMemo, useState } from 'react'
import { AlertTriangle, Check, Hash, RotateCcw } from 'lucide-react'
import type { LoteCalculoState, LotePayloadRequest } from './types'

interface Props {
  lote: LoteCalculoState
  osNumero: string
  carregando: boolean
  errosServidor: Record<string, string>
  onAplicar: (lote: LotePayloadRequest) => Promise<void>
  onUsarPadraoMaquina: () => Promise<void>
  onEdicaoPendenteChange?: (pendente: boolean) => void
}

function parseInteiroPositivoOuZero(raw: string): number | null {
  const limpo = raw.trim()
  if (!/^\d+$/.test(limpo)) return null
  const num = Number(limpo)
  if (!Number.isSafeInteger(num) || num < 0 || num > 1_000_000) return null
  return num
}

export function QuantidadeLoteCalculo({
  lote,
  osNumero,
  carregando,
  errosServidor,
  onAplicar,
  onUsarPadraoMaquina,
  onEdicaoPendenteChange,
}: Props) {
  const [qtdUnica, setQtdUnica] = useState<string>(() => String(lote.quantidade_aplicada))
  const [roebelFundo, setRoebelFundo] = useState<string>(() =>
    String(lote.lados?.fundo.aplicada ?? 0),
  )
  const [roebelTopo, setRoebelTopo] = useState<string>(() =>
    String(lote.lados?.topo.aplicada ?? 0),
  )
  const [gruposEdit, setGruposEdit] = useState<Record<number, string>>(() => {
    const mapa: Record<number, string> = {}
    ;(lote.grupos || []).forEach((g) => {
      mapa[g.id] = String(g.aplicada)
    })
    return mapa
  })
  const [erroLocal, setErroLocal] = useState<string | null>(null)

  useEffect(() => {
    setQtdUnica(String(lote.quantidade_aplicada))
    setRoebelFundo(String(lote.lados?.fundo.aplicada ?? 0))
    setRoebelTopo(String(lote.lados?.topo.aplicada ?? 0))
    const mapa: Record<number, string> = {}
    ;(lote.grupos || []).forEach((g) => {
      mapa[g.id] = String(g.aplicada)
    })
    setGruposEdit(mapa)
    setErroLocal(null)
  }, [lote, osNumero])

  const temEdicaoPendente = useMemo(() => {
    if (lote.tipo === 'bobinas') {
      return qtdUnica.trim() !== String(lote.quantidade_aplicada)
    }
    if (lote.tipo === 'roebel') {
      return (
        roebelFundo.trim() !== String(lote.lados?.fundo.aplicada ?? 0) ||
        roebelTopo.trim() !== String(lote.lados?.topo.aplicada ?? 0)
      )
    }
    return (lote.grupos || []).some((g) => (gruposEdit[g.id] ?? '').trim() !== String(g.aplicada))
  }, [lote, qtdUnica, roebelFundo, roebelTopo, gruposEdit])

  useEffect(() => {
    onEdicaoPendenteChange?.(temEdicaoPendente)
  }, [temEdicaoPendente, onEdicaoPendenteChange])

  const somaEmEdicao = useMemo(() => {
    if (lote.tipo === 'bobinas') {
      return parseInteiroPositivoOuZero(qtdUnica) ?? 0
    }
    if (lote.tipo === 'roebel') {
      const f = parseInteiroPositivoOuZero(roebelFundo) ?? 0
      const t = parseInteiroPositivoOuZero(roebelTopo) ?? 0
      return f + t
    }
    return (lote.grupos || []).reduce(
      (acc, g) => acc + (parseInteiroPositivoOuZero(gruposEdit[g.id] ?? '') ?? 0),
      0,
    )
  }, [lote, qtdUnica, roebelFundo, roebelTopo, gruposEdit])

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setErroLocal(null)

    if (lote.tipo === 'bobinas') {
      const qtd = parseInteiroPositivoOuZero(qtdUnica)
      if (qtd === null || qtd < 1) {
        setErroLocal('Informe um número inteiro maior ou igual a 1 para bobinas.')
        return
      }
      await onAplicar({ tipo: 'bobinas', quantidade: qtd })
      return
    }

    if (lote.tipo === 'roebel') {
      const fundo = parseInteiroPositivoOuZero(roebelFundo)
      const topo = parseInteiroPositivoOuZero(roebelTopo)
      if (fundo === null || topo === null) {
        setErroLocal('Informe apenas quantidades inteiras maiores ou iguais a zero para fundo e topo.')
        return
      }
      if (fundo + topo <= 0) {
        setErroLocal('Informe pelo menos 1 barra entre fundo e topo.')
        return
      }
      await onAplicar({ tipo: 'roebel', fundo, topo })
      return
    }

    const grupos = lote.grupos || []
    const payloadGrupos: { id: number; quantidade: number }[] = []
    let soma = 0
    for (const g of grupos) {
      const qtd = parseInteiroPositivoOuZero(gruposEdit[g.id] ?? '')
      if (qtd === null) {
        setErroLocal(`Informe um número inteiro maior ou igual a zero para ${g.nome} (Passo ${g.passo}).`)
        return
      }
      payloadGrupos.push({ id: g.id, quantidade: qtd })
      soma += qtd
    }
    if (soma <= 0) {
      setErroLocal('Informe quantidade maior que zero em pelo menos um tamanho de bobina.')
      return
    }
    await onAplicar({ tipo: 'variacoes', grupos: payloadGrupos })
  }

  const unidadeAplicada =
    lote.quantidade_aplicada === 1 ? lote.unidade_singular : lote.unidade_plural
  const mensagensErroServidor = Object.entries(errosServidor)
    .filter(([k]) => k === 'lote' || k.startsWith('lote.'))
    .map(([, msg]) => msg)

  const inputClass =
    'w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-mono text-xs font-semibold text-slate-900 transition focus:border-amber-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20'

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-4 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-700">
              <Hash className="h-3.5 w-3.5 text-amber-600" />
              Quantidade para calcular
            </span>
            <span className="rounded-full bg-blue-100 px-2.5 py-0.5 font-mono text-xs font-bold text-blue-900">
              Aplicado: {lote.quantidade_aplicada} {unidadeAplicada}
            </span>
            {lote.modo === 'simulado' ? (
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-900">
                Lote simulado (sem sobressalentes automáticos)
              </span>
            ) : (
              <span className="rounded-full bg-slate-200/80 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                Padrão da máquina
              </span>
            )}
            {temEdicaoPendente && (
              <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-800">
                Em edição ({somaEmEdicao} {somaEmEdicao === 1 ? lote.unidade_singular : lote.unidade_plural})
              </span>
            )}
          </div>
          <p className="mt-1 text-[11px] text-slate-600">
            Padrão cadastrado: <strong className="font-semibold text-slate-800">{lote.descricao_padrao}</strong>
            {lote.tipo === 'roebel' && lote.lados && (
              <>
                {' '}
                (Fundo: {lote.lados.fundo.padrao_base}
                {lote.lados.fundo.sobressalentes_padrao > 0 && ` + ${lote.lados.fundo.sobressalentes_padrao} sobress.`}
                {' = '}
                {lote.lados.fundo.padrao_total}; Topo: {lote.lados.topo.padrao_base}
                {lote.lados.topo.sobressalentes_padrao > 0 && ` + ${lote.lados.topo.sobressalentes_padrao} sobress.`}
                {' = '}
                {lote.lados.topo.padrao_total})
              </>
            )}
            . Na simulação, digite exatamente o total de produção desejado.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(lote.modo === 'simulado' || lote.invalido) && (
            <button
              type="button"
              disabled={carregando}
              onClick={onUsarPadraoMaquina}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Usar quantidade da máquina
            </button>
          )}
          <button
            type="submit"
            disabled={carregando}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-slate-800 disabled:opacity-50"
          >
            <Check className="h-3.5 w-3.5 text-amber-400" />
            Aplicar quantidade
          </button>
        </div>
      </div>

      {lote.invalido && (
        <div className="mt-3 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>
            {lote.mensagem_invalido ||
              'O lote salvo na sessão está desatualizado. Aplique uma nova quantidade ou volte ao padrão da máquina antes de exportar.'}
          </span>
        </div>
      )}

      {(erroLocal || mensagensErroServidor.length > 0) && (
        <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800">
          {erroLocal || mensagensErroServidor.join(' ')}
        </div>
      )}

      {/* Campos conforme tipo da máquina */}
      <div className="mt-3">
        {lote.tipo === 'bobinas' && (
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-48">
              <label
                htmlFor="lote-bobinas-qtd"
                className="mb-1 block text-[11px] font-semibold text-slate-600"
              >
                Quantidade de bobinas
              </label>
              <input
                id="lote-bobinas-qtd"
                type="number"
                min={1}
                step={1}
                inputMode="numeric"
                disabled={carregando}
                value={qtdUnica}
                onChange={(e) => {
                  setQtdUnica(e.target.value)
                  setErroLocal(null)
                }}
                className={inputClass}
              />
            </div>
          </div>
        )}

        {lote.tipo === 'roebel' && (
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-44">
              <label
                htmlFor="lote-roebel-fundo"
                className="mb-1 block text-[11px] font-semibold text-slate-600"
              >
                Barras de fundo
              </label>
              <input
                id="lote-roebel-fundo"
                type="number"
                min={0}
                step={1}
                inputMode="numeric"
                disabled={carregando}
                value={roebelFundo}
                onChange={(e) => {
                  setRoebelFundo(e.target.value)
                  setErroLocal(null)
                }}
                className={inputClass}
              />
            </div>
            <div className="w-44">
              <label
                htmlFor="lote-roebel-topo"
                className="mb-1 block text-[11px] font-semibold text-slate-600"
              >
                Barras de topo
              </label>
              <input
                id="lote-roebel-topo"
                type="number"
                min={0}
                step={1}
                inputMode="numeric"
                disabled={carregando}
                value={roebelTopo}
                onChange={(e) => {
                  setRoebelTopo(e.target.value)
                  setErroLocal(null)
                }}
                className={inputClass}
              />
            </div>
            <div className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600">
              Total informado:{' '}
              <strong className="font-mono font-bold text-slate-900">
                {somaEmEdicao} {somaEmEdicao === 1 ? 'barra' : 'barras'}
              </strong>
            </div>
          </div>
        )}

        {lote.tipo === 'variacoes' && (lote.grupos || []).length > 0 && (
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600">
                <tr>
                  <th className="px-3 py-2">Variação</th>
                  <th className="px-3 py-2">Passo</th>
                  <th className="px-3 py-2">Padrão da máquina</th>
                  <th className="w-36 px-3 py-2">Quantidade do lote</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(lote.grupos || []).map((grupo) => (
                  <tr key={grupo.id}>
                    <td className="px-3 py-1.5 font-semibold text-slate-900">{grupo.nome}</td>
                    <td className="px-3 py-1.5 font-mono text-slate-700">{grupo.passo}</td>
                    <td className="px-3 py-1.5 text-slate-600">
                      {grupo.padrao_base}
                      {grupo.sobressalentes_padrao > 0
                        ? ` + ${grupo.sobressalentes_padrao} sobress. = ${grupo.padrao_total}`
                        : ''}
                    </td>
                    <td className="px-3 py-1.5">
                      <input
                        aria-label={`Quantidade para ${grupo.nome} passo ${grupo.passo}`}
                        type="number"
                        min={0}
                        step={1}
                        inputMode="numeric"
                        disabled={carregando}
                        value={gruposEdit[grupo.id] ?? '0'}
                        onChange={(e) => {
                          const val = e.target.value
                          setGruposEdit((prev) => ({ ...prev, [grupo.id]: val }))
                          setErroLocal(null)
                        }}
                        className={inputClass}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="border-t border-slate-200 bg-slate-50 font-semibold text-slate-800">
                <tr>
                  <td colSpan={2} className="px-3 py-1.5">
                    Total
                  </td>
                  <td className="px-3 py-1.5 font-mono">{lote.quantidade_padrao_total} bobinas</td>
                  <td className="px-3 py-1.5 font-mono font-bold text-slate-900">
                    {somaEmEdicao} {somaEmEdicao === 1 ? 'bobina' : 'bobinas'}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </div>
    </form>
  )
}
