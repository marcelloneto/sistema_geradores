import { useEffect, useId, useMemo, useRef, useState } from 'react'
import { ChevronDown, Ruler, X } from 'lucide-react'
import { filtrarEOrdenarOpcoesLocais } from './buscaMaterial'
import { SelecionarMaterialModal } from './SelecionarMaterialModal'
import type { CriterioMedidaProjeto, OpcaoMaterialSelecao } from './types'

export interface SeletorMaterialProps {
  id?: string
  label?: string
  aplicacaoLabel?: string
  ladoLabel?: string
  valor: string
  valorVazio?: string
  placeholder?: string
  opcoes: OpcaoMaterialSelecao[]
  valorAtualExtra?: OpcaoMaterialSelecao | null
  contexto?: string
  aplicacao?: string
  processo?: string
  apiSelecaoUrl?: string
  suportaBuscaMedidas?: boolean
  tipoFitaIsolante?: string
  criteriosProjeto?: CriterioMedidaProjeto[]
  disabled?: boolean
  compact?: boolean
  exibirSelecaoCompleta?: boolean
  onChange: (novoValor: string, opcao?: OpcaoMaterialSelecao | null) => void
  onAbrirBuscaMedidas?: () => void
}

export function SeletorMaterial({
  id,
  label,
  aplicacaoLabel,
  ladoLabel,
  valor,
  valorVazio = '',
  placeholder = 'Buscar por nome, código ou medidas...',
  opcoes,
  valorAtualExtra,
  contexto,
  aplicacao,
  processo,
  apiSelecaoUrl,
  suportaBuscaMedidas = false,
  tipoFitaIsolante,
  criteriosProjeto,
  disabled = false,
  compact = false,
  exibirSelecaoCompleta = false,
  onChange,
  onAbrirBuscaMedidas,
}: SeletorMaterialProps) {
  const idGerado = useId()
  const idCampo = id ?? idGerado
  const [aberto, setAberto] = useState(false)
  const [termo, setTermo] = useState('')
  const [indiceAtivo, setIndiceAtivo] = useState(0)
  const [modalAberto, setModalAberto] = useState(false)
  const [opcaoConfirmadaRemota, setOpcaoConfirmadaRemota] = useState<OpcaoMaterialSelecao | null>(null)

  const wrapperRef = useRef<HTMLDivElement | null>(null)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const botaoMedidasRef = useRef<HTMLButtonElement | null>(null)

  const valorEhVazio = valor === '' || valor === valorVazio || valor === '-1'

  const opcaoAtual = useMemo(() => {
    if (valorEhVazio) return null
    const idNum = Number(valor)
    const daLista = opcoes.find((o) => o.id === idNum)
    if (daLista) return daLista
    if (opcaoConfirmadaRemota && opcaoConfirmadaRemota.id === idNum) return opcaoConfirmadaRemota
    if (valorAtualExtra && valorAtualExtra.id === idNum) return valorAtualExtra
    return null
  }, [valor, valorEhVazio, opcoes, opcaoConfirmadaRemota, valorAtualExtra])

  const textoExibicaoAtual = useMemo(() => {
    if (!opcaoAtual) return ''
    const base = opcaoAtual.codigo ? `[${opcaoAtual.codigo}] ${opcaoAtual.nome}` : opcaoAtual.nome
    return opcaoAtual.ativo === false ? `${base} (Inativo — seleção atual)` : base
  }, [opcaoAtual])

  const opcoesFiltradas = useMemo(() => {
    const base = tipoFitaIsolante
      ? opcoes.filter((o) => (o.tipo_fita_isolante || '') === tipoFitaIsolante)
      : opcoes
    return filtrarEOrdenarOpcoesLocais(base, termo, true)
  }, [opcoes, termo, tipoFitaIsolante])

  useEffect(() => {
    if (!aberto) {
      setTermo('')
      setIndiceAtivo(0)
    }
  }, [aberto])

  useEffect(() => {
    if (indiceAtivo >= opcoesFiltradas.length) {
      setIndiceAtivo(Math.max(0, opcoesFiltradas.length - 1))
    }
  }, [opcoesFiltradas.length, indiceAtivo])

  useEffect(() => {
    if (!aberto) return
    function handleOutside(event: MouseEvent) {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        setAberto(false)
      }
    }
    document.addEventListener('mousedown', handleOutside)
    return () => document.removeEventListener('mousedown', handleOutside)
  }, [aberto])

  function confirmarOpcao(op: OpcaoMaterialSelecao) {
    setOpcaoConfirmadaRemota(op)
    onChange(String(op.id), op)
    setAberto(false)
  }

  function limparSelecao() {
    setOpcaoConfirmadaRemota(null)
    onChange(valorVazio, null)
    setAberto(false)
    inputRef.current?.focus()
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Escape') {
      event.preventDefault()
      setAberto(false)
      return
    }
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      if (!aberto) {
        setAberto(true)
        setIndiceAtivo(0)
        return
      }
      if (opcoesFiltradas.length > 0) {
        setIndiceAtivo((prev) => (prev + 1) % Math.min(opcoesFiltradas.length, 50))
      }
      return
    }
    if (event.key === 'ArrowUp') {
      event.preventDefault()
      if (!aberto) {
        setAberto(true)
        return
      }
      if (opcoesFiltradas.length > 0) {
        const len = Math.min(opcoesFiltradas.length, 50)
        setIndiceAtivo((prev) => (prev - 1 + len) % len)
      }
      return
    }
    if (event.key === 'Enter' && aberto) {
      event.preventDefault()
      const escolhida = opcoesFiltradas[indiceAtivo]
      if (escolhida) {
        confirmarOpcao(escolhida)
      }
    }
  }

  const podeBuscarPorMedidas = Boolean(
    suportaBuscaMedidas && ((contexto && apiSelecaoUrl) || onAbrirBuscaMedidas),
  )

  const mostrarSelecaoCompleta = exibirSelecaoCompleta && !aberto && Boolean(textoExibicaoAtual)
  const espacamentoCampo = compact ? 'px-2.5 py-1.5 text-xs' : 'px-3 py-2 text-sm'

  return (
    <div ref={wrapperRef} className={exibirSelecaoCompleta ? 'relative @container' : 'relative'}>
      {label && (
        <label htmlFor={idCampo} className="mb-1 block text-xs font-semibold text-slate-700">
          {label}
        </label>
      )}

      <div className={exibirSelecaoCompleta
        ? 'grid items-start gap-2 @min-[27rem]:grid-cols-[minmax(0,1fr)_auto]'
        : 'flex items-stretch gap-1.5'}>
        <div className={exibirSelecaoCompleta ? 'relative grid min-w-0' : 'relative min-w-0 flex-1'}>
          <input
            ref={inputRef}
            id={idCampo}
            type="text"
            role="combobox"
            aria-label={label || aplicacaoLabel}
            aria-controls={aberto ? idCampo + '-opcoes' : undefined}
            aria-expanded={aberto}
            aria-autocomplete="list"
            disabled={disabled}
            autoComplete="off"
            value={aberto ? termo : textoExibicaoAtual}
            placeholder={placeholder}
            onFocus={() => {
              if (!disabled) {
                setAberto(true)
                setTermo('')
              }
            }}
            onChange={(e) => {
              setTermo(e.target.value)
              if (!aberto) setAberto(true)
              setIndiceAtivo(0)
            }}
            onKeyDown={handleKeyDown}
            className={`w-full min-w-0 rounded-xl border border-slate-200 bg-white transition focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/20 disabled:cursor-not-allowed disabled:bg-slate-100 ${espacamentoCampo} ${exibirSelecaoCompleta ? 'col-start-1 row-start-1' : ''} ${mostrarSelecaoCompleta ? 'text-transparent! caret-transparent' : 'text-slate-900'} pr-14`}
          />
          {mostrarSelecaoCompleta && (
            <span aria-hidden="true"
              className={`pointer-events-none relative col-start-1 row-start-1 self-center wrap-anywhere border border-transparent text-slate-900 ${espacamentoCampo} pr-14`}>
              {textoExibicaoAtual}
            </span>
          )}

          <div className="absolute right-1.5 top-1/2 flex -translate-y-1/2 items-center gap-0.5">
            {!valorEhVazio && !disabled && (
              <button
                type="button"
                title="Limpar seleção"
                aria-label="Limpar seleção"
                onClick={limparSelecao}
                className="rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
            <button
              type="button"
              tabIndex={-1}
              disabled={disabled}
              aria-label="Abrir lista de materiais"
              onClick={() => {
                if (disabled) return
                setAberto((v) => !v)
                if (!aberto) inputRef.current?.focus()
              }}
              className="rounded-md p-1 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
            >
              <ChevronDown className={`h-3.5 w-3.5 transition-transform ${aberto ? 'rotate-180' : ''}`} />
            </button>
          </div>
        </div>

        {podeBuscarPorMedidas && (
          <button
            ref={botaoMedidasRef}
            type="button"
            disabled={disabled}
            onClick={() => {
              setAberto(false)
              if (onAbrirBuscaMedidas) {
                onAbrirBuscaMedidas()
              } else {
                setModalAberto(true)
              }
            }}
            title="Buscar por medidas"
            className={`inline-flex shrink-0 items-center gap-1 rounded-xl border border-amber-300 bg-amber-50 font-semibold text-amber-900 transition hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50 ${
              compact ? 'px-2 py-1.5 text-[11px]' : 'px-2.5 py-2 text-xs'
            } ${exibirSelecaoCompleta ? 'justify-self-start' : ''}`}
          >
            <Ruler className="h-3.5 w-3.5" />
            <span className={exibirSelecaoCompleta ? undefined : 'hidden sm:inline'}>Buscar por medidas</span>
          </button>
        )}
      </div>

      {/* Resumo discreto do valor atual */}
      {opcaoAtual && !aberto && (
        <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
          {opcaoAtual.ativo === false && (
            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
              Inativo — seleção atual
            </span>
          )}
          {opcaoAtual.resumo_curto && <span>{opcaoAtual.resumo_curto}</span>}
          {opcaoAtual.aptidao_status === 'apto' && (
            <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-800">
              Apto
            </span>
          )}
          {opcaoAtual.aptidao_status === 'inapto' && (
            <span
              title={opcaoAtual.aptidao_motivo}
              className="rounded bg-rose-100 px-1.5 py-0.5 text-[10px] font-semibold text-rose-800"
            >
              Inapto
            </span>
          )}
          {opcaoAtual.preco_fmt && (
            <span className="font-semibold text-emerald-700">({opcaoAtual.preco_fmt})</span>
          )}
        </div>
      )}

      {/* Dropdown de escolha direta */}
      {aberto && (
        <div
          id={idCampo + '-opcoes'}
          role="listbox"
          className="absolute left-0 right-0 top-full z-40 mt-1 max-h-64 overflow-y-auto rounded-xl border border-slate-300 bg-white shadow-xl"
        >
          {opcoesFiltradas.length === 0 ? (
            <div className="px-3 py-3 text-xs text-slate-500">
              Nenhum material ativo encontrado.
            </div>
          ) : (
            opcoesFiltradas.slice(0, 50).map((op, idx) => {
              const ativoItem = idx === indiceAtivo
              const selecionado = opcaoAtual?.id === op.id
              return (
                <button
                  key={op.id}
                  type="button"
                  role="option"
                  aria-selected={selecionado}
                  onMouseDown={(e) => {
                    e.preventDefault()
                    confirmarOpcao(op)
                  }}
                  className={`block w-full border-b border-slate-100 px-3 py-2 text-left text-xs last:border-b-0 ${
                    ativoItem ? 'bg-amber-50' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-1">
                    <span className="font-semibold text-slate-900">{op.nome}</span>
                    {op.preco_fmt && (
                      <span className="font-mono text-[11px] font-semibold text-emerald-700">
                        {op.preco_fmt}
                      </span>
                    )}
                  </div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                    {op.resumo_curto && <span className="text-slate-700">{op.resumo_curto}</span>}
                    {op.codigo && (
                      <span className="rounded bg-slate-100 px-1 py-0.2 font-mono text-[10px] text-slate-700">
                        {op.codigo}
                      </span>
                    )}
                    {op.categoria_label && <span>· {op.categoria_label}</span>}
                    {op.referencia && <span>· {op.referencia}</span>}
                  </div>
                </button>
              )
            })
          )}
        </div>
      )}

      {/* Modal standalone Buscar por medidas */}
      {modalAberto && contexto && apiSelecaoUrl && (
        <SelecionarMaterialModal
          aberto={modalAberto}
          apiUrl={apiSelecaoUrl}
          contexto={contexto}
          aplicacao={aplicacao}
          processo={processo}
          aplicacaoLabel={aplicacaoLabel || label || 'Material'}
          ladoLabel={ladoLabel}
          atualId={valorEhVazio ? null : valor}
          valorAtualLocal={opcaoAtual}
          tipoFitaIsolante={tipoFitaIsolante}
          criteriosProjeto={criteriosProjeto}
          onConfirmar={(op) => {
            confirmarOpcao(op)
            setModalAberto(false)
            window.requestAnimationFrame(() => botaoMedidasRef.current?.focus())
          }}
          onFechar={() => {
            setModalAberto(false)
            window.requestAnimationFrame(() => botaoMedidasRef.current?.focus())
          }}
        />
      )}
    </div>
  )
}
