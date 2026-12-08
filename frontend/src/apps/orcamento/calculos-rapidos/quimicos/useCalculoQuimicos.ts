import { useMemo, useState } from "react";
import type {
  InstanciaQuimicoCalculada,
  InstanciaQuimicoInput,
  ResumoQuimicos,
} from "../tipos";
import { parseNumero } from "../compartilhado/formatacao";

function criarInstanciaQuimicoVazia(
  indice: number,
  preset?: Partial<InstanciaQuimicoInput>
): InstanciaQuimicoInput {
  return {
    id: `quim-${Date.now()}-${indice}-${Math.random().toString(36).slice(2, 7)}`,
    identificacao: preset?.identificacao ?? "",
    quantidade_pecas: preset?.quantidade_pecas ?? "",
    base_rendimento: preset?.base_rendimento ?? "kg_m",
    rendimento: preset?.rendimento ?? "",
    comprimento_aplicado_mm: preset?.comprimento_aplicado_mm ?? "",
    largura_secao_mm: preset?.largura_secao_mm ?? "",
    altura_secao_mm: preset?.altura_secao_mm ?? "",
    demaos: preset?.demaos ?? "1",
    embalagem_kg: preset?.embalagem_kg ?? "",
  };
}

export function useCalculoQuimicos() {
  const [margemQuimicosPct, setMargemQuimicosPct] = useState<string>("10");
  const [embalagemPadraoKg, setEmbalagemPadraoKg] = useState<string>("5");
  const [instanciasQuimico, setInstanciasQuimico] = useState<InstanciaQuimicoInput[]>([
    criarInstanciaQuimicoVazia(1, { identificacao: "Verniz Condutivo", base_rendimento: "kg_m" }),
  ]);

  const resumoQuimicos = useMemo<ResumoQuimicos>(() => {
    const margemNum = Number.isFinite(parseNumero(margemQuimicosPct))
      ? Math.max(0, parseNumero(margemQuimicosPct))
      : 0;
    const fatorMargem = 1 + margemNum / 100;
    const embGlobal = Number.isFinite(parseNumero(embalagemPadraoKg))
      ? Math.max(0, parseNumero(embalagemPadraoKg))
      : 0;

    const linhas: InstanciaQuimicoCalculada[] = [];
    let kgTotal = 0;
    let kgTotalMargem = 0;
    let embalagensTotalMargem = 0;
    let validas = 0;

    instanciasQuimico.forEach((item, idx) => {
      const qtdPecas = parseNumero(item.quantidade_pecas);
      const rend = parseNumero(item.rendimento);
      const demaos = item.demaos.trim() ? parseNumero(item.demaos) : 1;
      const compMm = parseNumero(item.comprimento_aplicado_mm);
      const largSecMm = parseNumero(item.largura_secao_mm);
      const altSecMm = parseNumero(item.altura_secao_mm);
      const embKg = item.embalagem_kg.trim() ? parseNumero(item.embalagem_kg) : embGlobal;

      let kgPeca = NaN;
      let areaPecaM2 = 0;

      if (
        Number.isFinite(qtdPecas) &&
        qtdPecas > 0 &&
        Number.isFinite(rend) &&
        rend > 0 &&
        Number.isFinite(demaos) &&
        demaos > 0
      ) {
        if (item.base_rendimento === "g_peca") {
          kgPeca = (rend / 1000) * demaos;
        } else if (item.base_rendimento === "kg_m") {
          if (Number.isFinite(compMm) && compMm > 0) {
            kgPeca = (compMm / 1000) * rend * demaos;
          }
        } else if (item.base_rendimento === "kg_m2") {
          if (
            Number.isFinite(compMm) &&
            compMm > 0 &&
            Number.isFinite(largSecMm) &&
            largSecMm > 0 &&
            Number.isFinite(altSecMm) &&
            altSecMm > 0
          ) {
            const perimetroM = (2 * (largSecMm + altSecMm)) / 1000;
            areaPecaM2 = perimetroM * (compMm / 1000);
            kgPeca = areaPecaM2 * rend * demaos;
          }
        }
      }

      if (!Number.isFinite(kgPeca) || kgPeca <= 0) {
        linhas.push({
          id: item.id,
          indice: idx + 1,
          identificacao: item.identificacao.trim() || `Químico ${idx + 1}`,
          valida: false,
          base_rendimento: item.base_rendimento,
          quantidade_pecas: 0,
          demaos: Number.isFinite(demaos) ? demaos : 1,
          area_peca_m2: 0,
          kg_por_peca: 0,
          kg_total: 0,
          kg_total_margem: 0,
          embalagem_kg: Number.isFinite(embKg) && embKg > 0 ? embKg : 0,
          embalagens_total: 0,
          embalagens_total_margem: 0,
        });
        return;
      }

      const kTot = kgPeca * qtdPecas;
      const kTotMargem = kTot * fatorMargem;
      const embValida = Number.isFinite(embKg) && embKg > 0 ? embKg : 0;
      const eTot = embValida > 0 ? Math.ceil(kTot / embValida) : 0;
      const eTotMargem = embValida > 0 ? Math.ceil(kTotMargem / embValida) : 0;

      validas += 1;
      kgTotal += kTot;
      kgTotalMargem += kTotMargem;
      embalagensTotalMargem += eTotMargem;

      linhas.push({
        id: item.id,
        indice: idx + 1,
        identificacao: item.identificacao.trim() || `Químico ${idx + 1}`,
        valida: true,
        base_rendimento: item.base_rendimento,
        quantidade_pecas: qtdPecas,
        demaos,
        area_peca_m2: areaPecaM2,
        kg_por_peca: kgPeca,
        kg_total: kTot,
        kg_total_margem: kTotMargem,
        embalagem_kg: embValida,
        embalagens_total: eTot,
        embalagens_total_margem: eTotMargem,
      });
    });

    return {
      linhas,
      validas,
      margemPct: margemNum,
      kgTotal,
      kgTotalMargem,
      embalagensTotalMargem,
    };
  }, [instanciasQuimico, margemQuimicosPct, embalagemPadraoKg]);

  const adicionarInstanciaQuimico = (preset?: Partial<InstanciaQuimicoInput>) => {
    setInstanciasQuimico((prev) =>
      prev.length < 50 ? [...prev, criarInstanciaQuimicoVazia(prev.length + 1, preset)] : prev
    );
  };

  const removerInstanciaQuimico = (id: string) => {
    setInstanciasQuimico((prev) => (prev.length > 1 ? prev.filter((item) => item.id !== id) : prev));
  };

  const atualizarCampoQuimico = (
    id: string,
    campo: keyof Omit<InstanciaQuimicoInput, "id">,
    valor: string
  ) => {
    setInstanciasQuimico((prev) =>
      prev.map((item) => (item.id === id ? { ...item, [campo]: valor } : item))
    );
  };

  const limparQuimicos = () => {
    setMargemQuimicosPct("10");
    setEmbalagemPadraoKg("5");
    setInstanciasQuimico([
      criarInstanciaQuimicoVazia(1, { identificacao: "Verniz Condutivo", base_rendimento: "kg_m" }),
    ]);
  };

  return {
    margemQuimicosPct,
    setMargemQuimicosPct,
    embalagemPadraoKg,
    setEmbalagemPadraoKg,
    instanciasQuimico,
    resumoQuimicos,
    adicionarInstanciaQuimico,
    removerInstanciaQuimico,
    atualizarCampoQuimico,
    limparQuimicos,
  };
}
