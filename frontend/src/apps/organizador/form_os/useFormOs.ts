import { useMemo, useRef, useState } from 'react'
import {
  calcularDocumentosPrevistos,
  hidratarHierarquia,
  nextUid,
  pertenceAoEscopo,
  proximoCodigo,
  serializarHierarquiaPayload,
  validarHierarquiaLocal,
} from './hierarquiaUtils'
import type {
  ConjuntoNode,
  DocPrevisto,
  FormOsInitialData,
  ItemNode,
  SubconjuntoNode,
} from './types'

export function useFormOs(initialData: FormOsInitialData) {
  const vIni = initialData.valores_iniciais
  const [etapa, setEtapa] = useState<1 | 2 | 3 | 4>(1)
  const [ordemCadastrosId, setOrdemCadastrosId] = useState(vIni.ordem_cadastros || '')
  const [usinaId, setUsinaId] = useState(vIni.usina || '')
  const [modeloCodigo, setModeloCodigo] = useState<'modelo_1' | 'modelo_2'>(
    vIni.modelo_codigo === 'modelo_2' ? 'modelo_2' : 'modelo_1',
  )
  const [descricao, setDescricao] = useState(vIni.descricao || '')
  const [criadoPor, setCriadoPor] = useState(vIni.criado_por || '')

  const [hierarquia, setHierarquia] = useState<ConjuntoNode[]>(() =>
    hidratarHierarquia(vIni.hierarquia),
  )
  const [docsPadraoSemArvore, setDocsPadraoSemArvore] = useState<string[]>(
    vIni.documentos_iniciais || [],
  )
  const [tiposLoteItens, setTiposLoteItens] = useState<string[]>([])

  const [responsaveisDocs, setResponsaveisDocs] = useState<Record<string, string>>(() => ({
    ...(vIni.responsaveis_docs || {}),
  }))
  const [disciplinasDocs, setDisciplinasDocs] = useState<Record<string, string>>(() => ({
    ...(vIni.disciplinas_docs || {}),
  }))
  const [docsSelecionadosLote, setDocsSelecionadosLote] = useState<Record<string, boolean>>({})
  const [respLoteSel, setRespLoteSel] = useState('')
  const [discLoteSel, setDiscLoteSel] = useState('')
  const [filtroTipoDoc, setFiltroTipoDoc] = useState('')
  const [filtroEscopo, setFiltroEscopo] = useState('')
  const [erroLocal, setErroLocal] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const formRef = useRef<HTMLFormElement | null>(null)
  const ehModelo2 = modeloCodigo === 'modelo_2'

  const osSelecionada = useMemo(
    () => initialData.os_cadastros.find((o) => o.id === ordemCadastrosId) || null,
    [initialData.os_cadastros, ordemCadastrosId],
  )

  const usinasEscopo = useMemo(() => osSelecionada?.usinas || [], [osSelecionada])
  const tipoNomePorCodigo = useMemo(() => {
    const map: Record<string, string> = {}
    for (const t of initialData.tipos_documento) map[t.codigo] = t.nome
    return map
  }, [initialData.tipos_documento])

  const handleTrocarOs = (novoId: string) => {
    setOrdemCadastrosId(novoId)
    setErroLocal(null)
    const novaOs = initialData.os_cadastros.find((o) => o.id === novoId)
    if (!novaOs || (novaOs.tipo_planta || 'usina') !== 'usina') {
      setUsinaId('')
      return
    }
    const us = novaOs.usinas || []
    setUsinaId(us.length === 1 ? String(us[0].id) : '')
  }

  const handleTrocarModelo = (novoMod: 'modelo_1' | 'modelo_2') => {
    if (novoMod === modeloCodigo) return
    setModeloCodigo(novoMod)
    setHierarquia([])
    setResponsaveisDocs({})
    setDisciplinasDocs({})
    setDocsSelecionadosLote({})
  }

  const adicionarConjunto = () => {
    const dig = ehModelo2 ? 3 : 2
    const prox = proximoCodigo(
      hierarquia.map((c) => c.acronimo_vv),
      dig,
    )
    setHierarquia((prev) => [
      ...prev,
      {
        uid: nextUid('conj'),
        acronimo_vv: prox,
        titulo_1: '',
        subconjuntos: [],
        itens: [],
      },
    ])
  }

  const removerConjunto = (conjUid: string) => {
    setHierarquia((prev) => prev.filter((c) => c.uid !== conjUid))
  }

  const atualizarConjunto = (
    conjUid: string,
    patch: Partial<Pick<ConjuntoNode, 'acronimo_vv' | 'titulo_1'>>,
  ) => {
    setHierarquia((prev) => prev.map((c) => (c.uid === conjUid ? { ...c, ...patch } : c)))
  }

  const adicionarSubconjunto = (conjUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) => {
        if (c.uid !== conjUid) return c
        const prox = proximoCodigo(
          c.subconjuntos.map((s) => s.acronimo_uu),
          2,
        )
        const novoSub: SubconjuntoNode = {
          uid: nextUid('sub'),
          acronimo_uu: prox,
          titulo_2: '',
          itens: [],
        }
        return { ...c, subconjuntos: [...c.subconjuntos, novoSub] }
      }),
    )
  }

  const removerSubconjunto = (conjUid: string, subUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid
          ? { ...c, subconjuntos: c.subconjuntos.filter((s) => s.uid !== subUid) }
          : c,
      ),
    )
  }

  const atualizarSubconjunto = (
    conjUid: string,
    subUid: string,
    patch: Partial<Pick<SubconjuntoNode, 'acronimo_uu' | 'titulo_2'>>,
  ) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid
          ? {
              ...c,
              subconjuntos: c.subconjuntos.map((s) =>
                s.uid === subUid ? { ...s, ...patch } : s,
              ),
            }
          : c,
      ),
    )
  }

  const adicionarItemM2 = (conjUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) => {
        if (c.uid !== conjUid) return c
        const prox = proximoCodigo(
          c.itens.map((i) => i.acronimo_tt),
          3,
        )
        const novoIt: ItemNode = {
          uid: nextUid('it'),
          acronimo_tt: prox,
          titulo_3: '',
          tipos_doc: [],
        }
        return { ...c, itens: [...c.itens, novoIt] }
      }),
    )
  }

  const removerItemM2 = (conjUid: string, itUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid ? { ...c, itens: c.itens.filter((i) => i.uid !== itUid) } : c,
      ),
    )
  }

  const atualizarItemM2 = (
    conjUid: string,
    itUid: string,
    patch: Partial<Pick<ItemNode, 'acronimo_tt' | 'titulo_3' | 'tipos_doc'>>,
  ) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid
          ? { ...c, itens: c.itens.map((i) => (i.uid === itUid ? { ...i, ...patch } : i)) }
          : c,
      ),
    )
  }

  const adicionarItemM1 = (conjUid: string, subUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) => {
        if (c.uid !== conjUid) return c
        return {
          ...c,
          subconjuntos: c.subconjuntos.map((s) => {
            if (s.uid !== subUid) return s
            const prox = proximoCodigo(
              s.itens.map((i) => i.acronimo_tt),
              2,
            )
            const novoIt: ItemNode = {
              uid: nextUid('it'),
              acronimo_tt: prox,
              titulo_3: '',
              tipos_doc: [],
            }
            return { ...s, itens: [...s.itens, novoIt] }
          }),
        }
      }),
    )
  }

  const removerItemM1 = (conjUid: string, subUid: string, itUid: string) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid
          ? {
              ...c,
              subconjuntos: c.subconjuntos.map((s) =>
                s.uid === subUid ? { ...s, itens: s.itens.filter((i) => i.uid !== itUid) } : s,
              ),
            }
          : c,
      ),
    )
  }

  const atualizarItemM1 = (
    conjUid: string,
    subUid: string,
    itUid: string,
    patch: Partial<Pick<ItemNode, 'acronimo_tt' | 'titulo_3' | 'tipos_doc'>>,
  ) => {
    setHierarquia((prev) =>
      prev.map((c) =>
        c.uid === conjUid
          ? {
              ...c,
              subconjuntos: c.subconjuntos.map((s) =>
                s.uid === subUid
                  ? {
                      ...s,
                      itens: s.itens.map((i) => (i.uid === itUid ? { ...i, ...patch } : i)),
                    }
                  : s,
              ),
            }
          : c,
      ),
    )
  }

  const aplicarTiposATodosItens = () => {
    if (!tiposLoteItens.length) return
    setHierarquia((prev) =>
      prev.map((c) => ({
        ...c,
        itens: c.itens.map((it) => ({
          ...it,
          tipos_doc: Array.from(new Set([...it.tipos_doc, ...tiposLoteItens])),
        })),
        subconjuntos: c.subconjuntos.map((s) => ({
          ...s,
          itens: s.itens.map((it) => ({
            ...it,
            tipos_doc: Array.from(new Set([...it.tipos_doc, ...tiposLoteItens])),
          })),
        })),
      })),
    )
  }

  const documentosPrevistos = useMemo(
    () =>
      calcularDocumentosPrevistos(
        hierarquia,
        docsPadraoSemArvore,
        ehModelo2,
        osSelecionada?.numero,
        tipoNomePorCodigo,
      ),
    [hierarquia, docsPadraoSemArvore, ehModelo2, osSelecionada, tipoNomePorCodigo],
  )

  const opcoesFiltroTipo = useMemo(() => {
    const vistos = new Map<string, string>()
    for (const d of documentosPrevistos) {
      if (!vistos.has(d.tipoCodigo)) vistos.set(d.tipoCodigo, d.tipoNome)
    }
    return Array.from(vistos.entries()).map(([codigo, nome]) => ({ codigo, nome }))
  }, [documentosPrevistos])

  const opcoesFiltroEscopo = useMemo(() => {
    const lista: Array<{ value: string; label: string }> = []
    const vistos = new Set<string>()
    for (const d of documentosPrevistos) {
      const cVal = `conj:${d.conjuntoKey}`
      if (!vistos.has(cVal)) {
        vistos.add(cVal)
        lista.push({ value: cVal, label: d.conjuntoLabel })
      }
      if (!ehModelo2 && d.subconjuntoKey && d.subconjuntoLabel) {
        const sVal = `sub:${d.subconjuntoKey}`
        if (!vistos.has(sVal)) {
          vistos.add(sVal)
          lista.push({ value: sVal, label: d.subconjuntoLabel })
        }
      }
    }
    return lista
  }, [documentosPrevistos, ehModelo2])

  const documentosFiltrados = useMemo(
    () =>
      documentosPrevistos.filter(
        (d) =>
          (!filtroTipoDoc || d.tipoCodigo === filtroTipoDoc) &&
          pertenceAoEscopo(d, filtroEscopo),
      ),
    [documentosPrevistos, filtroTipoDoc, filtroEscopo],
  )

  const temFiltroAtivo = Boolean(filtroTipoDoc || filtroEscopo)

  const totalSubconjuntos = useMemo(
    () => hierarquia.reduce((acc, c) => acc + c.subconjuntos.length, 0),
    [hierarquia],
  )
  const totalItens = useMemo(
    () =>
      hierarquia.reduce(
        (acc, c) =>
          acc +
          (ehModelo2
            ? c.itens.length
            : c.subconjuntos.reduce((a2, s) => a2 + s.itens.length, 0)),
        0,
      ),
    [hierarquia, ehModelo2],
  )
  const totalComResponsavel = useMemo(
    () => documentosPrevistos.filter((d) => Boolean(responsaveisDocs[d.docKey])).length,
    [documentosPrevistos, responsaveisDocs],
  )

  const todosVisiveisSelecionados =
    documentosFiltrados.length > 0 &&
    documentosFiltrados.every((d) => Boolean(docsSelecionadosLote[d.docKey]))

  const toggleSelecionarTodos = (marcar: boolean) => {
    setDocsSelecionadosLote((prev) => {
      const next = { ...prev }
      for (const d of documentosFiltrados) {
        if (marcar) next[d.docKey] = true
        else delete next[d.docKey]
      }
      return next
    })
  }

  const aplicarResponsavelLista = (lista: DocPrevisto[]) => {
    if (respLoteSel !== '__MANTER__') {
      setResponsaveisDocs((prev) => {
        const next = { ...prev }
        for (const d of lista) {
          if (respLoteSel) next[d.docKey] = respLoteSel
          else delete next[d.docKey]
        }
        return next
      })
    }
    if (discLoteSel) {
      setDisciplinasDocs((prev) => {
        const next = { ...prev }
        for (const d of lista) {
          next[d.docKey] = discLoteSel
        }
        return next
      })
    }
  }

  const aplicarResponsavelSelecionados = () => {
    aplicarResponsavelLista(
      documentosFiltrados.filter((d) => Boolean(docsSelecionadosLote[d.docKey])),
    )
  }

  const aplicarResponsavelTodos = () => {
    aplicarResponsavelLista(documentosFiltrados)
  }

  const aplicarResponsavelAoTipo = () => {
    if (!filtroTipoDoc) return
    aplicarResponsavelLista(documentosPrevistos.filter((d) => d.tipoCodigo === filtroTipoDoc))
  }

  const aplicarResponsavelAoEscopo = () => {
    if (!filtroEscopo) return
    aplicarResponsavelLista(documentosPrevistos.filter((d) => pertenceAoEscopo(d, filtroEscopo)))
  }

  const hierarquiaPayloadJson = useMemo(
    () => serializarHierarquiaPayload(hierarquia, ehModelo2),
    [hierarquia, ehModelo2],
  )

  const responsaveisPayloadJson = useMemo(() => {
    const keysValidas = new Set(documentosPrevistos.map((d) => d.docKey))
    const filtrado: Record<string, string> = {}
    for (const [k, v] of Object.entries(responsaveisDocs)) {
      if (keysValidas.has(k) && v) filtrado[k] = v
    }
    return Object.keys(filtrado).length ? JSON.stringify(filtrado) : ''
  }, [documentosPrevistos, responsaveisDocs])

  const disciplinasPayloadJson = useMemo(() => {
    const filtrado: Record<string, string> = {}
    for (const d of documentosPrevistos) {
      filtrado[d.docKey] = disciplinasDocs[d.docKey] || 'MEC'
    }
    return Object.keys(filtrado).length ? JSON.stringify(filtrado) : ''
  }, [documentosPrevistos, disciplinasDocs])

  const irParaEtapa = (destino: 1 | 2 | 3 | 4) => {
    if (destino > 1 && !ordemCadastrosId) {
      setErroLocal('Selecione a Ordem de Serviço Oficial na Etapa 1 antes de avançar.')
      setEtapa(1)
      return
    }
    if (destino > 2) {
      const erroHierarquia = validarHierarquiaLocal(hierarquia, ehModelo2)
      if (erroHierarquia) {
        setErroLocal(erroHierarquia)
        setEtapa(2)
        return
      }
    }
    setErroLocal(null)
    setEtapa(destino)
  }

  const handleFormKeyDown: React.KeyboardEventHandler<HTMLFormElement> = (e) => {
    if (e.key === 'Enter' && etapa !== 4) {
      const target = e.target as HTMLElement | null
      if (target && target.tagName !== 'TEXTAREA') {
        e.preventDefault()
      }
    }
  }

  const handleFormSubmit: React.FormEventHandler<HTMLFormElement> = (e) => {
    if (etapa !== 4) {
      e.preventDefault()
      return
    }
    if (!ordemCadastrosId) {
      e.preventDefault()
      setErroLocal('Selecione uma Ordem de Serviço Oficial.')
      setEtapa(1)
      return
    }
    const erroHierarquia = validarHierarquiaLocal(hierarquia, ehModelo2)
    if (erroHierarquia) {
      e.preventDefault()
      setErroLocal(erroHierarquia)
      setEtapa(2)
      return
    }
    setSubmitting(true)
  }

  return {
    etapa,
    ordemCadastrosId,
    usinaId,
    setUsinaId,
    modeloCodigo,
    ehModelo2,
    descricao,
    setDescricao,
    criadoPor,
    setCriadoPor,
    hierarquia,
    docsPadraoSemArvore,
    setDocsPadraoSemArvore,
    tiposLoteItens,
    setTiposLoteItens,
    responsaveisDocs,
    setResponsaveisDocs,
    disciplinasDocs,
    setDisciplinasDocs,
    docsSelecionadosLote,
    setDocsSelecionadosLote,
    respLoteSel,
    setRespLoteSel,
    discLoteSel,
    setDiscLoteSel,
    filtroTipoDoc,
    setFiltroTipoDoc,
    filtroEscopo,
    setFiltroEscopo,
    erroLocal,
    submitting,
    formRef,
    osSelecionada,
    usinasEscopo,
    handleTrocarOs,
    handleTrocarModelo,
    adicionarConjunto,
    removerConjunto,
    atualizarConjunto,
    adicionarSubconjunto,
    removerSubconjunto,
    atualizarSubconjunto,
    adicionarItemM2,
    removerItemM2,
    atualizarItemM2,
    adicionarItemM1,
    removerItemM1,
    atualizarItemM1,
    aplicarTiposATodosItens,
    documentosPrevistos,
    opcoesFiltroTipo,
    opcoesFiltroEscopo,
    documentosFiltrados,
    temFiltroAtivo,
    totalSubconjuntos,
    totalItens,
    totalComResponsavel,
    todosVisiveisSelecionados,
    toggleSelecionarTodos,
    aplicarResponsavelSelecionados,
    aplicarResponsavelTodos,
    aplicarResponsavelAoTipo,
    aplicarResponsavelAoEscopo,
    hierarquiaPayloadJson,
    responsaveisPayloadJson,
    disciplinasPayloadJson,
    irParaEtapa,
    handleFormKeyDown,
    handleFormSubmit,
  }
}
