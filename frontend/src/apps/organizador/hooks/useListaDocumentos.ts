import { useMemo } from 'react'
import type {
  CampoOrdenacaoLista,
  ConjuntoNode,
  DirecaoOrdenacaoLista,
  DocumentoItemNode,
  ItemNode,
  SubconjuntoNode,
} from '../types'

export interface LinhaListaDocumento {
  doc: DocumentoItemNode
  conjunto: ConjuntoNode
  subconjunto: SubconjuntoNode
  item: ItemNode
  isModelo2: boolean
  caminhoHierarquico: string
  dataOrdenacaoIso: string
}

const comparadorNatural = new Intl.Collator('pt-BR', {
  numeric: true,
  sensitivity: 'base',
})

function montarCaminhoHierarquico(
  conj: ConjuntoNode,
  sub: SubconjuntoNode,
  item: ItemNode,
  isModelo2: boolean,
): string {
  const parteConj = conj.titulo_1 ? `${conj.acronimo_vv} ${conj.titulo_1}` : conj.acronimo_vv
  const parteItem = item.titulo_3 ? `${item.acronimo_tt} ${item.titulo_3}` : item.acronimo_tt
  if (isModelo2) {
    return `${parteConj} › ${parteItem}`
  }
  const parteSub = sub.titulo_2 ? `${sub.acronimo_uu} ${sub.titulo_2}` : sub.acronimo_uu
  return `${parteConj} › ${parteSub} › ${parteItem}`
}

function compararOpcionalNoFinal(
  valA: string,
  valB: string,
  fator: number,
  comparar: (a: string, b: string) => number,
): number {
  const aVazio = !valA
  const bVazio = !valB
  if (aVazio && bVazio) return 0
  if (aVazio) return 1
  if (bVazio) return -1
  return comparar(valA, valB) * fator
}

export function useListaDocumentos(
  arvoreFiltrada: ConjuntoNode[],
  ordenarPor: CampoOrdenacaoLista,
  direcao: DirecaoOrdenacaoLista,
  osEhModelo2: boolean,
) {
  return useMemo(() => {
    const linhas: LinhaListaDocumento[] = []
    let totalItensSemDocumentos = 0
    let totalConjuntosSemDocumentos = 0

    for (const conj of arvoreFiltrada) {
      const isModelo2 = conj.modelo_codigo === 'modelo_2' || osEhModelo2
      let docsNoConjunto = 0
      for (const sub of conj.subconjuntos) {
        for (const item of sub.itens) {
          if (item.documentos.length === 0) {
            totalItensSemDocumentos += 1
            continue
          }
          for (const doc of item.documentos) {
            docsNoConjunto += 1
            linhas.push({
              doc,
              conjunto: conj,
              subconjunto: sub,
              item,
              isModelo2,
              caminhoHierarquico: montarCaminhoHierarquico(conj, sub, item, isModelo2),
              dataOrdenacaoIso: doc.data_emissao_final_iso || doc.data_emissao_inicial_iso || '',
            })
          }
        }
      }
      if (docsNoConjunto === 0) {
        totalConjuntosSemDocumentos += 1
      }
    }

    const fator = direcao === 'asc' ? 1 : -1

    linhas.sort((a, b) => {
      let cmp = 0
      if (ordenarPor === 'codigo') {
        cmp = comparadorNatural.compare(a.doc.codigo_completo, b.doc.codigo_completo) * fator
      } else if (ordenarPor === 'titulo') {
        cmp =
          comparadorNatural.compare(
            a.doc.nome_completo_formatado,
            b.doc.nome_completo_formatado,
          ) * fator
      } else if (ordenarPor === 'responsavel') {
        cmp = compararOpcionalNoFinal(
          (a.doc.responsavel || '').trim(),
          (b.doc.responsavel || '').trim(),
          fator,
          (x, y) => comparadorNatural.compare(x, y),
        )
      } else if (ordenarPor === 'data') {
        cmp = compararOpcionalNoFinal(
          a.dataOrdenacaoIso,
          b.dataOrdenacaoIso,
          fator,
          (x, y) => x.localeCompare(y),
        )
      }

      if (cmp !== 0) return cmp
      const desempateCodigo = comparadorNatural.compare(
        a.doc.codigo_completo,
        b.doc.codigo_completo,
      )
      return desempateCodigo !== 0 ? desempateCodigo : a.doc.id - b.doc.id
    })

    return {
      linhas,
      totalItensSemDocumentos,
      totalConjuntosSemDocumentos,
    }
  }, [arvoreFiltrada, ordenarPor, direcao, osEhModelo2])
}
