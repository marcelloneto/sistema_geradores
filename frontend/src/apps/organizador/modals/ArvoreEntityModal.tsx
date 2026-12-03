import React, { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Layers, Loader2, Plus, Trash2, X } from 'lucide-react'
import type { ConjuntoNode } from '../types'

export type ArvoreModalSpec =
  | {
      kind: 'conjunto'
      mode: 'create' | 'edit'
      url: string
      title: string
      osId: number
      ehModelo2: boolean
      numeroDoc: string
      nomeOs: string
      modeloDisplay: string
      initial?: { acronimo_vv: string; titulo_1: string; criado_por: string }
    }
  | {
      kind: 'subconjunto'
      mode: 'create' | 'edit'
      url: string
      title: string
      conjuntoId: number
      initial?: { acronimo_uu: string; titulo_2: string; criado_por: string }
    }
  | {
      kind: 'item'
      mode: 'create' | 'edit'
      url: string
      title: string
      ehModelo2: boolean
      subconjuntoId?: number
      conjuntoId?: number
      initial?: { subconjunto: number; acronimo_tt: string; titulo_3: string; criado_por: string }
    }
  | {
      kind: 'documento'
      mode: 'create' | 'edit'
      url: string
      title: string
      itemId: number
      ehModelo2: boolean
      codigoAtual?: string
      initial?: {
        tipo_documento: string
        disciplina: string
        responsavel: string
        data_emissao_inicial: string
        data_emissao_final: string
        esconder_titulo_2: boolean
        esconder_titulo_3: boolean
        titulo_2_custom: string
        titulo_3_custom: string
        criado_por: string
      }
    }

interface CascataDocMeta {
  disciplina: string
  responsavel: string
}

interface CascataFilhoRow {
  uid: number
  codigo: string
  nome: string
  item_codigo: string
  item_nome: string
  tipos_doc: string[]
  docs_config: Record<string, CascataDocMeta>
}

interface CascataDocRow {
  uid: number
  tipo_documento: string
  disciplina: string
  responsavel: string
  status: string
  revisao: string
  data_emissao_inicial: string
  data_emissao_final: string
}

interface Props {
  spec: ArvoreModalSpec | null
  csrfToken: string
  usuarioAtual: string
  opcoes: {
    status: string[]
    tipos_documento: { codigo: string; nome: string }[]
    disciplinas: { value: string; label: string }[]
    revisoes: string[]
    responsaveis: string[]
    componentes_sugeridos: string[]
  }
  onFechar: () => void
  onSucesso: (conjuntos: ConjuntoNode[], mensagem: string, abrirNoChave?: string) => void
}

let rowUidSeq = 1

