import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Check,
  CheckCircle2,
  Loader2,
  Pencil,
  Plus,
  Power,
  Search,
  Settings,
  Trash2,
  X,
} from 'lucide-react'

interface ChoiceItem {
  value: string
  label: string
}

interface LigaItem {
  id: number
  codigo: string
  nome: string
  sigla_codigo: string
  densidade_kg_m3: number
  aliases: string
  ordem: number
  ativo: boolean
}

interface BitolaItem {
  id: number
  tipo_material: string
  rotulo: string
  formato: string
  tipo_abas: string
  espessura_mm: number | null
  largura_mm: number | null
  aba_b_mm: number | null
  altura_mm: number | null
  diametro_externo_mm: number | null
  tolerancia_mm: number
  ativo: boolean
}

interface NormaItem {
  id: number
  codigo: string
  orgao: string
  categoria_lm: string
  tipo_fixador_padrao: string
  prefixo_codigo: string
  sufixo_codigo: string
  palavras_chave: string
  descricao: string
  ativo: boolean
}

interface OpcaoItem {
  id: number
  grupo: string
  codigo: string
  nome: string
  ordem: number
  ativo: boolean
}

interface RegraItem {
  id: number
  tipo_material: string
  subtipo: string
  categoria_lm: string
  prefixo: string
  sufixo: string
  palavras_chave: string
  prioridade: number
  descricao: string
  ativo: boolean
}

interface ConfigChoices {
  formatos_tubo: ChoiceItem[]
  tipos_abas: ChoiceItem[]
  orgaos_norma: ChoiceItem[]
  categorias_lm_norma: ChoiceItem[]
  categorias_lm_regra: ChoiceItem[]
  grupos_opcoes: ChoiceItem[]
  tipos_material: ChoiceItem[]
  subtipos_por_tipo?: Record<string, ChoiceItem[]>
}

interface ConfigPayload {
  pode_editar: boolean
  ligas: LigaItem[]
  bitolas: BitolaItem[]
  normas: NormaItem[]
  opcoes: OpcaoItem[]
  regras: RegraItem[]
  choices: ConfigChoices
}

type AbaId =
  | 'bitola_chapa'
  | 'bitola_barra_chata'
  | 'bitola_cantoneira'
  | 'bitola_tubo_perfil'
  | 'ligas'
  | 'normas'
  | 'opcoes'
  | 'regras'

interface Props {
  aberto: boolean
  onFechar: () => void
  apiUrl: string
  csrfToken: string
  onNotificar: (msg: { type: 'success' | 'error' | 'warning'; text: string }) => void
}

function fmtNum(v: number | null | undefined, maxCasas = 3): string {
  if (v === null || v === undefined) return '—'
  return v.toLocaleString('pt-BR', { minimumFractionDigits: 0, maximumFractionDigits: maxCasas })
}

