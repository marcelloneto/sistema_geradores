import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  Check,
  Cpu,
  ExternalLink,
  Factory,
  Loader2,
  Pencil,
  Plus,
  Trash2,
  X,
} from 'lucide-react'
import { NovoClienteModal } from '../../components/QuickAddCadastrosModals'
import type {
  ChoiceOption,
  ClienteOption,
  FormErrors,
  UsinaDetalhe,
  UsinaResumo,
} from './types'

const numFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const numFmt1 = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })
const intFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 })

export type DrawerMode = 'visualizar' | 'criar' | 'editar'

interface UsinaFormState {
  nome: string
  codigo_ceg: string
  tipo: string
  operadora: string
  localizacao: string
  estado: string
  n_maquinas: string
  potencia_total: string
  capacidade_ponte_rolante_t: string
  observacoes: string
}

interface UgFormState {
  nome: string
  fabricante: string
  potencia_kva: string
  tensao_kv: string
  ano_operacao: string
  tipo_turbina: string
  status: string
  observacoes: string
}

function criarUsinaFormVazio(tipoPadrao: string): UsinaFormState {
  return {
    nome: '',
    codigo_ceg: '',
    tipo: tipoPadrao || 'UHE',
    operadora: '',
    localizacao: '',
    estado: '',
    n_maquinas: '',
    potencia_total: '',
    capacidade_ponte_rolante_t: '',
    observacoes: '',
  }
}

function usinaParaForm(u: UsinaDetalhe): UsinaFormState {
  return {
    nome: u.nome,
    codigo_ceg: u.codigo_ceg,
    tipo: u.tipo || 'UHE',
    operadora: u.operadora_id ? String(u.operadora_id) : '',
    localizacao: u.localizacao,
    estado: u.estado,
    n_maquinas: u.n_maquinas !== null ? String(u.n_maquinas) : '',
    potencia_total: u.potencia_total !== null ? String(u.potencia_total) : '',
    capacidade_ponte_rolante_t:
      u.capacidade_ponte_rolante_t !== null ? String(u.capacidade_ponte_rolante_t) : '',
    observacoes: u.observacoes,
  }
}

function criarUgFormVazio(): UgFormState {
  return {
    nome: '',
    fabricante: '',
    potencia_kva: '',
    tensao_kv: '',
    ano_operacao: '',
    tipo_turbina: '',
    status: 'operacao',
    observacoes: '',
  }
}

function getStatusBadgeClasses(status: string): string {
  switch (status) {
    case 'operacao':
      return 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
    case 'manutencao':
      return 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
    case 'parada':
      return 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
    default:
      return 'bg-slate-100 text-slate-600 ring-1 ring-slate-200'
  }
}

interface UsinaDrawerProps {
  aberto: boolean
  modo: DrawerMode
  carregando: boolean
  detalhe: UsinaDetalhe | null
  tipoPadraoCriar: string
  clientes: ClienteOption[]
  choices: {
    tipos: ChoiceOption[]
    turbinas: ChoiceOption[]
    status_ug: ChoiceOption[]
  }
  csrfToken: string
  urls: {
    api_criar: string
    api_editar_base: string
    api_ug_criar_base: string
    api_ug_remover_base: string
    api_cliente_criar: string
  }
  onFechar: () => void
  onMudarModo: (modo: DrawerMode) => void
  onUsinaAtualizada: (resumo: UsinaResumo, detalhe: UsinaDetalhe, mensagem: string, criada?: boolean) => void
  onClienteCriado: (cliente: ClienteOption, mensagem: string) => void
  onErroToast: (msg: string) => void
}

