import React, { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2, X } from 'lucide-react'
import type { ConjuntoNode } from '../types'
import { FormConjunto } from './arvore/FormConjunto'
import { FormDocumento } from './arvore/FormDocumento'
import { FormItem } from './arvore/FormItem'
import { FormSubconjunto } from './arvore/FormSubconjunto'
import type {
  ArvoreModalOpcoes,
  ArvoreModalSpec,
  CascataDocRow,
  CascataFilhoRow,
} from './arvore/types'

export type { ArvoreModalSpec }

interface Props {
  spec: ArvoreModalSpec | null
  csrfToken: string
  usuarioAtual: string
  opcoes: ArvoreModalOpcoes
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

  const [codigo, setCodigo] = useState('')
  const [titulo, setTitulo] = useState('')
  const [criadoPor, setCriadoPor] = useState(usuarioAtual)

  const [subconjuntoId, setSubconjuntoId] = useState<string>('')
  const [subconjuntoOpcoes, setSubconjuntoOpcoes] = useState<Array<{ id: number; label: string }>>([])

  const [tipoDocumento, setTipoDocumento] = useState('')
  const [disciplina, setDisciplina] = useState('MEC')
  const [responsavel, setResponsavel] = useState('')
  const [dataEmissaoIni, setDataEmissaoIni] = useState('')
  const [dataEmissaoFim, setDataEmissaoFim] = useState('')
  const [esconderT2, setEsconderT2] = useState(false)
  const [esconderT3, setEsconderT3] = useState(false)
  const [t2Custom, setT2Custom] = useState('')
  const [t3Custom, setT3Custom] = useState('')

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

                {spec.kind === 'conjunto' && (
                  <FormConjunto
                    spec={spec}
                    opcoes={opcoes}
                    codigo={codigo}
                    setCodigo={setCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                    cascataFilhos={cascataFilhos}
                    setCascataFilhos={setCascataFilhos}
                    adicionarLinhaFilho={adicionarLinhaFilho}
                  />
                )}

                {spec.kind === 'subconjunto' && (
                  <FormSubconjunto
                    opcoes={opcoes}
                    codigo={codigo}
                    setCodigo={setCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                  />
                )}

                {spec.kind === 'item' && (
                  <FormItem
                    spec={spec}
                    opcoes={opcoes}
                    subconjuntoOpcoes={subconjuntoOpcoes}
                    subconjuntoId={subconjuntoId}
                    setSubconjuntoId={setSubconjuntoId}
                    codigo={codigo}
                    setCodigo={setCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                    cascataDocs={cascataDocs}
                    setCascataDocs={setCascataDocs}
                    adicionarLinhaDoc={adicionarLinhaDoc}
                  />
                )}

                {spec.kind === 'documento' && (
                  <FormDocumento
                    spec={spec}
                    opcoes={opcoes}
                    tipoDocumento={tipoDocumento}
                    setTipoDocumento={setTipoDocumento}
                    disciplina={disciplina}
                    setDisciplina={setDisciplina}
                    responsavel={responsavel}
                    setResponsavel={setResponsavel}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                    dataEmissaoIni={dataEmissaoIni}
                    setDataEmissaoIni={setDataEmissaoIni}
                    dataEmissaoFim={dataEmissaoFim}
                    setDataEmissaoFim={setDataEmissaoFim}
                    esconderT2={esconderT2}
                    setEsconderT2={setEsconderT2}
                    esconderT3={esconderT3}
                    setEsconderT3={setEsconderT3}
                    t2Custom={t2Custom}
                    setT2Custom={setT2Custom}
                    t3Custom={t3Custom}
                    setT3Custom={setT3Custom}
                  />
                )}
              </>
            )}
          </div>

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