export const ArvoreEntityModal: React.FC<Props> = ({
  spec,
  csrfToken,
  usuarioAtual,
  opcoes,
  onFechar,
  onSucesso,
}) => {
  const [carregando, setCarregando] = useState(false)
  const [salvando, setSalvando] = useState(false)
  const [erros, setErros] = useState<string[]>([])

  // Campos comuns
  const [codigo, setCodigo] = useState('')
  const [titulo, setTitulo] = useState('')
  const [criadoPor, setCriadoPor] = useState(usuarioAtual)

  // Item: subconjunto/componente
  const [subconjuntoId, setSubconjuntoId] = useState<string>('')
  const [subconjuntoOpcoes, setSubconjuntoOpcoes] = useState<Array<{ id: number; label: string }>>([])

  // Documento / Info
  const [tipoDocumento, setTipoDocumento] = useState('')
  const [disciplina, setDisciplina] = useState('MEC')
  const [responsavel, setResponsavel] = useState('')
  const [dataEmissaoIni, setDataEmissaoIni] = useState('')
  const [dataEmissaoFim, setDataEmissaoFim] = useState('')
  const [esconderT2, setEsconderT2] = useState(false)
  const [esconderT3, setEsconderT3] = useState(false)
  const [t2Custom, setT2Custom] = useState('')
  const [t3Custom, setT3Custom] = useState('')

  // Cascata
  const [cascataFilhos, setCascataFilhos] = useState<CascataFilhoRow[]>([])
  const [cascataDocs, setCascataDocs] = useState<CascataDocRow[]>([])

  useEffect(() => {
    if (!spec) return
    setErros([])
    setSalvando(false)
    setCascataFilhos([])
    setCascataDocs([])

    let cancelado = false
    async function hidratar() {
      if (!spec) return
      setCarregando(true)
      try {
        const sep = spec.url.includes('?') ? '&' : '?'
        const resp = await fetch(`${spec.url}${sep}format=json`, {
          headers: { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest' },
          credentials: 'same-origin',
        })
        const data = await resp.json()
        if (cancelado) return

        const ini = data?.initial || {}
        if (spec.kind === 'conjunto') {
          setCodigo(ini.acronimo_vv ?? spec.initial?.acronimo_vv ?? '')
          setTitulo(ini.titulo_1 ?? spec.initial?.titulo_1 ?? '')
          setCriadoPor(ini.criado_por || spec.initial?.criado_por || usuarioAtual)
        } else if (spec.kind === 'subconjunto') {
          setCodigo(ini.acronimo_uu ?? spec.initial?.acronimo_uu ?? '')
          setTitulo(ini.titulo_2 ?? spec.initial?.titulo_2 ?? '')
          setCriadoPor(ini.criado_por || spec.initial?.criado_por || usuarioAtual)
        } else if (spec.kind === 'item') {
          setCodigo(ini.acronimo_tt ?? spec.initial?.acronimo_tt ?? '')
          setTitulo(ini.titulo_3 ?? spec.initial?.titulo_3 ?? '')
          setCriadoPor(ini.criado_por || spec.initial?.criado_por || usuarioAtual)
          setSubconjuntoOpcoes(data?.subconjunto_opcoes || [])
          setSubconjuntoId(
            String(ini.subconjunto ?? spec.initial?.subconjunto ?? spec.subconjuntoId ?? ''),
          )
        } else if (spec.kind === 'documento') {
          setTipoDocumento(ini.tipo_documento ?? spec.initial?.tipo_documento ?? '')
          setDisciplina(ini.disciplina ?? spec.initial?.disciplina ?? 'MEC')
          setResponsavel(ini.responsavel ?? spec.initial?.responsavel ?? '')
          setDataEmissaoIni(ini.data_emissao_inicial ?? spec.initial?.data_emissao_inicial ?? '')
          setDataEmissaoFim(ini.data_emissao_final ?? spec.initial?.data_emissao_final ?? '')
          setEsconderT2(Boolean(ini.esconder_titulo_2 ?? spec.initial?.esconder_titulo_2 ?? false))
          setEsconderT3(Boolean(ini.esconder_titulo_3 ?? spec.initial?.esconder_titulo_3 ?? false))
          setT2Custom(ini.titulo_2_custom ?? spec.initial?.titulo_2_custom ?? '')
          setT3Custom(ini.titulo_3_custom ?? spec.initial?.titulo_3_custom ?? '')
          setCriadoPor(ini.criado_por || spec.initial?.criado_por || usuarioAtual)
        }
      } catch {
        if (!cancelado) setErros(['Não foi possível carregar os dados do formulário.'])
      } finally {
        if (!cancelado) setCarregando(false)
      }
    }

    hidratar()
    return () => {
      cancelado = true
    }
  }, [spec, usuarioAtual])

  if (!spec) return null

  const adicionarLinhaFilho = () => {
    const dig = spec.kind === 'conjunto' && spec.ehModelo2 ? 3 : 2
    let maior = 0
    for (const r of cascataFilhos) {
      if (/^\d+$/.test(r.codigo.trim())) maior = Math.max(maior, parseInt(r.codigo.trim(), 10))
    }
    rowUidSeq += 1
    setCascataFilhos((prev) => [
      ...prev,
      {
        uid: rowUidSeq,
        codigo: String(maior + 1).padStart(dig, '0'),
        nome: '',
        item_codigo: '',
        item_nome: '',
        tipos_doc: [],
        docs_config: {},
      },
    ])
  }

  const adicionarLinhaDoc = (tipoPre = '') => {
    if (tipoPre && cascataDocs.some((d) => d.tipo_documento === tipoPre)) return
    rowUidSeq += 1
    setCascataDocs((prev) => [
      ...prev,
      {
        uid: rowUidSeq,
        tipo_documento: tipoPre,
        disciplina: 'MEC',
        responsavel: '',
        status: opcoes.status[0] || 'Não iniciado',
        revisao: opcoes.revisoes[0] || 'R00',
        data_emissao_inicial: '',
        data_emissao_final: '',
      },
    ])
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setErros([])
    setSalvando(true)
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', csrfToken)

      let abrirNoChave: string | undefined
      let msgSucesso = 'Registro salvo com sucesso!'

      if (spec.kind === 'conjunto') {
        fd.append('os', String(spec.osId))
        fd.append('acronimo_vv', codigo.trim())
        fd.append('titulo_1', titulo.trim())
        fd.append('criado_por', criadoPor)
        if (spec.mode === 'create' && cascataFilhos.length > 0) {
          fd.append(
            'cascata_payload',
            JSON.stringify(
              cascataFilhos.map(
                ({ codigo: c, nome, item_codigo, item_nome, tipos_doc, docs_config }) => ({
                  codigo: c,
                  nome,
                  item_codigo,
                  item_nome,
                  tipos_doc,
                  docs_config,
                }),
              ),
            ),
          )
        }
        msgSucesso =
          spec.mode === 'create'
            ? `${spec.ehModelo2 ? 'Componente' : 'Conjunto'} criado com sucesso!`
            : `${spec.ehModelo2 ? 'Componente' : 'Conjunto'} atualizado com sucesso!`
      } else if (spec.kind === 'subconjunto') {
        fd.append('conjunto', String(spec.conjuntoId))
        fd.append('acronimo_uu', codigo.trim())
        fd.append('titulo_2', titulo.trim())
        fd.append('criado_por', criadoPor)
        abrirNoChave = `c-${spec.conjuntoId}`
        msgSucesso =
          spec.mode === 'create'
            ? 'Subconjunto criado com sucesso!'
            : 'Subconjunto atualizado com sucesso!'
      } else if (spec.kind === 'item') {
        fd.append('subconjunto', subconjuntoId || String(spec.subconjuntoId || ''))
        fd.append('acronimo_tt', codigo.trim())
        fd.append('titulo_3', titulo.trim())
        fd.append('criado_por', criadoPor)
        if (spec.mode === 'create' && cascataDocs.length > 0) {
          fd.append(
            'cascata_payload',
            JSON.stringify(
              cascataDocs.map(
                ({
                  tipo_documento,
                  disciplina: disc,
                  responsavel: r,
                  status: st,
                  revisao: rev,
                  data_emissao_inicial: di,
                  data_emissao_final: df,
                }) => ({
                  tipo_documento,
                  disciplina: disc,
                  responsavel: r,
                  status: st,
                  revisao: rev,
                  data_emissao_inicial: di,
                  data_emissao_final: df,
                }),
              ),
            ),
          )
        }
        if (spec.conjuntoId) abrirNoChave = `c-${spec.conjuntoId}`
        else if (spec.subconjuntoId) abrirNoChave = `s-${spec.subconjuntoId}`
        msgSucesso =
          spec.mode === 'create' ? 'Item criado com sucesso!' : 'Item atualizado com sucesso!'
      } else if (spec.kind === 'documento') {
        fd.append('item', String(spec.itemId))
        fd.append('tipo_documento', tipoDocumento)
        fd.append('disciplina', disciplina || 'MEC')
        fd.append('responsavel', responsavel)
        fd.append('data_emissao_inicial', dataEmissaoIni)
        fd.append('data_emissao_final', dataEmissaoFim)
        if (esconderT2) fd.append('esconder_titulo_2', 'on')
        if (esconderT3) fd.append('esconder_titulo_3', 'on')
        fd.append('titulo_2_custom', t2Custom)
        fd.append('titulo_3_custom', t3Custom)
        fd.append('criado_por', criadoPor)
        abrirNoChave = `i-${spec.itemId}`
        msgSucesso =
          spec.mode === 'create'
            ? 'Documento adicionado ao item!'
            : 'Informações do documento atualizadas!'
      }

      const resp = await fetch(spec.url, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': csrfToken,
        },
        credentials: 'same-origin',
        body: fd,
      })
      const data = await resp.json()
      if (!resp.ok || !data.success) {
        setErros(data.errors || [data.error || 'Erro ao salvar o registro.'])
        return
      }
      onSucesso(data.conjuntos || [], msgSucesso, abrirNoChave)
      onFechar()
    } catch {
      setErros(['Erro de comunicação ao salvar o registro.'])
    } finally {
      setSalvando(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-5"
      onClick={() => !salvando && onFechar()}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between gap-3 bg-gradient-to-r from-slate-900 to-slate-800 px-5 py-4 text-white">
          <div className="min-w-0">
            <h2 className="truncate text-base font-bold">{spec.title}</h2>
            {spec.kind === 'conjunto' && (
              <p className="mt-0.5 text-xs text-slate-300">{spec.modeloDisplay}</p>
            )}
          </div>
          <button
            type="button"
            onClick={onFechar}
            disabled={salvando}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <form onSubmit={handleSubmit} className="flex min-h-0 flex-1 flex-col">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {carregando ? (
              <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
                <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
                Carregando dados...
              </div>
            ) : (
              <>
                {erros.length > 0 && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 space-y-1">
                    <div className="flex items-center gap-1.5 font-bold">
                      <AlertTriangle className="h-4 w-4 shrink-0" /> Verifique os campos:
                    </div>
                    {erros.map((err, idx) => (
                      <div key={idx}>• {err}</div>
                    ))}
                  </div>
                )}

                {/* CONJUNTO / COMPONENTE */}
                {spec.kind === 'conjunto' && (
                  <>
                    <div className="rounded-xl border border-blue-200 bg-blue-50/70 px-3.5 py-2.5 text-xs text-slate-700">
                      <div>
                        <strong>Código gerado:</strong>{' '}
                        <code className="rounded border border-blue-200 bg-white px-1.5 py-0.5 font-mono text-blue-700">
                          {spec.ehModelo2
                            ? `XX.${spec.numeroDoc}.${codigo || '001'}.TTT`
                            : `XX.${spec.numeroDoc}.${codigo || '01'}.UU.TT`}
                        </code>
                      </div>
                      <div className="mt-1 text-[11px] text-slate-500">
                        {spec.nomeOs.toUpperCase()} —{' '}
                        {(titulo || (spec.ehModelo2 ? 'COMPONENTE' : 'CONJUNTO')).toUpperCase()} —
                        ITEM — TIPO
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
                      <div className="sm:col-span-4">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nº Componente (VVV) *' : 'Nº Conjunto (VV) *'}
                        </label>
                        <input
                          type="text"
                          required
                          value={codigo}
                          onChange={(e) => setCodigo(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                        />
                      </div>
                      <div className="sm:col-span-8">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nome do Componente' : 'Título 1 (Nome do Conjunto)'}
                        </label>
                        <input
                          type="text"
                          value={titulo}
                          onChange={(e) => setTitulo(e.target.value)}
                          placeholder={spec.ehModelo2 ? 'Ex.: Estator Completo' : 'Ex.: Estrutura'}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                        />
                      </div>
                    </div>

                    {spec.ehModelo2 && opcoes.componentes_sugeridos.length > 0 && (
                      <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                        <div className="mb-1.5 text-[11px] font-bold text-slate-600">
                          Sugestões de Componentes:
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {opcoes.componentes_sugeridos.map((c) => (
                            <button
                              key={c}
                              type="button"
                              onClick={() => setTitulo(c)}
                              className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-700 hover:border-blue-400 hover:text-blue-700"
                            >
                              {c}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    <div>
                      <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                        Criado por *
                      </label>
                      <select
                        required
                        value={criadoPor}
                        onChange={(e) => setCriadoPor(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                      >
                        <option value="">Selecione...</option>
                        {opcoes.responsaveis.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    </div>

                    {spec.mode === 'create' && (
                      <div className="border-t border-slate-200 pt-3">
                        <div className="mb-2 flex items-center justify-between gap-2">
                          <span className="flex items-center gap-1.5 text-xs font-bold uppercase text-slate-600">
                            <Layers className="h-3.5 w-3.5 text-blue-600" />
                            {spec.ehModelo2
                              ? 'Itens iniciais em cascata (opcional)'
                              : 'Subconjuntos iniciais em cascata (opcional)'}
                          </span>
                          <button
                            type="button"
                            onClick={adicionarLinhaFilho}
                            className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-1 text-xs font-bold text-blue-700 hover:bg-blue-100"
                          >
                            <Plus className="h-3 w-3" />
                            {spec.ehModelo2 ? 'Adicionar Item' : 'Adicionar Subconjunto'}
                          </button>
                        </div>
                        <div className="space-y-2">
                          {cascataFilhos.map((row) => (
                            <div
                              key={row.uid}
                              className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3"
                            >
                              <div className="grid grid-cols-12 items-center gap-2">
                                <input
                                  type="text"
                                  value={row.codigo}
                                  onChange={(e) =>
                                    setCascataFilhos((prev) =>
                                      prev.map((r) =>
                                        r.uid === row.uid ? { ...r, codigo: e.target.value } : r,
                                      ),
                                    )
                                  }
                                  placeholder={spec.ehModelo2 ? '001' : '01'}
                                  className="col-span-3 rounded-lg border border-slate-300 bg-white px-2 py-1 font-mono text-xs"
                                />
                                <input
                                  type="text"
                                  value={row.nome}
                                  onChange={(e) =>
                                    setCascataFilhos((prev) =>
                                      prev.map((r) =>
                                        r.uid === row.uid ? { ...r, nome: e.target.value } : r,
                                      ),
                                    )
                                  }
                                  placeholder={
                                    spec.ehModelo2 ? 'Nome do Item' : 'Nome do Subconjunto'
                                  }
                                  className="col-span-8 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                                />
                                <button
                                  type="button"
                                  onClick={() =>
                                    setCascataFilhos((prev) => prev.filter((r) => r.uid !== row.uid))
                                  }
                                  className="col-span-1 flex justify-end text-rose-600 hover:text-rose-800"
                                >
                                  <Trash2 className="h-4 w-4" />
                                </button>
                              </div>
                              <div className="flex flex-wrap gap-1">
                                {opcoes.tipos_documento.map((td) => {
                                  const on = row.tipos_doc.includes(td.codigo)
                                  return (
                                    <button
                                      key={td.codigo}
                                      type="button"
                                      title={`${td.codigo} — ${td.nome}`}
                                      onClick={() =>
                                        setCascataFilhos((prev) =>
                                          prev.map((r) => {
                                            if (r.uid !== row.uid) return r
                                            const novosTipos = on
                                              ? r.tipos_doc.filter((x) => x !== td.codigo)
                                              : [...r.tipos_doc, td.codigo]
                                            const novosCfg = { ...r.docs_config }
                                            if (!on && !novosCfg[td.codigo]) {
                                              novosCfg[td.codigo] = {
                                                disciplina: 'MEC',
                                                responsavel: '',
                                              }
                                            }
                                            return {
                                              ...r,
                                              tipos_doc: novosTipos,
                                              docs_config: novosCfg,
                                            }
                                          }),
                                        )
                                      }
                                      className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold cursor-pointer ${
                                        on
                                          ? 'border-blue-600 bg-blue-600 text-white'
                                          : 'border-slate-300 bg-white text-slate-600 hover:border-blue-400'
                                      }`}
                                    >
                                      {td.codigo}
                                    </button>
                                  )
                                })}
                              </div>
                              {row.tipos_doc.length > 0 && (
                                <div className="space-y-1.5 border-t border-slate-200 pt-2">
                                  {row.tipos_doc.map((codDoc) => {
                                    const cfgDoc = row.docs_config[codDoc] || {
                                      disciplina: 'MEC',
                                      responsavel: '',
                                    }
                                    return (
                                      <div
                                        key={codDoc}
                                        className="grid grid-cols-1 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 sm:grid-cols-12"
                                      >
                                        <div className="flex items-center gap-1.5 sm:col-span-3">
                                          <span className="rounded bg-blue-600 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white">
                                            {codDoc}
                                          </span>
                                          <span className="truncate text-[11px] font-semibold text-slate-600">
                                            {opcoes.tipos_documento.find((t) => t.codigo === codDoc)
                                              ?.nome || codDoc}
                                          </span>
                                        </div>
                                        <div className="sm:col-span-4">
                                          <select
                                            value={cfgDoc.disciplina}
                                            onChange={(e) =>
                                              setCascataFilhos((prev) =>
                                                prev.map((r) =>
                                                  r.uid === row.uid
                                                    ? {
                                                        ...r,
                                                        docs_config: {
                                                          ...r.docs_config,
                                                          [codDoc]: {
                                                            ...cfgDoc,
                                                            disciplina: e.target.value,
                                                          },
                                                        },
                                                      }
                                                    : r,
                                                ),
                                              )
                                            }
                                            aria-label={`Disciplina de ${codDoc}`}
                                            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs font-semibold"
                                          >
                                            {opcoes.disciplinas.map((d) => (
                                              <option key={d.value} value={d.value}>
                                                {d.label}
                                              </option>
                                            ))}
                                          </select>
                                        </div>
                                        <div className="sm:col-span-5">
                                          <select
                                            value={cfgDoc.responsavel}
                                            onChange={(e) =>
                                              setCascataFilhos((prev) =>
                                                prev.map((r) =>
                                                  r.uid === row.uid
                                                    ? {
                                                        ...r,
                                                        docs_config: {
                                                          ...r.docs_config,
                                                          [codDoc]: {
                                                            ...cfgDoc,
                                                            responsavel: e.target.value,
                                                          },
                                                        },
                                                      }
                                                    : r,
                                                ),
                                              )
                                            }
                                            aria-label={`Responsável de ${codDoc}`}
                                            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs"
                                          >
                                            <option value="">Sem responsável</option>
                                            {opcoes.responsaveis.map((u) => (
                                              <option key={u} value={u}>
                                                {u}
                                              </option>
                                            ))}
                                          </select>
                                        </div>
                                      </div>
                                    )
                                  })}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                )}

                {/* SUBCONJUNTO */}
                {spec.kind === 'subconjunto' && (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
                      <div className="sm:col-span-4">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Nº Subconjunto (UU) *
                        </label>
                        <input
                          type="text"
                          required
                          value={codigo}
                          onChange={(e) => setCodigo(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                        />
                      </div>
                      <div className="sm:col-span-8">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Título 2 (Opcional)
                        </label>
                        <input
                          type="text"
                          value={titulo}
                          onChange={(e) => setTitulo(e.target.value)}
                          placeholder="Ex.: Base / Carcaça"
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                        Criado por *
                      </label>
                      <select
                        required
                        value={criadoPor}
                        onChange={(e) => setCriadoPor(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                      >
                        <option value="">Selecione...</option>
                        {opcoes.responsaveis.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    </div>
                  </>
                )}

                {/* ITEM */}
                {spec.kind === 'item' && (
                  <>
                    {subconjuntoOpcoes.length > 0 && (
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Componente *' : 'Subconjunto *'}
                        </label>
                        <select
                          required
                          value={subconjuntoId}
                          onChange={(e) => setSubconjuntoId(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        >
                          {subconjuntoOpcoes.map((s) => (
                            <option key={s.id} value={String(s.id)}>
                              {s.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
                      <div className="sm:col-span-4">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nº Item (TTT) *' : 'Nº Item (TT) *'}
                        </label>
                        <input
                          type="text"
                          required
                          value={codigo}
                          onChange={(e) => setCodigo(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 font-mono text-sm"
                        />
                      </div>
                      <div className="sm:col-span-8">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nome do Item' : 'Título 3 (Opcional)'}
                        </label>
                        <input
                          type="text"
                          value={titulo}
                          onChange={(e) => setTitulo(e.target.value)}
                          placeholder="Ex.: Enrolamento do Estator"
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                        Criado por *
                      </label>
                      <select
                        required
                        value={criadoPor}
                        onChange={(e) => setCriadoPor(e.target.value)}
                        className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                      >
                        <option value="">Selecione...</option>
                        {opcoes.responsaveis.map((r) => (
                          <option key={r} value={r}>
                            {r}
                          </option>
                        ))}
                      </select>
                    </div>

                    {spec.mode === 'create' && (
                      <div className="border-t border-slate-200 pt-3">
                        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-bold uppercase text-slate-600">
                            Documentos iniciais (opcional)
                          </span>
                          <div className="flex flex-wrap gap-1">
                            {['DT', 'LM', 'PRO', 'MC'].map((cod) => (
                              <button
                                key={cod}
                                type="button"
                                onClick={() => adicionarLinhaDoc(cod)}
                                className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                              >
                                + {cod}
                              </button>
                            ))}
                            <button
                              type="button"
                              onClick={() => adicionarLinhaDoc('')}
                              className="inline-flex items-center gap-1 rounded-lg border border-blue-300 bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700"
                            >
                              <Plus className="h-3 w-3" /> Doc
                            </button>
                          </div>
                        </div>
                        <div className="space-y-2">
                          {cascataDocs.map((row) => (
                            <div
                              key={row.uid}
                              className="grid grid-cols-12 items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 p-2.5"
                            >
                              <select
                                value={row.tipo_documento}
                                onChange={(e) =>
                                  setCascataDocs((prev) =>
                                    prev.map((r) =>
                                      r.uid === row.uid
                                        ? { ...r, tipo_documento: e.target.value }
                                        : r,
                                    ),
                                  )
                                }
                                className="col-span-4 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                              >
                                <option value="">Tipo...</option>
                                {opcoes.tipos_documento.map((t) => (
                                  <option key={t.codigo} value={t.codigo}>
                                    {t.codigo} — {t.nome}
                                  </option>
                                ))}
                              </select>
                              <select
                                value={row.disciplina}
                                onChange={(e) =>
                                  setCascataDocs((prev) =>
                                    prev.map((r) =>
                                      r.uid === row.uid ? { ...r, disciplina: e.target.value } : r,
                                    ),
                                  )
                                }
                                className="col-span-2 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs font-semibold"
                              >
                                {opcoes.disciplinas.map((d) => (
                                  <option key={d.value} value={d.value}>
                                    {d.label}
                                  </option>
                                ))}
                              </select>
                              <select
                                value={row.responsavel}
                                onChange={(e) =>
                                  setCascataDocs((prev) =>
                                    prev.map((r) =>
                                      r.uid === row.uid ? { ...r, responsavel: e.target.value } : r,
                                    ),
                                  )
                                }
                                className="col-span-3 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                              >
                                <option value="">Sem responsável</option>
                                {opcoes.responsaveis.map((u) => (
                                  <option key={u} value={u}>
                                    {u}
                                  </option>
                                ))}
                              </select>
                              <select
                                value={row.revisao}
                                onChange={(e) =>
                                  setCascataDocs((prev) =>
                                    prev.map((r) =>
                                      r.uid === row.uid ? { ...r, revisao: e.target.value } : r,
                                    ),
                                  )
                                }
                                className="col-span-2 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                              >
                                {opcoes.revisoes.map((rv) => (
                                  <option key={rv} value={rv}>
                                    {rv}
                                  </option>
                                ))}
                              </select>
                              <button
                                type="button"
                                onClick={() =>
                                  setCascataDocs((prev) => prev.filter((r) => r.uid !== row.uid))
                                }
                                className="col-span-1 flex justify-end text-rose-600"
                              >
                                <Trash2 className="h-4 w-4" />
                              </button>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                )}

                {/* DOCUMENTO / INFO */}
                {spec.kind === 'documento' && (
                  <>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-12">
                      <div className="sm:col-span-7">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Tipo de Documento *
                        </label>
                        <select
                          required
                          value={tipoDocumento}
                          onChange={(e) => setTipoDocumento(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        >
                          <option value="">Selecione...</option>
                          {opcoes.tipos_documento.map((t) => (
                            <option key={t.codigo} value={t.codigo}>
                              {t.codigo} — {t.nome}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="sm:col-span-5">
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Disciplina *
                        </label>
                        <select
                          required
                          value={disciplina}
                          onChange={(e) => setDisciplina(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        >
                          {opcoes.disciplinas.map((d) => (
                            <option key={d.value} value={d.value}>
                              {d.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Responsável
                        </label>
                        <select
                          value={responsavel}
                          onChange={(e) => setResponsavel(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        >
                          <option value="">Sem responsável definido</option>
                          {opcoes.responsaveis.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Criado por *
                        </label>
                        <select
                          required
                          value={criadoPor}
                          onChange={(e) => setCriadoPor(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        >
                          <option value="">Selecione...</option>
                          {opcoes.responsaveis.map((r) => (
                            <option key={r} value={r}>
                              {r}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Data de Emissão Inicial
                        </label>
                        <input
                          type="date"
                          value={dataEmissaoIni}
                          onChange={(e) => setDataEmissaoIni(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          Data de Emissão Final
                        </label>
                        <input
                          type="date"
                          value={dataEmissaoFim}
                          onChange={(e) => setDataEmissaoFim(e.target.value)}
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 sm:grid-cols-2">
                      <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={esconderT2}
                          onChange={(e) => setEsconderT2(e.target.checked)}
                          className="rounded text-blue-600"
                        />
                        {spec.ehModelo2 ? 'Ocultar nome do Componente' : 'Ocultar Título 2'}
                      </label>
                      <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={esconderT3}
                          onChange={(e) => setEsconderT3(e.target.checked)}
                          className="rounded text-blue-600"
                        />
                        {spec.ehModelo2 ? 'Ocultar nome do Item' : 'Ocultar Título 3'}
                      </label>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nome do Componente (Customizado)' : 'Título 2 Customizado'}
                        </label>
                        <input
                          type="text"
                          value={t2Custom}
                          onChange={(e) => setT2Custom(e.target.value)}
                          placeholder="Opcional"
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-bold uppercase text-slate-600">
                          {spec.ehModelo2 ? 'Nome do Item (Customizado)' : 'Título 3 Customizado'}
                        </label>
                        <input
                          type="text"
                          value={t3Custom}
                          onChange={(e) => setT3Custom(e.target.value)}
                          placeholder="Opcional"
                          className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
                        />
                      </div>
                    </div>
                  </>
                )}
              </>
            )}
          </div>

          {/* Footer */}
          <div className="flex items-center justify-end gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3.5">
            <button
              type="button"
              onClick={onFechar}
              disabled={salvando}
              className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={carregando || salvando}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-5 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-700 disabled:opacity-60"
            >
              {salvando ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <CheckCircle2 className="h-4 w-4" />
              )}
              {salvando ? 'Salvando...' : 'Salvar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
