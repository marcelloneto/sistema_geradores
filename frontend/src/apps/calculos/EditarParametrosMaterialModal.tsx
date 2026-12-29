import { useEffect, useRef, useState } from 'react'
import { useAvisoSaida } from '../../utils/useAvisoSaida'
import { AlertCircle, AlertTriangle, Loader2, RefreshCw, Save, X } from 'lucide-react'
import type {
  ParametroMaterialCampo,
  ParametroMaterialRespostaGet,
  PendenciaItem,
} from './types'

interface Props {
  pendencia: PendenciaItem
  csrfToken: string
  onFechar: () => void
  onSalvoComSucesso: () => Promise<void> | void
  onAtualizarPendencias: () => Promise<void> | void
}

interface EstadoConflito {
  mensagem: string
  valoresAtuais: Record<string, string | null>
}

const REGEX_DECIMAL_LOCAL = /^\s*\d+(?:[.,]\d+)?\s*$/

function formatarValorEdicao(valor: string | null | undefined) {
  return valor == null ? '' : String(valor).replace('.', ',')
}

async function lerJsonTolerante(resp: Response): Promise<Record<string, unknown> | null> {
  try {
    const texto = await resp.text()
    if (!texto || !texto.trim()) return null
    const parsed = JSON.parse(texto)
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, unknown>) : null
  } catch {
    return null
  }
}

function formatarValorAtualParaExibicao(valor: string | null): string {
  if (valor === null || valor === undefined || valor === '') return 'Não preenchido'
  return String(valor).replace('.', ',')
}

function obterElementosFocaveis(container: HTMLElement | null): HTMLElement[] {
  if (!container) return []
  const seletores = [
    'button:not([disabled])',
    'input:not([disabled])',
    'select:not([disabled])',
    'textarea:not([disabled])',
    'a[href]',
    '[tabindex]:not([tabindex="-1"])',
  ].join(', ')
  return Array.from(container.querySelectorAll<HTMLElement>(seletores)).filter(
    (el) => el.offsetParent !== null,
  )
}

