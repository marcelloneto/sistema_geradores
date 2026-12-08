import { useMemo, useState } from "react";
import type { InstanciaFitaCalculada, InstanciaFitaInput, ResumoFitas } from "../tipos";
import { parseNumero } from "../compartilhado/formatacao";

function criarInstanciaFitaVazia(
  indice: number,
  preset?: Partial<InstanciaFitaInput>
): InstanciaFitaInput {
  return {
    id: `fita-${Date.now()}-${indice}-${Math.random().toString(36).slice(2, 7)}`,
    identificacao: preset?.identificacao ?? "",
    quantidade_pecas: preset?.quantidade_pecas ?? "",
    comprimento_aplicado_mm: preset?.comprimento_aplicado_mm ?? "",
    largura_secao_mm: preset?.largura_secao_mm ?? "",
    altura_secao_mm: preset?.altura_secao_mm ?? "",
    espessura_isolamento_mm: preset?.espessura_isolamento_mm ?? "",
    largura_fita_mm: preset?.largura_fita_mm ?? "25",
    espessura_fita_mm: preset?.espessura_fita_mm ?? "0,18",
    sobreposicao_pct: preset?.sobreposicao_pct ?? "50",
    camadas_manual: preset?.camadas_manual ?? "",
    comprimento_rolo_m: preset?.comprimento_rolo_m ?? "",
  };
}

