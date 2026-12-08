import { useCallback, useEffect, useMemo, useState } from 'react'
import type {
  AbaId,
  ConfigPayload,
  EntidadeConfig,
  FormState,
} from './types'

interface UseConfiguracoesMateriaisParams {
  aberto: boolean
  onFechar: () => void
  apiUrl: string
  csrfToken: string
  onNotificar: (msg: { type: 'success' | 'error' | 'warning'; text: string }) => void
}

export function useConfiguracoesMateriais({
  aberto,
  onFechar,
  apiUrl,
  csrfToken,
  onNotificar,
}: UseConfiguracoesMateriaisParams) {
  const [dados, setDados] = useState<ConfigPayload | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [erroCarga, setErroCarga] = useState<string | null>(null)

  const [abaAtiva, setAbaAtiva] = useState<AbaId>('bitola_cantoneira')
  const [busca, setBusca] = useState('')
  const [subfiltro, setSubfiltro] = useState('')
  const [mostrarInativos, setMostrarInativos] = useState(true)

  const [formAberto, setFormAberto] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [formState, setFormState] = useState<FormState>({})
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

  function selecionarAba(aba: AbaId) {
    setAbaAtiva(aba)
    setBusca('')
    setSubfiltro('')
    setFormAberto(false)
    setEditId(null)
    setErroForm(null)
    setConfirmExcluirId(null)
  }

  function entidadeAtual(): EntidadeConfig {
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
    const next: FormState = {}
    Object.entries(item).forEach(([k, v]) => {
      if (typeof v === 'boolean') next[k] = v
      else if (v === null || v === undefined) next[k] = ''
      else next[k] = String(v)
    })
    setFormState(next)
    setFormAberto(true)
  }

  function fecharFormulario() {
    setFormAberto(false)
    setEditId(null)
    setErroForm(null)
  }

  async function enviarMutacao(entidade: EntidadeConfig, payload: Record<string, unknown>) {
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
      const tipo = abaAtiva.replace('bitola_', '')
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

  return {
    dados,
    carregando,
    erroCarga,
    abaAtiva,
    selecionarAba,
    busca,
    setBusca,
    subfiltro,
    setSubfiltro,
    mostrarInativos,
    setMostrarInativos,
    formAberto,
    editId,
    formState,
    setFormState,
    salvando,
    erroForm,
    confirmExcluirId,
    setConfirmExcluirId,
    abrirNovoFormulario,
    abrirEdicao,
    fecharFormulario,
    handleSalvarForm,
    handleToggleAtivo,
    handleExcluir,
    contadores,
    mapaLabelFormato,
    mapaLabelGrupoOpcao,
    itensFiltrados,
  }
}