export function EditarParametrosMaterialModal({
  pendencia,
  csrfToken,
  onFechar,
  onSalvoComSucesso,
  onAtualizarPendencias,
}: Props) {
  const acao = pendencia.edicao_material!
  const camposKey = acao.campos.join(',')

  const [carregando, setCarregando] = useState(true)
  const [salvando, setSalvando] = useState(false)
  const [atualizandoPendencias, setAtualizandoPendencias] = useState(false)
  const [materialInfo, setMaterialInfo] = useState<{ id: number; nome: string; codigo: string }>({
    id: acao.material_id,
    nome: acao.nome,
    codigo: acao.codigo,
  })
  const [campos, setCampos] = useState<ParametroMaterialCampo[]>([])
  const [valoresTexto, setValoresTexto] = useState<Record<string, string>>({})
  const [valoresEsperados, setValoresEsperados] = useState<Record<string, string | null>>({})
  const [errosCampos, setErrosCampos] = useState<Record<string, string>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [erroCarregamento, setErroCarregamento] = useState<string | null>(null)
  const [conflito, setConflito] = useState<EstadoConflito | null>(null)
  const [tentativaCarregamento, setTentativaCarregamento] = useState(0)
  useAvisoSaida(salvando || campos.some((campo) =>
    (valoresTexto[campo.nome] ?? '') !== formatarValorEdicao(valoresEsperados[campo.nome]),
  ))

  const dialogRef = useRef<HTMLDivElement | null>(null)
  const inputsRefs = useRef<Map<string, HTMLInputElement>>(new Map())

  useEffect(() => {
    const controller = new AbortController()
    let ativo = true

    async function carregarCampos() {
      setCarregando(true)
      setErroCarregamento(null)
      setErroGeral(null)
      setErrosCampos({})
      setConflito(null)
      setCampos([])

      const params = new URLSearchParams()
      acao.campos.forEach((campo) => params.append('campos', campo))
      const url = `${acao.url}?${params.toString()}`

      try {
        const resp = await fetch(url, {
          method: 'GET',
          credentials: 'same-origin',
          headers: { Accept: 'application/json' },
          signal: controller.signal,
        })
        if (!ativo) return

        const data = await lerJsonTolerante(resp)
        if (!ativo) return

        if (resp.status === 409) {
          const mat = data?.material as { id?: number; nome?: string; codigo?: string } | undefined
          if (mat && typeof mat.nome === 'string') {
            setMaterialInfo({
              id: Number(mat.id ?? acao.material_id),
              nome: mat.nome,
              codigo: String(mat.codigo ?? ''),
            })
          }
          setConflito({
            mensagem:
              (typeof data?.erro === 'string' && data.erro) ||
              'Os parâmetros deste material já foram preenchidos no cadastro. Atualize as pendências.',
            valoresAtuais:
              data?.valores_atuais && typeof data.valores_atuais === 'object'
                ? (data.valores_atuais as Record<string, string | null>)
                : {},
          })
          return
        }

        if (resp.status === 401) {
          setErroCarregamento('Sua sessão expirou. Faça login novamente para continuar.')
          return
        }

        if (resp.status === 403) {
          setErroCarregamento(
            (typeof data?.erro === 'string' && data.erro) ||
              'Você não tem permissão para completar parâmetros de materiais.',
          )
          return
        }

        if (resp.status === 404) {
          setErroCarregamento(
            (typeof data?.erro === 'string' && data.erro) ||
              'O material selecionado não foi encontrado no cadastro.',
          )
          return
        }

        if (!resp.ok || !data || !Array.isArray(data.campos)) {
          setErroCarregamento(
            (typeof data?.erro === 'string' && data.erro) ||
              'Não foi possível carregar os parâmetros atuais do material.',
          )
          return
        }

        const resposta = data as unknown as ParametroMaterialRespostaGet
        setMaterialInfo(resposta.material)
        setCampos(resposta.campos)

        const iniciaisTexto: Record<string, string> = {}
        const iniciaisEsperados: Record<string, string | null> = {}
        for (const campo of resposta.campos) {
          iniciaisEsperados[campo.nome] = campo.valor
          iniciaisTexto[campo.nome] = formatarValorEdicao(campo.valor)
        }
        setValoresTexto(iniciaisTexto)
        setValoresEsperados(iniciaisEsperados)
      } catch (err) {
        if (!ativo || (err instanceof DOMException && err.name === 'AbortError')) return
        setErroCarregamento('Falha de rede ao consultar os parâmetros atuais do material.')
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    carregarCampos()

    return () => {
      ativo = false
      controller.abort()
    }
  }, [acao.url, acao.material_id, camposKey, tentativaCarregamento])

  useEffect(() => {
    if (carregando || erroCarregamento || conflito || campos.length === 0) return
    const primeiroNome = campos[0]?.nome
    if (!primeiroNome) return
    const id = window.requestAnimationFrame(() => {
      inputsRefs.current.get(primeiroNome)?.focus()
    })
    return () => window.cancelAnimationFrame(id)
  }, [carregando, erroCarregamento, conflito, campos])

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        if (!salvando && !atualizandoPendencias) {
          event.preventDefault()
          onFechar()
        }
        return
      }

      if (event.key === 'Tab') {
        const focaveis = obterElementosFocaveis(dialogRef.current)
        if (focaveis.length === 0) {
          event.preventDefault()
          return
        }
        const primeiro = focaveis[0]
        const ultimo = focaveis[focaveis.length - 1]
        const ativo = document.activeElement as HTMLElement | null

        if (event.shiftKey) {
          if (!ativo || ativo === primeiro || !dialogRef.current?.contains(ativo)) {
            event.preventDefault()
            ultimo.focus()
          }
        } else if (!ativo || ativo === ultimo || !dialogRef.current?.contains(ativo)) {
          event.preventDefault()
          primeiro.focus()
        }
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [salvando, atualizandoPendencias, onFechar])

  function validarCamposLocalmente(): Record<string, string> {
    const erros: Record<string, string> = {}
    for (const campo of campos) {
      const texto = (valoresTexto[campo.nome] ?? '').trim()
      if (!texto) {
        erros[campo.nome] = 'Informe um valor maior que zero.'
        continue
      }
      if (!REGEX_DECIMAL_LOCAL.test(texto)) {
        erros[campo.nome] =
          'Informe um número decimal válido (use vírgula ou ponto, sem separador de milhar).'
        continue
      }
      const numerico = Number(texto.replace(',', '.'))
      if (!Number.isFinite(numerico) || numerico <= 0) {
        erros[campo.nome] = 'Informe um valor maior que zero.'
      }
    }
    return erros
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    if (salvando || carregando || Boolean(erroCarregamento) || Boolean(conflito)) return

    setErroGeral(null)
    const errosLocais = validarCamposLocalmente()
    if (Object.keys(errosLocais).length > 0) {
      setErrosCampos(errosLocais)
      setErroGeral('Corrija os campos destacados antes de salvar.')
      const primeiroInvalido = campos.find((c) => Boolean(errosLocais[c.nome]))
      if (primeiroInvalido) {
        inputsRefs.current.get(primeiroInvalido.nome)?.focus()
      }
      return
    }

    setErrosCampos({})
    setSalvando(true)
    try {
      const valoresEnviar: Record<string, string> = {}
      const esperadosEnviar: Record<string, string | null> = {}
      for (const campo of campos) {
        valoresEnviar[campo.nome] = (valoresTexto[campo.nome] ?? '').trim()
        esperadosEnviar[campo.nome] = valoresEsperados[campo.nome] ?? null
      }

      const resp = await fetch(acao.url, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'X-CSRFToken': csrfToken,
        },
        body: JSON.stringify({
          valores: valoresEnviar,
          valores_esperados: esperadosEnviar,
        }),
      })

      const data = await lerJsonTolerante(resp)

      if (resp.status === 409) {
        setConflito({
          mensagem:
            (typeof data?.erro === 'string' && data.erro) ||
            'Os parâmetros deste material mudaram no cadastro desde o carregamento. Atualize as pendências.',
          valoresAtuais:
            data?.valores_atuais && typeof data.valores_atuais === 'object'
              ? (data.valores_atuais as Record<string, string | null>)
              : {},
        })
        return
      }

      if (resp.status === 400) {
        const errosResp: Record<string, string> = {}
        if (data?.erros_campos && typeof data.erros_campos === 'object') {
          Object.entries(data.erros_campos as Record<string, unknown>).forEach(([k, v]) => {
            if (typeof v === 'string') errosResp[k] = v
          })
        }
        setErrosCampos(errosResp)
        setErroGeral(
          (typeof data?.erro === 'string' && data.erro) ||
            'Não foi possível validar os valores informados.',
        )
        const primeiroInvalido = campos.find((c) => Boolean(errosResp[c.nome]))
        if (primeiroInvalido) {
          inputsRefs.current.get(primeiroInvalido.nome)?.focus()
        }
        return
      }

      if (resp.status === 401) {
        setErroGeral('Sua sessão expirou. Recarregue a página e faça login novamente.')
        return
      }

      if (resp.status === 403) {
        setErroGeral(
          (typeof data?.erro === 'string' && data.erro) ||
            'Permissão negada ou token de segurança (CSRF) inválido. Recarregue a página e tente novamente.',
        )
        return
      }

      if (resp.status === 404) {
        setErroGeral(
          (typeof data?.erro === 'string' && data.erro) ||
            'O material selecionado não foi encontrado no cadastro.',
        )
        return
      }

      if (!resp.ok || data?.salvo !== true) {
        setErroGeral(
          (typeof data?.erro === 'string' && data.erro) ||
            'Não foi possível salvar os parâmetros do material.',
        )
        return
      }

      await onSalvoComSucesso()
    } catch {
      setErroGeral('Falha de rede ao salvar os parâmetros. Nenhum dado foi perdido; tente novamente.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleAtualizarPendencias() {
    if (atualizandoPendencias || salvando) return
    setAtualizandoPendencias(true)
    try {
      await onAtualizarPendencias()
    } finally {
      setAtualizandoPendencias(false)
    }
  }

  const rotulosPorCampo = new Map(campos.map((c) => [c.nome, `${c.rotulo} (${c.unidade})`]))

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-[1px]"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !salvando && !atualizandoPendencias) {
          onFechar()
        }
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-completar-material-titulo"
        className="flex max-h-[90vh] w-full max-w-lg flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
      >
        {/* Cabeçalho */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 bg-slate-50 px-5 py-4">
          <div className="min-w-0">
            <h2
              id="modal-completar-material-titulo"
              className="text-base font-bold text-slate-900"
            >
              Completar cadastro do material
            </h2>
            <p className="mt-0.5 text-xs text-slate-600">
              Preencha apenas os parâmetros técnicos pendentes para liberar o cálculo.
            </p>
          </div>
          <button
            type="button"
            disabled={salvando || atualizandoPendencias}
            onClick={onFechar}
            aria-label="Fechar modal"
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-200 hover:text-slate-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Corpo rolável */}
        <div className="space-y-4 overflow-y-auto px-5 py-4">
          {/* Contexto do material e aplicação */}
          <dl className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs sm:grid-cols-2">
            <div>
              <dt className="font-semibold uppercase tracking-wide text-[10px] text-slate-500">
                Código
              </dt>
              <dd className="mt-0.5 font-mono font-semibold text-slate-800">
                {materialInfo.codigo || 'Sem código'}
              </dd>
            </div>
            <div>
              <dt className="font-semibold uppercase tracking-wide text-[10px] text-slate-500">
                Lado
              </dt>
              <dd className="mt-0.5 font-semibold text-slate-800">{pendencia.lado}</dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="font-semibold uppercase tracking-wide text-[10px] text-slate-500">
                Material
              </dt>
              <dd className="mt-0.5 font-semibold text-slate-900">{materialInfo.nome}</dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="font-semibold uppercase tracking-wide text-[10px] text-slate-500">
                Aplicação
              </dt>
              <dd className="mt-0.5 text-slate-800">{pendencia.item}</dd>
            </div>
          </dl>

          {/* Aviso de cadastro compartilhado */}
          <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <p className="font-medium">
              Esta alteração atualiza o cadastro do material em todos os projetos que o utilizam.
            </p>
          </div>

          {carregando ? (
            <div className="flex items-center justify-center gap-2 py-8 text-xs font-semibold text-slate-600">
              <Loader2 className="h-4 w-4 animate-spin text-amber-600" />
              Carregando parâmetros atuais do material...
            </div>
          ) : conflito ? (
            <div className="space-y-3 rounded-xl border border-amber-300 bg-amber-50/70 p-4 text-xs text-amber-950">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <p className="font-semibold">{conflito.mensagem}</p>
              </div>
              {Object.keys(conflito.valoresAtuais).length > 0 && (
                <div className="rounded-lg border border-amber-200 bg-white p-3">
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Valores atuais no cadastro
                  </div>
                  <dl className="space-y-1">
                    {Object.entries(conflito.valoresAtuais).map(([campo, valor]) => (
                      <div key={campo} className="flex items-center justify-between gap-2">
                        <dt className="text-slate-600">
                          {rotulosPorCampo.get(campo) || campo}
                        </dt>
                        <dd className="font-mono font-semibold text-slate-900">
                          {formatarValorAtualParaExibicao(valor)}
                        </dd>
                      </div>
                    ))}
                  </dl>
                </div>
              )}
              <div className="flex flex-wrap justify-end gap-2 pt-1">
                <button
                  type="button"
                  disabled={atualizandoPendencias}
                  onClick={onFechar}
                  className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  Cancelar
                </button>
                <button
                  type="button"
                  disabled={atualizandoPendencias}
                  onClick={handleAtualizarPendencias}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-amber-700 disabled:opacity-60"
                >
                  {atualizandoPendencias ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <RefreshCw className="h-3.5 w-3.5" />
                  )}
                  Atualizar pendências
                </button>
              </div>
            </div>
          ) : erroCarregamento ? (
            <div className="space-y-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-900">
              <div className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <p className="font-medium">{erroCarregamento}</p>
              </div>
              <div className="flex flex-wrap justify-end gap-2">
                <button
                  type="button"
                  onClick={onFechar}
                  className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  Cancelar
                </button>
                <button
                  type="button"
                  onClick={() => setTentativaCarregamento((v) => v + 1)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-800 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-900"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Tentar novamente
                </button>
              </div>
            </div>
          ) : (
            <form id="form-completar-parametros-material" onSubmit={handleSubmit} noValidate className="space-y-3.5">
              {erroGeral && (
                <div
                  role="alert"
                  className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-900"
                >
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                  <span>{erroGeral}</span>
                </div>
              )}

              {campos.map((campo) => {
                const inputId = `param-material-${campo.nome}`
                const erroId = `param-material-erro-${campo.nome}`
                const erro = errosCampos[campo.nome]
                return (
                  <div key={campo.nome}>
                    <label
                      htmlFor={inputId}
                      className="mb-1 flex items-center justify-between gap-2 text-xs font-semibold text-slate-800"
                    >
                      <span>{campo.rotulo}</span>
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-bold text-slate-700">
                        {campo.unidade}
                      </span>
                    </label>
                    <input
                      ref={(el) => {
                        if (el) inputsRefs.current.set(campo.nome, el)
                        else inputsRefs.current.delete(campo.nome)
                      }}
                      id={inputId}
                      name={campo.nome}
                      type="text"
                      inputMode="decimal"
                      autoComplete="off"
                      disabled={salvando}
                      value={valoresTexto[campo.nome] ?? ''}
                      onChange={(e) => {
                        const novoTexto = e.target.value
                        setValoresTexto((prev) => ({ ...prev, [campo.nome]: novoTexto }))
                        if (errosCampos[campo.nome]) {
                          setErrosCampos((prev) => {
                            const copia = { ...prev }
                            delete copia[campo.nome]
                            return copia
                          })
                        }
                      }}
                      aria-invalid={Boolean(erro)}
                      aria-describedby={erro ? erroId : undefined}
                      placeholder={`Ex.: ${campo.unidade === 'm' ? '50,00' : '25,0'}`}
                      className={`w-full rounded-xl border px-3 py-2 text-sm text-slate-900 transition focus:bg-white focus:outline-none focus:ring-2 ${
                        erro
                          ? 'border-rose-400 bg-rose-50/40 focus:border-rose-500 focus:ring-rose-500/20'
                          : 'border-slate-300 bg-slate-50 focus:border-amber-500 focus:ring-amber-500/20'
                      }`}
                    />
                    {erro ? (
                      <p id={erroId} className="mt-1 text-[11px] font-medium text-rose-700">
                        {erro}
                      </p>
                    ) : (
                      <p className="mt-1 text-[11px] text-slate-500">
                        Até {campo.casas_decimais} casas decimais ({campo.unidade}). Aceita vírgula ou ponto.
                      </p>
                    )}
                  </div>
                )
              })}
            </form>
          )}
        </div>

        {/* Rodapé (exibido no fluxo normal de edição) */}
        {!carregando && !erroCarregamento && !conflito && (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3.5">
            <button
              type="button"
              disabled={salvando}
              onClick={onFechar}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              form="form-completar-parametros-material"
              disabled={salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 shadow-xs transition hover:bg-amber-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {salvando ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Save className="h-3.5 w-3.5" />
              )}
              Salvar e recalcular
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
