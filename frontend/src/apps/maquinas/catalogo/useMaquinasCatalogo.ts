import { useMemo, useState } from 'react'
import type { MaquinaItem } from '../types'

export type SortField =
  | 'numero_serie'
  | 'cliente_nome'
  | 'local_instalacao'
  | 'potencia_kva'
  | 'numero_polos'
  | 'rotacao_rpm'
  | 'total_os'

export type SortDirection = 'asc' | 'desc'
export type ViewMode = 'table' | 'cards'

export interface ToastMessage {
  type: 'success' | 'error'
  text: string
}

const numFmt = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })

export function formatNumber(val: number | null): string {
  if (val === null || Number.isNaN(val)) return '—'
  return numFmt.format(val)
}

function formatPotenciaTotal(totalKva: number): { valor: string; unidade: string } {
  if (totalKva >= 1000) {
    return { valor: numFmt.format(totalKva / 1000), unidade: 'MVA' }
  }
  return { valor: numFmt.format(totalKva), unidade: 'kVA' }
}

export function useMaquinasCatalogo(maquinasIniciais: MaquinaItem[]) {
  const [maquinas, setMaquinas] = useState<MaquinaItem[]>(maquinasIniciais)
  const [busca, setBusca] = useState('')
  const [clienteFiltro, setClienteFiltro] = useState('')
  const [tipoPlantaFiltro, setTipoPlantaFiltro] = useState('')
  const [tipoFiltro, setTipoFiltro] = useState('')
  const [sortField, setSortField] = useState<SortField>('numero_serie')
  const [sortDir, setSortDir] = useState<SortDirection>('asc')
  const [viewMode, setViewMode] = useState<ViewMode>('table')

  const clientesComContagem = useMemo(() => {
    const termo = busca.trim().toLowerCase()
    const mapa = new Map<string, number>()
    let total = 0

    maquinas.forEach((m) => {
      if (tipoPlantaFiltro && m.tipo_planta !== tipoPlantaFiltro) return
      if (tipoFiltro && m.tipo !== tipoFiltro) return
      if (termo) {
        const texto = [
          m.numero_serie,
          m.cliente_nome,
          m.local_instalacao,
          m.usina_nome,
          m.unidade_fabril,
          m.tag_equipamento,
          m.unidade_geradora,
          m.tipo_acionamento_display,
        ]
          .join(' ')
          .toLowerCase()
        if (!texto.includes(termo)) return
      }
      total += 1
      if (m.cliente_nome) {
        mapa.set(m.cliente_nome, (mapa.get(m.cliente_nome) || 0) + 1)
      }
    })

    const options = Array.from(mapa.entries())
      .map(([nome, count]) => ({ value: nome, label: nome, count }))
      .sort((a, b) => a.label.localeCompare(b.label, 'pt-BR'))

    return { options, total }
  }, [maquinas, busca, tipoPlantaFiltro, tipoFiltro])

  const maquinasFiltradas = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    const filtradas = maquinas.filter((m) => {
      if (clienteFiltro && m.cliente_nome !== clienteFiltro) return false
      if (tipoPlantaFiltro && m.tipo_planta !== tipoPlantaFiltro) return false
      if (tipoFiltro && m.tipo !== tipoFiltro) return false
      if (!termo) return true

      const texto = [
        m.numero_serie,
        m.cliente_nome,
        m.local_instalacao,
        m.usina_nome,
        m.unidade_fabril,
        m.tag_equipamento,
        m.unidade_geradora,
        m.tipo_acionamento_display,
        m.tipo_display,
      ]
        .join(' ')
        .toLowerCase()

      return texto.includes(termo)
    })

    const fator = sortDir === 'asc' ? 1 : -1

    return [...filtradas].sort((a, b) => {
      const valA = a[sortField]
      const valB = b[sortField]

      if (valA === null || valA === '') return valB === null || valB === '' ? 0 : 1
      if (valB === null || valB === '') return -1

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
  }, [maquinas, busca, clienteFiltro, tipoPlantaFiltro, tipoFiltro, sortField, sortDir])

  const kpis = useMemo(() => {
    const clientesUnicos = new Set(maquinasFiltradas.map((m) => m.cliente_nome).filter(Boolean)).size
    const potenciaTotalKva = maquinasFiltradas.reduce((acc, m) => acc + (m.potencia_kva ?? 0), 0)
    const totalOs = maquinasFiltradas.reduce((acc, m) => acc + m.total_os, 0)
    return {
      total: maquinasFiltradas.length,
      clientesUnicos,
      potencia: formatPotenciaTotal(potenciaTotalKva),
      totalOs,
    }
  }, [maquinasFiltradas])

  const temFiltroAtivo = Boolean(
    busca.trim() || clienteFiltro || tipoPlantaFiltro || tipoFiltro
  )

  function handleSort(field: SortField) {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortField(field)
      setSortDir('asc')
    }
  }

  function limparFiltros() {
    setBusca('')
    setClienteFiltro('')
    setTipoPlantaFiltro('')
    setTipoFiltro('')
  }

  function adicionarMaquinaLocal(nova: MaquinaItem) {
    setMaquinas((prev) =>
      [...prev, nova].sort((a, b) => a.numero_serie.localeCompare(b.numero_serie, 'pt-BR'))
    )
  }

  function removerMaquinaLocal(id: number) {
    setMaquinas((prev) => prev.filter((m) => m.id !== id))
  }

  return {
    maquinas,
    busca,
    setBusca,
    clienteFiltro,
    setClienteFiltro,
    tipoPlantaFiltro,
    setTipoPlantaFiltro,
    tipoFiltro,
    setTipoFiltro,
    sortField,
    sortDir,
    viewMode,
    setViewMode,
    clientesComContagem,
    maquinasFiltradas,
    kpis,
    temFiltroAtivo,
    handleSort,
    limparFiltros,
    adicionarMaquinaLocal,
    removerMaquinaLocal,
  }
}
