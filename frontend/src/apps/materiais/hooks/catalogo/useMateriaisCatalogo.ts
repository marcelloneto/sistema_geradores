import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  useOrdenacaoTabela,
  type DirecaoOrdenacao,
} from '../../../../utils/useOrdenacaoTabela'
import type { MateriaisInitialData, MaterialItem } from '../../types'

export type SortField =
  | 'codigo_material'
  | 'nome'
  | 'tipo_display'
  | 'fornecedor_nome'
  | 'preco'
  | 'ativo'

export type SortDirection = DirecaoOrdenacao

export interface ToastMessage {
  type: 'success' | 'error' | 'warning'
  text: string
}

export interface FamiliaComContagem {
  codigo: string
  label: string
  total: number
}

const ITENS_POR_PAGINA = 25

function calcularPaginasVisiveis(paginaAtual: number, totalPaginas: number): Array<number | 'ellipsis'> {
  if (totalPaginas <= 7) {
    return Array.from({ length: totalPaginas }, (_, i) => i + 1)
  }
  const paginas: Array<number | 'ellipsis'> = [1]
  const inicio = Math.max(2, paginaAtual - 1)
  const fim = Math.min(totalPaginas - 1, paginaAtual + 1)
  if (inicio > 2) paginas.push('ellipsis')
  for (let p = inicio; p <= fim; p++) paginas.push(p)
  if (fim < totalPaginas - 1) paginas.push('ellipsis')
  paginas.push(totalPaginas)
  return paginas
}

function materialTemFornecedor(m: MaterialItem, fornecedorIdStr: string): boolean {
  if (!fornecedorIdStr) return true
  const alvo = Number(fornecedorIdStr)
  if (Array.isArray(m.fornecedores_ids) && m.fornecedores_ids.length > 0) {
    return m.fornecedores_ids.includes(alvo)
  }
  return String(m.fornecedor_id ?? '') === fornecedorIdStr
}

function textoBuscaMaterial(m: MaterialItem): string {
  return [
    m.codigo_material,
    m.ncm,
    m.grupo_material,
    m.grupo_material_display,
    m.familia_nome,
    m.familia_identificador,
    m.codigo_fornecedor,
    ...(m.referencias_fornecedores || []),
    m.nome,
    m.descricao,
    m.tipo_display,
    m.resumo_tecnico,
    m.fornecedor_nome,
    ...(m.fornecedores_nomes || []),
  ]
    .join(' ')
    .toLowerCase()
}

export interface GrupoModeloCatalogo {
  chave: string
  familia_id: number | null
  titulo: string
  identificador: string
  itens: MaterialItem[]
  tiposDistintos: string[]
}

interface UseMateriaisCatalogoParams {
  initialData: MateriaisInitialData
  csrfToken: string
  onNotificar: (msg: ToastMessage) => void
}