export function ConfiguracoesMateriaisModal({
  aberto,
  onFechar,
  apiUrl,
  csrfToken,
  onNotificar,
}: Props) {
  const [dados, setDados] = useState<ConfigPayload | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [erroCarga, setErroCarga] = useState<string | null>(null)

  const [abaAtiva, setAbaAtiva] = useState<AbaId>('bitola_cantoneira')
  const [busca, setBusca] = useState('')
  const [subfiltro, setSubfiltro] = useState('')
  const [mostrarInativos, setMostrarInativos] = useState(true)

  // Formulário inline (criar ou editar)
  const [formAberto, setFormAberto] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [formState, setFormState] = useState<Record<string, string | boolean>>({})
  const [salvando, setSalvando] = useState(false)
  const [erroForm, setErroForm] = useState<string | null>(null)
  const [confirmExcluirId, setConfirmExcluirId] = useState<number | null>(null)

  const baseMutacao = useMemo(() => apiUrl.replace(/\/+$/, ''), [apiUrl])

  const carregarDados = useCallback(async () => {
    setCarregando(true)
    setErroCarga(null)
    try {
      const resp = await fetch(apiUrl, { credentials: 'same-origin' })
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const json = (await resp.json()) as ConfigPayload
      setDados(json)
    } catch {
      setErroCarga('Não foi possível carregar as configurações de materiais.')
    } finally {
      setCarregando(false)
    }
  }, [apiUrl])

  useEffect(() => {
    if (aberto) {
      carregarDados()
    }
  }, [aberto, carregarDados])

  useEffect(() => {
    if (!aberto) return
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onFechar()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [aberto, onFechar])

  // Ao trocar de aba, limpa busca/subfiltro/formulário
  function selecionarAba(aba: AbaId) {
    setAbaAtiva(aba)
    setBusca('')
    setSubfiltro('')
    setFormAberto(false)
    setEditId(null)
    setErroForm(null)
    setConfirmExcluirId(null)
  }

  function entidadeAtual(): 'bitola' | 'liga' | 'norma' | 'opcao' | 'regra' {
    if (abaAtiva.startsWith('bitola_')) return 'bitola'
    if (abaAtiva === 'ligas') return 'liga'
    if (abaAtiva === 'normas') return 'norma'
    if (abaAtiva === 'opcoes') return 'opcao'
    return 'regra'
  }

  function tipoBitolaAtual(): string {
    return abaAtiva.replace('bitola_', '')
  }

  function abrirNovoFormulario() {
    setEditId(null)
    setErroForm(null)
    setConfirmExcluirId(null)

    if (abaAtiva === 'bitola_chapa') {
      setFormState({ rotulo: '', espessura_mm: '', tolerancia_mm: '0.200', ativo: true })
    } else if (abaAtiva === 'bitola_barra_chata') {
      setFormState({ rotulo: '', largura_mm: '', espessura_mm: '', tolerancia_mm: '0.200', ativo: true })
    } else if (abaAtiva === 'bitola_cantoneira') {
      setFormState({
        rotulo: '',
        tipo_abas: subfiltro || 'iguais',
        largura_mm: '',
        aba_b_mm: '',
        espessura_mm: '',
        tolerancia_mm: '0.200',
        ativo: true,
      })
    } else if (abaAtiva === 'bitola_tubo_perfil') {
      setFormState({
        rotulo: '',
        formato: subfiltro || 'tubo_quadrado',
        diametro_externo_mm: '',
        altura_mm: '',
        largura_mm: '',
        espessura_mm: '',
        tolerancia_mm: '0.200',
        ativo: true,
      })
    } else if (abaAtiva === 'ligas') {
      setFormState({
        codigo: '',
        nome: '',
        sigla_codigo: '',
        densidade_kg_m3: '7850.00',
        aliases: '',
        ordem: '50',
        ativo: true,
      })
    } else if (abaAtiva === 'normas') {
      setFormState({
        codigo: '',
        orgao: subfiltro || 'DIN',
        categoria_lm: 'fixador',
        tipo_fixador_padrao: '',
        prefixo_codigo: '',
        sufixo_codigo: '',
        palavras_chave: '',
        descricao: '',
        ativo: true,
      })
    } else if (abaAtiva === 'opcoes') {
      setFormState({
        grupo: subfiltro || (dados?.choices.grupos_opcoes[0]?.value ?? 'rosca_metrica'),
        codigo: '',
        nome: '',
        ordem: '50',
        ativo: true,
      })
    } else if (abaAtiva === 'regras') {
      setFormState({
        tipo_material: 'fixador',
        subtipo: '',
        categoria_lm: 'fixador',
        prefixo: '',
        sufixo: '',
        palavras_chave: '',
        prioridade: '50',
        descricao: '',
        ativo: true,
      })
    }
    setFormAberto(true)
  }

  function abrirEdicao(item: Record<string, unknown>) {
    setEditId(Number(item.id))
    setErroForm(null)
    setConfirmExcluirId(null)
    const next: Record<string, string | boolean> = {}
    Object.entries(item).forEach(([k, v]) => {
      if (typeof v === 'boolean') next[k] = v
      else if (v === null || v === undefined) next[k] = ''
      else next[k] = String(v)
    })
    setFormState(next)
    setFormAberto(true)
  }

  async function enviarMutacao(
    entidade: 'bitola' | 'liga' | 'norma' | 'opcao' | 'regra',
    payload: Record<string, unknown>
  ) {
    const resp = await fetch(`${baseMutacao}/${entidade}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrfToken,
      },
      credentials: 'same-origin',
      body: JSON.stringify(payload),
    })
    return resp.json()
  }

  async function handleSalvarForm(e: React.FormEvent) {
    e.preventDefault()
    setSalvando(true)
    setErroForm(null)
    const ent = entidadeAtual()
    const payload: Record<string, unknown> = {
      ...formState,
      acao: editId ? 'editar' : 'criar',
      ...(editId ? { id: editId } : {}),
      ...(ent === 'bitola' ? { tipo_material: tipoBitolaAtual() } : {}),
    }

    try {
      const res = await enviarMutacao(ent, payload)
      if (!res.success) {
        setErroForm(res.error || 'Não foi possível salvar a configuração.')
        return
      }
      setFormAberto(false)
      setEditId(null)
      await carregarDados()
      onNotificar({
        type: 'success',
        text: editId ? 'Configuração atualizada com sucesso.' : 'Configuração cadastrada com sucesso.',
      })
    } catch {
      setErroForm('Erro de comunicação ao salvar.')
    } finally {
      setSalvando(false)
    }
  }

  async function handleToggleAtivo(id: number) {
    const ent = entidadeAtual()
    try {
      const res = await enviarMutacao(ent, { acao: 'toggle_ativo', id })
      if (!res.success) {
        onNotificar({ type: 'error', text: res.error || 'Erro ao alterar status.' })
        return
      }
      await carregarDados()
    } catch {
      onNotificar({ type: 'error', text: 'Erro de comunicação ao alterar status.' })
    }
  }

  async function handleExcluir(id: number) {
    const ent = entidadeAtual()
    try {
      const res = await enviarMutacao(ent, { acao: 'excluir', id })
      if (!res.success) {
        onNotificar({ type: 'error', text: res.error || 'Erro ao excluir registro.' })
        return
      }
      setConfirmExcluirId(null)
      await carregarDados()
      onNotificar({ type: 'success', text: 'Registro excluído com sucesso.' })
    } catch {
      onNotificar({ type: 'error', text: 'Erro de comunicação ao excluir.' })
    }
  }

  const contadores = useMemo(() => {
    if (!dados) {
      return {
        bitola_chapa: 0,
        bitola_barra_chata: 0,
        bitola_cantoneira: 0,
        bitola_tubo_perfil: 0,
        ligas: 0,
        normas: 0,
        opcoes: 0,
        regras: 0,
      }
    }
    return {
      bitola_chapa: dados.bitolas.filter((b) => b.tipo_material === 'chapa').length,
      bitola_barra_chata: dados.bitolas.filter((b) => b.tipo_material === 'barra_chata').length,
      bitola_cantoneira: dados.bitolas.filter((b) => b.tipo_material === 'cantoneira').length,
      bitola_tubo_perfil: dados.bitolas.filter((b) => b.tipo_material === 'tubo_perfil').length,
      ligas: dados.ligas.length,
      normas: dados.normas.length,
      opcoes: dados.opcoes.length,
      regras: dados.regras.length,
    }
  }, [dados])

  const mapaLabelFormato = useMemo(() => {
    const m: Record<string, string> = {}
    dados?.choices.formatos_tubo.forEach((c) => {
      m[c.value] = c.label
    })
    return m
  }, [dados])

  const mapaLabelGrupoOpcao = useMemo(() => {
    const m: Record<string, string> = {}
    dados?.choices.grupos_opcoes.forEach((c) => {
      m[c.value] = c.label
    })
    return m
  }, [dados])

  const itensFiltrados = useMemo(() => {
    if (!dados) return []
    const termo = busca.trim().toLowerCase()

    if (abaAtiva.startsWith('bitola_')) {
      const tipo = tipoBitolaAtual()
      return dados.bitolas.filter((b) => {
        if (b.tipo_material !== tipo) return false
        if (!mostrarInativos && !b.ativo) return false
        if (tipo === 'cantoneira' && subfiltro && b.tipo_abas !== subfiltro) return false
        if (tipo === 'tubo_perfil' && subfiltro && b.formato !== subfiltro) return false
        if (!termo) return true
        return [b.rotulo, b.formato, mapaLabelFormato[b.formato] || '', b.tipo_abas]
          .join(' ')
          .toLowerCase()
          .includes(termo)
      })
    }

    if (abaAtiva === 'ligas') {
      return dados.ligas.filter((l) => {
        if (!mostrarInativos && !l.ativo) return false
        if (!termo) return true
        return [l.codigo, l.nome, l.sigla_codigo, l.aliases].join(' ').toLowerCase().includes(termo)
      })
    }

    if (abaAtiva === 'normas') {
      return dados.normas.filter((n) => {
        if (!mostrarInativos && !n.ativo) return false
        if (subfiltro && n.orgao !== subfiltro) return false
        if (!termo) return true
        return [n.codigo, n.orgao, n.descricao, n.prefixo_codigo, n.palavras_chave]
          .join(' ')
          .toLowerCase()
          .includes(termo)
      })
    }

    if (abaAtiva === 'opcoes') {
      return dados.opcoes.filter((o) => {
        if (!mostrarInativos && !o.ativo) return false
        if (subfiltro && o.grupo !== subfiltro) return false
        if (!termo) return true
        return [o.nome, o.codigo, mapaLabelGrupoOpcao[o.grupo] || o.grupo]
          .join(' ')
          .toLowerCase()
          .includes(termo)
      })
    }

    return dados.regras.filter((r) => {
      if (!mostrarInativos && !r.ativo) return false
      if (subfiltro && r.categoria_lm !== subfiltro) return false
      if (!termo) return true
      return [r.prefixo, r.tipo_material, r.subtipo, r.palavras_chave, r.descricao]
        .join(' ')
        .toLowerCase()
        .includes(termo)
    })
  }, [dados, abaAtiva, busca, subfiltro, mostrarInativos, mapaLabelFormato, mapaLabelGrupoOpcao])

  if (!aberto) return null

  const abasBitolas: Array<{ id: AbaId; label: string }> = [
    { id: 'bitola_chapa', label: 'Chapas Metálicas' },
    { id: 'bitola_barra_chata', label: 'Barras Chatas' },
    { id: 'bitola_cantoneira', label: 'Cantoneiras' },
    { id: 'bitola_tubo_perfil', label: 'Tubos / Perfis' },
  ]

  const abasGerais: Array<{ id: AbaId; label: string }> = [
    { id: 'ligas', label: 'Ligas Metálicas' },
    { id: 'normas', label: 'Normas Técnicas' },
    { id: 'opcoes', label: 'Opções Técnicas' },
    { id: 'regras', label: 'Regras de Codificação' },
  ]

  const tituloAba: Record<AbaId, string> = {
    bitola_chapa: 'Bitolas Comerciais — Chapas Metálicas',
    bitola_barra_chata: 'Bitolas Comerciais — Barras Chatas',
    bitola_cantoneira: 'Bitolas Comerciais — Cantoneiras',
    bitola_tubo_perfil: 'Bitolas Comerciais — Tubos, Perfis e Barras',
    ligas: 'Ligas Metálicas e Densidades',
    normas: 'Normas Técnicas (DIN / ISO / ABNT / ASTM)',
    opcoes: 'Opções Técnicas (Roscas, Substratos, Bases, Subtipos)',
    regras: 'Regras de Codificação e Leitura de PDF',
  }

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
              {abasBitolas.map((a) => {
                const ativo = abaAtiva === a.id
                return (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => selecionarAba(a.id)}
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
                      {contadores[a.id]}
                    </span>
                  </button>
                )
              })}
            </div>

            <div className="mb-1.5 px-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Tabelas Técnicas
            </div>
            <div className="flex flex-row gap-1 overflow-x-auto pb-1 md:flex-col md:overflow-visible md:pb-0">
              {abasGerais.map((a) => {
                const ativo = abaAtiva === a.id
                return (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => selecionarAba(a.id)}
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
                      {contadores[a.id]}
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
                <h3 className="text-sm font-bold text-slate-900">{tituloAba[abaAtiva]}</h3>
                <span className="text-xs text-slate-500">
                  {itensFiltrados.length} registro(s) exibido(s)
                </span>
              </div>
              {dados?.pode_editar ? (
                <button
                  type="button"
                  onClick={abrirNovoFormulario}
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
                  value={busca}
                  onChange={(e) => setBusca(e.target.value)}
                  placeholder="Filtrar nesta aba..."
                  className="w-full rounded-lg border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 focus:border-rose-500 focus:outline-none"
                />
              </div>

              {abaAtiva === 'bitola_cantoneira' && dados && (
                <select
                  value={subfiltro}
                  onChange={(e) => setSubfiltro(e.target.value)}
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
                  value={subfiltro}
                  onChange={(e) => setSubfiltro(e.target.value)}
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
                  value={subfiltro}
                  onChange={(e) => setSubfiltro(e.target.value)}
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
                  value={subfiltro}
                  onChange={(e) => setSubfiltro(e.target.value)}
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
                  value={subfiltro}
                  onChange={(e) => setSubfiltro(e.target.value)}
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
                  checked={mostrarInativos}
                  onChange={(e) => setMostrarInativos(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-slate-300 accent-rose-600"
                />
                Mostrar inativos
              </label>
            </div>

            {/* Formulário Inline (Criar / Editar) */}
            {formAberto && dados && dados.pode_editar && (
              <form
                onSubmit={handleSalvarForm}
                className="border-b border-rose-200 bg-rose-50/40 px-5 py-3.5"
              >
                <div className="mb-2.5 flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wide text-rose-800">
                    {editId ? 'Editar Registro' : 'Novo Registro'}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setFormAberto(false)
                      setEditId(null)
                      setErroForm(null)
                    }}
                    className="rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                {erroForm && (
                  <div className="mb-2.5 rounded-lg bg-rose-100 px-3 py-1.5 text-xs font-semibold text-rose-800">
                    {erroForm}
                  </div>
                )}

                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                  {/* Campos específicos por aba */}
                  {abaAtiva === 'bitola_chapa' && (
                    <>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Rótulo Comercial
                        </label>
                        <input
                          type="text"
                          value={String(formState.rotulo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
                          placeholder='Ex.: 6,35 mm (1/4")'
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Espessura (mm) *
                        </label>
                        <input
                          type="text"
                          value={String(formState.espessura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
                          placeholder="6.35"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Tolerância (mm)
                        </label>
                        <input
                          type="text"
                          value={String(formState.tolerancia_mm ?? '0.200')}
                          onChange={(e) => setFormState((p) => ({ ...p, tolerancia_mm: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'bitola_barra_chata' && (
                    <>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Rótulo Comercial
                        </label>
                        <input
                          type="text"
                          value={String(formState.rotulo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
                          placeholder='Ex.: 2" × 1/4"'
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Largura (mm) *
                        </label>
                        <input
                          type="text"
                          value={String(formState.largura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
                          placeholder="50.8"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Espessura (mm) *
                        </label>
                        <input
                          type="text"
                          value={String(formState.espessura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
                          placeholder="6.35"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'bitola_cantoneira' && (
                    <>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Rótulo Comercial
                        </label>
                        <input
                          type="text"
                          value={String(formState.rotulo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
                          placeholder='Ex.: 2.1/2" × 1/4"'
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Tipo de Abas
                        </label>
                        <select
                          value={String(formState.tipo_abas ?? 'iguais')}
                          onChange={(e) => setFormState((p) => ({ ...p, tipo_abas: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.tipos_abas.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          {formState.tipo_abas === 'desiguais' ? 'Aba A (mm) *' : 'Aba (mm) *'}
                        </label>
                        <input
                          type="text"
                          value={String(formState.largura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
                          placeholder="63.5"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      {formState.tipo_abas === 'desiguais' && (
                        <div>
                          <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                            Aba B (mm) *
                          </label>
                          <input
                            type="text"
                            value={String(formState.aba_b_mm ?? '')}
                            onChange={(e) => setFormState((p) => ({ ...p, aba_b_mm: e.target.value }))}
                            placeholder="50.8"
                            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                          />
                        </div>
                      )}
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Espessura (mm) *
                        </label>
                        <input
                          type="text"
                          value={String(formState.espessura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
                          placeholder="6.35"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'bitola_tubo_perfil' && (
                    <>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Rótulo Comercial
                        </label>
                        <input
                          type="text"
                          value={String(formState.rotulo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, rotulo: e.target.value }))}
                          placeholder="Ex.: 50 × 50 × 3,0 mm"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Formato
                        </label>
                        <select
                          value={String(formState.formato ?? 'tubo_quadrado')}
                          onChange={(e) => setFormState((p) => ({ ...p, formato: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.formatos_tubo.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Diâm. Ext. (mm)
                        </label>
                        <input
                          type="text"
                          value={String(formState.diametro_externo_mm ?? '')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, diametro_externo_mm: e.target.value }))
                          }
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Altura / Lado (mm)
                        </label>
                        <input
                          type="text"
                          value={String(formState.altura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, altura_mm: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Largura (mm)
                        </label>
                        <input
                          type="text"
                          value={String(formState.largura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, largura_mm: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Parede (mm)
                        </label>
                        <input
                          type="text"
                          value={String(formState.espessura_mm ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, espessura_mm: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'ligas' && (
                    <>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Código *
                        </label>
                        <input
                          type="text"
                          value={String(formState.codigo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, codigo: e.target.value }))}
                          placeholder="AISI 304"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Nome de Exibição
                        </label>
                        <input
                          type="text"
                          value={String(formState.nome ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, nome: e.target.value }))}
                          placeholder="Aço Inox AISI 304"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Sigla Código
                        </label>
                        <input
                          type="text"
                          value={String(formState.sigla_codigo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, sigla_codigo: e.target.value }))}
                          placeholder="304"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Densidade (kg/m³) *
                        </label>
                        <input
                          type="text"
                          value={String(formState.densidade_kg_m3 ?? '')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, densidade_kg_m3: e.target.value }))
                          }
                          placeholder="7850.00"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Sinônimos PDF (CSV)
                        </label>
                        <input
                          type="text"
                          value={String(formState.aliases ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, aliases: e.target.value }))}
                          placeholder="304,INOX 304,AISI 304"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Ordem
                        </label>
                        <input
                          type="number"
                          value={String(formState.ordem ?? '50')}
                          onChange={(e) => setFormState((p) => ({ ...p, ordem: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'normas' && (
                    <>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Código *
                        </label>
                        <input
                          type="text"
                          value={String(formState.codigo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, codigo: e.target.value }))}
                          placeholder="DIN 912"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Órgão
                        </label>
                        <select
                          value={String(formState.orgao ?? 'DIN')}
                          onChange={(e) => setFormState((p) => ({ ...p, orgao: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.orgaos_norma.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Categoria LM
                        </label>
                        <select
                          value={String(formState.categoria_lm ?? 'fixador')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, categoria_lm: e.target.value }))
                          }
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.categorias_lm_norma.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Prefixo Código
                        </label>
                        <input
                          type="text"
                          value={String(formState.prefixo_codigo ?? '')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, prefixo_codigo: e.target.value }))
                          }
                          placeholder="PA, PS, AR..."
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Descrição
                        </label>
                        <input
                          type="text"
                          value={String(formState.descricao ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, descricao: e.target.value }))}
                          placeholder="Parafuso Allen Cabeça Cilíndrica"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Palavras-chave PDF (CSV)
                        </label>
                        <input
                          type="text"
                          value={String(formState.palavras_chave ?? '')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, palavras_chave: e.target.value }))
                          }
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'opcoes' && (
                    <>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Grupo *
                        </label>
                        <select
                          value={String(formState.grupo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, grupo: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.grupos_opcoes.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Nome / Valor *
                        </label>
                        <input
                          type="text"
                          value={String(formState.nome ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, nome: e.target.value }))}
                          placeholder="Ex.: M14 ou Nomex"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Código (opcional)
                        </label>
                        <input
                          type="text"
                          value={String(formState.codigo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, codigo: e.target.value }))}
                          placeholder="Auto"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}

                  {abaAtiva === 'regras' && (
                    <>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Tipo Material *
                        </label>
                        <select
                          value={String(formState.tipo_material ?? 'fixador')}
                          onChange={(e) => {
                            const novoTipo = e.target.value
                            const opcoesSub = dados.choices.subtipos_por_tipo?.[novoTipo] || []
                            const subAtual = String(formState.subtipo ?? '')
                            const subValido = opcoesSub.some((o) => o.value === subAtual)
                            setFormState((p) => ({
                              ...p,
                              tipo_material: novoTipo,
                              subtipo: subValido ? subAtual : '',
                            }))
                          }}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        >
                          {dados.choices.tipos_material.map((c) => (
                            <option key={c.value} value={c.value}>
                              {c.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Subtipo
                        </label>
                        {(() => {
                          const tipoSel = String(formState.tipo_material ?? 'fixador')
                          const opcoesSub = dados.choices.subtipos_por_tipo?.[tipoSel] || []
                          const valAtual = String(formState.subtipo ?? '')
                          const temAtual = !valAtual || opcoesSub.some((o) => o.value === valAtual)
                          return (
                            <select
                              value={valAtual}
                              onChange={(e) =>
                                setFormState((p) => ({ ...p, subtipo: e.target.value }))
                              }
                              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                            >
                              <option value="">— (Padrão / Geral)</option>
                              {opcoesSub.map((c) => (
                                <option key={c.value} value={c.value}>
                                  {c.label}
                                </option>
                              ))}
                              {!temAtual && <option value={valAtual}>{valAtual}</option>}
                            </select>
                          )
                        })()}
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Prefixo *
                        </label>
                        <input
                          type="text"
                          value={String(formState.prefixo ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, prefixo: e.target.value }))}
                          placeholder="FIX-PA"
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Prioridade
                        </label>
                        <input
                          type="number"
                          value={String(formState.prioridade ?? '50')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, prioridade: e.target.value }))
                          }
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Palavras-chave PDF (CSV)
                        </label>
                        <input
                          type="text"
                          value={String(formState.palavras_chave ?? '')}
                          onChange={(e) =>
                            setFormState((p) => ({ ...p, palavras_chave: e.target.value }))
                          }
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="mb-0.5 block text-[11px] font-semibold text-slate-600">
                          Descrição / Exemplo
                        </label>
                        <input
                          type="text"
                          value={String(formState.descricao ?? '')}
                          onChange={(e) => setFormState((p) => ({ ...p, descricao: e.target.value }))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-rose-500 focus:outline-none"
                        />
                      </div>
                    </>
                  )}
                </div>

                <div className="mt-3 flex items-center justify-between gap-2">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-slate-700">
                    <input
                      type="checkbox"
                      checked={Boolean(formState.ativo ?? true)}
                      onChange={(e) => setFormState((p) => ({ ...p, ativo: e.target.checked }))}
                      className="h-3.5 w-3.5 rounded border-slate-300 accent-emerald-600"
                    />
                    Ativo
                  </label>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={salvando}
                      onClick={() => {
                        setFormAberto(false)
                        setEditId(null)
                      }}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100"
                    >
                      Cancelar
                    </button>
                    <button
                      type="submit"
                      disabled={salvando}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                    >
                      <Check className="h-3.5 w-3.5" />
                      {salvando ? 'Salvando...' : editId ? 'Salvar Alterações' : 'Cadastrar'}
                    </button>
                  </div>
                </div>
              </form>
            )}

            {/* Listagem (Tabela) */}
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
                      {dados?.pode_editar && <th className="px-4 py-2.5 text-right">Ações</th>}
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
                          {dados?.pode_editar && (
                            <td className="whitespace-nowrap px-4 py-2 text-right">
                              <div className="inline-flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() => abrirEdicao(item)}
                                  className="rounded-lg border border-slate-200 bg-white p-1 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                                  title="Editar"
                                >
                                  <Pencil className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleToggleAtivo(item.id)}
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
                                    onClick={() => handleExcluir(item.id)}
                                    className="rounded-lg bg-rose-600 px-2 py-1 text-[10px] font-bold text-white hover:bg-rose-700"
                                    title="Confirmar exclusão"
                                  >
                                    Confirmar?
                                  </button>
                                ) : (
                                  <button
                                    type="button"
                                    onClick={() => setConfirmExcluirId(item.id)}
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
          </div>
        </div>
      </div>
    </div>
  )
}
