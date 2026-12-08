import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { InstanciaCondutorInput, RespostaCalculoCondutor } from "../../types";
import type { ResumoLocalCondutor } from "../tipos";
import { getCsrfToken, parseNumero } from "../compartilhado/formatacao";

function criarInstanciaCondutorVazia(indice: number): InstanciaCondutorInput {
  return {
    id: `cond-${Date.now()}-${indice}-${Math.random().toString(36).slice(2, 7)}`,
    identificacao: "",
    quantidade_bobinas: "",
    comprimento_condutor_m: "",
    largura_mm: "",
    espessura_mm: "",
    condutores_por_bobina: "",
    densidade_g_cm3: "",
  };
}

export function useCalculoCondutor(endpointUrl: string) {
  const [densidadeGlobal, setDensidadeGlobalState] = useState<string>("");
  const [instancias, setInstancias] = useState<InstanciaCondutorInput[]>([
    criarInstanciaCondutorVazia(1),
  ]);
  const [resultado, setResultado] = useState<RespostaCalculoCondutor | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState<boolean>(false);

  // Proteção contra resposta antiga sobrescrevendo requisição mais recente
  const requestSeqRef = useRef<number>(0);
  const abortControllerRef = useRef<AbortController | null>(null);

  const invalidarRequisicaoEmAndamento = useCallback(() => {
    requestSeqRef.current += 1;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setCarregando(false);
  }, []);

  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

  const resumoLocal = useMemo<ResumoLocalCondutor>(() => {
    let totalBobinas = 0;
    let comprimentoTotalM = 0;
    let volumeTotalCm3 = 0;
    let massaTotalKg = 0;
    let validas = 0;

    const densGlobalNum = parseNumero(densidadeGlobal);

    for (const item of instancias) {
      if (
        [
          item.quantidade_bobinas,
          item.comprimento_condutor_m,
          item.largura_mm,
          item.espessura_mm,
          item.condutores_por_bobina,
        ].some((v) => !v.trim())
      ) {
        continue;
      }
      const qtdBob = parseNumero(item.quantidade_bobinas);
      const compM = parseNumero(item.comprimento_condutor_m);
      const largMm = parseNumero(item.largura_mm);
      const espMm = parseNumero(item.espessura_mm);
      const condBob = parseNumero(item.condutores_por_bobina);
      const densItem = item.densidade_g_cm3.trim()
        ? parseNumero(item.densidade_g_cm3)
        : densGlobalNum;

      if (
        Number.isFinite(qtdBob) &&
        qtdBob >= 0 &&
        Number.isFinite(compM) &&
        compM >= 0 &&
        Number.isFinite(largMm) &&
        largMm > 0 &&
        Number.isFinite(espMm) &&
        espMm > 0 &&
        Number.isFinite(condBob) &&
        condBob >= 0 &&
        Number.isFinite(densItem) &&
        densItem > 0
      ) {
        const areaMm2 = largMm * espMm;
        const compTotal = compM * condBob * qtdBob;
        const volCm3 = areaMm2 * compTotal;
        const massaKg = (volCm3 * densItem) / 1000;

        totalBobinas += qtdBob;
        comprimentoTotalM += compTotal;
        volumeTotalCm3 += volCm3;
        massaTotalKg += massaKg;
        validas += 1;
      }
    }

    return {
      instanciasValidas: validas,
      totalBobinas,
      comprimentoTotalM,
      volumeTotalCm3,
      massaTotalKg,
    };
  }, [instancias, densidadeGlobal]);

  const setDensidadeGlobal = (valor: string) => {
    invalidarRequisicaoEmAndamento();
    setErro(null);
    setResultado(null);
    setDensidadeGlobalState(valor);
  };

  const adicionarInstancia = () => {
    invalidarRequisicaoEmAndamento();
    setErro(null);
    setResultado(null);
    setInstancias((prev) =>
      prev.length < 100 ? [...prev, criarInstanciaCondutorVazia(prev.length + 1)] : prev
    );
  };

  const removerInstancia = (id: string) => {
    invalidarRequisicaoEmAndamento();
    setErro(null);
    setResultado(null);
    setInstancias((prev) => (prev.length > 1 ? prev.filter((item) => item.id !== id) : prev));
  };

  const atualizarCampo = (
    id: string,
    campo: keyof Omit<InstanciaCondutorInput, "id">,
    valor: string
  ) => {
    invalidarRequisicaoEmAndamento();
    setErro(null);
    setResultado(null);
    setInstancias((prev) =>
      prev.map((item) => (item.id === id ? { ...item, [campo]: valor } : item))
    );
  };

  const limpar = () => {
    invalidarRequisicaoEmAndamento();
    setErro(null);
    setResultado(null);
    setInstancias([criarInstanciaCondutorVazia(1)]);
    setDensidadeGlobalState("");
  };

  const validarAntesDoEnvio = (): {
    ok: boolean;
    mensagem?: string;
    payload?: Record<string, unknown>;
  } => {
    const densGlobalNum = parseNumero(densidadeGlobal);
    const temDensidadeGlobal = densidadeGlobal.trim() !== "";
    const temDensGlobal = temDensidadeGlobal && Number.isFinite(densGlobalNum) && densGlobalNum > 0;
    if (temDensidadeGlobal && !temDensGlobal) {
      return {
        ok: false,
        mensagem: "A densidade global deve ser um número finito maior que zero.",
      };
    }

    if (!temDensGlobal && instancias.some((i) => !i.densidade_g_cm3.trim())) {
      return {
        ok: false,
        mensagem: "Informe uma densidade válida (> 0) global ou em cada instância.",
      };
    }

    const instanciasFormatadas = [];

    for (let idx = 0; idx < instancias.length; idx += 1) {
      const item = instancias[idx];
      const obrigatorios = [
        item.quantidade_bobinas,
        item.comprimento_condutor_m,
        item.largura_mm,
        item.espessura_mm,
        item.condutores_por_bobina,
      ];
      if (obrigatorios.some((valor) => !valor.trim())) {
        return {
          ok: false,
          mensagem: `Instância ${idx + 1}: preencha todos os campos obrigatórios.`,
        };
      }
      const qtdBob = parseNumero(item.quantidade_bobinas);
      const compM = parseNumero(item.comprimento_condutor_m);
      const largMm = parseNumero(item.largura_mm);
      const espMm = parseNumero(item.espessura_mm);
      const condBob = parseNumero(item.condutores_por_bobina);
      const densItem = item.densidade_g_cm3.trim()
        ? parseNumero(item.densidade_g_cm3)
        : densGlobalNum;

      if (!Number.isInteger(qtdBob) || qtdBob < 0) {
        return {
          ok: false,
          mensagem: `Instância ${idx + 1}: quantidade de bobinas deve ser inteiro >= 0.`,
        };
      }
      if (!Number.isFinite(compM) || compM < 0) {
        return {
          ok: false,
          mensagem: `Instância ${idx + 1}: comprimento do condutor (m) deve ser >= 0.`,
        };
      }
      if (!Number.isFinite(largMm) || largMm <= 0 || !Number.isFinite(espMm) || espMm <= 0) {
        return {
          ok: false,
          mensagem: `Instância ${idx + 1}: largura e espessura (mm) devem ser > 0.`,
        };
      }
      if (!Number.isInteger(condBob) || condBob < 0) {
        return {
          ok: false,
          mensagem: `Instância ${idx + 1}: condutores por bobina deve ser inteiro >= 0.`,
        };
      }
      if (!Number.isFinite(densItem) || densItem <= 0) {
        return { ok: false, mensagem: `Instância ${idx + 1}: densidade (g/cm³) deve ser > 0.` };
      }

      instanciasFormatadas.push({
        identificacao: item.identificacao.trim() || `Instância ${idx + 1}`,
        quantidade_bobinas: qtdBob,
        comprimento_condutor_m: compM,
        largura_mm: largMm,
        espessura_mm: espMm,
        condutores_por_bobina: condBob,
        densidade_g_cm3: densItem,
      });
    }

    return {
      ok: true,
      payload: {
        densidade_g_cm3: temDensGlobal ? densGlobalNum : null,
        instancias: instanciasFormatadas,
      },
    };
  };

  const calcular = async (e?: React.FormEvent) => {
    e?.preventDefault();
    setErro(null);

    const validacao = validarAntesDoEnvio();
    if (!validacao.ok || !validacao.payload) {
      setErro(validacao.mensagem || "Dados inválidos.");
      return;
    }

    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;
    const seqAtual = requestSeqRef.current + 1;
    requestSeqRef.current = seqAtual;

    setCarregando(true);
    try {
      const resp = await fetch(endpointUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        credentials: "same-origin",
        signal: controller.signal,
        body: JSON.stringify(validacao.payload),
      });

      const dados = await resp.json();
      if (seqAtual !== requestSeqRef.current) return;

      if (!resp.ok) {
        setErro(dados?.erro || dados?.error || `Falha no cálculo (${resp.status}).`);
        return;
      }

      setResultado(dados as RespostaCalculoCondutor);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (seqAtual !== requestSeqRef.current) return;
      setErro("Não foi possível comunicar com o servidor para calcular.");
    } finally {
      if (seqAtual === requestSeqRef.current) {
        setCarregando(false);
      }
    }
  };

  return {
    densidadeGlobal,
    setDensidadeGlobal,
    instancias,
    resultado,
    erro,
    carregando,
    resumoLocal,
    adicionarInstancia,
    removerInstancia,
    atualizarCampo,
    calcular,
    limpar,
  };
}
