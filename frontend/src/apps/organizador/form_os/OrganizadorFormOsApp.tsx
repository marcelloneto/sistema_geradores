import React, { useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  FolderOpen,
  Layers,
  Plus,
  Trash2,
  Users,
} from 'lucide-react'
import type {
  ConjuntoNode,
  DocPrevisto,
  FormOsInitialData,
  ItemNode,
  SubconjuntoNode,
} from './types'

let uidCounter = 1
function nextUid(prefix: string): string {
  uidCounter += 1
  return `${prefix}_${uidCounter}`
}

function proximoCodigo(codigos: string[], digitos: number): string {
  let maior = 0
  for (const raw of codigos) {
    const v = raw.trim()
    if (/^\d+$/.test(v)) {
      const n = parseInt(v, 10)
      if (n > maior) maior = n
    }
  }
  return String(maior + 1).padStart(digitos, '0')
}

function extrairNumeroDoc(numero?: string): string {
  if (!numero) return 'YYYY'
  const dig = String(numero).replace(/\D/g, '')
  if (dig.length >= 4) return dig.slice(0, 4)
  return String(numero).split('.')[0].slice(0, 4) || 'YYYY'
}

function hidratarHierarquia(
  raw: FormOsInitialData['valores_iniciais']['hierarquia'],
): ConjuntoNode[] {
  return (raw || []).map((c) => ({
    uid: nextUid('conj'),
    acronimo_vv: c.acronimo_vv || '',
    titulo_1: c.titulo_1 || '',
    subconjuntos: (c.subconjuntos || []).map((s) => ({
      uid: nextUid('sub'),
      acronimo_uu: s.acronimo_uu || '',
      titulo_2: s.titulo_2 || '',
      itens: (s.itens || []).map((it) => ({
        uid: nextUid('it'),
        acronimo_tt: it.acronimo_tt || '',
        titulo_3: it.titulo_3 || '',
        tipos_doc: Array.isArray(it.tipos_doc) ? [...it.tipos_doc] : [],
      })),
    })),
    itens: (c.itens || []).map((it) => ({
      uid: nextUid('it'),
      acronimo_tt: it.acronimo_tt || '',
      titulo_3: it.titulo_3 || '',
      tipos_doc: Array.isArray(it.tipos_doc) ? [...it.tipos_doc] : [],
    })),
  }))
}

interface Props {
  initialData: FormOsInitialData
}