export function useMateriaisCatalogo({
  initialData,
  csrfToken,
  onNotificar,
}: UseMateriaisCatalogoParams) {
  const [materiais, setMateriais] = useState<MaterialItem[]>(initialData.materiais)
  const [busca, setBusca] = useState(initialData.filtros_iniciais.q || '')
  const [tipoFiltro, setTipoFiltro] = useState(initialData.filtros_iniciais.tipo || '')
  const [grupoMaterialFiltro, setGrupoMaterialFiltro] = useState('')
  const [fornecedorFiltro, setFornecedorFiltro] = useState(
    initialData.filtros_iniciais.fornecedor || ''
  )
  const [statusFiltro, setStatusFiltro] = useState(initialData.filtros_iniciais.status || '')
  const [agruparPorModelo, setAgruparPorModelo] = useState(false)

  const { sortField, sortDir, handleSort } = useOrdenacaoTabela<SortField>({
    campoInicial: 'nome',
    direcaoInicial: 'asc',
  })
  const [paginaAtual, setPaginaAtual] = useState(1)

  const [selecionados, setSelecionados] = useState<Set<number>>(new Set())
  const [confirmandoExclusaoLote, setConfirmandoExclusaoLote] = useState(false)
  const [processandoLote, setProcessandoLote] = useState(false)

  const recarregarListaApi = useCallback(async () => {
    try {
      const resp = await fetch(initialData.urls.api_lista, { credentials: 'same-origin' })
      if (!resp.ok) return
      const data = await resp.json()
      if (Array.isArray(data.materiais)) {
        setMateriais(data.materiais)
      }
    } catch {
      // ignora falha silenciosa
    }
  }, [initialData.urls.api_lista])

  const familiasComContagem = useMemo<FamiliaComContagem[]>(() => {
    const mapa: Record<string, number> = {}
    materiais.forEach((m) => {
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return
      mapa[m.tipo_material] = (mapa[m.tipo_material] || 0) + 1
    })
    return initialData.familias.map((f) => ({
      ...f,
      total: mapa[f.codigo] || 0,
    }))
  }, [materiais, statusFiltro, grupoMaterialFiltro, fornecedorFiltro, initialData.familias])

  const gruposMateriaisComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo && !textoBuscaMaterial(m).includes(termo)) return

      total += 1
      if (m.grupo_material) {
        const cur = mapa.get(m.grupo_material)
        if (cur) cur.count += 1
        else
          mapa.set(m.grupo_material, {
            label: m.grupo_material_display || m.grupo_material,
            count: 1,
          })
      }
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, fornecedorFiltro, statusFiltro, busca])

  const fornecedoresComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, { label: string; count: number }>()
    let total = 0

    materiais.forEach((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return
      if (statusFiltro === 'ativos' && !m.ativo) return
      if (statusFiltro === 'inativos' && m.ativo) return
      if (termo && !textoBuscaMaterial(m).includes(termo)) return

      total += 1
      const ids =
        m.fornecedores_ids && m.fornecedores_ids.length > 0
          ? m.fornecedores_ids
          : m.fornecedor_id
          ? [m.fornecedor_id]
          : []
      const nomes =
        m.fornecedores_nomes && m.fornecedores_nomes.length > 0
          ? m.fornecedores_nomes
          : m.fornecedor_nome
          ? [m.fornecedor_nome]
          : []

      ids.forEach((fid, idx) => {
        const idStr = String(fid)
        const nome =
          nomes[idx] || initialData.fornecedores.find((f) => f.id === fid)?.nome || `#${fid}`
        const cur = mapa.get(idStr)
        if (cur) cur.count += 1
        else mapa.set(idStr, { label: nome, count: 1 })
      })
    })

    const options = Array.from(mapa.entries())
      .map(([value, info]) => ({ value, label: info.label, count: info.count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [materiais, tipoFiltro, grupoMaterialFiltro, statusFiltro, busca, initialData.fornecedores])

  const materiaisFiltrados = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtrados = materiais.filter((m) => {
      if (tipoFiltro && m.tipo_material !== tipoFiltro) return false
      if (grupoMaterialFiltro && (m.grupo_material || '') !== grupoMaterialFiltro) return false
      if (fornecedorFiltro && !materialTemFornecedor(m, fornecedorFiltro)) return false
      if (statusFiltro === 'ativos' && !m.ativo) return false
      if (statusFiltro === 'inativos' && m.ativo) return false
      if (!termo) return true

      return textoBuscaMaterial(m).includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1
    return [...filtrados].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]

      if (valA === null || valA === '') return valB === null || valB === '' ? 0 : 1
      if (valB === null || valB === '') return -1

      if (typeof valA === 'boolean' && typeof valB === 'boolean') {
        return (Number(valB) - Number(valA)) * fator
      }
      if (typeof valA === 'number' && typeof valB === 'number') {
        return (valA - valB) * fator
      }

      return (
        String(valA).localeCompare(String(valB), 'pt-BR', {
          numeric: true,
          sensitivity: 'base',
        }) * fator
      )
    })
  }, [materiais, busca, tipoFiltro, grupoMaterialFiltro, fornecedorFiltro, statusFiltro, sortField, sortDir])

  const kpis = useMemo(() => {
    const ativos = materiaisFiltrados.filter((m) => m.ativo).length
    const familiasUnicas = new Set(materiaisFiltrados.map((m) => m.tipo_material)).size
    const fornSet = new Set<number>()
    materiaisFiltrados.forEach((m) => {
      if (Array.isArray(m.fornecedores_ids) && m.fornecedores_ids.length > 0) {
        m.fornecedores_ids.forEach((id) => fornSet.add(id))
      } else if (m.fornecedor_id) {
        fornSet.add(m.fornecedor_id)
      }
    })
    return {
      total: materiaisFiltrados.length,
      ativos,
      familiasUnicas,
      fornecedoresUnicos: fornSet.size,
    }
  }, [materiaisFiltrados])

  useEffect(() => {
    setPaginaAtual(1)
  }, [busca, tipoFiltro, grupoMaterialFiltro, fornecedorFiltro, statusFiltro, sortField, sortDir])

  const totalPaginas = Math.max(1, Math.ceil(materiaisFiltrados.length / ITENS_POR_PAGINA))
  const paginaSegura = Math.min(paginaAtual, totalPaginas)

  const materiaisPaginados = useMemo(() => {
    const inicio = (paginaSegura - 1) * ITENS_POR_PAGINA
    return materiaisFiltrados.slice(inicio, inicio + ITENS_POR_PAGINA)
  }, [materiaisFiltrados, paginaSegura])

  const paginasVisiveis = useMemo(
    () => calcularPaginasVisiveis(paginaSegura, totalPaginas),
    [paginaSegura, totalPaginas]
  )

  const indiceInicio = materiaisFiltrados.length === 0 ? 0 : (paginaSegura - 1) * ITENS_POR_PAGINA + 1
  const indiceFim = Math.min(paginaSegura * ITENS_POR_PAGINA, materiaisFiltrados.length)

  const temFiltroAtivo = Boolean(
    busca.trim() || tipoFiltro || grupoMaterialFiltro || fornecedorFiltro || statusFiltro
  )

  const todosVisiveisSelecionados =
    materiaisPaginados.length > 0 && materiaisPaginados.every((m) => selecionados.has(m.id))

  function toggleSelecionarTodos() {
    if (todosVisiveisSelecionados) {
      setSelecionados((prev) => {
        const next = new Set(prev)
        materiaisPaginados.forEach((m) => next.delete(m.id))
        return next
      })
    } else {
      setSelecionados((prev) => {
        const next = new Set(prev)
        materiaisPaginados.forEach((m) => next.add(m.id))
        return next
      })
    }
  }

  function toggleSelecionado(id: number) {
    setSelecionados((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  async function executarAcaoLote(acao: 'inativar' | 'excluir') {
    if (selecionados.size === 0) return
    setProcessandoLote(true)

    try {
      const resp = await fetch(initialData.urls.api_lote, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          ids: Array.from(selecionados),
          acao,
        }),
      })
      const data = await resp.json()
      if (!resp.ok) {
        onNotificar({ type: 'error', text: data.error || 'Erro ao executar ação em lote.' })
        return
      }

      if (Array.isArray(data.materiais)) {
        setMateriais(data.materiais)
      }
      setSelecionados(new Set())
      setConfirmandoExclusaoLote(false)
      onNotificar({
        type: data.tipo === 'warning' ? 'warning' : 'success',
        text: data.mensagem,
      })
    } catch {
      onNotificar({ type: 'error', text: 'Erro de comunicação na ação em lote.' })
    } finally {
      setProcessandoLote(false)
    }
  }

  function limparFiltros() {
    setBusca('')
    setTipoFiltro('')
    setGrupoMaterialFiltro('')
    setFornecedorFiltro('')
    setStatusFiltro('')
  }

  const labelFamiliaAtiva = useMemo(() => {
    if (!tipoFiltro) return ''
    return initialData.familias.find((f) => f.codigo === tipoFiltro)?.label || tipoFiltro
  }, [tipoFiltro, initialData.familias])

  const labelGrupoMaterialAtivo = useMemo(() => {
    if (!grupoMaterialFiltro) return ''
    return (
      initialData.grupos_materiais?.find((g) => g.codigo === grupoMaterialFiltro)?.label ||
      gruposMateriaisComContagem.options.find((g) => g.value === grupoMaterialFiltro)?.label ||
      grupoMaterialFiltro
    )
  }, [grupoMaterialFiltro, initialData.grupos_materiais, gruposMateriaisComContagem.options])

  const nomeFornecedorAtivo = useMemo(() => {
    if (!fornecedorFiltro) return ''
    return (
      initialData.fornecedores.find((f) => String(f.id) === fornecedorFiltro)?.nome ||
      fornecedorFiltro
    )
  }, [fornecedorFiltro, initialData.fornecedores])

  const totalBaseSidebar = useMemo(() => {
    return familiasComContagem.reduce((acc, f) => acc + f.total, 0)
  }, [familiasComContagem])

  const gruposPorModelo = useMemo<GrupoModeloCatalogo[]>(() => {
    const mapa = new Map<string, GrupoModeloCatalogo>()
    materiaisFiltrados.forEach((m) => {
      const temFamilia = Boolean(m.familia_id && m.familia_nome)
      const chave = temFamilia ? `fam_${m.familia_id}` : 'sem_modelo'
      const existente = mapa.get(chave)
      if (existente) {
        existente.itens.push(m)
        if (!existente.tiposDistintos.includes(m.tipo_display)) {
          existente.tiposDistintos.push(m.tipo_display)
        }
      } else {
        mapa.set(chave, {
          chave,
          familia_id: temFamilia ? m.familia_id ?? null : null,
          titulo: temFamilia ? m.familia_nome || 'Modelo' : 'Sem modelo agrupado',
          identificador: temFamilia ? m.familia_identificador || '' : '',
          itens: [m],
          tiposDistintos: [m.tipo_display],
        })
      }
    })
    return Array.from(mapa.values()).sort((a, b) => {
      if (a.familia_id === null && b.familia_id !== null) return 1
      if (b.familia_id === null && a.familia_id !== null) return -1
      return a.titulo.localeCompare(b.titulo, 'pt-BR', { sensitivity: 'base' })
    })
  }, [materiaisFiltrados])

  return {
    materiais,
    busca,
    setBusca,
    tipoFiltro,
    setTipoFiltro,
    grupoMaterialFiltro,
    setGrupoMaterialFiltro,
    fornecedorFiltro,
    setFornecedorFiltro,
    statusFiltro,
    setStatusFiltro,
    agruparPorModelo,
    setAgruparPorModelo,
    gruposPorModelo,
    sortField,
    sortDir,
    paginaSegura,
    setPaginaAtual,
    totalPaginas,
    paginasVisiveis,
    indiceInicio,
    indiceFim,
    temFiltroAtivo,
    familiasComContagem,
    totalBaseSidebar,
    gruposMateriaisComContagem,
    fornecedoresComContagem,
    materiaisFiltrados,
    materiaisPaginados,
    kpis,
    labelFamiliaAtiva,
    labelGrupoMaterialAtivo,
    nomeFornecedorAtivo,
    selecionados,
    setSelecionados,
    todosVisiveisSelecionados,
    confirmandoExclusaoLote,
    setConfirmandoExclusaoLote,
    processandoLote,
    recarregarListaApi,
    toggleSelecionarTodos,
    toggleSelecionado,
    executarAcaoLote,
    handleSort,
    limparFiltros,
  }
}
