import { useCallback, useEffect, useMemo, useState } from "react";
import type {
  AbaDadosSetor,
  EtapaDefinicao,
  EtapaId,
  FixacaoCuraOrcamento,
  OrcamentoEditorInitialData,
  OrcamentoEditorPayload,
  OrcamentoFormState,
  PresetEscopo,
  SimulacaoOrcamentoResult,
} from "../../editorTypes";
import { importarMateriaisMaquinaApi, salvarOrcamentoApi, simularOrcamentoApi } from "../services/orcamentoEditorApi";
import { useMateriaisEditor } from "./useMateriaisEditor";

export const ETAPAS: EtapaDefinicao[] = [
  { id: "cadastro", num: 1, label: "Informações Cadastrais", sub: "Cliente, equipamento e tipo" },
  { id: "setores", num: 2, label: "Seleção de Setores", sub: "Quais setores entram" },
  { id: "itens", num: 3, label: "Seleção de Itens", sub: "Itens a calcular e exibir" },
  { id: "dados", num: 4, label: "Entrada de Dados", sub: "Medidas e materiais" },
  { id: "resultados", num: 5, label: "Resultados & Valores", sub: "Memória técnica e custo" },
];

export function useOrcamentoEditor(initialData: OrcamentoEditorInitialData) {
  const [form, setForm] = useState<OrcamentoFormState>(initialData.orcamento);
  const [etapa, setEtapa] = useState<EtapaId>("cadastro");
  const [subAbaDados, setSubAbaDados] = useState<string>("geometria");

  const [simulacao, setSimulacao] = useState<SimulacaoOrcamentoResult | null>(null);
  const [simulando, setSimulando] = useState(false);
  const [erroSimulacao, setErroSimulacao] = useState("");

  const [salvando, setSalvando] = useState(false);
  const [erroSalvar, setErroSalvar] = useState("");
  const [errosCamposMateriais, setErrosCamposMateriais] = useState<Record<string, string>>({});
  const [importandoMaquina, setImportandoMaquina] = useState(false);
  const [mensagemImportacaoMaquina, setMensagemImportacaoMaquina] = useState("");

  const tipoBobina = form.dados_gerais.tipo_bobina || "barra_roebel";
  const isRoebel = tipoBobina === "barra_roebel";
  const isMultiespira = tipoBobina === "multiespiras";

  const setoresCatalogo = initialData.catalogo.setores;
  const itensCatalogo = initialData.catalogo.itens;
  const presetsCatalogo = initialData.catalogo.presets;

  // Itens compatíveis com o tipo construtivo selecionado (Roebel ou Multiespira)
  const itensCompativeis = useMemo(
    () => itensCatalogo.filter((item) => !item.oculto && item.tipos_bobina.includes(tipoBobina)),
    [itensCatalogo, tipoBobina]
  );

  // Setores selecionados na Página 2
  const setoresSelecionadosSet = useMemo(() => new Set(form.escopo_setores), [form.escopo_setores]);

  // Itens disponíveis na Página 3 (pertencentes aos setores selecionados e ao tipo construtivo)
  const itensDisponiveisPorSetor = useMemo(() => {
    return setoresCatalogo
      .filter((s) => setoresSelecionadosSet.has(s.id))
      .map((s) => ({
        setor: s,
        itens: itensCompativeis.filter((i) => i.setor === s.id),
      }))
      .filter((g) => g.itens.length > 0);
  }, [setoresCatalogo, setoresSelecionadosSet, itensCompativeis]);

  // Itens efetivamente ativos (marcados na Página 3 AND pertencentes a um setor selecionado AND compatíveis)
  const itensAtivos = useMemo(() => {
    const validIds = new Set(itensCompativeis.map((i) => i.id));
    return form.escopo_itens.filter((id) => {
      if (!validIds.has(id)) return false;
      const item = itensCatalogo.find((x) => x.id === id);
      return item ? setoresSelecionadosSet.has(item.setor) : false;
    });
  }, [form.escopo_itens, itensCompativeis, itensCatalogo, setoresSelecionadosSet]);

  const itensAtivosSet = useMemo(() => new Set(itensAtivos), [itensAtivos]);

  // Requisitos geométricos deduplicados a partir dos itens marcados na Página 3
  const requisitosAtivos = useMemo(() => {
    const reqs = new Set<string>();
    for (const item of itensCatalogo) {
      if (itensAtivosSet.has(item.id)) {
        for (const r of item.requisitos) reqs.add(r);
      }
    }
    return reqs;
  }, [itensCatalogo, itensAtivosSet]);

  const temCondutorNoEscopo =
    itensAtivosSet.has("condutor_fundo") ||
    itensAtivosSet.has("condutor_topo") ||
    itensAtivosSet.has("condutor_multiespira");

  const precisaBlocoGeometria = useMemo(() => {
    return (
      requisitosAtivos.has("croqui_roebel_fundo") ||
      requisitosAtivos.has("croqui_roebel_topo") ||
      requisitosAtivos.has("croqui_multiespira") ||
      requisitosAtivos.has("croqui_base") ||
      requisitosAtivos.has("ranhura") ||
      requisitosAtivos.has("feixe_ou_condutor")
    );
  }, [requisitosAtivos]);

  // Setores com ao menos 1 item marcado para a Página 4
  const setoresAtivosDados = useMemo<AbaDadosSetor[]>(() => {
    const abas: AbaDadosSetor[] = [];
    if (precisaBlocoGeometria) {
      abas.push({ id: "geometria", nome: "Geometria & Medidas", itens: [] });
    }
    const grupos = [
      { id: "fabricacao", nome: "Fabrica\u00e7\u00e3o", processo: "fabricacao" },
      { id: "ferramentas", nome: "Ferramentas", processo: "ferramentas" },
      { id: "bobinagem", nome: "Bobinagem", processo: "bobinagem" },
    ] as const;
    for (const grupo of grupos) {
      const itensGrupo = itensCompativeis
        .filter((item) => itensAtivosSet.has(item.id) && item.grupo_processo === grupo.processo && item.setor !== "condutor")
        .sort((a, b) => (a.etapa_fabricacao ?? 99) - (b.etapa_fabricacao ?? 99));
      if (itensGrupo.length) abas.push({ id: grupo.id, nome: grupo.nome, itens: itensGrupo });
    }
    return abas;
  }, [precisaBlocoGeometria, itensCompativeis, itensAtivosSet]);

  // Garante que subAbaDados sempre aponte para uma aba válida na Etapa 4
  useEffect(() => {
    if (setoresAtivosDados.length > 0 && !setoresAtivosDados.some((a) => a.id === subAbaDados)) {
      setSubAbaDados(setoresAtivosDados[0].id);
    }
  }, [setoresAtivosDados, subAbaDados]);

  const presetsVisiveis = useMemo(
    () => presetsCatalogo.filter((p) => p.tipo_bobina === "ambos" || p.tipo_bobina === tipoBobina),
    [presetsCatalogo, tipoBobina]
  );

  // Listas de materiais necessárias apenas para os itens selecionados na Etapa 3
  const listasMateriaisNecessarias = useMemo(() => {
    const listas = new Set<string>();
    for (const item of itensCatalogo) {
      if (itensAtivosSet.has(item.id) && item.lista_materiais) {
        listas.add(item.lista_materiais);
      }
    }
    if (temCondutorNoEscopo) {
      listas.add("condutores");
    }
    return Array.from(listas).sort();
  }, [itensCatalogo, itensAtivosSet, temCondutorNoEscopo]);

  const {
    materiaisCache,
    carregandoMateriais,
    erroMateriais,
    recarregarMateriais,
  } = useMateriaisEditor({
    urlMateriais: initialData.urls.materiais,
    materiaisIniciais: initialData.materiais,
    listasNecessarias: listasMateriaisNecessarias,
    ativo: etapa === "dados",
  });

  // Helpers de atualização de estado
  const setDadosGerais = (campo: keyof OrcamentoFormState["dados_gerais"], valor: string) => {
    setErrosCamposMateriais((prev) => {
      if (!(campo in prev)) return prev;
      const prox = { ...prev };
      delete prox[campo];
      return prox;
    });
    setForm((prev) => {
      const nextDados = { ...prev.dados_gerais, [campo]: valor };
      if (campo === "maquina" && valor && !prev.dados_gerais.tensao_nominal_v) {
        const maq = initialData.maquinas.find((m) => String(m.id) === valor);
        if (maq?.tensao_v) {
          nextDados.tensao_nominal_v = maq.tensao_v;
        }
      }
      return {
        ...prev,
        dados_gerais: nextDados,
      };
    });
  };

  const importarMateriaisDaMaquina = useCallback(async () => {
    const maquinaId = form.dados_gerais.maquina;
    if (!maquinaId) {
      setMensagemImportacaoMaquina("Selecione uma máquina antes de importar.");
      return;
    }
    if (!window.confirm("Importar dados do prontuário? Materiais, parâmetros e ferramentas correspondentes substituirão os valores atuais.")) return;
    setImportandoMaquina(true);
    setMensagemImportacaoMaquina("");
    const resposta = await importarMateriaisMaquinaApi(
      initialData.urls.importar_maquina,
      maquinaId,
      form.dados_gerais.cliente
    );
    if (resposta.ok) {
      setForm((prev) => ({
        ...prev,
        materiais: { ...prev.materiais, ...resposta.data.materiais },
        parametros: { ...prev.parametros, ...resposta.data.parametros },
        dados_gerais: { ...prev.dados_gerais, ...resposta.data.dados_gerais },
        ferramentas_fabricacao: resposta.data.ferramentas_fabricacao,
      }));
      setMensagemImportacaoMaquina(resposta.data.avisos.length
        ? `Importado com ressalvas: ${resposta.data.avisos.join(" ")}`
        : "Materiais e ferramentas importados do prontuário.");
    } else {
      setMensagemImportacaoMaquina(resposta.erro);
    }
    setImportandoMaquina(false);
  }, [form.dados_gerais.maquina, form.dados_gerais.cliente, initialData.urls.importar_maquina]);

  const setGeometria = (campo: keyof OrcamentoFormState["geometria"], valor: string) => {
    setForm((prev) => ({
      ...prev,
      geometria: { ...prev.geometria, [campo]: valor },
    }));
  };

  const setVariacoesBobina = (variacoes: OrcamentoFormState["geometria"]["variacoes_bobinas"]) => {
    setForm((prev) => ({
      ...prev,
      geometria: { ...prev.geometria, variacoes_bobinas: variacoes },
    }));
  };

  const setPossuiVariosTamanhosBobina = (ativo: boolean) => {
    setForm((prev) => ({
      ...prev,
      geometria: { ...prev.geometria, possui_varios_tamanhos_bobina: ativo },
    }));
  };

  const copiarFundoParaTopo = () => {
    setForm((prev) => ({
      ...prev,
      geometria: {
        ...prev.geometria,
        topo_condutor: prev.geometria.fundo_condutor,
        topo_num_condutores: prev.geometria.fundo_num_condutores,
        topo_tipo_construcao_roebel: prev.geometria.fundo_tipo_construcao_roebel,
        topo_comprimento_transposicao_mm: prev.geometria.fundo_comprimento_transposicao_mm,
        topo_n_transposicao: prev.geometria.fundo_n_transposicao,
        topo_a: prev.geometria.fundo_a,
        topo_b: prev.geometria.fundo_b,
        topo_c: prev.geometria.fundo_c,
        topo_d: prev.geometria.fundo_d,
        topo_l: prev.geometria.fundo_l,
      },
    }));
  };

  const setMaterial = (campo: string, valor: string) => {
    setErrosCamposMateriais((prev) => {
      if (!(campo in prev)) return prev;
      const prox = { ...prev };
      delete prox[campo];
      return prox;
    });
    setForm((prev) => {
      const legadasAtuais = prev.selecoes_legadas || {};
      let novasLegadas = legadasAtuais;
      if (campo in legadasAtuais && valor !== String(legadasAtuais[campo].id)) {
        novasLegadas = { ...legadasAtuais };
        delete novasLegadas[campo];
      }
      return {
        ...prev,
        materiais: { ...prev.materiais, [campo]: valor },
        selecoes_legadas: novasLegadas,
      };
    });
  };

  const setParametro = (campo: keyof OrcamentoFormState["parametros"], valor: string) => {
    setForm((prev) => ({
      ...prev,
      parametros: { ...prev.parametros, [campo]: valor },
    }));
  };

  const setItemManual = (itemId: string, campo: "quantidade" | "observacao", valor: string) => {
    setForm((prev) => {
      const atual = prev.itens_manuais[itemId] || { quantidade: "", observacao: "" };
      return {
        ...prev,
        itens_manuais: {
          ...prev.itens_manuais,
          [itemId]: { ...atual, [campo]: valor },
        },
      };
    });
  };

  const setFerramenta = (campo: string, valor: string) => {
    setForm((prev) => ({
      ...prev,
      ferramentas_fabricacao: { ...prev.ferramentas_fabricacao, [campo]: valor },
    }));
  };

  const setFixacoesCura = (fixacoes: FixacaoCuraOrcamento[]) => {
    setForm((prev) => ({
      ...prev,
      ferramentas_fabricacao: { ...prev.ferramentas_fabricacao, fixacoes_cura_isolacao: fixacoes || [] },
    }));
  };

  const toggleSetor = (setorId: string) => {
    setForm((prev) => {
      const jaTem = prev.escopo_setores.includes(setorId);
      const novosSetores = jaTem
        ? prev.escopo_setores.filter((s) => s !== setorId)
        : [...prev.escopo_setores, setorId];

      let novosItens = [...prev.escopo_itens];
      if (!jaTem) {
        const itensDoSetor = itensCompativeis.filter((i) => i.setor === setorId);
        const jaTemAlgum = itensDoSetor.some((i) => novosItens.includes(i.id));
        if (!jaTemAlgum) {
          const autoIds = itensDoSetor
            .filter((i) => i.modo_calculo === "automatico")
            .map((i) => i.id);
          const paraMarcar = autoIds.length > 0 ? autoIds : itensDoSetor.slice(0, 1).map((i) => i.id);
          novosItens = Array.from(new Set([...novosItens, ...paraMarcar]));
        }
      }
      return {
        ...prev,
        escopo_setores: novosSetores,
        escopo_itens: novosItens,
      };
    });
  };

  const limparEscopo = () => {
    setForm((prev) => ({ ...prev, escopo_setores: [], escopo_itens: [] }));
  };

  const toggleItem = (itemId: string) => {
    setForm((prev) => {
      const jaTem = prev.escopo_itens.includes(itemId);
      return {
        ...prev,
        escopo_itens: jaTem
          ? prev.escopo_itens.filter((i) => i !== itemId)
          : [...prev.escopo_itens, itemId],
      };
    });
  };

  const marcarTodosDoSetor = (setorId: string, marcar: boolean) => {
    const idsSetor = itensCompativeis.filter((i) => i.setor === setorId).map((i) => i.id);
    setForm((prev) => {
      if (marcar) {
        return { ...prev, escopo_itens: Array.from(new Set([...prev.escopo_itens, ...idsSetor])) };
      }
      const rm = new Set(idsSetor);
      return { ...prev, escopo_itens: prev.escopo_itens.filter((i) => !rm.has(i)) };
    });
  };

  const aplicarPreset = (preset: PresetEscopo) => {
    const validIds = new Set(itensCompativeis.map((i) => i.id));
    const itensFiltrados = preset.itens.filter((id) => validIds.has(id));
    setForm((prev) => ({
      ...prev,
      escopo_setores: [...preset.setores],
      escopo_itens: itensFiltrados,
    }));
  };

  const montarPayload = useCallback((): OrcamentoEditorPayload => {
    return {
      dados_gerais: form.dados_gerais,
      escopo_setores: form.escopo_setores,
      escopo_itens: itensAtivos,
      geometria: form.geometria,
      materiais: form.materiais,
      parametros: form.parametros,
      itens_manuais: form.itens_manuais,
      ferramentas_fabricacao: form.ferramentas_fabricacao,
    };
  }, [form, itensAtivos]);

  const executarSimulacao = useCallback(async () => {
    setSimulando(true);
    setErroSimulacao("");
    const res = await simularOrcamentoApi(initialData.urls.simular, montarPayload());
    if (res.ok) {
      setSimulacao(res.data);
      setErrosCamposMateriais({});
    } else {
      setErroSimulacao(res.erro);
      if (res.erros_campos) {
        setErrosCamposMateriais(res.erros_campos);
      }
    }
    setSimulando(false);
  }, [initialData.urls.simular, montarPayload]);

  // Dispara simulação automaticamente ao abrir a Etapa 5 (Resultados)
  useEffect(() => {
    if (etapa === "resultados") {
      void executarSimulacao();
    }
  }, [etapa, executarSimulacao]);

  const handleSalvar = async () => {
    setErroSalvar("");
    if (!form.dados_gerais.cliente) {
      setErroSalvar("Selecione um cliente na Etapa 1 (Informações Cadastrais).");
      setEtapa("cadastro");
      return;
    }
    setSalvando(true);
    const res = await salvarOrcamentoApi(initialData.urls.salvar, montarPayload());
    if (res.ok) {
      window.location.href = res.data.redirect_url || initialData.urls.lista;
    } else {
      setErroSalvar(res.erro);
      if (res.erros_campos) {
        setErrosCamposMateriais(res.erros_campos);
      }
      setSalvando(false);
    }
  };

  const irParaEtapa = (destino: EtapaId) => {
    setErroSalvar("");
    setEtapa(destino);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const etapaIdx = ETAPAS.findIndex((e) => e.id === etapa);
  const podeAvancar = (() => {
    if (etapa === "cadastro") return Boolean(form.dados_gerais.cliente);
    if (etapa === "setores") return form.escopo_setores.length > 0;
    if (etapa === "itens") return itensAtivos.length > 0;
    return true;
  })();

  const avancarEtapa = () => {
    if (etapaIdx < ETAPAS.length - 1) {
      irParaEtapa(ETAPAS[etapaIdx + 1].id);
    }
  };

  const voltarEtapa = () => {
    if (etapaIdx > 0) {
      irParaEtapa(ETAPAS[etapaIdx - 1].id);
    }
  };

  return {
    form,
    etapa,
    etapaIdx,
    subAbaDados,
    setSubAbaDados,
    simulacao,
    simulando,
    erroSimulacao,
    salvando,
    erroSalvar,
    errosCamposMateriais,
    importandoMaquina,
    mensagemImportacaoMaquina,
    isRoebel,
    isMultiespira,
    setoresCatalogo,
    itensCompativeis,
    setoresSelecionadosSet,
    itensDisponiveisPorSetor,
    itensAtivos,
    itensAtivosSet,
    requisitosAtivos,
    temCondutorNoEscopo,
    precisaBlocoGeometria,
    setoresAtivosDados,
    presetsVisiveis,
    materiaisCache,
    carregandoMateriais,
    erroMateriais,
    recarregarMateriais,
    podeAvancar,
    setDadosGerais,
    importarMateriaisDaMaquina,
    setGeometria,
    setVariacoesBobina,
    setPossuiVariosTamanhosBobina,
    copiarFundoParaTopo,
    setMaterial,
    setParametro,
    setItemManual,
    setFerramenta,
    setFixacoesCura,
    toggleSetor,
    limparEscopo,
    toggleItem,
    marcarTodosDoSetor,
    aplicarPreset,
    executarSimulacao,
    handleSalvar,
    irParaEtapa,
    avancarEtapa,
    voltarEtapa,
  };
}
