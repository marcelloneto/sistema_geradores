import { Check, Plus, Search, Settings, X } from 'lucide-react'
import { TabelaConfiguracoes } from './configuracoes/TabelaConfiguracoes'
import { BitolaFormFields } from './configuracoes/forms/BitolaFormFields'
import { LigaFormFields } from './configuracoes/forms/LigaFormFields'
import { NormaFormFields } from './configuracoes/forms/NormaFormFields'
import { OpcaoTecnicaFormFields } from './configuracoes/forms/OpcaoTecnicaFormFields'
import { RegraCodificacaoFormFields } from './configuracoes/forms/RegraCodificacaoFormFields'
import type { AbaId } from './configuracoes/types'
import { useConfiguracoesMateriais } from './configuracoes/useConfiguracoesMateriais'

interface Props {
  aberto: boolean
  onFechar: () => void
  apiUrl: string
  csrfToken: string
  onNotificar: (msg: { type: 'success' | 'error' | 'warning'; text: string }) => void
}

const ABAS_BITOLAS: Array<{ id: AbaId; label: string }> = [
  { id: 'bitola_chapa', label: 'Chapas Metálicas' },
  { id: 'bitola_barra_chata', label: 'Barras Chatas' },
  { id: 'bitola_cantoneira', label: 'Cantoneiras' },
  { id: 'bitola_tubo_perfil', label: 'Tubos / Perfis' },
]

const ABAS_GERAIS: Array<{ id: AbaId; label: string }> = [
  { id: 'ligas', label: 'Ligas Metálicas' },
  { id: 'normas', label: 'Normas Técnicas' },
  { id: 'opcoes', label: 'Opções Técnicas' },
  { id: 'regras', label: 'Regras de Codificação' },
]

const TITULO_ABA: Record<AbaId, string> = {
  bitola_chapa: 'Bitolas Comerciais — Chapas Metálicas',
  bitola_barra_chata: 'Bitolas Comerciais — Barras Chatas',
  bitola_cantoneira: 'Bitolas Comerciais — Cantoneiras',
  bitola_tubo_perfil: 'Bitolas Comerciais — Tubos, Perfis e Barras',
  ligas: 'Ligas Metálicas e Densidades',
  normas: 'Normas Técnicas (DIN / ISO / ABNT / ASTM)',
  opcoes: 'Opções Técnicas (Roscas, Substratos, Bases, Subtipos)',
  regras: 'Regras de Codificação e Leitura de PDF',
}

