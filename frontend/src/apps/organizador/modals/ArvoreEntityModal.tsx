import React, { useEffect, useState } from 'react'
import { useAvisoSaida } from '../../../utils/useAvisoSaida'
import { AlertTriangle, CheckCircle2, Loader2, X } from 'lucide-react'
import type { ConjuntoNode } from '../types'
import { FormConjunto } from './arvore/FormConjunto'
import { FormDocumento } from './arvore/FormDocumento'
import { FormItem } from './arvore/FormItem'
import { FormSubconjunto } from './arvore/FormSubconjunto'
import { itensDoRamo, SeletoresHierarquia, subconjuntosDoConjunto } from './arvore/SeletoresHierarquia'
import type {
  ArvoreModalOpcoes,
  ArvoreModalSpec,
  CascataDocRow,
  CascataItem,
  CascataSubconjunto,
  CaminhoVinculo,
  OpcoesVinculo,
} from './arvore/types'

export type { ArvoreModalSpec }

interface Props {
  spec: ArvoreModalSpec | null
  csrfToken: string
  usuarioAtual: string
  opcoes: ArvoreModalOpcoes
  onFechar: () => void
  onSucesso: (conjuntos: ConjuntoNode[], mensagem: string, abrirNos?: string[]) => void
}

const CAMINHO_VAZIO: CaminhoVinculo = { conjunto: '', subconjunto: '', item: '' }
const OPCOES_VAZIAS: OpcoesVinculo = { conjuntos: [], subconjuntos: [], itens: [] }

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
  const [alterado, setAlterado] = useState(false)
  useAvisoSaida(Boolean(spec) && (alterado || salvando))

  const [codigo, setCodigo] = useState('')
  const [titulo, setTitulo] = useState('')
  const [criadoPor, setCriadoPor] = useState(usuarioAtual)

  const [caminho, setCaminho] = useState(CAMINHO_VAZIO)
  const [opcoesVinculo, setOpcoesVinculo] = useState(OPCOES_VAZIAS)
  const [codigoEditadoManualmente, setCodigoEditadoManualmente] = useState(false)
  const [specCarregada, setSpecCarregada] = useState<ArvoreModalSpec | null>(null)

  const [tipoDocumento, setTipoDocumento] = useState('')
  const [disciplina, setDisciplina] = useState('MEC')
  const [responsavel, setResponsavel] = useState('')
  const [dataEmissaoIni, setDataEmissaoIni] = useState('')
  const [dataEmissaoFim, setDataEmissaoFim] = useState('')
  const [esconderT2, setEsconderT2] = useState(false)
  const [esconderT3, setEsconderT3] = useState(false)
  const [t2Custom, setT2Custom] = useState('')
  const [t3Custom, setT3Custom] = useState('')

  const [subconjuntosIniciais, setSubconjuntosIniciais] = useState<CascataSubconjunto[]>([])
  const [itensIniciais, setItensIniciais] = useState<CascataItem[]>([])
  const [cascataDocs, setCascataDocs] = useState<CascataDocRow[]>([])

  useEffect(() => {
    if (!spec) return
    setErros([])
    setAlterado(false)
    setSalvando(false)
    setSpecCarregada(null)
    setCaminho(CAMINHO_VAZIO)
    setOpcoesVinculo(OPCOES_VAZIAS)
    setCodigoEditadoManualmente(false)
    setSubconjuntosIniciais([])
    setItensIniciais([])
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

        if (!resp.ok || !data.success) {
          setErros(data.errors || [data.error || 'Não foi possível carregar o formulário.'])
          return
        }

        const ini = data.initial || {}
        setOpcoesVinculo({
          conjuntos: data.conjunto_opcoes || [],
          subconjuntos: data.subconjunto_opcoes || [],
          itens: data.item_opcoes || [],
        })
        setCaminho({
          conjunto: String(ini.conjunto ?? ''),
          subconjunto: String(ini.subconjunto ?? ''),
          item: String(ini.item ?? ''),
        })
        setSpecCarregada(spec)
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

  const ehModelo2 = 'ehModelo2' in spec && spec.ehModelo2
  const paiSelecionado = spec.kind === 'subconjunto' ? caminho.conjunto
    : spec.kind === 'item' ? caminho.subconjunto
    : spec.kind === 'documento' ? caminho.item
    : String(spec.osId)
  const podeSalvar = specCarregada === spec && Boolean(paiSelecionado)

  const editarCodigo = (value: string) => {
    setCodigoEditadoManualmente(true)
    setCodigo(value)
  }

  const alterarVinculo = (nivel: keyof CaminhoVinculo, id: string) => {
    const novo = { ...caminho, [nivel]: id }
    if (nivel === 'conjunto') {
      novo.subconjunto = String(subconjuntosDoConjunto(opcoesVinculo, id)[0]?.id ?? '')
      novo.item = ''
    }
    if (spec.kind === 'documento' && nivel !== 'item') {
      const primeiro = itensDoRamo(opcoesVinculo, novo, ehModelo2)[0]
      novo.item = String(primeiro?.id ?? '')
      if (ehModelo2) novo.subconjunto = String(primeiro?.subconjunto_id ?? '')
    }
    setCaminho(novo)

    if (spec.mode !== 'create' || codigoEditadoManualmente) return
    if (spec.kind === 'subconjunto') {
      setCodigo(opcoesVinculo.conjuntos.find((item) => String(item.id) === novo.conjunto)?.next_code ?? '')
    } else if (spec.kind === 'item') {
      setCodigo(opcoesVinculo.subconjuntos.find((item) => String(item.id) === novo.subconjunto)?.next_code ?? '')
    }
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
    if (!podeSalvar || salvando) return
    setErros([])
    setSalvando(true)
    try {
      const fd = new FormData()
      fd.append('csrfmiddlewaretoken', csrfToken)

      let abrirNos: string[] | undefined
      let msgSucesso = 'Registro salvo com sucesso!'

      if (spec.kind === 'conjunto') {
        fd.append('os', String(spec.osId))
        fd.append('acronimo_vv', codigo.trim())
        fd.append('titulo_1', titulo.trim())
        fd.append('criado_por', criadoPor)
        if (spec.mode === 'create') {
          const linhas = spec.ehModelo2 ? itensIniciais : subconjuntosIniciais
          if (linhas.length) fd.append('cascata_payload', JSON.stringify(linhas))
        }
        msgSucesso =
          spec.mode === 'create'
            ? `${spec.ehModelo2 ? 'Componente' : 'Conjunto'} criado com sucesso!`
            : `${spec.ehModelo2 ? 'Componente' : 'Conjunto'} atualizado com sucesso!`
      } else if (spec.kind === 'subconjunto') {
        fd.append('conjunto', caminho.conjunto)
        fd.append('acronimo_uu', codigo.trim())
        fd.append('titulo_2', titulo.trim())
        fd.append('criado_por', criadoPor)
        if (spec.mode === 'create' && itensIniciais.length) {
          fd.append('cascata_payload', JSON.stringify(itensIniciais))
        }
        abrirNos = [`c-${caminho.conjunto}`]
        msgSucesso =
          spec.mode === 'create'
            ? 'Subconjunto criado com sucesso!'
            : 'Subconjunto atualizado com sucesso!'
      } else if (spec.kind === 'item') {
        fd.append('subconjunto', caminho.subconjunto)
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
        abrirNos = ehModelo2 ? [`c-${caminho.conjunto}`] : [`c-${caminho.conjunto}`, `s-${caminho.subconjunto}`]
        msgSucesso =
          spec.mode === 'create' ? 'Item criado com sucesso!' : 'Item atualizado com sucesso!'
      } else if (spec.kind === 'documento') {
        fd.append('item', caminho.item)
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
        abrirNos = [`c-${caminho.conjunto}`, `s-${caminho.subconjunto}`, `i-${caminho.item}`]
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
      onSucesso(data.conjuntos || [], msgSucesso, abrirNos)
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

        <form onSubmit={handleSubmit} onChange={() => setAlterado(true)} className="flex min-h-0 flex-1 flex-col">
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

                {specCarregada === spec && spec.kind !== 'conjunto' && (
                  <SeletoresHierarquia
                    tipo={spec.kind}
                    ehModelo2={ehModelo2}
                    caminho={caminho}
                    opcoes={opcoesVinculo}
                    onAlterar={alterarVinculo}
                  />
                )}

                {specCarregada === spec && spec.kind === 'conjunto' && (
                  <FormConjunto
                    spec={spec}
                    opcoes={opcoes}
                    codigo={codigo}
                    setCodigo={setCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                    subconjuntos={subconjuntosIniciais}
                    onMudarSubconjuntos={setSubconjuntosIniciais}
                    itens={itensIniciais}
                    onMudarItens={setItensIniciais}
                  />
                )}

                {specCarregada === spec && spec.kind === 'subconjunto' && (
                  <FormSubconjunto
                    opcoes={opcoes}
                    itens={itensIniciais}
                    onMudarItens={spec.mode === 'create' ? setItensIniciais : undefined}
                    codigo={codigo}
                    setCodigo={editarCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                  />
                )}

                {specCarregada === spec && spec.kind === 'item' && (
                  <FormItem
                    spec={spec}
                    opcoes={opcoes}
                    codigo={codigo}
                    setCodigo={editarCodigo}
                    titulo={titulo}
                    setTitulo={setTitulo}
                    criadoPor={criadoPor}
                    setCriadoPor={setCriadoPor}
                    cascataDocs={cascataDocs}
                    setCascataDocs={setCascataDocs}
                    adicionarLinhaDoc={adicionarLinhaDoc}
                  />
                )}

                {specCarregada === spec && spec.kind === 'documento' && (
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
              disabled={!podeSalvar || carregando || salvando}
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
