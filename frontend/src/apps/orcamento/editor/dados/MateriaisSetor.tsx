import { AlertTriangle, Plus, Sliders, Trash2 } from "lucide-react";
import { SeletorMaterial } from "../../../../components/selecionarMaterial/SeletorMaterial";
import type { CriterioMedidaProjeto } from "../../../../components/selecionarMaterial/types";
import type {
  AbaDadosSetor,
  ItemManualConfig,
  FixacaoCuraOrcamento,
  FerramentasFabricacaoState,
  OpcaoMaterial,
  OrcamentoEditorInitialData,
  OrcamentoFormState,
  SelecaoLegadaMaterial,
} from "../../editorTypes";

const OPCOES_PROCESSO_IMPREGNACAO = [
  { value: "resin_rich", label: "Resin Rich" },
  { value: "vpi", label: "VPI" },
  { value: "manual", label: "Impregnação manual" },
] as const;

function resolverPoliticaLocal(
  tensaoRaw: string,
  processoSalvo: string,
): {
  tensaoNum: number | null;
  permitidos: string[];
  fixo: boolean;
  efetivo: string;
  tipoFita: "prepreg" | "mica_seca" | undefined;
  compactacaoTexto: string;
  aviso: string;
} {
  const limpo = String(tensaoRaw || "").trim().replace(",", ".");
  const n = limpo ? Number(limpo) : NaN;
  const tensaoNum = Number.isFinite(n) && n > 0 ? n : null;
  if (tensaoNum === null) {
    return {
      tensaoNum: null,
      permitidos: [],
      fixo: false,
      efetivo: "",
      tipoFita: undefined,
      compactacaoTexto: "",
      aviso: "Informe a tensão nominal (V) para liberar a política de processo de impregnação.",
    };
  }
  if (tensaoNum === 13800) {
    return {
      tensaoNum,
      permitidos: ["resin_rich"],
      fixo: true,
      efetivo: "resin_rich",
      tipoFita: "prepreg",
      compactacaoTexto: "65%",
      aviso: "",
    };
  }
  if (tensaoNum === 6600) {
    const permitidos = ["resin_rich", "vpi", "manual"];
    const efetivo = permitidos.includes(processoSalvo) ? processoSalvo : "";
    return {
      tensaoNum,
      permitidos,
      fixo: false,
      efetivo,
      tipoFita: efetivo === "resin_rich" ? "prepreg" : efetivo ? "mica_seca" : undefined,
      compactacaoTexto: efetivo === "resin_rich" ? "65%" : efetivo ? "Não aplicável" : "",
      aviso: efetivo ? "" : "Escolha o processo de impregnação permitido para 6.600 V.",
    };
  }
  if (tensaoNum > 0 && tensaoNum < 6600) {
    const permitidos = ["vpi", "manual"];
    const efetivo = permitidos.includes(processoSalvo) ? processoSalvo : "";
    return {
      tensaoNum,
      permitidos,
      fixo: false,
      efetivo,
      tipoFita: efetivo ? "mica_seca" : undefined,
      compactacaoTexto: efetivo ? "Não aplicável" : "",
      aviso: efetivo ? "" : "Escolha VPI ou Impregnação manual para tensões abaixo de 6.600 V.",
    };
  }
  return {
    tensaoNum,
    permitidos: [],
    fixo: false,
    efetivo: "",
    tipoFita: undefined,
    compactacaoTexto: "",
    aviso: `Tensão ${tensaoNum.toLocaleString("pt-BR")} V fora das faixas padronizadas (< 6.600 V, 6.600 V ou 13.800 V); definição pendente de engenharia.`,
  };
}