export const OrganizadorFormOsApp: React.FC<Props> = ({ initialData }) => {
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

  const [responsaveisDocs, setResponsaveisDocs] = useState<Record<string, string>>(
    () => ({ ...(vIni.responsaveis_docs || {}) }),
  )
  const [disciplinasDocs, setDisciplinasDocs] = useState<Record<string, string>>(
    () => ({ ...(vIni.disciplinas_docs || {}) }),
  )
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

  // --- Manipulação da Árvore (Etapa 2) ---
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

  const toggleTipoEmLista = (lista: string[], cod: string): string[] =>
    lista.includes(cod) ? lista.filter((x) => x !== cod) : [...lista, cod]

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

  // --- Documentos Previstos (Etapas 3 e 4) ---
  const documentosPrevistos = useMemo<DocPrevisto[]>(() => {
    const yyyy = extrairNumeroDoc(osSelecionada?.numero)
    const out: DocPrevisto[] = []

    if (hierarquia.length > 0) {
      for (const c of hierarquia) {
        const vv = c.acronimo_vv.trim() || (ehModelo2 ? '001' : '01')
        const conjLbl = ehModelo2
          ? `Comp. ${vv}${c.titulo_1 ? ` — ${c.titulo_1}` : ''}`
          : `Conj. ${vv}${c.titulo_1 ? ` — ${c.titulo_1}` : ''}`
        if (ehModelo2) {
          for (const it of c.itens) {
            const tt = it.acronimo_tt.trim() || '001'
            const itemKey = `${vv}|000|${tt}`
            const ctx = [c.titulo_1 || `Comp. ${vv}`, it.titulo_3 || `Item ${tt}`].join(' › ')
            for (const tipo of it.tipos_doc) {
              out.push({
                docKey: `${itemKey}::${tipo}`,
                codigoPrevisto: `${tipo}.${yyyy}.${vv}.${tt}`,
                tipoCodigo: tipo,
                tipoNome: tipoNomePorCodigo[tipo] || tipo,
                contexto: ctx,
                conjuntoKey: vv,
                conjuntoLabel: conjLbl,
              })
            }
          }
        } else {
          for (const s of c.subconjuntos) {
            const uu = s.acronimo_uu.trim() || '01'
            const subKey = `${vv}|${uu}`
            const subLbl = `Conj. ${vv} › Sub. ${uu}${s.titulo_2 ? ` — ${s.titulo_2}` : ''}`
            for (const it of s.itens) {
              const tt = it.acronimo_tt.trim() || '01'
              const itemKey = `${vv}|${uu}|${tt}`
              const ctx = [
                c.titulo_1 || `Conj. ${vv}`,
                s.titulo_2 || `Sub. ${uu}`,
                it.titulo_3 || `Item ${tt}`,
              ].join(' › ')
              for (const tipo of it.tipos_doc) {
                out.push({
                  docKey: `${itemKey}::${tipo}`,
                  codigoPrevisto: `${tipo}.${yyyy}.${vv}.${uu}.${tt}`,
                  tipoCodigo: tipo,
                  tipoNome: tipoNomePorCodigo[tipo] || tipo,
                  contexto: ctx,
                  conjuntoKey: vv,
                  conjuntoLabel: conjLbl,
                  subconjuntoKey: subKey,
                  subconjuntoLabel: subLbl,
                })
              }
            }
          }
        }
      }
    } else if (docsPadraoSemArvore.length > 0) {
      const itemKey = ehModelo2 ? '001|000|001' : '01|01|01'
      const base = ehModelo2 ? `${yyyy}.001.001` : `${yyyy}.01.01.01`
      const ctx = ehModelo2
        ? 'Estrutura inicial padrão (Componente 001 › Item 001)'
        : 'Estrutura inicial padrão (Conjunto 01 › Subconjunto 01 › Item 01)'
      for (const tipo of docsPadraoSemArvore) {
        out.push({
          docKey: `${itemKey}::${tipo}`,
          codigoPrevisto: `${tipo}.${base}`,
          tipoCodigo: tipo,
          tipoNome: tipoNomePorCodigo[tipo] || tipo,
          contexto: ctx,
          conjuntoKey: ehModelo2 ? '001' : '01',
          conjuntoLabel: ehModelo2 ? 'Comp. 001 (Padrão)' : 'Conj. 01 (Padrão)',
          subconjuntoKey: ehModelo2 ? undefined : '01|01',
          subconjuntoLabel: ehModelo2 ? undefined : 'Conj. 01 › Sub. 01 (Padrão)',
        })
      }
    }

    return out
  }, [hierarquia, docsPadraoSemArvore, ehModelo2, osSelecionada, tipoNomePorCodigo])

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

  const pertenceAoEscopo = (doc: DocPrevisto, escopo: string): boolean => {
    if (!escopo) return true
    if (escopo.startsWith('conj:')) return doc.conjuntoKey === escopo.slice(5)
    if (escopo.startsWith('sub:')) return doc.subconjuntoKey === escopo.slice(4)
    return true
  }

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

  // --- Payloads JSON serializados ---
  const hierarquiaPayloadJson = useMemo(() => {
    if (!hierarquia.length) return ''
    const data = hierarquia.map((c) =>
      ehModelo2
        ? {
            acronimo_vv: c.acronimo_vv.trim(),
            titulo_1: c.titulo_1.trim(),
            itens: c.itens.map((it) => ({
              acronimo_tt: it.acronimo_tt.trim(),
              titulo_3: it.titulo_3.trim(),
              tipos_doc: it.tipos_doc,
            })),
          }
        : {
            acronimo_vv: c.acronimo_vv.trim(),
            titulo_1: c.titulo_1.trim(),
            subconjuntos: c.subconjuntos.map((s) => ({
              acronimo_uu: s.acronimo_uu.trim(),
              titulo_2: s.titulo_2.trim(),
              itens: s.itens.map((it) => ({
                acronimo_tt: it.acronimo_tt.trim(),
                titulo_3: it.titulo_3.trim(),
                tipos_doc: it.tipos_doc,
              })),
            })),
          },
    )
    return JSON.stringify(data)
  }, [hierarquia, ehModelo2])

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
    setSubmitting(true)
  }

  const etapasMeta: Array<{ num: 1 | 2 | 3 | 4; titulo: string; icon: React.ReactNode }> = [
    { num: 1, titulo: 'Dados da OS', icon: <FolderOpen className="h-4 w-4" /> },
    { num: 2, titulo: 'Hierarquia & Docs', icon: <Layers className="h-4 w-4" /> },
    { num: 3, titulo: 'Responsáveis', icon: <Users className="h-4 w-4" /> },
    { num: 4, titulo: 'Revisão e Finalizar', icon: <ClipboardCheck className="h-4 w-4" /> },
  ]

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 pb-12">
      {/* Header */}
      <header className="bg-gradient-to-br from-slate-900 via-slate-800 to-slate-700 text-white pt-8 pb-20 px-4">
        <div className="max-w-4xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-sky-400/15 border border-sky-400/35 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-sky-200 mb-2">
              <FolderOpen className="h-3.5 w-3.5" /> Organizador de Projetos
            </div>
            <h1 className="text-2xl font-bold tracking-tight">{initialData.titulo}</h1>
            <p className="text-sm text-slate-300 mt-1">{initialData.subtitulo}</p>
          </div>
          <a
            href={initialData.voltar_url}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/25 bg-white/10 hover:bg-white/20 px-3.5 py-2 text-sm font-semibold text-white transition"
          >
            <ArrowLeft className="h-4 w-4" /> Voltar
          </a>
        </div>
      </header>

      {/* Main Card */}
      <main className="max-w-4xl mx-auto -mt-12 px-4">
        <div className="bg-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
          <form
            ref={formRef}
            method="post"
            action={initialData.post_url}
            onKeyDown={handleFormKeyDown}
            onSubmit={handleFormSubmit}
            className="p-6 md:p-8"
            noValidate
          >
            <input type="hidden" name="csrfmiddlewaretoken" value={initialData.csrf_token} />
            <input type="hidden" name="ordem_cadastros" value={ordemCadastrosId} />
            <input type="hidden" name="usina" value={usinaId} />
            <input type="hidden" name="modelo_codigo" value={modeloCodigo} />
            <input type="hidden" name="descricao" value={descricao} />
            <input type="hidden" name="criado_por" value={criadoPor} />
            <input type="hidden" name="hierarquia_os_payload" value={hierarquiaPayloadJson} />
            <input type="hidden" name="responsaveis_docs_payload" value={responsaveisPayloadJson} />
            <input type="hidden" name="disciplinas_docs_payload" value={disciplinasPayloadJson} />
            {hierarquia.length === 0 &&
              docsPadraoSemArvore.map((cod) => (
                <input key={cod} type="hidden" name="documentos_iniciais" value={cod} />
              ))}

            {/* Erros */}
            {(initialData.erros.length > 0 || erroLocal) && (
              <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800 space-y-1">
                <div className="flex items-center gap-2 font-semibold">
                  <AlertTriangle className="h-4 w-4 shrink-0" /> Verifique os dados antes de prosseguir:
                </div>
                {erroLocal && <div>• {erroLocal}</div>}
                {initialData.erros.map((err, i) => (
                  <div key={i}>• {err}</div>
                ))}
              </div>
            )}

            {/* Stepper */}
            <nav className="grid grid-cols-2 md:grid-cols-4 gap-2 pb-5 mb-6 border-b border-slate-200">
              {etapasMeta.map((st) => {
                const active = etapa === st.num
                const done = etapa > st.num
                return (
                  <button
                    key={st.num}
                    type="button"
                    onClick={() => irParaEtapa(st.num)}
                    className={`flex items-center gap-2 rounded-xl border px-3 py-2.5 text-left text-xs font-bold transition cursor-pointer ${
                      active
                        ? 'border-blue-600 bg-blue-600 text-white shadow-sm'
                        : done
                          ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                          : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-blue-50 hover:border-blue-300'
                    }`}
                  >
                    <span
                      className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-extrabold ${
                        active
                          ? 'bg-white/20 text-white'
                          : done
                            ? 'bg-emerald-200 text-emerald-900'
                            : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {st.num}
                    </span>
                    <span className="truncate">{st.titulo}</span>
                  </button>
                )
              })}
            </nav>

            {/* ETAPA 1 — DADOS DA OS */}
            {etapa === 1 && (
              <div className="space-y-5">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    Ordem de Serviço Oficial <span className="text-red-600">*</span>
                  </label>
                  <select
                    value={ordemCadastrosId}
                    onChange={(e) => handleTrocarOs(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
                  >
                    <option value="">Selecione uma Ordem de Serviço...</option>
                    {initialData.os_cadastros.map((os) => (
                      <option key={os.id} value={os.id}>
                        {os.label}
                      </option>
                    ))}
                  </select>

                  {osSelecionada && (
                    <div className="mt-3 rounded-xl border border-blue-200 bg-gradient-to-b from-slate-50 to-blue-50/70 p-4 grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
                      <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-500">Número</div>
                        <div className="font-mono font-bold text-blue-700 mt-0.5">
                          {osSelecionada.numero || '—'}
                        </div>
                      </div>
                      <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-500">Nome</div>
                        <div className="font-bold text-slate-900 mt-0.5">
                          {osSelecionada.nome || '—'}
                        </div>
                      </div>
                      <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-500">Cliente</div>
                        <div className="font-bold text-slate-900 mt-0.5">
                          {osSelecionada.cliente || 'Não informado'}
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {(!osSelecionada || (osSelecionada.tipo_planta || 'usina') === 'usina') && (
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                      Usina da Pasta
                    </label>
                    <select
                      value={usinaId}
                      onChange={(e) => setUsinaId(e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
                    >
                      <option value="">
                        {usinasEscopo.length === 0
                          ? 'Sem usina vinculada (pasta direto em Cliente / OS)'
                          : 'Automática (conforme escopo da OS)'}
                      </option>
                      {usinasEscopo.map((u) => (
                        <option key={u.id} value={String(u.id)}>
                          {u.estado ? `${u.nome} (${u.estado})` : u.nome}
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    Modelo de Estruturação / Código <span className="text-red-600">*</span>
                  </label>
                  <select
                    value={modeloCodigo}
                    onChange={(e) =>
                      handleTrocarModelo(e.target.value === 'modelo_2' ? 'modelo_2' : 'modelo_1')
                    }
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
                  >
                    {initialData.modelos.map((m) => (
                      <option key={m.value} value={m.value}>
                        {m.label}
                      </option>
                    ))}
                  </select>
                  <div className="mt-2 rounded-xl border border-blue-200 bg-blue-50/60 p-3 text-xs text-slate-700 space-y-1">
                    <div>
                      <strong>Formato:</strong>{' '}
                      <code className="bg-white px-1.5 py-0.5 rounded border border-blue-200 text-blue-700">
                        {ehModelo2
                          ? 'XX.YYYY.VVV.TTT (ex.: DT.2788.001.001)'
                          : 'XX.YYYY.VV.UU.TT (ex.: DT.2788.01.01.01)'}
                      </code>
                    </div>
                    <div>
                      <strong>Hierarquia:</strong>{' '}
                      {ehModelo2
                        ? 'OS → Componente (001, 002...) → Item (001, 002...) → Documentos'
                        : 'OS → Conjunto (01, 02...) → Subconjunto (01, 02...) → Item (01, 02...) → Documentos'}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                      Complemento / Descrição (opcional)
                    </label>
                    <input
                      type="text"
                      value={descricao}
                      onChange={(e) => setDescricao(e.target.value)}
                      placeholder="Padrão: usa o Nome da OS oficial"
                      className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                      Criado por
                    </label>
                    <select
                      value={criadoPor}
                      onChange={(e) => setCriadoPor(e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm focus:bg-white focus:border-blue-600 focus:outline-none"
                    >
                      <option value="">Selecione o responsável...</option>
                      {initialData.usuarios.map((u) => (
                        <option key={u.value} value={u.value}>
                          {u.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* ETAPA 2 — HIERARQUIA & DOCUMENTOS POR ITEM */}
            {etapa === 2 && (
              <div className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700 flex items-center gap-2">
                      <Layers className="h-4 w-4 text-blue-600" />
                      {ehModelo2
                        ? 'Componentes, Itens e Documentos (Modelo 2)'
                        : 'Conjuntos, Subconjuntos, Itens e Documentos (Modelo 1)'}
                      <span className="rounded-full bg-blue-100 text-blue-700 px-2 py-0.5 text-xs">
                        {hierarquia.length}
                      </span>
                    </h2>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Monte a árvore e selecione os tipos de documento em cada Item. Se preferir, deixe vazio para criar apenas a OS ou usar a estrutura padrão.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={adicionarConjunto}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-600 bg-blue-50 hover:bg-blue-100 px-3 py-1.5 text-xs font-bold text-blue-700 transition cursor-pointer"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    {ehModelo2 ? 'Adicionar Componente (VVV)' : 'Adicionar Conjunto (VV)'}
                  </button>
                </div>

                {/* Aplicar tipos em lote a todos os itens */}
                {totalItens > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-700 flex items-center gap-1.5">
                        <FileText className="h-3.5 w-3.5 text-blue-600" />
                        Aplicar tipos de documento em lote a todos os {totalItens} item(ns):
                      </span>
                      <button
                        type="button"
                        disabled={tiposLoteItens.length === 0}
                        onClick={aplicarTiposATodosItens}
                        className="rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-40 px-3 py-1 text-xs font-semibold text-white transition cursor-pointer"
                      >
                        Aplicar a todos os itens
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {initialData.tipos_documento.map((td) => {
                        const ativo = tiposLoteItens.includes(td.codigo)
                        return (
                          <button
                            key={td.codigo}
                            type="button"
                            title={`${td.codigo} — ${td.nome}`}
                            onClick={() =>
                              setTiposLoteItens((prev) => toggleTipoEmLista(prev, td.codigo))
                            }
                            className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold transition cursor-pointer ${
                              ativo
                                ? 'border-blue-600 bg-blue-600 text-white'
                                : 'border-slate-300 bg-white text-slate-700 hover:border-blue-400'
                            }`}
                          >
                            {td.codigo}
                          </button>
                        )
                      })}
                    </div>
                  </div>
                )}

                {hierarquia.length === 0 ? (
                  <div className="space-y-4">
                    <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-6 px-4 text-center text-xs text-slate-500">
                      Nenhum {ehModelo2 ? 'componente' : 'conjunto'} adicionado. Clique no botão acima para montar a árvore agora ou selecione documentos iniciais padrão abaixo.
                    </div>
                    <div className="rounded-xl border border-slate-200 p-4 space-y-2.5">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold uppercase tracking-wider text-slate-600">
                          Documentos Iniciais Padrão (cria {ehModelo2 ? '001/001' : '01/01/01'})
                        </span>
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() =>
                              setDocsPadraoSemArvore(
                                initialData.tipos_documento.map((t) => t.codigo),
                              )
                            }
                            className="text-xs font-semibold text-blue-600 hover:underline cursor-pointer"
                          >
                            Marcar todos
                          </button>
                          <span className="text-slate-300">|</span>
                          <button
                            type="button"
                            onClick={() => setDocsPadraoSemArvore([])}
                            className="text-xs font-semibold text-slate-500 hover:underline cursor-pointer"
                          >
                            Limpar
                          </button>
                        </div>
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                        {initialData.tipos_documento.map((td) => {
                          const checked = docsPadraoSemArvore.includes(td.codigo)
                          return (
                            <label
                              key={td.codigo}
                              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold cursor-pointer transition ${
                                checked
                                  ? 'border-blue-600 bg-blue-50 text-blue-800'
                                  : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-blue-300'
                              }`}
                            >
                              <input
                                type="checkbox"
                                checked={checked}
                                onChange={() =>
                                  setDocsPadraoSemArvore((prev) =>
                                    toggleTipoEmLista(prev, td.codigo),
                                  )
                                }
                                className="rounded text-blue-600"
                              />
                              <span className="font-mono text-[11px] bg-slate-200/80 px-1.5 py-0.5 rounded">
                                {td.codigo}
                              </span>
                              <span className="truncate">{td.nome}</span>
                            </label>
                          )
                        })}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {hierarquia.map((conj) => (
                      <div
                        key={conj.uid}
                        className="rounded-xl border border-slate-300 bg-slate-50 p-4 space-y-3"
                      >
                        <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-end">
                          <div className="sm:col-span-2">
                            <label className="block text-[11px] font-bold text-slate-600 mb-1">
                              {ehModelo2 ? 'Nº Comp. *' : 'Nº Conj. *'}
                            </label>
                            <input
                              type="text"
                              value={conj.acronimo_vv}
                              onChange={(e) =>
                                atualizarConjunto(conj.uid, { acronimo_vv: e.target.value })
                              }
                              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-mono"
                            />
                          </div>
                          <div className="sm:col-span-8">
                            <label className="block text-[11px] font-bold text-slate-600 mb-1">
                              {ehModelo2 ? 'Nome do Componente' : 'Nome do Conjunto'}
                            </label>
                            <input
                              type="text"
                              value={conj.titulo_1}
                              onChange={(e) =>
                                atualizarConjunto(conj.uid, { titulo_1: e.target.value })
                              }
                              placeholder={ehModelo2 ? 'Ex.: Estator' : 'Ex.: Estrutura'}
                              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                            />
                          </div>
                          <div className="sm:col-span-2 flex justify-end gap-1">
                            <button
                              type="button"
                              onClick={() =>
                                ehModelo2
                                  ? adicionarItemM2(conj.uid)
                                  : adicionarSubconjunto(conj.uid)
                              }
                              className="rounded-lg border border-blue-500 bg-white hover:bg-blue-50 px-2 py-1.5 text-xs font-bold text-blue-700 cursor-pointer"
                            >
                              {ehModelo2 ? '+ Item' : '+ Sub'}
                            </button>
                            <button
                              type="button"
                              onClick={() => removerConjunto(conj.uid)}
                              title="Remover"
                              className="rounded-lg border border-red-200 bg-white hover:bg-red-50 p-1.5 text-red-600 cursor-pointer"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </div>

                        {/* Filhos Modelo 2: Itens diretos */}
                        {ehModelo2 && conj.itens.length > 0 && (
                          <div className="space-y-2 pt-2 border-t border-slate-200">
                            {conj.itens.map((it) => (
                              <div
                                key={it.uid}
                                className="rounded-lg border border-slate-200 bg-white p-3 space-y-2"
                              >
                                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                                  <div className="sm:col-span-2">
                                    <input
                                      type="text"
                                      value={it.acronimo_tt}
                                      onChange={(e) =>
                                        atualizarItemM2(conj.uid, it.uid, {
                                          acronimo_tt: e.target.value,
                                        })
                                      }
                                      placeholder="001"
                                      className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-mono"
                                    />
                                  </div>
                                  <div className="sm:col-span-9">
                                    <input
                                      type="text"
                                      value={it.titulo_3}
                                      onChange={(e) =>
                                        atualizarItemM2(conj.uid, it.uid, {
                                          titulo_3: e.target.value,
                                        })
                                      }
                                      placeholder="Nome do Item (TTT)"
                                      className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                                    />
                                  </div>
                                  <div className="sm:col-span-1 flex justify-end">
                                    <button
                                      type="button"
                                      onClick={() => removerItemM2(conj.uid, it.uid)}
                                      className="rounded-lg border border-red-200 hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                                    >
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                  </div>
                                </div>
                                <div className="flex flex-wrap items-center gap-1 pt-1">
                                  <span className="text-[11px] text-slate-500 mr-1">Docs:</span>
                                  {initialData.tipos_documento.map((td) => {
                                    const ativo = it.tipos_doc.includes(td.codigo)
                                    return (
                                      <button
                                        key={td.codigo}
                                        type="button"
                                        title={`${td.codigo} — ${td.nome}`}
                                        onClick={() =>
                                          atualizarItemM2(conj.uid, it.uid, {
                                            tipos_doc: toggleTipoEmLista(it.tipos_doc, td.codigo),
                                          })
                                        }
                                        className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                                          ativo
                                            ? 'border-blue-600 bg-blue-600 text-white'
                                            : 'border-slate-300 bg-slate-50 text-slate-600 hover:border-blue-400'
                                        }`}
                                      >
                                        {td.codigo}
                                      </button>
                                    )
                                  })}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}

                        {/* Filhos Modelo 1: Subconjuntos -> Itens */}
                        {!ehModelo2 && conj.subconjuntos.length > 0 && (
                          <div className="space-y-2 pt-2 border-t border-slate-200">
                            {conj.subconjuntos.map((sub) => (
                              <div
                                key={sub.uid}
                                className="rounded-lg border border-slate-200 border-l-4 border-l-blue-500 bg-white p-3 space-y-2"
                              >
                                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                                  <div className="sm:col-span-2">
                                    <input
                                      type="text"
                                      value={sub.acronimo_uu}
                                      onChange={(e) =>
                                        atualizarSubconjunto(conj.uid, sub.uid, {
                                          acronimo_uu: e.target.value,
                                        })
                                      }
                                      placeholder="01"
                                      className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-mono"
                                    />
                                  </div>
                                  <div className="sm:col-span-7">
                                    <input
                                      type="text"
                                      value={sub.titulo_2}
                                      onChange={(e) =>
                                        atualizarSubconjunto(conj.uid, sub.uid, {
                                          titulo_2: e.target.value,
                                        })
                                      }
                                      placeholder="Nome do Subconjunto (UU)"
                                      className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                                    />
                                  </div>
                                  <div className="sm:col-span-3 flex justify-end gap-1">
                                    <button
                                      type="button"
                                      onClick={() => adicionarItemM1(conj.uid, sub.uid)}
                                      className="rounded-lg border border-blue-500 hover:bg-blue-50 px-2 py-1 text-xs font-bold text-blue-700 cursor-pointer"
                                    >
                                      + Item
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => removerSubconjunto(conj.uid, sub.uid)}
                                      className="rounded-lg border border-red-200 hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                                    >
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                  </div>
                                </div>

                                {sub.itens.length > 0 && (
                                  <div className="space-y-2 pl-3 border-l-2 border-slate-200">
                                    {sub.itens.map((it) => (
                                      <div
                                        key={it.uid}
                                        className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-2"
                                      >
                                        <div className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                                          <div className="sm:col-span-2">
                                            <input
                                              type="text"
                                              value={it.acronimo_tt}
                                              onChange={(e) =>
                                                atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                                  acronimo_tt: e.target.value,
                                                })
                                              }
                                              placeholder="01"
                                              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-mono"
                                            />
                                          </div>
                                          <div className="sm:col-span-9">
                                            <input
                                              type="text"
                                              value={it.titulo_3}
                                              onChange={(e) =>
                                                atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                                  titulo_3: e.target.value,
                                                })
                                              }
                                              placeholder="Nome do Item (TT)"
                                              className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                                            />
                                          </div>
                                          <div className="sm:col-span-1 flex justify-end">
                                            <button
                                              type="button"
                                              onClick={() =>
                                                removerItemM1(conj.uid, sub.uid, it.uid)
                                              }
                                              className="rounded-lg border border-red-200 bg-white hover:bg-red-50 p-1 text-red-600 cursor-pointer"
                                            >
                                              <Trash2 className="h-3.5 w-3.5" />
                                            </button>
                                          </div>
                                        </div>
                                        <div className="flex flex-wrap items-center gap-1">
                                          <span className="text-[11px] text-slate-500 mr-1">
                                            Docs:
                                          </span>
                                          {initialData.tipos_documento.map((td) => {
                                            const ativo = it.tipos_doc.includes(td.codigo)
                                            return (
                                              <button
                                                key={td.codigo}
                                                type="button"
                                                title={`${td.codigo} — ${td.nome}`}
                                                onClick={() =>
                                                  atualizarItemM1(conj.uid, sub.uid, it.uid, {
                                                    tipos_doc: toggleTipoEmLista(
                                                      it.tipos_doc,
                                                      td.codigo,
                                                    ),
                                                  })
                                                }
                                                className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold transition cursor-pointer ${
                                                  ativo
                                                    ? 'border-blue-600 bg-blue-600 text-white'
                                                    : 'border-slate-300 bg-white text-slate-600 hover:border-blue-400'
                                                }`}
                                              >
                                                {td.codigo}
                                              </button>
                                            )
                                          })}
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* ETAPA 3 — RESPONSÁVEIS POR DOCUMENTO */}
            {etapa === 3 && (
              <div className="space-y-4">
                <div>
                  <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700 flex items-center gap-2">
                    <Users className="h-4 w-4 text-blue-600" />
                    Responsáveis por Documento
                    <span className="rounded-full bg-blue-100 text-blue-700 px-2 py-0.5 text-xs">
                      {documentosPrevistos.length}
                    </span>
                  </h2>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Defina o responsável individualmente ou selecione vários documentos para aplicar em lote.
                  </p>
                </div>

                {documentosPrevistos.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-8 px-4 text-center text-xs text-slate-500">
                    Nenhum documento previsto. Volte à <strong>Etapa 2</strong> para marcar os tipos de documento nos itens, ou avance para criar a OS sem documentos.
                  </div>
                ) : (
                  <>
                    {/* Filtros por Tipo de Documento e Conjunto/Subconjunto (ou Componente) */}
                    <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3 grid grid-cols-1 md:grid-cols-12 gap-2.5 items-end">
                      <div className="md:col-span-5">
                        <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                          Filtrar por Tipo de Documento
                        </label>
                        <select
                          value={filtroTipoDoc}
                          onChange={(e) => setFiltroTipoDoc(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                        >
                          <option value="">Todos os tipos ({opcoesFiltroTipo.length})</option>
                          {opcoesFiltroTipo.map((t) => (
                            <option key={t.codigo} value={t.codigo}>
                              {t.codigo} — {t.nome}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="md:col-span-5">
                        <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                          {ehModelo2 ? 'Filtrar por Componente' : 'Filtrar por Conjunto / Subconjunto'}
                        </label>
                        <select
                          value={filtroEscopo}
                          onChange={(e) => setFiltroEscopo(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                        >
                          <option value="">
                            {ehModelo2 ? 'Todos os componentes' : 'Todos os conjuntos / subconjuntos'}
                          </option>
                          {opcoesFiltroEscopo.map((op) => (
                            <option key={op.value} value={op.value}>
                              {op.label}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="md:col-span-2 flex items-center justify-between md:justify-end gap-2">
                        {temFiltroAtivo ? (
                          <button
                            type="button"
                            onClick={() => {
                              setFiltroTipoDoc('')
                              setFiltroEscopo('')
                            }}
                            className="w-full rounded-lg border border-slate-300 bg-white hover:bg-slate-100 px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition cursor-pointer"
                          >
                            Limpar filtros
                          </button>
                        ) : (
                          <span className="text-[11px] text-slate-500">
                            {documentosFiltrados.length}/{documentosPrevistos.length}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Barra de aplicação em lote */}
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2.5">
                      <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 items-center">
                        <label className="md:col-span-4 flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={todosVisiveisSelecionados}
                            onChange={(e) => toggleSelecionarTodos(e.target.checked)}
                            className="rounded text-blue-600"
                          />
                          Selecionar todos {temFiltroAtivo ? `(${documentosFiltrados.length} filtrados)` : ''}
                        </label>
                        <div className="md:col-span-4">
                          <select
                            value={discLoteSel}
                            onChange={(e) => setDiscLoteSel(e.target.value)}
                            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          >
                            <option value="">Disciplina: manter atual</option>
                            {initialData.disciplinas.map((d) => (
                              <option key={d.value} value={d.value}>
                                Disciplina: {d.label} ({d.value})
                              </option>
                            ))}
                          </select>
                        </div>
                        <div className="md:col-span-4">
                          <select
                            value={respLoteSel}
                            onChange={(e) => setRespLoteSel(e.target.value)}
                            className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                          >
                            <option value="">Responsável: Sem responsável</option>
                            <option value="__MANTER__">Responsável: manter atual</option>
                            {initialData.usuarios.map((u) => (
                              <option key={u.value} value={u.value}>
                                {u.label}
                              </option>
                            ))}
                          </select>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-slate-200">
                        <button
                          type="button"
                          onClick={aplicarResponsavelSelecionados}
                          className="rounded-lg bg-blue-600 hover:bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white transition cursor-pointer"
                        >
                          Aplicar aos selecionados
                        </button>
                        <button
                          type="button"
                          onClick={aplicarResponsavelTodos}
                          className="rounded-lg border border-blue-600 bg-white hover:bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 transition cursor-pointer"
                        >
                          {temFiltroAtivo ? 'Aplicar aos filtrados' : 'Aplicar a todos'}
                        </button>
                        <button
                          type="button"
                          disabled={!filtroTipoDoc}
                          title={
                            filtroTipoDoc
                              ? `Aplicar a todos os documentos do tipo ${filtroTipoDoc}`
                              : 'Selecione um Tipo de Documento no filtro acima'
                          }
                          onClick={aplicarResponsavelAoTipo}
                          className="rounded-lg border border-indigo-600 bg-white hover:bg-indigo-50 disabled:opacity-40 disabled:cursor-not-allowed px-3 py-1.5 text-xs font-semibold text-indigo-700 transition cursor-pointer"
                        >
                          Aplicar ao tipo{filtroTipoDoc ? ` (${filtroTipoDoc})` : ''}
                        </button>
                        <button
                          type="button"
                          disabled={!filtroEscopo}
                          title={
                            filtroEscopo
                              ? 'Aplicar a todos os documentos do escopo selecionado no filtro'
                              : ehModelo2
                                ? 'Selecione um Componente no filtro acima'
                                : 'Selecione um Conjunto ou Subconjunto no filtro acima'
                          }
                          onClick={aplicarResponsavelAoEscopo}
                          className="rounded-lg border border-teal-600 bg-white hover:bg-teal-50 disabled:opacity-40 disabled:cursor-not-allowed px-3 py-1.5 text-xs font-semibold text-teal-700 transition cursor-pointer"
                        >
                          {ehModelo2 ? 'Aplicar ao componente' : 'Aplicar ao conjunto/subconjunto'}
                        </button>
                      </div>
                    </div>

                    {documentosFiltrados.length === 0 ? (
                      <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 py-6 px-4 text-center text-xs text-slate-500">
                        Nenhum documento corresponde aos filtros ativos.
                      </div>
                    ) : (
                      <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
                        {documentosFiltrados.map((doc) => (
                          <div
                            key={doc.docKey}
                            className="rounded-xl border border-slate-200 bg-white p-3 grid grid-cols-1 md:grid-cols-12 gap-2 items-center"
                          >
                            <div className="md:col-span-6 flex items-start gap-2.5 min-w-0">
                              <input
                                type="checkbox"
                                checked={Boolean(docsSelecionadosLote[doc.docKey])}
                                onChange={(e) =>
                                  setDocsSelecionadosLote((prev) => ({
                                    ...prev,
                                    [doc.docKey]: e.target.checked,
                                  }))
                                }
                                className="mt-1 rounded text-blue-600"
                              />
                              <div className="min-w-0">
                                <div className="flex flex-wrap items-center gap-1.5">
                                  <code className="text-xs font-bold text-blue-700">
                                    {doc.codigoPrevisto}
                                  </code>
                                  <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-slate-600">
                                    {doc.tipoNome}
                                  </span>
                                </div>
                                <div className="text-xs text-slate-500 truncate">{doc.contexto}</div>
                              </div>
                            </div>
                            <div className="md:col-span-2">
                              <select
                                value={disciplinasDocs[doc.docKey] || 'MEC'}
                                onChange={(e) => {
                                  const val = e.target.value || 'MEC'
                                  setDisciplinasDocs((prev) => ({ ...prev, [doc.docKey]: val }))
                                }}
                                title="Disciplina do documento"
                                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1.5 text-xs font-semibold focus:bg-white focus:border-blue-600"
                              >
                                {initialData.disciplinas.map((d) => (
                                  <option key={d.value} value={d.value}>
                                    {d.label}
                                  </option>
                                ))}
                              </select>
                            </div>
                            <div className="md:col-span-4">
                              <select
                                value={responsaveisDocs[doc.docKey] || ''}
                                onChange={(e) => {
                                  const val = e.target.value
                                  setResponsaveisDocs((prev) => {
                                    const next = { ...prev }
                                    if (val) next[doc.docKey] = val
                                    else delete next[doc.docKey]
                                    return next
                                  })
                                }}
                                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs focus:bg-white focus:border-blue-600"
                              >
                                <option value="">Sem responsável</option>
                                {initialData.usuarios.map((u) => (
                                  <option key={u.value} value={u.value}>
                                    {u.label}
                                  </option>
                                ))}
                              </select>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </>
                )}
              </div>
            )}

            {/* ETAPA 4 — REVISÃO E FINALIZAÇÃO */}
            {etapa === 4 && (
              <div className="space-y-4">
                <div className="rounded-xl border border-blue-200 bg-gradient-to-b from-slate-50 to-blue-50/70 p-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-blue-700 mb-3 flex items-center gap-1.5">
                    <ClipboardCheck className="h-4 w-4" /> Resumo Final da Ordem de Serviço
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
                    <div className="rounded-lg bg-white border border-slate-200 p-2.5 sm:col-span-2">
                      <div className="text-[10px] font-bold uppercase text-slate-500">OS Oficial</div>
                      <div className="font-bold text-slate-900 mt-0.5">
                        {osSelecionada?.label || 'Não selecionada'}
                      </div>
                    </div>
                    <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                      <div className="text-[10px] font-bold uppercase text-slate-500">Modelo</div>
                      <div className="font-bold text-blue-700 mt-0.5">
                        {ehModelo2 ? 'Modelo 2 (VVV.TTT)' : 'Modelo 1 (VV.UU.TT)'}
                      </div>
                    </div>
                    <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                      <div className="text-[10px] font-bold uppercase text-slate-500">
                        {ehModelo2 ? 'Componentes' : 'Conjuntos'}
                      </div>
                      <div className="text-base font-extrabold text-slate-900 mt-0.5">
                        {hierarquia.length}
                      </div>
                    </div>
                    {!ehModelo2 && (
                      <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                        <div className="text-[10px] font-bold uppercase text-slate-500">
                          Subconjuntos
                        </div>
                        <div className="text-base font-extrabold text-slate-900 mt-0.5">
                          {totalSubconjuntos}
                        </div>
                      </div>
                    )}
                    <div className="rounded-lg bg-white border border-slate-200 p-2.5">
                      <div className="text-[10px] font-bold uppercase text-slate-500">Itens</div>
                      <div className="text-base font-extrabold text-slate-900 mt-0.5">
                        {totalItens}
                      </div>
                    </div>
                    <div className="rounded-lg bg-white border border-slate-200 p-2.5 sm:col-span-3">
                      <div className="text-[10px] font-bold uppercase text-slate-500">
                        Documentos Previstos &amp; Responsáveis
                      </div>
                      <div className="font-bold text-slate-900 mt-0.5">
                        {documentosPrevistos.length} documento(s) • {totalComResponsavel} com
                        responsável atribuído
                      </div>
                    </div>
                  </div>
                </div>

                {documentosPrevistos.length > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2 max-h-64 overflow-y-auto">
                    <div className="text-xs font-bold uppercase tracking-wider text-slate-600">
                      Lista de Documentos que Serão Criados
                    </div>
                    {documentosPrevistos.map((d) => (
                      <div
                        key={d.docKey}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white border border-slate-200 px-3 py-1.5 text-xs"
                      >
                        <div>
                          <code className="font-bold text-blue-700 mr-2">{d.codigoPrevisto}</code>
                          <span className="text-slate-600">{d.contexto}</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <span className="rounded bg-indigo-50 border border-indigo-200 px-2 py-0.5 text-[11px] font-bold text-indigo-700">
                            {disciplinasDocs[d.docKey] || 'MEC'}
                          </span>
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                            {responsaveisDocs[d.docKey] || 'Sem responsável'}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Rodapé de navegação — Submit APENAS na Etapa 4 */}
            <div className="mt-6 pt-4 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <a
                  href={initialData.voltar_url}
                  className="rounded-xl border border-slate-300 bg-white hover:bg-slate-50 px-4 py-2 text-sm font-semibold text-slate-700 transition"
                >
                  Cancelar
                </a>
                {etapa > 1 && (
                  <button
                    type="button"
                    onClick={() => irParaEtapa((etapa - 1) as 1 | 2 | 3 | 4)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-blue-600 bg-white hover:bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 transition cursor-pointer"
                  >
                    <ArrowLeft className="h-4 w-4" /> Voltar
                  </button>
                )}
              </div>

              <div className="flex items-center gap-2">
                {etapa < 4 ? (
                  <button
                    type="button"
                    onClick={() => irParaEtapa((etapa + 1) as 1 | 2 | 3 | 4)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 px-5 py-2 text-sm font-bold text-white shadow-sm transition cursor-pointer"
                  >
                    Avançar <ArrowRight className="h-4 w-4" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 px-5 py-2 text-sm font-bold text-white shadow-sm transition cursor-pointer"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    {submitting ? 'Criando OS...' : 'Finalizar e Criar OS'}
                  </button>
                )}
              </div>
            </div>
          </form>
        </div>
      </main>
    </div>
  )
}
