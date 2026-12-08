import { useEffect, useState } from 'react'
import { AlertTriangle, Building2, Check, Factory, Loader2, Plus, X } from 'lucide-react'

export interface ClienteOptionBasic {
  id: number
  nome: string
}

export interface UsinaOptionBasic {
  id: number
  nome: string
}

export interface ChoiceOptionBasic {
  value: string
  label: string
}

interface NovoClienteModalProps {
  aberto: boolean
  apiUrl: string
  csrfToken: string
  accent?: 'teal' | 'emerald'
  onFechar: () => void
  onCriado: (cliente: ClienteOptionBasic, mensagem: string) => void
}

const CLIENTE_FORM_VAZIO = {
  nome: '',
  localizacao: '',
  meio_contato_1: '',
  contato_1: '',
  meio_contato_2: '',
  contato_2: '',
}

export function NovoClienteModal({
  aberto,
  apiUrl,
  csrfToken,
  accent = 'teal',
  onFechar,
  onCriado,
}: NovoClienteModalProps) {
  const [form, setForm] = useState(CLIENTE_FORM_VAZIO)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState('')
  const [salvando, setSalvando] = useState(false)

  useEffect(() => {
    if (aberto) {
      setForm(CLIENTE_FORM_VAZIO)
      setErros({})
      setErroGeral('')
    }
  }, [aberto])

  useEffect(() => {
    if (!aberto) return
    function handleEsc(e: KeyboardEvent) {
      if (e.key === 'Escape' && !salvando) {
        e.stopPropagation()
        onFechar()
      }
    }
    window.addEventListener('keydown', handleEsc, true)
    return () => window.removeEventListener('keydown', handleEsc, true)
  }, [aberto, salvando, onFechar])

  if (!aberto) return null

  const focusClass =
    accent === 'emerald'
      ? 'focus:border-emerald-600 focus:ring-emerald-500/20'
      : 'focus:border-teal-600 focus:ring-teal-500/20'
  const headerBg = accent === 'emerald' ? 'bg-emerald-700' : 'bg-teal-700'
  const btnBg =
    accent === 'emerald'
      ? 'bg-emerald-600 hover:bg-emerald-700'
      : 'bg-teal-600 hover:bg-teal-700'

  const inputClass = `w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:outline-none focus:ring-2 ${focusClass}`

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    e.stopPropagation()
    setSalvando(true)
    setErros({})
    setErroGeral('')

    try {
      const resp = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(form),
      })
      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) setErros(data.errors)
        if (data.error && !data.errors?.nome) setErroGeral(data.error)
        return
      }
      onCriado(
        { id: data.cliente.id, nome: data.cliente.nome },
        data.mensagem || `Cliente '${data.cliente.nome}' cadastrado com sucesso.`
      )
      onFechar()
    } catch {
      setErroGeral('Erro de comunicação ao cadastrar o cliente.')
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-900/65 p-4 backdrop-blur-[1px]"
      onClick={(e) => {
        e.stopPropagation()
        if (!salvando) onFechar()
      }}
    >
      <div
        className="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className={`flex items-center justify-between ${headerBg} px-5 py-3.5 text-white`}>
          <h3 className="flex items-center gap-2 text-sm font-bold">
            <Building2 className="h-4 w-4" />
            Novo Cliente
          </h3>
          <button
            type="button"
            disabled={salvando}
            onClick={onFechar}
            className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5 p-5">
          {(erroGeral || erros.__all__) && (
            <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700 ring-1 ring-rose-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{erroGeral || erros.__all__?.join(' ')}</span>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Nome do Cliente *
            </label>
            <input
              type="text"
              required
              autoFocus
              maxLength={150}
              value={form.nome}
              onChange={(e) => setForm({ ...form, nome: e.target.value })}
              placeholder="Ex.: Engie Brasil Energia"
              className={inputClass}
            />
            {erros.nome && <p className="mt-1 text-xs text-rose-600">{erros.nome.join(' ')}</p>}
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Localização
            </label>
            <input
              type="text"
              maxLength={200}
              value={form.localizacao}
              onChange={(e) => setForm({ ...form, localizacao: e.target.value })}
              placeholder="Ex.: Florianópolis / SC"
              className={inputClass}
            />
            {erros.localizacao && (
              <p className="mt-1 text-xs text-rose-600">{erros.localizacao.join(' ')}</p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
            <div className="sm:col-span-5">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Meio de Contato 1
              </label>
              <input
                type="text"
                maxLength={50}
                value={form.meio_contato_1}
                onChange={(e) => setForm({ ...form, meio_contato_1: e.target.value })}
                placeholder="Ex.: Telefone, E-mail"
                className={inputClass}
              />
            </div>
            <div className="sm:col-span-7">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Contato 1
              </label>
              <input
                type="text"
                maxLength={150}
                value={form.contato_1}
                onChange={(e) => setForm({ ...form, contato_1: e.target.value })}
                placeholder="Ex.: (48) 99999-0000"
                className={inputClass}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
            <div className="sm:col-span-5">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Meio de Contato 2
              </label>
              <input
                type="text"
                maxLength={50}
                value={form.meio_contato_2}
                onChange={(e) => setForm({ ...form, meio_contato_2: e.target.value })}
                placeholder="Ex.: WhatsApp, E-mail"
                className={inputClass}
              />
            </div>
            <div className="sm:col-span-7">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Contato 2
              </label>
              <input
                type="text"
                maxLength={150}
                value={form.contato_2}
                onChange={(e) => setForm({ ...form, contato_2: e.target.value })}
                placeholder="Ex.: engenharia@cliente.com.br"
                className={inputClass}
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
            <button
              type="button"
              disabled={salvando}
              onClick={onFechar}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={salvando}
              className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white transition disabled:opacity-60 ${btnBg}`}
            >
              {salvando ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
              Salvar Cliente
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

interface NovaInstalacaoModalProps {
  aberto: boolean
  apiUrl: string
  apiClienteUrl: string
  csrfToken: string
  clientes: ClienteOptionBasic[]
  tiposUsina: ChoiceOptionBasic[]
  clienteInicial?: string
  onFechar: () => void
  onClienteCriado: (cliente: ClienteOptionBasic, mensagem: string) => void
  onCriada: (usina: UsinaOptionBasic, mensagem: string) => void
}

function criarInstalacaoFormVazio(clienteInicial?: string) {
  return {
    nome: '',
    tipo: 'UHE',
    codigo_ceg: '',
    operadora: clienteInicial || '',
    localizacao: '',
    estado: '',
    n_maquinas: '',
    potencia_total: '',
    capacidade_ponte_rolante_t: '',
    observacoes: '',
  }
}

export function NovaInstalacaoModal({
  aberto,
  apiUrl,
  apiClienteUrl,
  csrfToken,
  clientes,
  tiposUsina,
  clienteInicial,
  onFechar,
  onClienteCriado,
  onCriada,
}: NovaInstalacaoModalProps) {
  const [form, setForm] = useState(() => criarInstalacaoFormVazio(clienteInicial))
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [modalClienteAberto, setModalClienteAberto] = useState(false)

  useEffect(() => {
    if (aberto) {
      setForm(criarInstalacaoFormVazio(clienteInicial))
      setErros({})
      setErroGeral('')
    }
  }, [aberto, clienteInicial])

  useEffect(() => {
    if (!aberto || modalClienteAberto) return
    function handleEsc(e: KeyboardEvent) {
      if (e.key === 'Escape' && !salvando) {
        e.stopPropagation()
        onFechar()
      }
    }
    window.addEventListener('keydown', handleEsc, true)
    return () => window.removeEventListener('keydown', handleEsc, true)
  }, [aberto, modalClienteAberto, salvando, onFechar])

  if (!aberto) return null

  const inputClass =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 transition placeholder:text-slate-400 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-500/20'

  const ehIndustrial = form.tipo === 'IND' || form.tipo === 'OUTRO'

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    e.stopPropagation()
    setSalvando(true)
    setErros({})
    setErroGeral('')

    try {
      const resp = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify(form),
      })
      const data = await resp.json()
      if (!resp.ok) {
        if (data.errors) setErros(data.errors)
        if (data.error && !data.errors?.nome) setErroGeral(data.error)
        return
      }
      onCriada(
        { id: data.usina.id, nome: data.usina.nome },
        data.mensagem || `Instalação '${data.usina.nome}' cadastrada com sucesso.`
      )
      onFechar()
    } catch {
      setErroGeral('Erro de comunicação ao cadastrar a instalação.')
    } finally {
      setSalvando(false)
    }
  }

  return (
    <>
      <div
        className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-900/65 p-4 backdrop-blur-[1px]"
        onClick={(e) => {
          e.stopPropagation()
          if (!salvando) onFechar()
        }}
      >
        <div
          className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="flex items-center justify-between bg-teal-700 px-5 py-3.5 text-white">
            <h3 className="flex items-center gap-2 text-sm font-bold">
              <Factory className="h-4 w-4" />
              Nova Usina / Instalação
            </h3>
            <button
              type="button"
              disabled={salvando}
              onClick={onFechar}
              className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white disabled:opacity-50"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3.5 overflow-y-auto p-5">
            {(erroGeral || erros.__all__) && (
              <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700 ring-1 ring-rose-200">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{erroGeral || erros.__all__?.join(' ')}</span>
              </div>
            )}

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
              <div className="sm:col-span-7">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {ehIndustrial
                    ? 'Nome da Instalação / Planta Industrial *'
                    : 'Nome da Usina / Instalação *'}
                </label>
                <input
                  type="text"
                  required
                  autoFocus
                  maxLength={150}
                  value={form.nome}
                  onChange={(e) => setForm({ ...form, nome: e.target.value })}
                  placeholder={ehIndustrial ? 'Ex.: Planta Industrial Suzano' : 'Ex.: UHE Itaipu'}
                  className={inputClass}
                />
                {erros.nome && <p className="mt-1 text-xs text-rose-600">{erros.nome.join(' ')}</p>}
              </div>

              <div className="sm:col-span-5">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Tipo de Instalação
                </label>
                <select
                  value={form.tipo}
                  onChange={(e) => setForm({ ...form, tipo: e.target.value })}
                  className={inputClass}
                >
                  <option value="">—</option>
                  {tiposUsina.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-6">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {ehIndustrial ? 'Código CEG / Identificação (opcional)' : 'Código CEG (ANEEL)'}
                </label>
                <input
                  type="text"
                  maxLength={30}
                  value={form.codigo_ceg}
                  onChange={(e) => setForm({ ...form, codigo_ceg: e.target.value })}
                  placeholder={ehIndustrial ? 'Opcional' : 'Ex.: UHE.PH.PR.001164-9.01'}
                  className={`${inputClass} font-mono`}
                />
                {erros.codigo_ceg && (
                  <p className="mt-1 text-xs text-rose-600">{erros.codigo_ceg.join(' ')}</p>
                )}
              </div>

              <div className="sm:col-span-6">
                <div className="mb-1 flex items-center justify-between gap-2">
                  <label className="block text-xs font-semibold text-slate-700">
                    {ehIndustrial ? 'Cliente / Empresa Proprietária' : 'Operadora / Cliente'}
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
                  value={form.operadora}
                  onChange={(e) => setForm({ ...form, operadora: e.target.value })}
                  className={inputClass}
                >
                  <option value="">Nenhum cliente vinculado</option>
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
                  maxLength={200}
                  value={form.localizacao}
                  onChange={(e) => setForm({ ...form, localizacao: e.target.value })}
                  className={inputClass}
                />
              </div>

              <div className="sm:col-span-3">
                <label className="mb-1 block text-xs font-semibold text-slate-700">UF</label>
                <input
                  type="text"
                  maxLength={2}
                  placeholder="PR"
                  value={form.estado}
                  onChange={(e) => setForm({ ...form, estado: e.target.value.toUpperCase() })}
                  className={`${inputClass} uppercase`}
                />
              </div>

              <div className="sm:col-span-4">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Nº Unidades
                </label>
                <input
                  type="number"
                  min={0}
                  value={form.n_maquinas}
                  onChange={(e) => setForm({ ...form, n_maquinas: e.target.value })}
                  className={inputClass}
                />
              </div>

              <div className="sm:col-span-4">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Potência Total (kVA)
                </label>
                <input
                  type="number"
                  step="any"
                  value={form.potencia_total}
                  onChange={(e) => setForm({ ...form, potencia_total: e.target.value })}
                  className={inputClass}
                />
                {erros.potencia_total && (
                  <p className="mt-1 text-xs text-rose-600">{erros.potencia_total.join(' ')}</p>
                )}
              </div>

              <div className="sm:col-span-4">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Ponte Rolante (t)
                </label>
                <input
                  type="number"
                  step="any"
                  value={form.capacidade_ponte_rolante_t}
                  onChange={(e) =>
                    setForm({ ...form, capacidade_ponte_rolante_t: e.target.value })
                  }
                  className={inputClass}
                />
              </div>

              <div className="sm:col-span-12">
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Observações
                </label>
                <textarea
                  rows={2}
                  value={form.observacoes}
                  onChange={(e) => setForm({ ...form, observacoes: e.target.value })}
                  className={inputClass}
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
              <button
                type="button"
                disabled={salvando}
                onClick={onFechar}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Cancelar
              </button>
              <button
                type="submit"
                disabled={salvando}
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-teal-700 disabled:opacity-60"
              >
                {salvando ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Check className="h-3.5 w-3.5" />
                )}
                Salvar Instalação
              </button>
            </div>
          </form>
        </div>
      </div>

      <NovoClienteModal
        aberto={modalClienteAberto}
        apiUrl={apiClienteUrl}
        csrfToken={csrfToken}
        accent="teal"
        onFechar={() => setModalClienteAberto(false)}
        onCriado={(cliente, mensagem) => {
          onClienteCriado(cliente, mensagem)
          setForm((prev) => ({ ...prev, operadora: String(cliente.id) }))
        }}
      />
    </>
  )
}