const CONTEXTO_SELECAO_ORCAMENTO: Record<string, { contexto: string; suportaMedidas: boolean; aplicacao?: string }> = {
  isolacao_principal: { contexto: "isolacao", suportaMedidas: true, aplicacao: "isolacao_reta" },
  isolacao_panqueca: { contexto: "isolacao", suportaMedidas: true, aplicacao: "panqueca" },
  isolacao_condutores: { contexto: "isolacao", suportaMedidas: true },
  isolacao_entre_colunas: { contexto: "isolacao", suportaMedidas: true, aplicacao: "entre_colunas" },
  isolacao_antiaderente: { contexto: "isolacao", suportaMedidas: true, aplicacao: "antiaderente" },
  protecao_forma_sem_adesivo: { contexto: "isolacao_sem_adesivo", suportaMedidas: true, aplicacao: "antiaderente" },
  fita_condutiva: { contexto: "fita", suportaMedidas: true, aplicacao: "anticorona_condutiva" },
  fita_semicondutiva: { contexto: "fita", suportaMedidas: true, aplicacao: "controle_campo_semicondutivo" },
  fita_sacrificio: { contexto: "fita", suportaMedidas: true, aplicacao: "sacrificio" },
  cadarco_fibra_vidro: { contexto: "fita", suportaMedidas: true, aplicacao: "amarracao_cadarco" },
  fita_acabamento: { contexto: "fita", suportaMedidas: true, aplicacao: "amarracao_cadarco" },
  termorretratil: { contexto: "termorretratil", suportaMedidas: true, aplicacao: "termorretratil" },
  consolidacao_condutores: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "consolidacao" },
  resina_impregnacao: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "impregnacao_principal" },
  resina_acabamento: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "acabamento" },
  tinta_acabamento: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "acabamento" },
  verniz_condutivo: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "anticorona_condutiva" },
  verniz_semicondutivo: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "controle_campo_semicondutivo" },
  massa_enchimento: { contexto: "resina_verniz", suportaMedidas: false },
  massa_condutiva: { contexto: "resina_verniz", suportaMedidas: false, aplicacao: "anticorona_condutiva" },
  material_solda: { contexto: "solda", suportaMedidas: false },
  lamina_solda: { contexto: "solda", suportaMedidas: false },
  pavio_central: { contexto: "cordao_pavio", suportaMedidas: false },
  aros_amarracao: { contexto: "cordao_pavio", suportaMedidas: false },
  calcos_radiais: { contexto: "calco", suportaMedidas: true },
  calcos_tangenciais: { contexto: "calco", suportaMedidas: true },
  cunhagem: { contexto: "cunha", suportaMedidas: true },
  sensor: { contexto: "sensor", suportaMedidas: false },
  conexoes: { contexto: "auxiliar", suportaMedidas: false },
  barramentos_ligacao: { contexto: "auxiliar", suportaMedidas: false },
};

interface MateriaisSetorProps {
  aba: AbaDadosSetor;
  isRoebel: boolean;
  itensAtivosSet: Set<string>;
  materiaisSelecionados: Record<string, string>;
  selecoesLegadas: Record<string, SelecaoLegadaMaterial>;
  errosCamposMateriais: Record<string, string>;
  parametros: OrcamentoFormState["parametros"];
  itensManuais: Record<string, ItemManualConfig>;
  ferramentasFabricacao: FerramentasFabricacaoState;
  quantidadePecas: number;
  isMultiespira: boolean;
  catalogoMateriais: Record<string, OpcaoMaterial[]>;
  geometria?: OrcamentoFormState["geometria"];
  dadosGerais?: OrcamentoFormState["dados_gerais"];
  maquinas?: OrcamentoEditorInitialData["maquinas"];
  apiSelecaoUrl?: string;
  onChangeDadoGeral?: (campo: keyof OrcamentoFormState["dados_gerais"], valor: string) => void;
  onChangeMaterial: (campo: string, valor: string) => void;
  onChangeParametro: (campo: keyof OrcamentoFormState["parametros"], valor: string) => void;
  onChangeItemManual: (itemId: string, campo: "quantidade" | "observacao", valor: string) => void;
  onChangeFerramenta: (campo: string, valor: string) => void;
  onChangeFixacoes: (fixacoes: FixacaoCuraOrcamento[]) => void;
}