export function UsinaDrawer({
  aberto,
  modo,
  carregando,
  detalhe,
  tipoPadraoCriar,
  clientes,
  choices,
  csrfToken,
  urls,
  onFechar,
  onMudarModo,
  onUsinaAtualizada,
  onClienteCriado,
  onErroToast,
}: UsinaDrawerProps) {
  const [formUsina, setFormUsina] = useState<UsinaFormState>(() =>
    criarUsinaFormVazio(tipoPadraoCriar)
  )
  const [errosUsina, setErrosUsina] = useState<FormErrors>({})
  const [salvandoUsina, setSalvandoUsina] = useState(false)

  const [mostrarFormUg, setMostrarFormUg] = useState(false)
  const [formUg, setFormUg] = useState<UgFormState>(() => criarUgFormVazio())
  const [errosUg, setErrosUg] = useState<FormErrors>({})
  const [salvandoUg, setSalvandoUg] = useState(false)

  const [ugConfirmandoRemocao, setUgConfirmandoRemocao] = useState<number | null>(null)
  const [removendoUgId, setRemovendoUgId] = useState<number | null>(null)
  const [modalClienteAberto, setModalClienteAberto] = useState(false)

  useEffect(() => {
    setErrosUsina({})
    setErrosUg({})
    setMostrarFormUg(false)
    setUgConfirmandoRemocao(null)

    if (modo === 'criar') {
      setFormUsina(criarUsinaFormVazio(tipoPadraoCriar))
    } else if (modo === 'editar' && detalhe) {
      setFormUsina(usinaParaForm(detalhe))
    }
  }, [modo, detalhe, tipoPadraoCriar, aberto])

  useEffect(() => {
    if (!aberto) return
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && !salvandoUsina && !salvandoUg && !modalClienteAberto) {
        onFechar()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [aberto, salvandoUsina, salvandoUg, modalClienteAberto, onFechar])

  if (!aberto) return null

  async function salvarUsina(e: React.FormEvent) {
    e.preventDefault()
    setSalvandoUsina(true)
    setErrosUsina({})

    const endpoint =
      modo === 'criar'
        ? urls.api_criar
        : urls.api_editar_base.replace('/0/', `/${detalhe!.id}/`)

    try {
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(formUsina),
      })

      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) {
          setErrosUsina(data.errors)
        } else {
          onErroToast('Não foi possível salvar os dados da instalação.')
        }
        return
      }

      onUsinaAtualizada(data.usina, data.detalhe, data.mensagem, modo === 'criar')
    } catch {
      onErroToast('Erro de comunicação ao salvar a instalação.')
    } finally {
      setSalvandoUsina(false)
    }
  }

  async function salvarNovaUg(e: React.FormEvent) {
    e.preventDefault()
    if (!detalhe) return
    setSalvandoUg(true)
    setErrosUg({})

    const endpoint = urls.api_ug_criar_base.replace('/0/', `/${detalhe.id}/`)

    try {
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(formUg),
      })

      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) {
          setErrosUg(data.errors)
        } else {
          onErroToast('Não foi possível cadastrar a unidade.')
        }
        return
      }

      setFormUg(criarUgFormVazio())
      setMostrarFormUg(false)
      onUsinaAtualizada(data.usina, data.detalhe, data.mensagem)
    } catch {
      onErroToast('Erro de comunicação ao adicionar a unidade.')
    } finally {
      setSalvandoUg(false)
    }
  }

  async function removerUg(ugId: number) {
    if (!detalhe) return
    setRemovendoUgId(ugId)

    const endpoint = urls.api_ug_remover_base.replace(
      '/0/unidades/0/',
      `/${detalhe.id}/unidades/${ugId}/`
    )

    try {
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
      })

      const data = await resp.json()
      if (!resp.ok) {
        onErroToast('Não foi possível remover a unidade.')
        return
      }

      setUgConfirmandoRemocao(null)
      onUsinaAtualizada(data.usina, data.detalhe, data.mensagem)
    } catch {
      onErroToast('Erro de comunicação ao remover a unidade.')
    } finally {
      setRemovendoUgId(null)
    }
  }

  const inputBase =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20'

  const ehIndustrialForm = formUsina.tipo === 'IND' || formUsina.tipo === 'OUTRO'
  const ehIndustrialDetalhe = detalhe?.tipo === 'IND' || detalhe?.tipo === 'OUTRO'

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/55 backdrop-blur-[1px]"
      onClick={() => {
        if (!salvandoUsina && !salvandoUg) onFechar()
      }}
    >
      <aside
        className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho */}
        <div className="flex items-start justify-between gap-4 border-b border-slate-200 bg-slate-50 px-6 py-4">
          <div className="min-w-0">
            <div className="mb-1 flex flex-wrap items-center gap-2">
              {modo !== 'criar' && detalhe?.codigo_ceg && (
                <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-xs font-semibold text-white">
                  {detalhe.codigo_ceg}
                </span>
              )}
              {modo !== 'criar' && detalhe?.tipo_display && (
                <span
                  className={`rounded-md px-2 py-0.5 text-xs font-semibold ${
                    detalhe.tipo === 'IND'
                      ? 'bg-purple-100 text-purple-800'
                      : 'bg-sky-100 text-sky-800'
                  }`}
                >
                  {detalhe.tipo_display}
                </span>
              )}
            </div>
            <h2 className="truncate text-lg font-bold text-slate-900">
              {modo === 'criar'
                ? 'Cadastrar Nova Instalação'
                : carregando
                ? 'Carregando instalação...'
                : detalhe?.nome || 'Detalhes da Instalação'}
            </h2>
          </div>

          <button
            type="button"
            onClick={onFechar}
            disabled={salvandoUsina || salvandoUg}
            className="rounded-xl p-2 text-slate-400 transition hover:bg-slate-200/70 hover:text-slate-700 disabled:opacity-50"
            title="Fechar (Esc)"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Corpo rolável */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {carregando ? (
            <div className="flex flex-col items-center justify-center py-24 text-slate-500">
              <Loader2 className="h-8 w-8 animate-spin text-teal-600" />
              <span className="mt-3 text-sm font-medium">Carregando dados da instalação...</span>
            </div>
          ) : modo === 'visualizar' && detalhe ? (
            <div className="space-y-6">
              {/* Barra de ações */}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <button
                  type="button"
                  onClick={() => onMudarModo('editar')}
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-teal-700"
                >
                  <Pencil className="h-3.5 w-3.5" />
                  Editar Instalação
                </button>
                {detalhe.data_registro && (
                  <span className="text-xs text-slate-400">
                    Registro: {detalhe.data_registro}
                  </span>
                )}
              </div>

              {/* Dados Gerais e Infraestrutura */}
              <div>
                <h3 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-500">
                  Dados Gerais e Infraestrutura
                </h3>
                <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                    <span className="block text-[11px] font-medium text-slate-500">
                      {ehIndustrialDetalhe ? 'Cliente / Empresa Proprietária' : 'Operadora / Cliente'}
                    </span>
                    <strong className="mt-0.5 block text-sm text-slate-900">
                      {detalhe.operadora_nome || '—'}
                    </strong>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                    <span className="block text-[11px] font-medium text-slate-500">
                      Localização / UF
                    </span>
                    <strong className="mt-0.5 block text-sm text-slate-900">
                      {detalhe.localizacao || '—'}
                      {detalhe.estado ? ` / ${detalhe.estado}` : ''}
                    </strong>
                  </div>
                </div>
                <div className="mt-2.5 grid grid-cols-3 gap-2.5">
                  <div className="rounded-xl border border-slate-200 bg-white p-3">
                    <span className="block text-[11px] font-medium text-slate-500">
                      Potência Total
                    </span>
                    <strong className="mt-0.5 block font-mono text-sm text-slate-900">
                      {detalhe.potencia_total !== null
                        ? `${numFmt.format(detalhe.potencia_total)} kVA`
                        : '—'}
                    </strong>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-3">
                    <span className="block text-[11px] font-medium text-slate-500">
                      Nº de Unidades
                    </span>
                    <strong className="mt-0.5 block font-mono text-sm text-slate-900">
                      {detalhe.n_maquinas !== null ? detalhe.n_maquinas : '—'}
                    </strong>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-white p-3">
                    <span className="block text-[11px] font-medium text-slate-500">
                      Ponte Rolante
                    </span>
                    <strong className="mt-0.5 block font-mono text-sm text-slate-900">
                      {detalhe.capacidade_ponte_rolante_t !== null
                        ? `${numFmt1.format(detalhe.capacidade_ponte_rolante_t)} t`
                        : '—'}
                    </strong>
                  </div>
                </div>
              </div>

              {/* Observações */}
              {detalhe.observacoes && (
                <div>
                  <h3 className="mb-1.5 text-xs font-bold uppercase tracking-wider text-slate-500">
                    Observações
                  </h3>
                  <p className="whitespace-pre-line rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {detalhe.observacoes}
                  </p>
                </div>
              )}

              {/* Unidades Geradoras / Equipamentos */}
              <div>
                <div className="mb-3 flex items-center justify-between gap-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    {ehIndustrialDetalhe
                      ? `Unidades / Equipamentos (${detalhe.unidades.length})`
                      : `Unidades Geradoras (${detalhe.unidades.length})`}
                  </h3>
                  <button
                    type="button"
                    onClick={() => {
                      setMostrarFormUg((v) => !v)
                      setErrosUg({})
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-700 transition hover:bg-teal-600 hover:text-white"
                  >
                    {mostrarFormUg ? <X className="h-3.5 w-3.5" /> : <Plus className="h-3.5 w-3.5" />}
                    {mostrarFormUg
                      ? 'Fechar formulário'
                      : ehIndustrialDetalhe
                      ? 'Adicionar Unidade'
                      : 'Adicionar UG'}
                  </button>
                </div>

                {/* Formulário inline de Nova UG / Unidade */}
                {mostrarFormUg && (
                  <form
                    onSubmit={salvarNovaUg}
                    className="mb-4 rounded-2xl border border-teal-200 bg-teal-50/40 p-4"
                  >
                    <div className="mb-3 text-xs font-bold uppercase tracking-wide text-teal-800">
                      {ehIndustrialDetalhe ? 'Nova Unidade / Equipamento' : 'Nova Unidade Geradora'}
                    </div>
                    {errosUg.__all__ && (
                      <div className="mb-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
                        {errosUg.__all__.join(' ')}
                      </div>
                    )}
                    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-6">
                      <div className="sm:col-span-3">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          {ehIndustrialDetalhe ? 'TAG / Identificação *' : 'Identificação *'}
                        </label>
                        <input
                          type="text"
                          required
                          placeholder={ehIndustrialDetalhe ? 'Ex.: GMG-01, TG-02' : 'Ex.: UG-01'}
                          value={formUg.nome}
                          onChange={(e) => setFormUg({ ...formUg, nome: e.target.value })}
                          className={inputBase}
                        />
                        {errosUg.nome && (
                          <p className="mt-1 text-xs text-rose-600">{errosUg.nome.join(' ')}</p>
                        )}
                      </div>
                      <div className="sm:col-span-3">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Fabricante
                        </label>
                        <input
                          type="text"
                          placeholder="Ex.: WEG, Voith, GE"
                          value={formUg.fabricante}
                          onChange={(e) => setFormUg({ ...formUg, fabricante: e.target.value })}
                          className={inputBase}
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Potência (kVA)
                        </label>
                        <input
                          type="number"
                          step="any"
                          value={formUg.potencia_kva}
                          onChange={(e) => setFormUg({ ...formUg, potencia_kva: e.target.value })}
                          className={inputBase}
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Tensão (kV)
                        </label>
                        <input
                          type="number"
                          step="any"
                          value={formUg.tensao_kv}
                          onChange={(e) => setFormUg({ ...formUg, tensao_kv: e.target.value })}
                          className={inputBase}
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Ano Operação
                        </label>
                        <input
                          type="number"
                          value={formUg.ano_operacao}
                          onChange={(e) => setFormUg({ ...formUg, ano_operacao: e.target.value })}
                          className={inputBase}
                        />
                      </div>
                      <div className="sm:col-span-3">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          {ehIndustrialDetalhe ? 'Acionamento / Turbina' : 'Tipo de Turbina'}
                        </label>
                        <select
                          value={formUg.tipo_turbina}
                          onChange={(e) => setFormUg({ ...formUg, tipo_turbina: e.target.value })}
                          className={inputBase}
                        >
                          <option value="">—</option>
                          {choices.turbinas.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="sm:col-span-3">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Status
                        </label>
                        <select
                          value={formUg.status}
                          onChange={(e) => setFormUg({ ...formUg, status: e.target.value })}
                          className={inputBase}
                        >
                          {choices.status_ug.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="sm:col-span-6">
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Observações
                        </label>
                        <textarea
                          rows={2}
                          value={formUg.observacoes}
                          onChange={(e) => setFormUg({ ...formUg, observacoes: e.target.value })}
                          className={inputBase}
                        />
                      </div>
                    </div>
                    <div className="mt-3 flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setMostrarFormUg(false)}
                        className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                      >
                        Cancelar
                      </button>
                      <button
                        type="submit"
                        disabled={salvandoUg}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-60"
                      >
                        {salvandoUg ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Check className="h-3.5 w-3.5" />
                        )}
                        {ehIndustrialDetalhe ? 'Salvar Unidade' : 'Salvar UG'}
                      </button>
                    </div>
                  </form>
                )}

                {detalhe.unidades.length > 0 ? (
                  <div className="space-y-2.5">
                    {detalhe.unidades.map((ug) => (
                      <div
                        key={ug.id}
                        className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="font-bold text-slate-900">
                            {ug.nome}
                            {ug.fabricante && (
                              <span className="ml-1.5 text-xs font-normal text-slate-500">
                                • {ug.fabricante}
                              </span>
                            )}
                          </div>

                          <div className="flex items-center gap-2">
                            <span
                              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${getStatusBadgeClasses(
                                ug.status
                              )}`}
                            >
                              {ug.status_display}
                            </span>

                            {ugConfirmandoRemocao === ug.id ? (
                              <div className="inline-flex items-center gap-1 rounded-lg bg-rose-50 px-2 py-0.5 ring-1 ring-rose-200">
                                <span className="text-[11px] font-semibold text-rose-700">
                                  Remover?
                                </span>
                                <button
                                  type="button"
                                  disabled={removendoUgId === ug.id}
                                  onClick={() => removerUg(ug.id)}
                                  className="rounded px-1.5 py-0.5 text-[11px] font-bold text-white bg-rose-600 hover:bg-rose-700 disabled:opacity-50"
                                >
                                  Sim
                                </button>
                                <button
                                  type="button"
                                  onClick={() => setUgConfirmandoRemocao(null)}
                                  className="rounded px-1.5 py-0.5 text-[11px] font-semibold text-slate-600 hover:bg-slate-200/60"
                                >
                                  Não
                                </button>
                              </div>
                            ) : (
                              <button
                                type="button"
                                onClick={() => setUgConfirmandoRemocao(ug.id)}
                                className="rounded-lg p-1 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
                                title={ehIndustrialDetalhe ? 'Remover unidade' : 'Remover UG'}
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            )}
                          </div>
                        </div>

                        <div className="mt-2.5 grid grid-cols-3 gap-2 text-xs">
                          <div>
                            <span className="block text-[11px] text-slate-400">
                              Potência / Tensão
                            </span>
                            <strong className="font-mono text-slate-800">
                              {ug.potencia_kva !== null ? `${intFmt.format(ug.potencia_kva)} kVA` : '—'}
                              {ug.tensao_kv !== null ? ` / ${numFmt.format(ug.tensao_kv)} kV` : ''}
                            </strong>
                          </div>
                          <div>
                            <span className="block text-[11px] text-slate-400">
                              {ehIndustrialDetalhe ? 'Acionamento / Ano' : 'Turbina / Ano'}
                            </span>
                            <strong className="text-slate-800">
                              {ug.tipo_turbina_display || '—'}
                              {ug.ano_operacao ? ` (${ug.ano_operacao})` : ''}
                            </strong>
                          </div>
                          <div>
                            <span className="block text-[11px] text-slate-400">
                              Gerador Vinculado
                            </span>
                            {ug.maquina_url && ug.maquina_serie ? (
                              <a
                                href={ug.maquina_url}
                                className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-blue-700 hover:border-blue-300 hover:bg-blue-50"
                              >
                                {ug.maquina_serie}
                                <ExternalLink className="h-3 w-3" />
                              </a>
                            ) : (
                              <span className="text-slate-400">Não vinculado</span>
                            )}
                          </div>
                        </div>

                        {ug.observacoes && (
                          <div className="mt-2 border-t border-slate-100 pt-2 text-xs text-slate-500">
                            {ug.observacoes}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-5 text-center text-xs text-slate-500">
                    Nenhuma unidade detalhada cadastrada para esta instalação.
                  </div>
                )}
              </div>

              {/* Máquinas Vinculadas */}
              {detalhe.maquinas.length > 0 && (
                <div>
                  <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-500">
                    <Cpu className="h-3.5 w-3.5 text-indigo-500" />
                    Máquinas Vinculadas ({detalhe.maquinas.length})
                  </h3>
                  <div className="overflow-hidden rounded-xl border border-slate-200">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                      <thead className="bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Nº Série</th>
                          <th className="px-3 py-2">{ehIndustrialDetalhe ? 'TAG / Unidade' : 'UG'}</th>
                          <th className="px-3 py-2 text-right">Potência</th>
                          <th className="px-3 py-2 text-right">Tensão</th>
                          <th className="px-3 py-2 text-right">Rotação / Polos</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {detalhe.maquinas.map((maq) => (
                          <tr key={maq.id} className="hover:bg-slate-50">
                            <td className="px-3 py-2 font-mono font-semibold">
                              <a
                                href={maq.url}
                                className="inline-flex items-center gap-1 text-blue-700 hover:underline"
                              >
                                {maq.numero_serie}
                                <ExternalLink className="h-3 w-3" />
                              </a>
                            </td>
                            <td className="px-3 py-2 text-slate-600">
                              {maq.unidade_geradora || '—'}
                            </td>
                            <td className="px-3 py-2 text-right font-mono text-slate-700">
                              {maq.potencia_kva !== null
                                ? `${intFmt.format(maq.potencia_kva)} kVA`
                                : '—'}
                            </td>
                            <td className="px-3 py-2 text-right font-mono text-slate-700">
                              {maq.tensao_v !== null ? `${intFmt.format(maq.tensao_v)} V` : '—'}
                            </td>
                            <td className="px-3 py-2 text-right font-mono text-slate-700">
                              {maq.rotacao_rpm !== null
                                ? `${intFmt.format(maq.rotacao_rpm)} rpm`
                                : '—'}
                              {maq.numero_polos ? ` / ${maq.numero_polos}p` : ''}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          ) : (
            /* Modo Criar / Editar Instalação */
            <form onSubmit={salvarUsina} className="space-y-4">
              <div className="rounded-xl border border-teal-200/80 bg-teal-50/60 px-3.5 py-2.5 text-xs text-teal-900">
                Cadastre <strong>usinas de geração</strong> (UHE, PCH, CGH, UTE) ou{' '}
                <strong>plantas fabris / instalações industriais</strong> (ex.: parques de
                motogeradores em fábricas). O código CEG é opcional.
              </div>

              {errosUsina.__all__ && (
                <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700 ring-1 ring-rose-200">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{errosUsina.__all__.join(' ')}</span>
                </div>
              )}

              <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-12">
                <div className="sm:col-span-7">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    {ehIndustrialForm
                      ? 'Nome da Instalação / Planta Industrial *'
                      : 'Nome da Usina / Instalação *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={formUsina.nome}
                    onChange={(e) => setFormUsina({ ...formUsina, nome: e.target.value })}
                    placeholder={
                      ehIndustrialForm
                        ? 'Ex.: Planta Industrial Suzano — Mucuri'
                        : 'Ex.: UHE Itaipu'
                    }
                    className={inputBase}
                  />
                  {errosUsina.nome && (
                    <p className="mt-1 text-xs text-rose-600">{errosUsina.nome.join(' ')}</p>
                  )}
                </div>

                <div className="sm:col-span-5">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Tipo de Instalação
                  </label>
                  <select
                    value={formUsina.tipo}
                    onChange={(e) => setFormUsina({ ...formUsina, tipo: e.target.value })}
                    className={inputBase}
                  >
                    <option value="">—</option>
                    {choices.tipos.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="sm:col-span-6">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    {ehIndustrialForm ? 'Código CEG / Identificação (opcional)' : 'Código CEG (ANEEL)'}
                  </label>
                  <input
                    type="text"
                    value={formUsina.codigo_ceg}
                    onChange={(e) => setFormUsina({ ...formUsina, codigo_ceg: e.target.value })}
                    placeholder={
                      ehIndustrialForm
                        ? 'Opcional — não obrigatório para planta fabril'
                        : 'Ex.: UHE.PH.PR.001164-9.01'
                    }
                    className={`${inputBase} font-mono`}
                  />
                  {errosUsina.codigo_ceg && (
                    <p className="mt-1 text-xs text-rose-600">
                      {errosUsina.codigo_ceg.join(' ')}
                    </p>
                  )}
                </div>

                <div className="sm:col-span-6">
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <label className="block text-xs font-semibold text-slate-700">
                      {ehIndustrialForm ? 'Cliente / Empresa Proprietária' : 'Operadora / Cliente'}
                    </label>
                    <button
                      type="button"
                      onClick={() => setModalClienteAberto(true)}
                      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-semibold text-teal-700 transition hover:bg-teal-50"
                    >
                      <Plus className="h-3 w-3" />
                      Novo Cliente
                    </button>
                  </div>
                  <select
                    value={formUsina.operadora}
                    onChange={(e) => setFormUsina({ ...formUsina, operadora: e.target.value })}
                    className={inputBase}
                  >
                    <option value="">
                      {ehIndustrialForm
                        ? 'Nenhum cliente vinculado'
                        : 'Nenhuma operadora / cliente vinculado'}
                    </option>
                    {clientes.map((c) => (
                      <option key={c.id} value={String(c.id)}>
                        {c.nome}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="sm:col-span-9">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Localização / Município
                  </label>
                  <input
                    type="text"
                    value={formUsina.localizacao}
                    onChange={(e) => setFormUsina({ ...formUsina, localizacao: e.target.value })}
                    className={inputBase}
                  />
                </div>

                <div className="sm:col-span-3">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">UF</label>
                  <input
                    type="text"
                    maxLength={2}
                    placeholder="PR"
                    value={formUsina.estado}
                    onChange={(e) =>
                      setFormUsina({ ...formUsina, estado: e.target.value.toUpperCase() })
                    }
                    className={`${inputBase} uppercase`}
                  />
                </div>

                <div className="sm:col-span-4">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Nº Unidades
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={formUsina.n_maquinas}
                    onChange={(e) => setFormUsina({ ...formUsina, n_maquinas: e.target.value })}
                    className={inputBase}
                  />
                </div>

                <div className="sm:col-span-4">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Potência Total (kVA)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={formUsina.potencia_total}
                    onChange={(e) =>
                      setFormUsina({ ...formUsina, potencia_total: e.target.value })
                    }
                    className={inputBase}
                  />
                  {errosUsina.potencia_total && (
                    <p className="mt-1 text-xs text-rose-600">
                      {errosUsina.potencia_total.join(' ')}
                    </p>
                  )}
                </div>

                <div className="sm:col-span-4">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Ponte Rolante (t)
                  </label>
                  <input
                    type="number"
                    step="any"
                    value={formUsina.capacidade_ponte_rolante_t}
                    onChange={(e) =>
                      setFormUsina({
                        ...formUsina,
                        capacidade_ponte_rolante_t: e.target.value,
                      })
                    }
                    className={inputBase}
                  />
                </div>

                <div className="sm:col-span-12">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Observações
                  </label>
                  <textarea
                    rows={3}
                    value={formUsina.observacoes}
                    onChange={(e) => setFormUsina({ ...formUsina, observacoes: e.target.value })}
                    className={inputBase}
                  />
                </div>
              </div>

              <div className="flex items-center gap-2.5 border-t border-slate-100 pt-4">
                <button
                  type="submit"
                  disabled={salvandoUsina}
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-teal-700 disabled:opacity-60"
                >
                  {salvandoUsina ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Factory className="h-4 w-4" />
                  )}
                  {modo === 'criar' ? 'Cadastrar Instalação' : 'Salvar Alterações'}
                </button>

                <button
                  type="button"
                  disabled={salvandoUsina}
                  onClick={() => {
                    if (modo === 'editar' && detalhe) {
                      onMudarModo('visualizar')
                    } else {
                      onFechar()
                    }
                  }}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Cancelar
                </button>
              </div>
            </form>
          )}
        </div>
      </aside>

      <NovoClienteModal
        aberto={modalClienteAberto}
        apiUrl={urls.api_cliente_criar}
        csrfToken={csrfToken}
        accent="teal"
        onFechar={() => setModalClienteAberto(false)}
        onCriado={(cliente, mensagem) => {
          onClienteCriado(cliente, mensagem)
          setFormUsina((prev) => ({ ...prev, operadora: String(cliente.id) }))
        }}
      />
    </div>
  )
}