export function useCalculoFitas() {
  const [margemFitasPct, setMargemFitasPct] = useState<string>("10");
  const [roloPadraoM, setRoloPadraoM] = useState<string>("50");
  const [instanciasFita, setInstanciasFita] = useState<InstanciaFitaInput[]>([
    criarInstanciaFitaVazia(1, { identificacao: "Fita Isolante Principal" }),
  ]);

  const resumoFitas = useMemo<ResumoFitas>(() => {
    const margemNum = Number.isFinite(parseNumero(margemFitasPct))
      ? Math.max(0, parseNumero(margemFitasPct))
      : 0;
    const fatorMargem = 1 + margemNum / 100;
    const roloGlobal = Number.isFinite(parseNumero(roloPadraoM))
      ? Math.max(0, parseNumero(roloPadraoM))
      : 0;

    const linhas: InstanciaFitaCalculada[] = [];
    let metrosTotal = 0;
    let metrosTotalMargem = 0;
    let rolosTotal = 0;
    let rolosTotalMargem = 0;
    let validas = 0;

    instanciasFita.forEach((item, idx) => {
      const qtdPecas = parseNumero(item.quantidade_pecas);
      const compAplicMm = parseNumero(item.comprimento_aplicado_mm);
      const largSecMm = parseNumero(item.largura_secao_mm);
      const altSecMm = parseNumero(item.altura_secao_mm);
      const espIsoRaw = item.espessura_isolamento_mm.trim()
        ? parseNumero(item.espessura_isolamento_mm)
        : 0;
      const largFitaMm = parseNumero(item.largura_fita_mm);
      const espFitaRaw = item.espessura_fita_mm.trim()
        ? parseNumero(item.espessura_fita_mm)
        : 0;
      const sobrepPct = item.sobreposicao_pct.trim() ? parseNumero(item.sobreposicao_pct) : 50;
      const camadasManual = item.camadas_manual.trim() ? parseNumero(item.camadas_manual) : NaN;
      const compRoloM = item.comprimento_rolo_m.trim()
        ? parseNumero(item.comprimento_rolo_m)
        : roloGlobal;

      const sobrepFrac = sobrepPct / 100;
      const passoMm = (1 - sobrepFrac) * largFitaMm;

      let camadas = 0;
      if (Number.isFinite(camadasManual) && camadasManual > 0) {
        camadas = camadasManual;
      } else if (
        Number.isFinite(espIsoRaw) &&
        espIsoRaw > 0 &&
        Number.isFinite(espFitaRaw) &&
        espFitaRaw > 0 &&
        1 - sobrepFrac > 0
      ) {
        const espEfetivaCamada = espFitaRaw / (1 - sobrepFrac);
        camadas = Math.ceil(espIsoRaw / espEfetivaCamada);
      } else {
        camadas = 1;
      }

      const dadosValidos =
        Number.isFinite(qtdPecas) &&
        qtdPecas > 0 &&
        Number.isFinite(compAplicMm) &&
        compAplicMm > 0 &&
        Number.isFinite(largSecMm) &&
        largSecMm > 0 &&
        Number.isFinite(altSecMm) &&
        altSecMm > 0 &&
        Number.isFinite(largFitaMm) &&
        largFitaMm > 0 &&
        Number.isFinite(sobrepPct) &&
        sobrepPct >= 0 &&
        sobrepPct < 100 &&
        passoMm > 0 &&
        camadas > 0;

      if (!dadosValidos) {
        linhas.push({
          id: item.id,
          indice: idx + 1,
          identificacao: item.identificacao.trim() || `Fita ${idx + 1}`,
          valida: false,
          quantidade_pecas: 0,
          perimetro_mm: 0,
          passo_mm: 0,
          voltas_por_peca: 0,
          camadas: 0,
          sobreposicao_pct: Number.isFinite(sobrepPct) ? sobrepPct : 0,
          metros_por_peca: 0,
          metros_total: 0,
          metros_total_margem: 0,
          comprimento_rolo_m: Number.isFinite(compRoloM) && compRoloM > 0 ? compRoloM : 0,
          rolos_total: 0,
          rolos_total_margem: 0,
        });
        return;
      }

      const espIso = Number.isFinite(espIsoRaw) && espIsoRaw > 0 ? espIsoRaw : 0;
      const perimInt = 2 * (largSecMm + altSecMm);
      const perimExt = 2 * (largSecMm + 2 * espIso + (altSecMm + 2 * espIso));
      const perimMedio = (perimInt + perimExt) / 2;

      const voltasExatas = compAplicMm / passoMm;
      const metrosPeca = (voltasExatas * perimMedio * camadas) / 1000;
      const mTot = metrosPeca * qtdPecas;
      const mTotMargem = mTot * fatorMargem;
      const roloValido = Number.isFinite(compRoloM) && compRoloM > 0 ? compRoloM : 0;
      const rTot = roloValido > 0 ? Math.ceil(mTot / roloValido) : 0;
      const rTotMargem = roloValido > 0 ? Math.ceil(mTotMargem / roloValido) : 0;

      validas += 1;
      metrosTotal += mTot;
      metrosTotalMargem += mTotMargem;
      rolosTotal += rTot;
      rolosTotalMargem += rTotMargem;

      linhas.push({
        id: item.id,
        indice: idx + 1,
        identificacao: item.identificacao.trim() || `Fita ${idx + 1}`,
        valida: true,
        quantidade_pecas: qtdPecas,
        perimetro_mm: perimMedio,
        passo_mm: passoMm,
        voltas_por_peca: Math.ceil(voltasExatas),
        camadas,
        sobreposicao_pct: sobrepPct,
        metros_por_peca: metrosPeca,
        metros_total: mTot,
        metros_total_margem: mTotMargem,
        comprimento_rolo_m: roloValido,
        rolos_total: rTot,
        rolos_total_margem: rTotMargem,
      });
    });

    return {
      linhas,
      validas,
      margemPct: margemNum,
      metrosTotal,
      metrosTotalMargem,
      rolosTotal,
      rolosTotalMargem,
    };
  }, [instanciasFita, margemFitasPct, roloPadraoM]);

  const adicionarInstanciaFita = (preset?: Partial<InstanciaFitaInput>) => {
    setInstanciasFita((prev) =>
      prev.length < 50 ? [...prev, criarInstanciaFitaVazia(prev.length + 1, preset)] : prev
    );
  };

  const removerInstanciaFita = (id: string) => {
    setInstanciasFita((prev) => (prev.length > 1 ? prev.filter((item) => item.id !== id) : prev));
  };

  const atualizarCampoFita = (
    id: string,
    campo: keyof Omit<InstanciaFitaInput, "id">,
    valor: string
  ) => {
    setInstanciasFita((prev) =>
      prev.map((item) => (item.id === id ? { ...item, [campo]: valor } : item))
    );
  };

  const limparFitas = () => {
    setMargemFitasPct("10");
    setRoloPadraoM("50");
    setInstanciasFita([criarInstanciaFitaVazia(1, { identificacao: "Fita Isolante Principal" })]);
  };

  return {
    margemFitasPct,
    setMargemFitasPct,
    roloPadraoM,
    setRoloPadraoM,
    instanciasFita,
    resumoFitas,
    adicionarInstanciaFita,
    removerInstanciaFita,
    atualizarCampoFita,
    limparFitas,
  };
}