export function MateriaisSetor({
  aba,
  isRoebel,
  materiaisSelecionados,
  selecoesLegadas,
  errosCamposMateriais,
  parametros,
  itensManuais,
  ferramentasFabricacao,
  quantidadePecas,
  isMultiespira,
  catalogoMateriais,
  geometria,
  dadosGerais,
  maquinas = [],
  apiSelecaoUrl,
  onChangeDadoGeral,
  onChangeMaterial,
  onChangeParametro,
  onChangeItemManual,
  onChangeFerramenta,
  onChangeFixacoes,
}: MateriaisSetorProps) {
  const ferramentaValor = (campo: string) => {
    const valor = ferramentasFabricacao[campo];
    return typeof valor === "string" || typeof valor === "number" ? String(valor) : "";
  };
  const fixacoes = ferramentasFabricacao.fixacoes_cura_isolacao || [];
  const qtdLixasAuto = quantidadePecas * (isMultiespira ? 2 : 1);
  const capacidadeFitaCrepe = isMultiespira ? 5 : 10;
  const qtdFitaCrepeAuto = quantidadePecas > 0 ? Math.ceil(quantidadePecas / capacidadeFitaCrepe) : 0;
  const lotesFixacaoRoebel = !isMultiespira && quantidadePecas > 0 ? Math.ceil(quantidadePecas / 50) : 0;
  const qtdBarraRoscada1Auto = lotesFixacaoRoebel * 6;
  const qtdPorca1Auto = lotesFixacaoRoebel * 96;
  const nomesFerramenta: Record<string, string> = {
    etiquetas_qtd_manual: "Ajuste manual de etiquetas",
    cura_cond_pote_plastico_qtd: "Pote plástico",
    cura_cond_barra_roscada_qtd: isMultiespira ? "Barra roscada" : 'Ajuste manual — Barra roscada 1"',
    cura_cond_porca_qtd: isMultiespira ? "Porca" : 'Ajuste manual — Porca 1"',
    cura_cond_formas_qtd: "Formas",
    acab_cond_gabarito_qtd: "Gabarito",
    acab_cond_lixas_qtd_manual: "Ajuste manual de lixas",
    conf_cura_cond_gabarito_qtd: "Gabarito",
    conf_cura_iso_gabarito_qtd: "Gabarito",
    acab_iso_lixa_qtd: "Lixas",
  };

  const maquinaSel = dadosGerais?.maquina
    ? maquinas.find((m) => String(m.id) === dadosGerais.maquina)
    : undefined;
  const tensaoEfetivaStr = dadosGerais?.tensao_nominal_v || maquinaSel?.tensao_v || "";
  const politicaImpregnacao = resolverPoliticaLocal(
    tensaoEfetivaStr,
    dadosGerais?.processo_impregnacao || "",
  );
  const erroTensao = errosCamposMateriais.tensao_nominal_v;
  const erroProcesso = errosCamposMateriais.processo_impregnacao;

  return (
    <div className="space-y-4">
      {/* Parâmetros de processo específicos do setor */}
      {aba.itens.some((item) => item.id === "isolacao_principal") && (
        <div className="space-y-3 rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold text-blue-700">
            <span className="flex items-center gap-1.5">
              <Sliders className="h-3.5 w-3.5" />
              Processo de Impregnação e Parâmetros — Isolação Principal
            </span>
            {politicaImpregnacao.compactacaoTexto && (
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-blue-800 ring-1 ring-blue-200">
                Compactação: {politicaImpregnacao.compactacaoTexto}
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Tensão nominal (V)
              </label>
              <input
                type="number"
                min={1}
                step="any"
                value={dadosGerais?.tensao_nominal_v || ""}
                placeholder={maquinaSel?.tensao_v ? `Da máquina: ${maquinaSel.tensao_v} V` : "Ex.: 13800, 6600, 4160"}
                onChange={(e) => onChangeDadoGeral?.("tensao_nominal_v", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
              {erroTensao && (
                <p className="mt-1 text-[11px] font-medium text-red-700">{erroTensao}</p>
              )}
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Processo de impregnação
              </label>
              {politicaImpregnacao.fixo ? (
                <div className="rounded-lg border border-blue-200 bg-white px-3 py-2 text-sm font-semibold text-blue-900">
                  Resin Rich <span className="text-xs font-normal text-slate-500">(obrigatório em 13.800 V)</span>
                </div>
              ) : politicaImpregnacao.permitidos.length > 0 ? (
                <select
                  value={dadosGerais?.processo_impregnacao || ""}
                  onChange={(e) => onChangeDadoGeral?.("processo_impregnacao", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                >
                  <option value="">Selecionar processo...</option>
                  {OPCOES_PROCESSO_IMPREGNACAO.filter((op) =>
                    politicaImpregnacao.permitidos.includes(op.value),
                  ).map((op) => (
                    <option key={op.value} value={op.value}>
                      {op.label}
                    </option>
                  ))}
                </select>
              ) : (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                  {politicaImpregnacao.aviso}
                </div>
              )}
              {erroProcesso && (
                <p className="mt-1 text-[11px] font-medium text-red-700">{erroProcesso}</p>
              )}
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Sobreposição Isolação Principal (%)
              </label>
              <input
                type="number"
                step="1"
                value={parametros.sobreposicao_iso_principal}
                onChange={(e) => onChangeParametro("sobreposicao_iso_principal", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
          {politicaImpregnacao.efetivo && (
            <div className="rounded-lg border border-blue-100 bg-white/80 px-3 py-2 text-[11px] text-slate-600">
              {politicaImpregnacao.efetivo === "resin_rich"
                ? "Resin Rich: fita Prepreg obrigatória, compactação de 65% na isolação principal e resina de impregnação separada omitida (resina já incorporada na fita)."
                : "VPI / Impregnação manual: fita de mica seca obrigatória, compactação não aplicável e resina de impregnação separada (quantitativo automático pendente; pode informar quantidade manual)."}
            </div>
          )}
        </div>
      )}

      {aba.itens.some((item) => item.id === "isolacao_panqueca") && (
        <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
            <Sliders className="h-3.5 w-3.5" />
            Aplicação preliminar da panqueca
          </div>
          <div className="max-w-xs">
            <label className="mb-1 block text-xs font-semibold text-slate-700">Sobreposição da isolação da panqueca (%)</label>
            <input
              type="number"
              min={0}
              max={99.99}
              step="1"
              value={parametros.sobreposicao_iso_panqueca}
              onChange={(e) => onChangeParametro("sobreposicao_iso_panqueca", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>
        </div>
      )}

      {aba.itens.some((item) => item.id === "fita_semicondutiva") && (
        <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
            <Sliders className="h-3.5 w-3.5" />
            Parâmetros de Aplicação — Fita Semicondutiva
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Sobreposição Semicondutiva (%)
              </label>
              <input
                type="number"
                step="1"
                value={parametros.sobreposicao_semicondutiva}
                onChange={(e) => onChangeParametro("sobreposicao_semicondutiva", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Comp. Semicondutiva por Cabeceira (mm)
              </label>
              <input
                type="number"
                step="10"
                value={parametros.comprimento_semicondutiva_cabeceira_mm}
                onChange={(e) =>
                  onChangeParametro("comprimento_semicondutiva_cabeceira_mm", e.target.value)
                }
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>
      )}

      {aba.itens.some((item) => item.id === "cadarco_fibra_vidro" || item.id === "fita_acabamento") && (
          <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
              <Sliders className="h-3.5 w-3.5" />
              Parâmetros de Aplicação — Fibra de Vidro / Acabamento
            </div>
            <div className="max-w-xs">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Sobreposição Fibra de Vidro / Acabamento (%)
              </label>
              <input
                type="number"
                step="1"
                value={parametros.sobreposicao_fibra_vidro}
                onChange={(e) => onChangeParametro("sobreposicao_fibra_vidro", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

      {/* Cards dos itens marcados neste setor */}
      <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
        {aba.itens.map((item) => {
          if (item.grupo_processo === "ferramentas") {
            const campos = item.campos_ferramenta || (item.campo_ferramenta ? [item.campo_ferramenta] : []);
            return (
              <section key={item.id} className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-slate-800">
                    {item.etapa_fabricacao ? `Etapa ${item.etapa_fabricacao} — ` : ""}{item.nome}
                  </h3>
                  <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-semibold text-slate-700">Ferramenta</span>
                </div>
                <p className="mb-3 text-xs text-slate-500">{item.descricao}</p>
                {item.id === "ferr_fixacoes_cura_iso" ? (
                  <div className="space-y-2">
                    {fixacoes.map((fixacao, index) => (
                      <div key={`${fixacao.ordem ?? index}-${index}`} className="grid grid-cols-1 items-end gap-2 sm:grid-cols-[1fr_1fr_1fr_0.7fr_auto]">
                        <label className="text-[11px] font-semibold text-slate-600">Tipo
                          <select value={fixacao.tipo} onChange={(event) => onChangeFixacoes(fixacoes.map((atual, i) => i === index ? { ...atual, tipo: event.target.value as FixacaoCuraOrcamento["tipo"] } : atual))} className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs">
                            <option value="barra_roscada">Barra roscada</option><option value="porca">Porca</option>
                          </select>
                        </label>
                        <label className="text-[11px] font-semibold text-slate-600">Tamanho / bitola
                          <input value={fixacao.tamanho} onChange={(event) => onChangeFixacoes(fixacoes.map((atual, i) => i === index ? { ...atual, tamanho: event.target.value } : atual))} placeholder="Ex.: M10" className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs" />
                        </label>
                        <label className="text-[11px] font-semibold text-slate-600">Comprimento (mm, opcional)
                          <input type="number" min="0" step="1" value={fixacao.comprimento_mm} onChange={(event) => onChangeFixacoes(fixacoes.map((atual, i) => i === index ? { ...atual, comprimento_mm: event.target.value } : atual))} className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs" />
                        </label>
                        <label className="text-[11px] font-semibold text-slate-600">Quantidade
                          <input type="number" min="1" step="1" value={fixacao.quantidade} onChange={(event) => onChangeFixacoes(fixacoes.map((atual, i) => i === index ? { ...atual, quantidade: event.target.value } : atual))} className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs" />
                        </label>
                        <button type="button" onClick={() => onChangeFixacoes(fixacoes.filter((_, i) => i !== index))} aria-label="Remover fixação" className="rounded-lg border border-rose-200 bg-white p-2 text-rose-600"><Trash2 className="h-4 w-4" /></button>
                      </div>
                    ))}
                    <button type="button" onClick={() => onChangeFixacoes([...fixacoes, { tipo: "barra_roscada", tamanho: "", comprimento_mm: "", quantidade: "", ordem: fixacoes.length }])} className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-white px-3 py-2 text-xs font-semibold text-blue-700"><Plus className="h-3.5 w-3.5" />Adicionar fixação</button>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {item.id === "fita_crepe" && (
                      <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800 sm:col-span-2">
                        Fita crepe automática: <strong>{qtdFitaCrepeAuto} {qtdFitaCrepeAuto === 1 ? "rolo" : "rolos"}</strong> ({capacidadeFitaCrepe} {isMultiespira ? "bobinas" : "barras"}/rolo, sem ajuste manual).
                      </div>
                    )}
                    {item.id === "escova_rotativa" && !isMultiespira && (
                      <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800 sm:col-span-2">
                        Escova rotativa automática em <strong>unidades</strong> (2 un. por par a cada 300 condutores físicos), calculada na etapa de resultados conforme a geometria das barras.
                      </div>
                    )}
                    {item.id === "ferr_etiquetas" && <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800">Quantidade automática: <strong>{quantidadePecas} un.</strong></div>}
                    {item.id === "ferr_cura_condutores" && !isMultiespira && (
                      <>
                        <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800">
                          Barra roscada 1&quot; automática: <strong>{qtdBarraRoscada1Auto} un.</strong> ({lotesFixacaoRoebel} lote(s) de 50 barras)
                        </div>
                        <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800">
                          Porca 1&quot; automática: <strong>{qtdPorca1Auto} un.</strong> ({lotesFixacaoRoebel} lote(s) de 50 barras)
                        </div>
                      </>
                    )}
                    {item.id === "ferr_acab_condutores" && <div className="rounded-lg border border-blue-100 bg-blue-50 px-3 py-2 text-xs text-blue-800">Lixas automáticas: <strong>{qtdLixasAuto} un.</strong></div>}
                    {campos.map((campo) => {
                      const usaAutoRoebel = !isMultiespira && (campo === "cura_cond_barra_roscada_qtd" || campo === "cura_cond_porca_qtd");
                      return (
                        <label key={campo} className="text-xs font-semibold text-slate-700">
                          {nomesFerramenta[campo] || campo}
                          <input type={campo === "cura_cond_observacoes" ? "text" : "number"} min={campo === "cura_cond_observacoes" ? undefined : 0} step={campo === "cura_cond_observacoes" ? undefined : 1} value={ferramentaValor(campo)} onChange={(event) => onChangeFerramenta(campo, event.target.value)} placeholder={campo.endsWith("manual") || usaAutoRoebel ? "Vazio usa quantidade automática" : "Quantidade"} className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
                        </label>
                      );
                    })}
                    {item.id === "ferr_cura_condutores" && <label className="text-xs font-semibold text-slate-700">Observações<textarea value={ferramentaValor("cura_cond_observacoes")} onChange={(event) => onChangeFerramenta("cura_cond_observacoes", event.target.value)} maxLength={250} rows={2} className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" /></label>}
                  </div>
                )}
              </section>
            );
          }
          const campo = item.campo_material || item.id;
          const manualCfg = itensManuais[item.id] || { quantidade: "", observacao: "" };
          const opcoes = catalogoMateriais[item.lista_materiais] || [];
          const valorAtual = materiaisSelecionados[campo] || "";
          const legada = selecoesLegadas[campo];
          const mostrarOpcaoLegada =
            Boolean(legada) &&
            valorAtual === String(legada.id) &&
            !opcoes.some((op) => String(op.id) === String(legada.id));
          const erroCampo = errosCamposMateriais[campo];

          return (
            <div
              key={item.id}
              className={`rounded-xl border p-4 ${
                erroCampo
                  ? "border-red-300 bg-red-50/40"
                  : mostrarOpcaoLegada
                    ? "border-amber-300 bg-amber-50/40"
                    : "border-slate-200 bg-slate-50/60"
              }`}
            >
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="text-sm font-bold text-slate-800">
                  {item.etapa_fabricacao ? <span className="mr-1 text-[10px] uppercase tracking-wide text-blue-600">Etapa {item.etapa_fabricacao}</span> : null}
                  {item.id === "isolacao_condutores"
                    ? (isRoebel ? "Isola\u00e7\u00e3o da transposi\u00e7\u00e3o" : "Isola\u00e7\u00e3o entre espiras")
                    : item.id === "isolacao_panqueca"
                      ? "Isola\u00e7\u00e3o da panqueca (etapa preliminar)"
                      : item.id === "isolacao_principal"
                        ? "Isola\u00e7\u00e3o principal"
                        : item.id === "isolacao_entre_colunas"
                          ? "Isola\u00e7\u00e3o entre colunas (Roebel)"
                          : item.nome}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    item.modo_calculo === "automatico"
                      ? "bg-emerald-50 text-emerald-700"
                      : item.id === "isolacao_entre_colunas"
                        ? "bg-blue-50 text-blue-700"
                        : "bg-slate-200 text-slate-700"
                  }`}
                >
                  {item.modo_calculo === "automatico"
                    ? "Cálculo automático"
                    : item.id === "isolacao_entre_colunas"
                      ? "Est. técnica (m) • Custo manual"
                      : "Qtd. manual"}
                </span>
              </div>
              <p className="mb-2.5 text-xs text-slate-500">
                {item.id === "isolacao_condutores"
                  ? isRoebel
                    ? "Material de isolação da transposição em barras Roebel."
                    : "Separador entre espiras da bobina."
                  : item.descricao}
              </p>

              <div className="space-y-2.5">
                <div>
                  {(() => {
                    const cfgSel = CONTEXTO_SELECAO_ORCAMENTO[campo] || {
                      contexto: "catalogo_geral",
                      suportaMedidas: false,
                    };
                    const criteriosProjeto: CriterioMedidaProjeto[] = [];
                    if (isRoebel && campo === "isolacao_condutores" && geometria) {
                      const ct = Number(String(geometria.fundo_comprimento_transposicao_mm || "").replace(",", "."));
                      if (Number.isFinite(ct) && ct > 0) {
                        const valBr = String(Number(ct.toFixed(2))).replace(".", ",");
                        criteriosProjeto.push({
                          campo: "largura_mm",
                          operador: "min",
                          valor: valBr,
                          explicacao: `Largura mínima útil do rolo para cortar 1 peça da transposição (${valBr} mm).`,
                        });
                      }
                    } else if (isRoebel && campo === "isolacao_entre_colunas" && geometria) {
                      const altFeixe = Number(String(geometria.feixe_altura_mm || "").replace(",", "."));
                      if (Number.isFinite(altFeixe) && altFeixe > 0) {
                        const largCorte = Number((altFeixe * 1.05).toFixed(2));
                        const valBr = String(largCorte).replace(".", ",");
                        criteriosProjeto.push({
                          campo: "largura_mm",
                          operador: "min",
                          valor: valBr,
                          explicacao: `Largura mínima de corte entre colunas (altura do feixe × 1,05 = ${valBr} mm).`,
                        });
                      }
                      const parteReta = Number(String(geometria.fundo_l || "").replace(",", "."));
                      if (Number.isFinite(parteReta) && parteReta > 0) {
                        const compMinM = Number(((parteReta + 40) / 1000).toFixed(2));
                        const valCompBr = String(compMinM).replace(".", ",");
                        criteriosProjeto.push({
                          campo: "comprimento_rolo_m",
                          operador: "min",
                          valor: valCompBr,
                          explicacao: `Comprimento mínimo da tira baseado na parte reta + 20 mm por extremidade (${valCompBr} m).`,
                        });
                      }
                    }

                    const valorAtualExtra = mostrarOpcaoLegada && legada
                      ? {
                          id: legada.id,
                          codigo: legada.codigo,
                          nome: legada.nome,
                          ativo: legada.inativo ? false : true,
                        }
                      : null;

                    const aplicacaoCtx =
                      campo === "isolacao_condutores"
                        ? (isRoebel ? "transposicao" : "entre_espiras")
                        : cfgSel.aplicacao;

                    return (
                      <SeletorMaterial
                        label="Material"
                        aplicacaoLabel={item.nome}
                        valor={valorAtual}
                        valorVazio=""
                        placeholder="Buscar por nome, código ou medidas..."
                        opcoes={opcoes}
                        valorAtualExtra={valorAtualExtra}
                        contexto={cfgSel.contexto}
                        aplicacao={aplicacaoCtx}
                        processo={politicaImpregnacao.efetivo || undefined}
                        tipoFitaIsolante={
                          campo === "isolacao_principal" ? politicaImpregnacao.tipoFita : undefined
                        }
                        apiSelecaoUrl={apiSelecaoUrl}
                        suportaBuscaMedidas={cfgSel.suportaMedidas}
                        criteriosProjeto={criteriosProjeto.length > 0 ? criteriosProjeto : undefined}
                        onChange={(novoValor) => onChangeMaterial(campo, novoValor)}
                      />
                    );
                  })()}

                  {mostrarOpcaoLegada && legada && (
                    <div className="mt-1.5 flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        {legada.inativo
                          ? "Inativo — seleção atual. Pode ser mantido neste orçamento ou substituído por um material ativo."
                          : legada.motivo || "Material salvo atualmente requer revisão."}
                      </span>
                    </div>
                  )}

                  {erroCampo && (
                    <div className="mt-1.5 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-[11px] font-medium text-red-700">
                      {erroCampo}
                    </div>
                  )}
                  {campo === "resina_impregnacao" && politicaImpregnacao.efetivo === "resin_rich" && (
                    <div className="mt-1.5 rounded-lg border border-slate-200 bg-slate-100 px-2.5 py-1.5 text-[11px] text-slate-600">
                      Omitida nos quantitativos e custos do processo Resin Rich (resina já incorporada na fita prepreg).
                    </div>
                  )}
                </div>

                {item.modo_calculo === "manual_extensivel" && (
                  <div className="space-y-2 pt-1">
                    {item.id === "isolacao_entre_colunas" && (
                      <div className="rounded-lg border border-blue-100 bg-blue-50 px-2.5 py-1.5 text-[11px] text-blue-800">
                        O consumo técnico em metros é calculado automaticamente na etapa Resultados (+5% transversal). A quantidade abaixo é usada apenas para o custo comercial manual do orçamento.
                      </div>
                    )}
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Quantidade (para custo)
                        </label>
                        <input
                          type="number"
                          min={0}
                          step="0.01"
                          placeholder="Ex.: 12"
                          value={manualCfg.quantidade}
                          onChange={(e) => onChangeItemManual(item.id, "quantidade", e.target.value)}
                          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700">
                          Observação / Unidade
                        </label>
                        <input
                          type="text"
                          placeholder="Ex.: 6 un/estator"
                          value={manualCfg.observacao}
                          onChange={(e) => onChangeItemManual(item.id, "observacao", e.target.value)}
                          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
