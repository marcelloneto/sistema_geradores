import { useState } from 'react'
import { Plus, X } from 'lucide-react'
import type { PcpInitialData } from '../types'

interface Props {
  aberto: boolean
  dados: PcpInitialData
  salvando: boolean
  onClose: () => void
  onCriar: (payload: Record<string, unknown>) => Promise<void>
}

export function NovoRecursoModal({ aberto, dados, salvando, onClose, onCriar }: Props) {
  const [setorId, setSetorId] = useState<string>(dados.setores[0] ? String(dados.setores[0].id) : '')
  const [nome, setNome] = useState('')
  const [tipoRecurso, setTipoRecurso] = useState('maquina')
  const [capacidadeMin, setCapacidadeMin] = useState('480')
  const [simultanea, setSimultanea] = useState(false)
  const [observacoes, setObservacoes] = useState('')
  const [erro, setErro] = useState<string | null>(null)

  if (!aberto) return null

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setErro(null)
    try {
      await onCriar({
        setor_id: Number(setorId),
        nome,
        tipo_recurso: tipoRecurso,
        capacidade_diaria_min: Number(capacidadeMin) || 480,
        permite_execucao_simultanea: simultanea,
        observacoes,
      })
      setNome('')
      setObservacoes('')
      onClose()
    } catch (err) {
      setErro(err instanceof Error ? err.message : 'Erro ao cadastrar máquina/recurso.')
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <h3 className="text-base font-bold text-slate-900">Nova Máquina / Posto Produtivo</h3>
            <p className="mt-0.5 text-xs text-slate-500">
              O recurso herda os processos padrão do setor e pode ser ajustado no Admin.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 p-5 text-xs">
          {erro && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 font-semibold text-rose-700">
              {erro}
            </div>
          )}

          <div>
            <label className="mb-1 block font-bold text-slate-700">Setor Produtivo *</label>
            <select
              required
              value={setorId}
              onChange={(e) => setSetorId(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
            >
              {dados.setores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.nome}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block font-bold text-slate-700">Nome da Máquina / Posto *</label>
            <input
              type="text"
              required
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Ex.: Torno CNC 02, Mandrilhadora, Bancada Bobinagem 02..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block font-bold text-slate-700">Tipo de Recurso</label>
              <select
                value={tipoRecurso}
                onChange={(e) => setTipoRecurso(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              >
                {dados.opcoes.tipos_recurso.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block font-bold text-slate-700">Capacidade/dia (min)</label>
              <input
                type="number"
                min={30}
                value={capacidadeMin}
                onChange={(e) => setCapacidadeMin(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          <label className="flex cursor-pointer items-center gap-2 font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={simultanea}
              onChange={(e) => setSimultanea(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-blue-600"
            />
            Permite execução simultânea (equipamento em lote / estufa)
          </label>

          <div>
            <label className="mb-1 block font-bold text-slate-700">Observações</label>
            <input
              type="text"
              value={observacoes}
              onChange={(e) => setObservacoes(e.target.value)}
              placeholder="Capacidade dimensional, turno, limitações..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-blue-500 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              {salvando ? 'Cadastrando...' : 'Cadastrar Recurso'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
