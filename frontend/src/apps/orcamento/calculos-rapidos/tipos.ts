export type AbaCalculoRapido = "condutor" | "fitas" | "quimicos" | "resumo";

export type BaseRendimentoQuimico = "kg_m" | "kg_m2" | "g_peca";

export interface ResumoLocalCondutor {
  instanciasValidas: number;
  totalBobinas: number;
  comprimentoTotalM: number;
  volumeTotalCm3: number;
  massaTotalKg: number;
}

export interface InstanciaFitaInput {
  id: string;
  identificacao: string;
  quantidade_pecas: string;
  comprimento_aplicado_mm: string;
  largura_secao_mm: string;
  altura_secao_mm: string;
  espessura_isolamento_mm: string;
  largura_fita_mm: string;
  espessura_fita_mm: string;
  sobreposicao_pct: string;
  camadas_manual: string;
  comprimento_rolo_m: string;
}

export interface InstanciaFitaCalculada {
  id: string;
  indice: number;
  identificacao: string;
  valida: boolean;
  quantidade_pecas: number;
  perimetro_mm: number;
  passo_mm: number;
  voltas_por_peca: number;
  camadas: number;
  sobreposicao_pct: number;
  metros_por_peca: number;
  metros_total: number;
  metros_total_margem: number;
  comprimento_rolo_m: number;
  rolos_total: number;
  rolos_total_margem: number;
}

export interface ResumoFitas {
  linhas: InstanciaFitaCalculada[];
  validas: number;
  margemPct: number;
  metrosTotal: number;
  metrosTotalMargem: number;
  rolosTotal: number;
  rolosTotalMargem: number;
}

export interface InstanciaQuimicoInput {
  id: string;
  identificacao: string;
  quantidade_pecas: string;
  base_rendimento: BaseRendimentoQuimico;
  rendimento: string;
  comprimento_aplicado_mm: string;
  largura_secao_mm: string;
  altura_secao_mm: string;
  demaos: string;
  embalagem_kg: string;
}

export interface InstanciaQuimicoCalculada {
  id: string;
  indice: number;
  identificacao: string;
  valida: boolean;
  base_rendimento: BaseRendimentoQuimico;
  quantidade_pecas: number;
  demaos: number;
  area_peca_m2: number;
  kg_por_peca: number;
  kg_total: number;
  kg_total_margem: number;
  embalagem_kg: number;
  embalagens_total: number;
  embalagens_total_margem: number;
}

export interface ResumoQuimicos {
  linhas: InstanciaQuimicoCalculada[];
  validas: number;
  margemPct: number;
  kgTotal: number;
  kgTotalMargem: number;
  embalagensTotalMargem: number;
}
