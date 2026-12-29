import { useState } from 'react'
import { ChevronDown, ChevronRight, Eye, Layers, Package, Pencil } from 'lucide-react'
import type { GrupoModeloCatalogo } from '../../hooks/catalogo/useMateriaisCatalogo'

const currencyFmt = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
})

interface AgrupamentoModeloCatalogoProps {
  grupos: GrupoModeloCatalogo[]
  temFiltroAtivo: boolean
  onLimparFiltros: () => void
  onAbrirPainel: (url: string) => void
}

export function AgrupamentoModeloCatalogo({
  grupos,
  temFiltroAtivo,
  onLimparFiltros,
  onAbrirPainel,
}: AgrupamentoModeloCatalogoProps) {
  const [recolhidos, setRecolhidos] = useState<Set<string>>(() => new Set())

  function toggleGrupo(chave: string) {
    setRecolhidos((prev) => {
      const next = new Set(prev)
      if (next.has(chave)) next.delete(chave)
      else next.add(chave)
      return next
    })
  }

  if (grupos.length === 0) {
    return (
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white px-6 py-16 text-center shadow-sm">
        <Package className="mx-auto h-10 w-10 text-slate-300" />
        <h3 className="mt-3 text-base font-semibold text-slate-800">
          Nenhum material encontrado
        </h3>
        <p className="mt-1 text-sm text-slate-500">
          {temFiltroAtivo
            ? 'Nenhum material corresponde aos filtros aplicados.'
            : 'Cadastre o primeiro material clicando em "Novo Material".'}
        </p>
        {temFiltroAtivo && (
          <button
            type="button"
            onClick={onLimparFiltros}
            className="mt-4 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Limpar filtros
          </button>
        )}
      </section>
    )
  }

  return (
    <div className="space-y-3">
      {grupos.map((grupo) => {
        const aberto = !recolhidos.has(grupo.chave)
        const multiTipos = grupo.tiposDistintos.length > 1
        return (
          <section
            key={grupo.chave}
            className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
          >
            <button
              type="button"
              onClick={() => toggleGrupo(grupo.chave)}
              className="flex w-full items-center justify-between gap-3 bg-slate-50/90 px-4 py-3 text-left transition hover:bg-slate-100/80"
            >
              <div className="flex min-w-0 items-center gap-2.5">
                {aberto ? (
                  <ChevronDown className="h-4 w-4 shrink-0 text-slate-500" />
                ) : (
                  <ChevronRight className="h-4 w-4 shrink-0 text-slate-500" />
                )}
                <Layers
                  className={`h-4 w-4 shrink-0 ${
                    grupo.familia_id ? 'text-rose-600' : 'text-slate-400'
                  }`}
                />
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="truncate text-sm font-bold text-slate-900">
                      {grupo.titulo}
                    </span>
                    {grupo.identificador && (
                      <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
                        {grupo.identificador}
                      </span>
                    )}
                    {multiTipos && (
                      <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700 ring-1 ring-indigo-200">
                        {grupo.tiposDistintos.length} categorias
                      </span>
                    )}
                  </div>
                </div>
              </div>
              <span className="shrink-0 rounded-full bg-white px-2.5 py-0.5 text-xs font-bold text-slate-700 ring-1 ring-slate-200">
                {grupo.itens.length} {grupo.itens.length === 1 ? 'variante' : 'variantes'}
              </span>
            </button>

            {aberto && (
              <div className="divide-y divide-slate-100">
                {grupo.itens.map((m) => (
                  <div
                    key={m.id}
                    onClick={() => onAbrirPainel(m.painel_url)}
                    className={`flex cursor-pointer flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-sm transition hover:bg-rose-50/40 ${
                      !m.ativo ? 'bg-slate-50/70 opacity-65' : ''
                    }`}
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        {m.codigo_material && (
                          <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                            {m.codigo_material}
                          </span>
                        )}
                        <span className="font-semibold text-slate-900">{m.nome}</span>
                        <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[11px] font-semibold text-blue-700 ring-1 ring-blue-200/70">
                          {m.tipo_display}
                        </span>
                        {!m.ativo && (
                          <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                            Inativo
                          </span>
                        )}
                      </div>
                      {m.resumo_tecnico && (
                        <div className="mt-0.5 truncate text-xs text-slate-500">
                          {m.resumo_tecnico}
                        </div>
                      )}
                    </div>

                    <div
                      className="flex shrink-0 items-center gap-3"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <div className="text-right text-xs">
                        <div className="font-semibold text-slate-800">
                          {m.preco !== null ? currencyFmt.format(m.preco) : '—'}
                          {m.preco !== null && m.unidade_preco ? ` / ${m.unidade_preco}` : ''}
                        </div>
                        {m.fornecedor_nome && (
                          <div className="text-[11px] text-slate-400">{m.fornecedor_nome}</div>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => onAbrirPainel(m.painel_url)}
                        className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                        title="Visualizar"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => onAbrirPainel(m.editar_painel_url)}
                        className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-700"
                        title="Editar"
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )
      })}
    </div>
  )
}
