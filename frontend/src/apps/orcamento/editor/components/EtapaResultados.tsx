import { AlertTriangle, Calculator, ClipboardList, Loader2, RefreshCw } from "lucide-react";
import type { SimulacaoOrcamentoResult } from "../../editorTypes";
import { BobinagemSecaoSvg } from "../../../../components/BobinagemSecaoSvg";

interface EtapaResultadosProps {
  qtdItensAtivos: number;
  isMultiespira: boolean;
  simulacao: SimulacaoOrcamentoResult | null;
  simulando: boolean;
  erroSimulacao: string;
  onRecalcular: () => void;
}

export function EtapaResultados({
  qtdItensAtivos,
  isMultiespira,
  simulacao,
  simulando,
  erroSimulacao,
  onRecalcular,
}: EtapaResultadosProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">5. Resultados Técnicos & Valores do Orçamento</h2>
          <p className="text-sm text-slate-500">
            Apresentando exclusivamente os <strong>{qtdItensAtivos}</strong> itens selecionados no escopo.
          </p>
        </div>
        <button
          type="button"
          onClick={onRecalcular}
          disabled={simulando}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${simulando ? "animate-spin" : ""}`} />
          Recalcular
        </button>
      </div>

      {erroSimulacao && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {erroSimulacao}
        </div>
      )}

      {simulando && !simulacao && (
        <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
          Calculando resultados do escopo selecionado...
        </div>
      )}

      {simulacao && (
        <div className="space-y-6">
          <BobinagemSecaoSvg visualizacao={simulacao.visualizacao} />
          {simulacao.impregnacao?.processo_efetivo_label && (
            <div className="flex flex-wrap items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50/60 px-4 py-2.5 text-xs text-indigo-950">
              <span className="font-bold">
                Processo de impregnação: {simulacao.impregnacao.processo_efetivo_label}
              </span>
              {simulacao.impregnacao.tensao_formatada && (
                <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 ring-1 ring-slate-200">
                  Tensão: {simulacao.impregnacao.tensao_formatada}
                </span>
              )}
              {simulacao.impregnacao.compactacao_texto && (
                <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-indigo-800 ring-1 ring-indigo-200">
                  Compactação: {simulacao.impregnacao.compactacao_texto}
                </span>
              )}
            </div>
          )}
          {simulacao.variacoes_bobinas && simulacao.variacoes_bobinas.length > 0 && (
            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
              <div className="border-b border-slate-200 bg-slate-50 px-4 py-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">Resumo por tamanho de bobina</h3>
                <p className="mt-1 text-xs text-slate-500">As sobressalentes foram inclu?das no grupo de maior comprimento.</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50/60 text-[10px] uppercase text-slate-500">
                    <tr>
                      <th className="px-3 py-2">Bobina / Passo</th>
                      <th className="px-3 py-2">Qtd.</th>
                      <th className="px-3 py-2">Parte reta</th>
                      <th className="px-3 py-2">Cabeceira A</th>
                      <th className="px-3 py-2">Cabeceira B</th>
                      <th className="px-3 py-2">Espira m?dia</th>
                      <th className="px-3 py-2 text-right">Cobre total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {simulacao.variacoes_bobinas.map((item) => (
                      <tr key={item.ordem}>
                        <td className="px-3 py-2 font-semibold text-slate-800">{item.nome} ? {item.passo}</td>
                        <td className="px-3 py-2 text-slate-700">{item.quantidade + item.quantidade_sobressalentes}</td>
                        <td className="px-3 py-2 text-slate-700">{formatarMedida(item.parte_reta_mm)} mm</td>
                        <td className="px-3 py-2 text-slate-700">{formatarMedida(item.cabeceira_a_mm)} mm</td>
                        <td className="px-3 py-2 text-slate-700">{formatarMedida(item.cabeceira_b_mm)} mm</td>
                        <td className="px-3 py-2 text-slate-700">{formatarMedida(item.comprimento_espira_media_mm)} mm</td>
                        <td className="px-3 py-2 text-right font-semibold text-slate-800">{formatarMedida(item.peso_cobre_total_kg)} kg</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
          {/* KPIs Financeiros */}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Total Calculado</div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {simulacao.financeiro.total_calculado_fmt}
              </div>
            </div>
            <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-4">
              <div className="text-[11px] font-semibold uppercase text-blue-700">
                Total Recomendado (c/ seg.)
              </div>
              <div className="mt-1 text-xl font-bold text-blue-800">
                {simulacao.financeiro.total_recomendado_fmt}
              </div>
              {simulacao.financeiro.subtotal_parcial && (
                <div className="mt-1 text-[11px] font-semibold text-amber-700">
                  Subtotal parcial ({simulacao.financeiro.qtd_pendentes_tecnicos} item(ns) com pendência técnica)
                </div>
              )}
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-[11px] font-semibold uppercase text-slate-500">
                Custo por {isMultiespira ? "Bobina" : "Barra"}
              </div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {simulacao.financeiro.custo_por_barra_fmt}
              </div>
              <div className="text-[11px] text-slate-500">
                Base: {simulacao.quantidade_barras_considerada} {isMultiespira ? "bobinas" : "barras"}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Itens no Escopo</div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {simulacao.financeiro.total_itens}
              </div>
              <div className="text-[11px] text-slate-500">
                {simulacao.financeiro.qtd_sem_preco > 0
                  ? `${simulacao.financeiro.qtd_sem_preco} sem preço cadastrado`
                  : "Todos com preço"}
              </div>
            </div>
          </div>

          {/* Pendências focadas */}
          {simulacao.pendencias.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
              <div className="mb-2 flex items-center gap-2 text-xs font-bold uppercase text-amber-800">
                <AlertTriangle className="h-4 w-4" />
                Pendências nos Itens Selecionados ({simulacao.pendencias.length})
              </div>
              <ul className="space-y-1 text-xs text-amber-900">
                {simulacao.pendencias.map((p, idx) => (
                  <li key={idx}>
                    <strong>{p.item}:</strong> {p.motivo}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Cards Técnicos */}
          {simulacao.cards_tecnicos.length > 0 && (
            <div>
              <h3 className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
                <Calculator className="h-4 w-4 text-blue-600" />
                Resumo Técnico (Quantitativos Calculados)
              </h3>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {simulacao.cards_tecnicos.map((card) => (
                  <div
                    key={`${card.setor_id}-${card.item_id}`}
                    className="rounded-xl border border-slate-200 bg-white p-4"
                  >
                    <div className="flex flex-wrap items-center gap-1.5 text-xs font-semibold text-slate-500">
                      <span>{card.titulo}</span>
                      {card.etapa_fabricacao && <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[9px] font-bold text-blue-700">Etapa {card.etapa_fabricacao}</span>}
                      {card.grupo_processo === "ferramentas" && <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-bold text-slate-600">Ferramentas</span>}
                    </div>
                    <div className="mt-1 text-lg font-bold text-slate-900">{card.valor_principal}</div>
                    <div className="mt-1.5 space-y-0.5">
                      {card.detalhes.map((d, i) => (
                        <div key={i} className="text-[11px] text-slate-500">
                          {d}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Tabela Financeira Agrupada por Setor */}
          <div className="space-y-4">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
              <ClipboardList className="h-4 w-4 text-blue-600" />
              Detalhamento Financeiro por Setor
            </h3>

            {simulacao.financeiro.setores_resumo.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-5 text-center text-sm text-slate-500">
                Preencha os materiais e medidas na Etapa 4 para visualizar os custos por setor.
              </div>
            ) : (
              simulacao.financeiro.setores_resumo.map((setorRes) => {
                const todasLinhas = [
                  ...setorRes.itens_quantificados,
                  ...setorRes.itens_complementares,
                ];
                return (
                  <div
                    key={setorRes.id}
                    className="overflow-hidden rounded-xl border border-slate-200 bg-white"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2.5">
                      <span className="text-sm font-bold text-slate-800">{setorRes.nome}</span>
                      <div className="flex items-center gap-4 text-xs">
                        <span className="text-slate-500">
                          Calc.: <strong className="text-slate-800">{setorRes.subtotal_calc_fmt}</strong>
                        </span>
                        <span className="text-blue-700">
                          Recom.: <strong>{setorRes.subtotal_rec_fmt}</strong>
                        </span>
                      </div>
                    </div>

                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-xs">
                        <thead className="border-b border-slate-200 bg-slate-50/50 text-[11px] uppercase text-slate-500">
                          <tr>
                            <th className="px-4 py-2">Item / Material</th>
                            <th className="px-3 py-2">Qtd. Calc.</th>
                            <th className="px-3 py-2">Qtd. Recom.</th>
                            <th className="px-3 py-2">Preço Unit.</th>
                            <th className="px-4 py-2 text-right">Subtotal Recom.</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {todasLinhas.map((linha, idx) => (
                            <tr key={idx} className="hover:bg-slate-50/60">
                              <td className="px-4 py-2.5">
                                <div className="flex flex-wrap items-center gap-1.5 font-semibold text-slate-800">
                                  <span>{linha.etapa}</span>
                                  {linha.grupo_processo && <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-slate-500">{linha.grupo_processo === "bobinagem" ? "Bobinagem" : linha.grupo_processo === "ferramentas" ? "Ferramentas" : "Fabrica\u00e7\u00e3o"}</span>}
                                </div>
                                <div className="text-[11px] text-slate-500">
                                  {linha.codigo} • {linha.nome}
                                  {linha.detalhe ? ` (${linha.detalhe})` : ""}
                                </div>
                              </td>
                              <td className="px-3 py-2.5 text-slate-700">{linha.qtd_calc_fmt}</td>
                              <td className="px-3 py-2.5 font-medium text-slate-800">{linha.qtd_rec_fmt}</td>
                              <td className="px-3 py-2.5 text-slate-600">{linha.preco_unitario_fmt}</td>
                              <td className="px-4 py-2.5 text-right font-bold text-slate-900">
                                {linha.subtotal_rec_fmt}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default EtapaResultados;

function formatarMedida(valor: number | string | null | undefined): string {
  const numero = Number(valor ?? 0);
  return Number.isFinite(numero) ? numero.toLocaleString("pt-BR", { maximumFractionDigits: 2 }) : "0";
}
