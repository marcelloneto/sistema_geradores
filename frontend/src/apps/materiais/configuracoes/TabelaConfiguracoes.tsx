import { CheckCircle2, Loader2, Pencil, Power, Trash2 } from 'lucide-react'
import {
  fmtNum,
  type AbaId,
  type BitolaItem,
  type LigaItem,
  type NormaItem,
  type OpcaoItem,
  type RegraItem,
} from './types'

interface TabelaConfiguracoesProps {
  abaAtiva: AbaId
  carregando: boolean
  erroCarga: string | null
  itensFiltrados: Array<BitolaItem | LigaItem | NormaItem | OpcaoItem | RegraItem>
  podeEditar: boolean
  mapaLabelFormato: Record<string, string>
  mapaLabelGrupoOpcao: Record<string, string>
  confirmExcluirId: number | null
  onAbrirEdicao: (item: Record<string, unknown>) => void
  onToggleAtivo: (id: number) => void
  onSolicitarExclusao: (id: number) => void
  onConfirmarExclusao: (id: number) => void
}

export function TabelaConfiguracoes({
  abaAtiva,
  carregando,
  erroCarga,
  itensFiltrados,
  podeEditar,
  mapaLabelFormato,
  mapaLabelGrupoOpcao,
  confirmExcluirId,
  onAbrirEdicao,
  onToggleAtivo,
  onSolicitarExclusao,
  onConfirmarExclusao,
}: TabelaConfiguracoesProps) {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      {carregando ? (
        <div className="flex h-48 flex-col items-center justify-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin text-rose-600" />
          <span className="mt-2 text-xs font-medium">Carregando configurações...</span>
        </div>
      ) : erroCarga ? (
        <div className="p-6 text-center text-xs font-semibold text-rose-600">{erroCarga}</div>
      ) : itensFiltrados.length === 0 ? (
        <div className="p-10 text-center text-xs text-slate-400">
          Nenhum registro encontrado para os filtros aplicados.
        </div>
      ) : (
        <table className="w-full divide-y divide-slate-200 text-left text-xs">
          <thead className="sticky top-0 z-10 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              {abaAtiva.startsWith('bitola_') && (
                <>
                  <th className="px-4 py-2.5">Rótulo Comercial</th>
                  {abaAtiva === 'bitola_cantoneira' && <th className="px-3 py-2.5">Abas</th>}
                  {abaAtiva === 'bitola_tubo_perfil' && <th className="px-3 py-2.5">Formato</th>}
                  <th className="px-3 py-2.5">Dimensões (mm)</th>
                </>
              )}
              {abaAtiva === 'ligas' && (
                <>
                  <th className="px-4 py-2.5">Código</th>
                  <th className="px-3 py-2.5">Nome</th>
                  <th className="px-3 py-2.5">Sigla</th>
                  <th className="px-3 py-2.5 text-right">Densidade (kg/m³)</th>
                </>
              )}
              {abaAtiva === 'normas' && (
                <>
                  <th className="px-4 py-2.5">Código</th>
                  <th className="px-3 py-2.5">Órgão</th>
                  <th className="px-3 py-2.5">Prefixo</th>
                  <th className="px-3 py-2.5">Descrição</th>
                </>
              )}
              {abaAtiva === 'opcoes' && (
                <>
                  <th className="px-4 py-2.5">Grupo</th>
                  <th className="px-3 py-2.5">Nome / Valor</th>
                  <th className="px-3 py-2.5">Código</th>
                </>
              )}
              {abaAtiva === 'regras' && (
                <>
                  <th className="px-4 py-2.5">Prefixo</th>
                  <th className="px-3 py-2.5">Tipo / Subtipo</th>
                  <th className="px-3 py-2.5">Palavras-chave</th>
                </>
              )}
              <th className="px-3 py-2.5">Status</th>
              {podeEditar && <th className="px-4 py-2.5 text-right">Ações</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {itensFiltrados.map((raw) => {
              const item = raw as unknown as Record<string, unknown> & {
                id: number
                ativo: boolean
              }
              const b = raw as BitolaItem
              const l = raw as LigaItem
              const n = raw as NormaItem
              const o = raw as OpcaoItem
              const r = raw as RegraItem

              let dimStr = '—'
              if (abaAtiva === 'bitola_chapa') {
                dimStr = `Esp. ${fmtNum(b.espessura_mm)} mm`
              } else if (abaAtiva === 'bitola_barra_chata') {
                dimStr = `${fmtNum(b.largura_mm)} × ${fmtNum(b.espessura_mm)} mm`
              } else if (abaAtiva === 'bitola_cantoneira') {
                dimStr =
                  b.tipo_abas === 'desiguais'
                    ? `${fmtNum(b.largura_mm)} × ${fmtNum(b.aba_b_mm)} × ${fmtNum(b.espessura_mm)} mm`
                    : `${fmtNum(b.largura_mm)} × ${fmtNum(b.espessura_mm)} mm`
              } else if (abaAtiva === 'bitola_tubo_perfil') {
                const partes: string[] = []
                if (b.diametro_externo_mm) partes.push(`Ø ${fmtNum(b.diametro_externo_mm)}`)
                if (b.altura_mm) partes.push(`H ${fmtNum(b.altura_mm)}`)
                if (b.largura_mm) partes.push(`L ${fmtNum(b.largura_mm)}`)
                if (b.espessura_mm) partes.push(`t ${fmtNum(b.espessura_mm)}`)
                dimStr = partes.length ? `${partes.join(' × ')} mm` : '—'
              }

              return (
                <tr
                  key={item.id}
                  className={`hover:bg-slate-50/90 ${!item.ativo ? 'bg-slate-50/70 opacity-60' : ''}`}
                >
                  {abaAtiva.startsWith('bitola_') && (
                    <>
                      <td className="px-4 py-2 font-semibold text-slate-900">{b.rotulo}</td>
                      {abaAtiva === 'bitola_cantoneira' && (
                        <td className="px-3 py-2 text-slate-600">
                          {b.tipo_abas === 'desiguais' ? 'Desiguais' : 'Iguais'}
                        </td>
                      )}
                      {abaAtiva === 'bitola_tubo_perfil' && (
                        <td className="px-3 py-2 text-slate-600">
                          {mapaLabelFormato[b.formato] || b.formato || '—'}
                        </td>
                      )}
                      <td className="px-3 py-2 font-mono text-slate-600">{dimStr}</td>
                    </>
                  )}
                  {abaAtiva === 'ligas' && (
                    <>
                      <td className="px-4 py-2 font-mono font-semibold text-slate-900">
                        {l.codigo}
                      </td>
                      <td className="px-3 py-2 text-slate-700">{l.nome}</td>
                      <td className="px-3 py-2 font-mono text-slate-500">{l.sigla_codigo}</td>
                      <td className="px-3 py-2 text-right font-mono text-slate-700">
                        {fmtNum(l.densidade_kg_m3, 2)}
                      </td>
                    </>
                  )}
                  {abaAtiva === 'normas' && (
                    <>
                      <td className="px-4 py-2 font-mono font-semibold text-slate-900">
                        {n.codigo}
                      </td>
                      <td className="px-3 py-2 text-slate-600">{n.orgao}</td>
                      <td className="px-3 py-2 font-mono text-slate-500">
                        {n.prefixo_codigo || '—'}
                      </td>
                      <td className="max-w-[260px] truncate px-3 py-2 text-slate-600">
                        {n.descricao || '—'}
                      </td>
                    </>
                  )}
                  {abaAtiva === 'opcoes' && (
                    <>
                      <td className="px-4 py-2 text-slate-600">
                        {mapaLabelGrupoOpcao[o.grupo] || o.grupo}
                      </td>
                      <td className="px-3 py-2 font-semibold text-slate-900">{o.nome}</td>
                      <td className="px-3 py-2 font-mono text-slate-500">{o.codigo}</td>
                    </>
                  )}
                  {abaAtiva === 'regras' && (
                    <>
                      <td className="px-4 py-2 font-mono font-semibold text-slate-900">
                        {r.prefixo}
                      </td>
                      <td className="px-3 py-2 text-slate-700">
                        {r.tipo_material}
                        {r.subtipo ? ` / ${r.subtipo}` : ''}
                      </td>
                      <td className="max-w-[260px] truncate px-3 py-2 text-slate-500">
                        {r.palavras_chave || r.descricao || '—'}
                      </td>
                    </>
                  )}
                  <td className="px-3 py-2">
                    {item.ativo ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700 ring-1 ring-emerald-200">
                        <CheckCircle2 className="h-3 w-3" /> Ativo
                      </span>
                    ) : (
                      <span className="inline-flex rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-500 ring-1 ring-slate-200">
                        Inativo
                      </span>
                    )}
                  </td>
                  {podeEditar && (
                    <td className="whitespace-nowrap px-4 py-2 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => onAbrirEdicao(item)}
                          className="rounded-lg border border-slate-200 bg-white p-1 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                          title="Editar"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onToggleAtivo(item.id)}
                          className={`rounded-lg border p-1 transition ${
                            item.ativo
                              ? 'border-amber-200 bg-amber-50 text-amber-700 hover:bg-amber-100'
                              : 'border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                          }`}
                          title={item.ativo ? 'Inativar' : 'Ativar'}
                        >
                          <Power className="h-3.5 w-3.5" />
                        </button>
                        {confirmExcluirId === item.id ? (
                          <button
                            type="button"
                            onClick={() => onConfirmarExclusao(item.id)}
                            className="rounded-lg bg-rose-600 px-2 py-1 text-[10px] font-bold text-white hover:bg-rose-700"
                            title="Confirmar exclusão"
                          >
                            Confirmar?
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => onSolicitarExclusao(item.id)}
                            className="rounded-lg border border-slate-200 bg-white p-1 text-rose-600 hover:border-rose-300 hover:bg-rose-600 hover:text-white"
                            title="Excluir"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    </td>
                  )}
                </tr>
              )
            })}
          </tbody>
        </table>
      )}
    </div>
  )
}
