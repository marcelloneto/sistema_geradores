import React from 'react'
import { Factory, Loader2, PackageCheck, Save } from 'lucide-react'
import type { ContextoProcessosItem, ModoFornecimento, TipoItemProjeto } from './types'

interface Props {
  modoFornecimento: ModoFornecimento
  setModoFornecimento: (v: ModoFornecimento) => void
  tipoItemProjeto: TipoItemProjeto
  setTipoItemProjeto: (v: TipoItemProjeto) => void
  quantidadeRef: string
  setQuantidadeRef: (v: string) => void
  observacoes: string
  setObservacoes: (v: string) => void
  tiposItemOpcoes: ContextoProcessosItem['opcoes']['tipos_item_projeto']
  configAlterada: boolean
  salvando: boolean
  onSalvarConfig: (
    overrides?: Partial<{
      modo_fornecimento: ModoFornecimento
      tipo_item_projeto: TipoItemProjeto
      quantidade_referencia: number
      observacoes: string
    }>,
  ) => void
}

export const ConfiguracaoRotaCard: React.FC<Props> = ({
  modoFornecimento,
  setModoFornecimento,
  tipoItemProjeto,
  setTipoItemProjeto,
  quantidadeRef,
  setQuantidadeRef,
  observacoes,
  setObservacoes,
  tiposItemOpcoes,
  configAlterada,
  salvando,
  onSalvarConfig,
}) => {
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
        <div className="md:col-span-5">
          <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600">
            Modo de Fornecimento
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              disabled={salvando}
              onClick={() => {
                setModoFornecimento('com_processos')
                onSalvarConfig({ modo_fornecimento: 'com_processos' })
              }}
              className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
                modoFornecimento === 'com_processos'
                  ? 'border-indigo-600 bg-indigo-600 text-white shadow-xs'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <Factory className="h-3.5 w-3.5" />
              Com processos
            </button>
            <button
              type="button"
              disabled={salvando}
              onClick={() => {
                setModoFornecimento('comprado_pronto')
                onSalvarConfig({ modo_fornecimento: 'comprado_pronto' })
              }}
              className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
                modoFornecimento === 'comprado_pronto'
                  ? 'border-emerald-600 bg-emerald-600 text-white shadow-xs'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
              }`}
            >
              <PackageCheck className="h-3.5 w-3.5" />
              Comprado pronto
            </button>
          </div>
        </div>

        <div className="md:col-span-3">
          <label className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600">
            Natureza do Item
          </label>
          <select
            value={tipoItemProjeto}
            onChange={(e) => setTipoItemProjeto(e.target.value as TipoItemProjeto)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
          >
            {tiposItemOpcoes.map((op) => (
              <option key={op.value} value={op.value}>
                {op.label}
              </option>
            ))}
          </select>
        </div>

        <div className="md:col-span-2">
          <label
            className="mb-1.5 block text-[11px] font-bold uppercase tracking-wider text-slate-600"
            title="Quantidade usada para totalizar etapas por unidade versus etapas por lote"
          >
            Qtd. Ref.
          </label>
          <div className="flex items-center overflow-hidden rounded-xl border border-slate-300 bg-white focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/20">
            <button
              type="button"
              disabled={salvando || (parseInt(quantidadeRef, 10) || 1) <= 1}
              onClick={() => {
                const atual = parseInt(quantidadeRef, 10) || 1
                setQuantidadeRef(String(Math.max(1, atual - 1)))
              }}
              className="px-2.5 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100 disabled:opacity-35"
              title="Diminuir quantidade"
            >
              −
            </button>
            <input
              type="number"
              min={1}
              step={1}
              value={quantidadeRef}
              onChange={(e) => setQuantidadeRef(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && configAlterada && !salvando) {
                  e.preventDefault()
                  onSalvarConfig()
                }
              }}
              className="w-full min-w-0 border-x border-slate-200 bg-white px-1.5 py-2 text-center font-mono text-xs font-bold text-slate-800 focus:outline-none [appearance:textfield] [&::-webkit-inner-spin-button]:appearance-none [&::-webkit-outer-spin-button]:appearance-none"
            />
            <button
              type="button"
              disabled={salvando}
              onClick={() => {
                const atual = parseInt(quantidadeRef, 10) || 0
                setQuantidadeRef(String(Math.max(1, atual + 1)))
              }}
              className="px-2.5 py-2 text-xs font-bold text-slate-600 hover:bg-slate-100 disabled:opacity-35"
              title="Aumentar quantidade"
            >
              +
            </button>
          </div>
        </div>

        <div className="flex items-end md:col-span-2">
          <button
            type="button"
            disabled={salvando || !configAlterada}
            onClick={() => onSalvarConfig()}
            className={`inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold text-white transition disabled:opacity-40 ${
              configAlterada
                ? 'bg-indigo-600 shadow-xs hover:bg-indigo-700'
                : 'bg-slate-900 hover:bg-slate-800'
            }`}
          >
            {salvando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Salvar
          </button>
        </div>

        <div className="md:col-span-12">
          <input
            type="text"
            value={observacoes}
            onChange={(e) => setObservacoes(e.target.value)}
            placeholder="Observações gerais da rota de fabricação deste item (opcional)..."
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-700"
          />
        </div>
      </div>
    </div>
  )
}
