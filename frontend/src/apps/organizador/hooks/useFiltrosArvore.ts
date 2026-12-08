import { useMemo, useState } from 'react'
import { correspondeBusca, type ModoBusca } from '../../../utils/busca'
import type { ConjuntoNode, OrganizadorDetalheInitialData } from '../types'
import {
  calcularKpisArvore,
  documentoTemAlgumArquivo,
  toggleSetValue,
  type AlertaFiltro,
  type ArquivoFiltro,
} from '../utils/documentos'

export function useFiltrosArvore(
  conjuntosState: ConjuntoNode[],
  filtrosIniciais: OrganizadorDetalheInitialData['filtros_iniciais'],
  usuarioAtualNome: string,
) {
  const [busca, setBusca] = useState(filtrosIniciais.q || '')
  const [modoBusca, setModoBusca] = useState<ModoBusca>('palavras')
  const [dataEntrega, setDataEntrega] = useState(filtrosIniciais.data_entrega || '')
  const [conjuntosSel, setConjuntosSel] = useState<Set<string>>(
    () => new Set(filtrosIniciais.conjuntos),
  )
  const [tiposSel, setTiposSel] = useState<Set<string>>(() => new Set(filtrosIniciais.tipos))
  const [respSel, setRespSel] = useState<Set<string>>(() => new Set(filtrosIniciais.responsaveis))
  const [etapasSel, setEtapasSel] = useState<Set<string>>(() => new Set(filtrosIniciais.etapas))
  const [prazoFiltro, setPrazoFiltro] = useState<AlertaFiltro>('')
  const [arquivoFiltro, setArquivoFiltro] = useState<ArquivoFiltro>('')

  const opcoesFiltros = useMemo(() => {
    const tipos = new Map<string, number>()
    const responsaveis = new Map<string, number>()
    const etapas = new Map<string, number>()
    let semArquivo = 0
    let comArquivo = 0

    conjuntosState.forEach((c) => {
      c.subconjuntos.forEach((s) => {
        s.itens.forEach((i) => {
          i.documentos.forEach((d) => {
            if (d.tipo_documento) {
              tipos.set(d.tipo_documento, (tipos.get(d.tipo_documento) || 0) + 1)
            }
            if (d.responsavel) {
              responsaveis.set(d.responsavel, (responsaveis.get(d.responsavel) || 0) + 1)
            }
            if (d.status) {
              etapas.set(d.status, (etapas.get(d.status) || 0) + 1)
            }
            if (documentoTemAlgumArquivo(d)) comArquivo += 1
            else semArquivo += 1
          })
        })
      })
    })

    return {
      tipos: Array.from(tipos.entries()).sort((a, b) => a[0].localeCompare(b[0])),
      responsaveis: Array.from(responsaveis.entries()).sort((a, b) =>
        a[0].localeCompare(b[0], 'pt-BR'),
      ),
      etapas: Array.from(etapas.entries()).sort((a, b) => a[0].localeCompare(b[0], 'pt-BR')),
      semArquivo,
      comArquivo,
    }
  }, [conjuntosState])

  const temFiltroDoc = Boolean(
    busca.trim() ||
      dataEntrega ||
      tiposSel.size > 0 ||
      respSel.size > 0 ||
      etapasSel.size > 0 ||
      prazoFiltro ||
      arquivoFiltro,
  )
  const temAlgumFiltro = temFiltroDoc || conjuntosSel.size > 0

  const arvoreFiltrada: ConjuntoNode[] = useMemo(() => {
    const termo = busca.trim().toLowerCase()

    return conjuntosState
      .filter((c) => conjuntosSel.size === 0 || conjuntosSel.has(c.acronimo_vv))
      .map((c) => {
        const subconjuntosFiltrados = c.subconjuntos
          .map((s) => {
            const itensFiltrados = s.itens
              .map((it) => {
                const docsFiltrados = it.documentos.filter((d) => {
                  if (tiposSel.size > 0 && !tiposSel.has(d.tipo_documento)) return false
                  if (respSel.size > 0 && !respSel.has(d.responsavel)) return false
                  if (etapasSel.size > 0 && !etapasSel.has(d.status)) return false
                  if (prazoFiltro && d.alerta_prazo !== prazoFiltro) return false
                  if (arquivoFiltro === 'sem_arquivo' && documentoTemAlgumArquivo(d)) return false
                  if (arquivoFiltro === 'com_arquivo' && !documentoTemAlgumArquivo(d)) return false
                  if (dataEntrega) {
                    if (!d.data_emissao_final_iso || d.data_emissao_final_iso > dataEntrega) {
                      return false
                    }
                  }
                  if (!termo) return true
                  const textoPesquisavel = [
                    d.codigo_completo,
                    d.nome_completo_formatado,
                    d.tipo_documento,
                    d.tipo_documento_display,
                    d.revisao,
                    d.status,
                    d.responsavel,
                    d.modelo_3d_nome,
                    d.detalhamento_2d_nome,
                    ...(d.adicionais || []).flatMap((ad) => [
                      ad.finalidade_display,
                      ad.nome_arquivo,
                      ad.descricao,
                    ]),
                    it.titulo_3,
                    s.titulo_2,
                    c.titulo_1,
                  ]
                    .filter(Boolean)
                    .join(' ')
                  return correspondeBusca(textoPesquisavel, termo, modoBusca)
                })
                return { ...it, documentos: docsFiltrados }
              })
              .filter((it) => !temFiltroDoc || it.documentos.length > 0)

            return { ...s, itens: itensFiltrados }
          })
          .filter((s) => !temFiltroDoc || s.itens.length > 0)

        return { ...c, subconjuntos: subconjuntosFiltrados }
      })
      .filter((c) => !temFiltroDoc || c.subconjuntos.length > 0)
  }, [
    conjuntosState,
    conjuntosSel,
    tiposSel,
    respSel,
    etapasSel,
    prazoFiltro,
    arquivoFiltro,
    dataEntrega,
    busca,
    modoBusca,
    temFiltroDoc,
  ])

  const idsVisiveis = useMemo(() => {
    const ids: number[] = []
    arvoreFiltrada.forEach((c) =>
      c.subconjuntos.forEach((s) =>
        s.itens.forEach((i) => i.documentos.forEach((d) => ids.push(d.id))),
      ),
    )
    return ids
  }, [arvoreFiltrada])

  const kpis = useMemo(() => calcularKpisArvore(arvoreFiltrada), [arvoreFiltrada])

  function limparFiltros() {
    setBusca('')
    setDataEntrega('')
    setConjuntosSel(new Set())
    setTiposSel(new Set())
    setRespSel(new Set())
    setEtapasSel(new Set())
    setPrazoFiltro('')
    setArquivoFiltro('')
  }

  function filtrarMeusItens() {
    if (!usuarioAtualNome) return
    setRespSel((prev) => toggleSetValue(prev, usuarioAtualNome))
  }

  return {
    busca,
    setBusca,
    modoBusca,
    setModoBusca,
    dataEntrega,
    setDataEntrega,
    conjuntosSel,
    toggleConjunto: (vv: string) => setConjuntosSel((prev) => toggleSetValue(prev, vv)),
    tiposSel,
    toggleTipo: (t: string) => setTiposSel((prev) => toggleSetValue(prev, t)),
    respSel,
    toggleResp: (r: string) => setRespSel((prev) => toggleSetValue(prev, r)),
    etapasSel,
    toggleEtapa: (et: string) => setEtapasSel((prev) => toggleSetValue(prev, et)),
    prazoFiltro,
    setPrazoFiltro,
    arquivoFiltro,
    setArquivoFiltro,
    opcoesFiltros,
    temFiltroDoc,
    temAlgumFiltro,
    arvoreFiltrada,
    idsVisiveis,
    kpis,
    limparFiltros,
    filtrarMeusItens,
  }
}