export function ConfiguracoesMateriaisModal({
  aberto,
  onFechar,
  apiUrl,
  csrfToken,
  onNotificar,
}: Props) {
  const cfg = useConfiguracoesMateriais({
    aberto,
    onFechar,
    apiUrl,
    csrfToken,
    onNotificar,
  })

  if (!aberto) return null

  const { dados, abaAtiva } = cfg

  return (
    <div
      className="fixed inset-0 z-[65] flex items-center justify-center bg-slate-900/65 p-3 backdrop-blur-[2px] sm:p-5"
      onClick={onFechar}
    >
      <div
        className="flex h-[88vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Cabeçalho do Modal */}
        <div className="flex items-center justify-between border-b border-slate-200 bg-slate-900 px-5 py-3.5 text-white">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-rose-500/20 text-rose-300">
              <Settings className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold leading-tight">Configurações do Catálogo de Materiais</h2>
              <p className="text-[11px] text-slate-300">
                Gerencie bitolas comerciais, ligas metálicas, normas técnicas, roscas e opções do banco de dados.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/10 hover:text-white"
            title="Fechar (Esc)"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Corpo com Abas Laterais + Conteúdo */}
        <div className="flex min-h-0 flex-1 flex-col md:flex-row">
          {/* Sidebar de Abas por Tipo */}
          <aside className="w-full shrink-0 overflow-y-auto border-b border-slate-200 bg-slate-50/90 p-3 md:w-60 md:border-b-0 md:border-r">
            <div className="mb-1.5 px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Bitolas por Tipo
            </div>
            <div className="mb-4 flex flex-row gap-1 overflow-x-auto pb-1 md:flex-col md:overflow-visible md:pb-0">
              {ABAS_BITOLAS.map((a) => {
                const ativo = abaAtiva === a.id
                return (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => cfg.selecionarAba(a.id)}
                    className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                      ativo
                        ? 'bg-rose-600 text-white shadow-xs'
                        : 'text-slate-700 hover:bg-slate-200/70'
                    }`}
                  >
                    <span className="truncate">{a.label}</span>
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                        ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                      }`}
                    >
                      {cfg.contadores[a.id]}
                    </span>
                  </button>
                )
              })}
            </div>

            <div className="mb-1.5 px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Tabelas Técnicas
            </div>
            <div className="flex flex-row gap-1 overflow-x-auto pb-1 md:flex-col md:overflow-visible md:pb-0">
              {ABAS_GERAIS.map((a) => {
                const ativo = abaAtiva === a.id
                return (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => cfg.selecionarAba(a.id)}
                    className={`flex shrink-0 items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs font-semibold transition ${
                      ativo
                        ? 'bg-rose-600 text-white shadow-xs'
                        : 'text-slate-700 hover:bg-slate-200/70'
                    }`}
                  >
                    <span className="truncate">{a.label}</span>
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                        ativo ? 'bg-white/20 text-white' : 'bg-slate-200/80 text-slate-600'
                      }`}
                    >
                      {cfg.contadores[a.id]}
                    </span>
                  </button>
                )
              })}
            </div>
          </aside>

          {/* Painel Direito */}
          <div className="flex min-h-0 flex-1 flex-col bg-white">
            {/* Barra de Ferramentas da Aba */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{TITULO_ABA[abaAtiva]}</h3>
                <span className="text-xs text-slate-500">
                  {cfg.itensFiltrados.length} registro(s) exibido(s)
                </span>
              </div>
              {dados?.pode_editar ? (
                <button
                  type="button"
                  onClick={cfg.abrirNovoFormulario}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-rose-700"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Adicionar Novo
                </button>
              ) : (
                <span className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-800">
                  Somente leitura — alterações restritas a superusuários
                </span>
              )}
            </div>

            {/* Filtros da Aba */}
            <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 bg-slate-50/70 px-5 py-2.5">
              <div className="relative min-w-[200px] flex-1">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  value={cfg.busca}
                  onChange={(e) => cfg.setBusca(e.target.value)}
                  placeholder="Filtrar nesta aba..."
                  className="w-full rounded-lg border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 focus:border-rose-500 focus:outline-none"
                />
              </div>

              {abaAtiva === 'bitola_cantoneira' && dados && (
                <select
                  value={cfg.subfiltro}
                  onChange={(e) => cfg.setSubfiltro(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-rose-500 focus:outline-none"
                >
                  <option value="">Todas as abas</option>
                  {dados.choices.tipos_abas.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              )}

              {abaAtiva === 'bitola_tubo_perfil' && dados && (
                <select
                  value={cfg.subfiltro}
                  onChange={(e) => cfg.setSubfiltro(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-rose-500 focus:outline-none"
                >
                  <option value="">Todos os formatos</option>
                  {dados.choices.formatos_tubo.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              )}

              {abaAtiva === 'normas' && dados && (
                <select
                  value={cfg.subfiltro}
                  onChange={(e) => cfg.setSubfiltro(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-rose-500 focus:outline-none"
                >
                  <option value="">Todos os órgãos</option>
                  {dados.choices.orgaos_norma.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              )}

              {abaAtiva === 'opcoes' && dados && (
                <select
                  value={cfg.subfiltro}
                  onChange={(e) => cfg.setSubfiltro(e.target.value)}
                  className="max-w-[240px] rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-rose-500 focus:outline-none"
                >
                  <option value="">Todos os grupos</option>
                  {dados.choices.grupos_opcoes.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              )}

              {abaAtiva === 'regras' && dados && (
                <select
                  value={cfg.subfiltro}
                  onChange={(e) => cfg.setSubfiltro(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-rose-500 focus:outline-none"
                >
                  <option value="">Todas as categorias LM</option>
                  {dados.choices.categorias_lm_regra.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              )}

              <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-slate-600">
                <input
                  type="checkbox"
                  checked={cfg.mostrarInativos}
                  onChange={(e) => cfg.setMostrarInativos(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-slate-300 accent-rose-600"
                />
                Mostrar inativos
              </label>
            </div>

            {/* Formulário Inline (Criar / Editar) */}
            {cfg.formAberto && dados && dados.pode_editar && (
              <form
                onSubmit={cfg.handleSalvarForm}
                className="border-b border-rose-200 bg-rose-50/40 px-5 py-3.5"
              >
                <div className="mb-2.5 flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wide text-rose-800">
                    {cfg.editId ? 'Editar Registro' : 'Novo Registro'}
                  </span>
                  <button
                    type="button"
                    onClick={cfg.fecharFormulario}
                    className="rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                {cfg.erroForm && (
                  <div className="mb-2.5 rounded-lg bg-rose-100 px-3 py-1.5 text-xs font-semibold text-rose-800">
                    {cfg.erroForm}
                  </div>
                )}

                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                  {abaAtiva.startsWith('bitola_') && (
                    <BitolaFormFields
                      abaAtiva={abaAtiva}
                      formState={cfg.formState}
                      setFormState={cfg.setFormState}
                      choices={dados.choices}
                    />
                  )}
                  {abaAtiva === 'ligas' && (
                    <LigaFormFields formState={cfg.formState} setFormState={cfg.setFormState} />
                  )}
                  {abaAtiva === 'normas' && (
                    <NormaFormFields
                      formState={cfg.formState}
                      setFormState={cfg.setFormState}
                      choices={dados.choices}
                    />
                  )}
                  {abaAtiva === 'opcoes' && (
                    <OpcaoTecnicaFormFields
                      formState={cfg.formState}
                      setFormState={cfg.setFormState}
                      choices={dados.choices}
                    />
                  )}
                  {abaAtiva === 'regras' && (
                    <RegraCodificacaoFormFields
                      formState={cfg.formState}
                      setFormState={cfg.setFormState}
                      choices={dados.choices}
                    />
                  )}
                </div>

                <div className="mt-3 flex items-center justify-between gap-2">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-slate-700">
                    <input
                      type="checkbox"
                      checked={Boolean(cfg.formState.ativo ?? true)}
                      onChange={(e) =>
                        cfg.setFormState((p) => ({ ...p, ativo: e.target.checked }))
                      }
                      className="h-3.5 w-3.5 rounded border-slate-300 accent-emerald-600"
                    />
                    Ativo
                  </label>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={cfg.salvando}
                      onClick={cfg.fecharFormulario}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100"
                    >
                      Cancelar
                    </button>
                    <button
                      type="submit"
                      disabled={cfg.salvando}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                    >
                      <Check className="h-3.5 w-3.5" />
                      {cfg.salvando ? 'Salvando...' : cfg.editId ? 'Salvar Alterações' : 'Cadastrar'}
                    </button>
                  </div>
                </div>
              </form>
            )}

            <TabelaConfiguracoes
              abaAtiva={abaAtiva}
              carregando={cfg.carregando}
              erroCarga={cfg.erroCarga}
              itensFiltrados={cfg.itensFiltrados}
              podeEditar={Boolean(dados?.pode_editar)}
              mapaLabelFormato={cfg.mapaLabelFormato}
              mapaLabelGrupoOpcao={cfg.mapaLabelGrupoOpcao}
              confirmExcluirId={cfg.confirmExcluirId}
              onAbrirEdicao={cfg.abrirEdicao}
              onToggleAtivo={cfg.handleToggleAtivo}
              onSolicitarExclusao={cfg.setConfirmExcluirId}
              onConfirmarExclusao={cfg.handleExcluir}
            />
          </div>
        </div>
      </div>
    </div>
  )
}
