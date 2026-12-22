import type { Dispatch, SetStateAction } from 'react'
import { Check, Cpu, Loader2, Plus, X } from 'lucide-react'
import type { ChoiceOption, ClienteOption, UsinaOption } from '../types'

export interface NovaMaquinaFormState {
  numero_serie: string
  cliente: string
  tipo_planta: string
  usina: string
  unidade_fabril: string
  tag_equipamento: string
  tipo_acionamento: string
  potencia_valor: string
  potencia_unidade: 'kVA' | 'kW'
  fator_potencia: string
  numero_polos: string
  rotacao_rpm: string
}

export const FORM_VAZIO: NovaMaquinaFormState = {
  numero_serie: '',
  cliente: '',
  tipo_planta: 'usina',
  usina: '',
  unidade_fabril: '',
  tag_equipamento: '',
  tipo_acionamento: '',
  potencia_valor: '',
  potencia_unidade: 'kVA',
  fator_potencia: '',
  numero_polos: '',
  rotacao_rpm: '',
}

interface NovaMaquinaModalProps {
  aberto: boolean
  salvando: boolean
  form: NovaMaquinaFormState
  setForm: Dispatch<SetStateAction<NovaMaquinaFormState>>
  erros: Record<string, string[]>
  clientes: ClienteOption[]
  usinas: UsinaOption[]
  tiposPlanta: ChoiceOption[]
  tiposAcionamento: ChoiceOption[]
  onFechar: () => void
  onSubmit: (e: React.FormEvent) => void
  onAbrirNovoCliente: () => void
  onAbrirNovaInstalacao: () => void
}

const inputBase =
  'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/20'

