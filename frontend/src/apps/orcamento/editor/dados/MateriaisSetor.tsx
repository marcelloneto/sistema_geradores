import { AlertTriangle, Plus, Sliders, Trash2 } from "lucide-react";
import type {
  AbaDadosSetor,
  ItemManualConfig,
  FixacaoCuraOrcamento,
  FerramentasFabricacaoState,
  OpcaoMaterial,
  OrcamentoFormState,
  SelecaoLegadaMaterial,
} from "../../editorTypes";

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

  return (
    <div className="space-y-4">
      {/* Parâmetros de processo específicos do setor */}
      {aba.itens.some((item) => item.id === "isolacao_principal") && (
        <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
            <Sliders className="h-3.5 w-3.5" />
            Parâmetros de Aplicação — Isolação Principal
          </div>
          <div className="max-w-xs">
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
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Material</label>
                  <select
                    value={valorAtual}
                    onChange={(e) => onChangeMaterial(campo, e.target.value)}
                    className={`w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-800 focus:outline-none ${
                      erroCampo
                        ? "border-red-400 focus:border-red-500"
                        : mostrarOpcaoLegada
                          ? "border-amber-400 focus:border-amber-500"
                          : "border-slate-200 focus:border-blue-500"
                    }`}
                  >
                    <option value="">Selecionar material...</option>
                    {mostrarOpcaoLegada && legada && (
                      <option value={String(legada.id)}>
                        [Seleção legada incompatível]{" "}
                        {legada.codigo ? `${legada.codigo} — ` : ""}
                        {legada.nome}
                      </option>
                    )}
                    {opcoes.map((op) => (
                      <option key={op.id} value={String(op.id)}>
                        {op.label} {op.preco_fmt ? `(${op.preco_fmt})` : ""}
                      </option>
                    ))}
                  </select>

                  {mostrarOpcaoLegada && legada && (
                    <div className="mt-1.5 flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        Seleção legada incompatível com a finalidade deste campo (
                        {legada.finalidades.length > 0
                          ? `finalidades atuais: ${legada.finalidades.join(", ")}`
                          : "sem finalidade classificada"}
                        ). Substitua por um material válido antes de salvar.
                      </span>
                    </div>
                  )}

                  {erroCampo && (
                    <div className="mt-1.5 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-[11px] font-medium text-red-700">
                      {erroCampo}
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
