import type { CategoriaLm, ItemLm } from '../types'

export interface TentativaModeloIa {
  ordem: number
  model: string
  label: string
  status: 'sucesso' | 'falha'
  motivo: string
  duracao_ms: number
}

export interface ExecucaoIaInfo {
  modelo: string
  modeloLabel: string
  modoCascata: boolean
  executouFallback: boolean
  tentativas: TentativaModeloIa[]
}

let uidSeq = 1

export function gerarUid(): string {
  uidSeq += 1
  return `lm-row-${uidSeq}-${Date.now()}`
}

export function normalizarItem(raw: Partial<ItemLm>): ItemLm {
  return {
    uid: raw.uid || gerarUid(),
    id: raw.id,
    categoria_item: (raw.categoria_item as CategoriaLm) || 'estrutural',
    pos: raw.pos || '',
    qtd: raw.qtd || '',
    descricao: raw.descricao || '',
    numero_peca: raw.numero_peca || '',
    documento_referencia_codigo: raw.documento_referencia_codigo || '',
    material_catalogo_id: raw.material_catalogo_id ?? null,
    material_catalogo_nome: raw.material_catalogo_nome || '',
    material_catalogo_tipo: raw.material_catalogo_tipo || '',
    material_catalogo_tipo_display: raw.material_catalogo_tipo_display || '',
    codigo_interno: raw.codigo_interno || '',
    bitola_identificada: raw.bitola_identificada || '',
    dimensoes_mm: raw.dimensoes_mm || '',
    area_unitaria_m2: raw.area_unitaria_m2 || '',
    area_total_m2: raw.area_total_m2 || '',
    comprimento_unitario_m: raw.comprimento_unitario_m || '',
    material: raw.material || '',
    peso_kg: raw.peso_kg || '',
    precisa_cadastro_catalogo: Boolean(raw.precisa_cadastro_catalogo),
    familia_sugerida: raw.familia_sugerida || '',
    familia_sugerida_label: raw.familia_sugerida_label || '',
    codigo_sugerido: raw.codigo_sugerido || '',
    dados_sugeridos: raw.dados_sugeridos || {},
    url_cadastro_catalogo: raw.url_cadastro_catalogo || '',
  }
}

export function filtrarItensPreenchidos(itens: ItemLm[]): ItemLm[] {
  return itens.filter(
    (it) =>
      it.pos.trim() ||
      it.qtd.trim() ||
      it.descricao.trim() ||
      it.numero_peca.trim() ||
      it.codigo_interno.trim() ||
      it.material.trim() ||
      it.peso_kg.trim() ||
      it.dimensoes_mm.trim(),
  )
}