export function NovaMaquinaModal({
  aberto,
  salvando,
  form,
  setForm,
  erros,
  clientes,
  usinas,
  tiposPlanta,
  tiposAcionamento,
  onFechar,
  onSubmit,
  onAbrirNovoCliente,
  onAbrirNovaInstalacao,
}: NovaMaquinaModalProps) {
  if (!aberto) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-2xl bg-white shadow-2xl"
      >
        <div className="flex items-center justify-between bg-emerald-700 px-5 py-4 text-white">
          <h2 className="flex items-center gap-2 text-base font-bold">
            <Cpu className="h-5 w-5" />
            Cadastrar Nova Máquina
          </h2>
          <button
            type="button"
            disabled={salvando}
            aria-label="Fechar cadastro"
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={onSubmit} className="max-h-[75vh] space-y-4 overflow-y-auto p-5">
          {erros.__all__ && (
            <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
              {erros.__all__.join(' ')}
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Número de Série *
              </label>
              <input
                type="text"
                required
                value={form.numero_serie}
                onChange={(e) => setForm({ ...form, numero_serie: e.target.value })}
                placeholder="Ex.: GER-2026-001"
                className={`${inputBase} font-mono`}
              />
              {erros.numero_serie && (
                <p className="mt-1 text-xs text-rose-600">{erros.numero_serie.join(' ')}</p>
              )}
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between gap-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Cliente Proprietário
                </label>
                <button
                  type="button"
                  onClick={onAbrirNovoCliente}
                  className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 transition hover:bg-emerald-50"
                >
                  <Plus className="h-3 w-3" />
                  Novo Cliente
                </button>
              </div>
              <select
                value={form.cliente}
                onChange={(e) => setForm({ ...form, cliente: e.target.value })}
                className={inputBase}
              >
                <option value="">Selecione um cliente</option>
                {clientes.map((c) => (
                  <option key={c.id} value={String(c.id)}>
                    {c.nome}
                  </option>
                ))}
              </select>
              {erros.cliente && (
                <p className="mt-1 text-xs text-rose-600">{erros.cliente.join(' ')}</p>
              )}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Tipo de Planta *
            </label>
            <select
              value={form.tipo_planta}
              onChange={(e) =>
                setForm({
                  ...form,
                  tipo_planta: e.target.value,
                  usina: e.target.value === 'usina' ? form.usina : '',
                  unidade_fabril: e.target.value === 'usina' ? '' : form.unidade_fabril,
                })
              }
              className={inputBase}
            >
              {tiposPlanta.map((tp) => (
                <option key={tp.value} value={tp.value}>
                  {tp.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {form.tipo_planta === 'usina' ? (
              <div>
                <div className="mb-1 flex items-center justify-between gap-2">
                  <label className="block text-xs font-semibold text-slate-700">
                    Usina Vinculada
                  </label>
                  <button
                    type="button"
                    onClick={onAbrirNovaInstalacao}
                    className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 transition hover:bg-emerald-50"
                  >
                    <Plus className="h-3 w-3" />
                    Nova Instalação
                  </button>
                </div>
                <select
                  value={form.usina}
                  onChange={(e) => setForm({ ...form, usina: e.target.value })}
                  className={inputBase}
                >
                  <option value="">Selecione uma usina</option>
                  {usinas.map((u) => (
                    <option key={u.id} value={String(u.id)}>
                      {u.nome}
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {form.tipo_planta === 'planta_fabril'
                    ? 'Unidade / Planta Fabril'
                    : 'Local / Instalação'}
                </label>
                <input
                  type="text"
                  value={form.unidade_fabril}
                  onChange={(e) => setForm({ ...form, unidade_fabril: e.target.value })}
                  placeholder={
                    form.tipo_planta === 'planta_fabril'
                      ? 'Ex.: Unidade Mucuri - BA'
                      : 'Ex.: Plataforma / Subestação'
                  }
                  className={inputBase}
                />
              </div>
            )}

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                TAG / Equipamento
              </label>
              <input
                type="text"
                value={form.tag_equipamento}
                onChange={(e) => setForm({ ...form, tag_equipamento: e.target.value })}
                placeholder={
                  form.tipo_planta === 'usina' ? 'Ex.: UG-01' : 'Ex.: GMG-01, TG-02'
                }
                className={inputBase}
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Tipo de Acionamento
            </label>
            <select
              value={form.tipo_acionamento}
              onChange={(e) => setForm({ ...form, tipo_acionamento: e.target.value })}
              className={inputBase}
            >
              <option value="">Selecione o acionamento...</option>
              {tiposAcionamento.map((ta) => (
                <option key={ta.value} value={ta.value}>
                  {ta.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="nova-maquina-potencia" className="mb-1 block text-xs font-semibold text-slate-700">
                Potência
              </label>
              <input
                id="nova-maquina-potencia"
                inputMode="decimal"
                value={form.potencia_valor}
                onChange={(e) => setForm({ ...form, potencia_valor: e.target.value })}
                className={inputBase}
              />
              {erros.potencia_valor && (
                <p className="mt-1 text-xs text-rose-600">{erros.potencia_valor.join(' ')}</p>
              )}
            </div>
            <div>
              <label htmlFor="nova-maquina-unidade" className="mb-1 block text-xs font-semibold text-slate-700">
                Unidade
              </label>
              <select
                id="nova-maquina-unidade"
                value={form.potencia_unidade}
                onChange={(e) => setForm({ ...form, potencia_unidade: e.target.value === 'kW' ? 'kW' : 'kVA' })}
                className={inputBase}
              >
                <option value="kVA">kVA</option>
                <option value="kW">kW</option>
              </select>
              {erros.potencia_unidade && (
                <p className="mt-1 text-xs text-rose-600">{erros.potencia_unidade.join(' ')}</p>
              )}
            </div>
            {form.potencia_unidade === 'kW' && (
              <div>
                <label htmlFor="nova-maquina-fator" className="mb-1 block text-xs font-semibold text-slate-700">
                  Fator de potência
                </label>
                <input
                  id="nova-maquina-fator"
                  inputMode="decimal"
                  placeholder="Opcional"
                  value={form.fator_potencia}
                  onChange={(e) => setForm({ ...form, fator_potencia: e.target.value })}
                  className={inputBase}
                />
                {erros.fator_potencia && (
                  <p className="mt-1 text-xs text-rose-600">{erros.fator_potencia.join(' ')}</p>
                )}
              </div>
            )}
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Polos</label>
              <input
                type="number"
                min={0}
                value={form.numero_polos}
                onChange={(e) => setForm({ ...form, numero_polos: e.target.value })}
                className={inputBase}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Rotação (rpm)
              </label>
              <input
                type="number"
                step="any"
                value={form.rotacao_rpm}
                onChange={(e) => setForm({ ...form, rotacao_rpm: e.target.value })}
                className={inputBase}
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-4">
            <button
              type="button"
              disabled={salvando}
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              {salvando ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
              Cadastrar e Abrir Prontuário
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
