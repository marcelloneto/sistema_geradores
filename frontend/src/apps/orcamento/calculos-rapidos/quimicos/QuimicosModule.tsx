import React from "react";
import type { InstanciaQuimicoInput, ResumoQuimicos } from "../tipos";

export interface QuimicosModuleProps {
  margemQuimicosPct: string;
  onChangeMargemQuimicosPct: (valor: string) => void;
  embalagemPadraoKg: string;
  onChangeEmbalagemPadraoKg: (valor: string) => void;
  instanciasQuimico: InstanciaQuimicoInput[];
  resumoQuimicos: ResumoQuimicos;
  onAdicionarInstanciaQuimico: (preset?: Partial<InstanciaQuimicoInput>) => void;
  onRemoverInstanciaQuimico: (id: string) => void;
  onAtualizarCampoQuimico: (
    id: string,
    campo: keyof Omit<InstanciaQuimicoInput, "id">,
    valor: string
  ) => void;
}

export const QuimicosModule: React.FC<QuimicosModuleProps> = ({
  margemQuimicosPct,
  onChangeMargemQuimicosPct,
  embalagemPadraoKg,
  onChangeEmbalagemPadraoKg,
  instanciasQuimico,
  resumoQuimicos,
  onAdicionarInstanciaQuimico,
  onRemoverInstanciaQuimico,
  onAtualizarCampoQuimico,
}) => {
  return (
    <div className="space-y-4">
      {/* Parâmetros globais de químicos */}
      <div className="grid grid-cols-1 items-end gap-3 rounded-md border border-gray-200 bg-gray-50 p-3 sm:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs font-medium text-gray-700">
            Margem de Segurança (%)
          </label>
          <input
            type="text"
            inputMode="decimal"
            value={margemQuimicosPct}
            onChange={(e) => onChangeMargemQuimicosPct(e.target.value)}
            placeholder="10"
            className="w-full rounded border border-gray-300 bg-white px-2.5 py-1.5 text-xs text-gray-900 focus:border-amber-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-gray-700">
            Embalagem Padrão (kg)
          </label>
          <input
            type="text"
            inputMode="decimal"
            value={embalagemPadraoKg}
            onChange={(e) => onChangeEmbalagemPadraoKg(e.target.value)}
            placeholder="5"
            className="w-full rounded border border-gray-300 bg-white px-2.5 py-1.5 text-xs text-gray-900 focus:border-amber-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center justify-end gap-1.5 sm:col-span-2">
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaQuimico({
                identificacao: "Verniz Condutivo",
                base_rendimento: "kg_m",
              })
            }
            className="rounded bg-amber-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-amber-700"
          >
            + Verniz
          </button>
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaQuimico({
                identificacao: "Resina de Impregnação",
                base_rendimento: "g_peca",
                rendimento: "80",
              })
            }
            className="rounded border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100"
          >
            + Resina
          </button>
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaQuimico({
                identificacao: "Tinta de Acabamento",
                base_rendimento: "kg_m2",
              })
            }
            className="rounded border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100"
          >
            + Tinta (m²)
          </button>
        </div>
      </div>

      {/* Lista de instâncias de tintas / resinas / vernizes */}
      <div className="space-y-3">
        {instanciasQuimico.map((inst, idx) => {
          const calc = resumoQuimicos.linhas[idx];
          const usaComprimento = inst.base_rendimento !== "g_peca";
          const usaArea = inst.base_rendimento === "kg_m2";
          const labelRendimento =
            inst.base_rendimento === "kg_m"
              ? "Rendimento (kg/m) *"
              : inst.base_rendimento === "kg_m2"
                ? "Rendimento (kg/m²) *"
                : "Consumo (g/peça) *";

          return (
            <div
              key={inst.id}
              className="rounded-md border border-gray-200 bg-white p-3 shadow-2xs"
            >
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex max-w-xs flex-1 items-center gap-2">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-amber-50 text-[11px] font-bold text-amber-800">
                    {idx + 1}
                  </span>
                  <input
                    type="text"
                    value={inst.identificacao}
                    onChange={(e) =>
                      onAtualizarCampoQuimico(inst.id, "identificacao", e.target.value)
                    }
                    placeholder={`Tinta / Resina / Verniz ${idx + 1}`}
                    className="w-full rounded border border-gray-300 px-2 py-1 text-xs font-semibold text-gray-800 focus:border-amber-500 focus:outline-none"
                  />
                </div>

                <div className="flex items-center gap-3 text-[11px]">
                  {calc?.valida && (
                    <span className="rounded-full bg-amber-50 px-2.5 py-0.5 font-mono font-bold text-amber-800">
                      {calc.kg_total_margem.toFixed(3)} kg c/ margem
                      {calc.embalagem_kg > 0
                        ? ` (${calc.embalagens_total_margem} emb. ${calc.embalagem_kg}kg)`
                        : ""}
                    </span>
                  )}
                  {instanciasQuimico.length > 1 && (
                    <button
                      type="button"
                      onClick={() => onRemoverInstanciaQuimico(inst.id)}
                      className="rounded px-2 py-1 text-xs text-red-600 hover:bg-red-50"
                    >
                      Remover
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-6">
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Qtd. Peças *
                  </label>
                  <input
                    type="text"
                    inputMode="numeric"
                    value={inst.quantidade_pecas}
                    onChange={(e) =>
                      onAtualizarCampoQuimico(inst.id, "quantidade_pecas", e.target.value)
                    }
                    placeholder="Ex.: 36"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Base de Rendimento
                  </label>
                  <select
                    value={inst.base_rendimento}
                    onChange={(e) =>
                      onAtualizarCampoQuimico(inst.id, "base_rendimento", e.target.value)
                    }
                    className="w-full rounded border border-gray-300 bg-white px-2 py-1.5 text-xs"
                  >
                    <option value="kg_m">Por comprimento (kg/m)</option>
                    <option value="kg_m2">Por área (kg/m²)</option>
                    <option value="g_peca">Fixo por peça (g/peça)</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    {labelRendimento}
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.rendimento}
                    onChange={(e) => onAtualizarCampoQuimico(inst.id, "rendimento", e.target.value)}
                    placeholder={
                      inst.base_rendimento === "g_peca"
                        ? "Ex.: 80"
                        : inst.base_rendimento === "kg_m2"
                          ? "Ex.: 0,25"
                          : "Ex.: 0,05"
                    }
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                {usaComprimento && (
                  <div>
                    <label className="mb-1 block text-[11px] font-medium text-gray-600">
                      Comp. Aplicação (mm) *
                    </label>
                    <input
                      type="text"
                      inputMode="decimal"
                      value={inst.comprimento_aplicado_mm}
                      onChange={(e) =>
                        onAtualizarCampoQuimico(inst.id, "comprimento_aplicado_mm", e.target.value)
                      }
                      placeholder="Ex.: 2000"
                      className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                    />
                  </div>
                )}

                {usaArea && (
                  <>
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-gray-600">
                        Largura Seção (mm) *
                      </label>
                      <input
                        type="text"
                        inputMode="decimal"
                        value={inst.largura_secao_mm}
                        onChange={(e) =>
                          onAtualizarCampoQuimico(inst.id, "largura_secao_mm", e.target.value)
                        }
                        placeholder="Ex.: 18"
                        className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-gray-600">
                        Altura Seção (mm) *
                      </label>
                      <input
                        type="text"
                        inputMode="decimal"
                        value={inst.altura_secao_mm}
                        onChange={(e) =>
                          onAtualizarCampoQuimico(inst.id, "altura_secao_mm", e.target.value)
                        }
                        placeholder="Ex.: 36"
                        className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                      />
                    </div>
                  </>
                )}

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">Demãos</label>
                  <input
                    type="text"
                    inputMode="numeric"
                    value={inst.demaos}
                    onChange={(e) => onAtualizarCampoQuimico(inst.id, "demaos", e.target.value)}
                    placeholder="1"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Embalagem (kg) <span className="text-gray-400">opc.</span>
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.embalagem_kg}
                    onChange={(e) =>
                      onAtualizarCampoQuimico(inst.id, "embalagem_kg", e.target.value)
                    }
                    placeholder={embalagemPadraoKg || "—"}
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Tabela consolidada de Tintas / Resinas / Vernizes */}
      {resumoQuimicos.validas > 0 && (
        <div className="space-y-3 rounded-md border border-amber-200 bg-amber-50/40 p-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-amber-900">
              Resultado Consolidado — Tintas / Resinas / Vernizes (Margem {resumoQuimicos.margemPct}
              %)
            </h3>
            <span className="text-[11px] text-amber-800">
              {resumoQuimicos.validas} item(ns) calculado(s)
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 border border-gray-200 bg-white text-xs">
              <thead className="bg-gray-50 text-left text-[11px] font-medium text-gray-600">
                <tr>
                  <th className="px-2.5 py-2">Material</th>
                  <th className="px-2.5 py-2 text-right">Peças</th>
                  <th className="px-2.5 py-2 text-right">Demãos</th>
                  <th className="px-2.5 py-2 text-right">g / Peça</th>
                  <th className="px-2.5 py-2 text-right">Massa Líq. (kg)</th>
                  <th className="px-2.5 py-2 text-right">Massa c/ Margem (kg)</th>
                  <th className="px-2.5 py-2 text-right">Embalagens c/ Margem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-gray-800">
                {resumoQuimicos.linhas
                  .filter((l) => l.valida)
                  .map((row) => (
                    <tr key={row.id}>
                      <td className="px-2.5 py-1.5 font-medium">{row.identificacao}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.quantidade_pecas}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.demaos}</td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {(row.kg_por_peca * 1000).toFixed(1)} g
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {row.kg_total.toFixed(3)} kg
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono font-semibold text-amber-800">
                        {row.kg_total_margem.toFixed(3)} kg
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-semibold">
                        {row.embalagem_kg > 0
                          ? `${row.embalagens_total_margem} (${row.embalagem_kg}kg)`
                          : "—"}
                      </td>
                    </tr>
                  ))}
              </tbody>
              <tfoot className="bg-gray-100 font-semibold text-gray-900">
                <tr>
                  <td colSpan={4} className="px-2.5 py-2">
                    Total Químicos
                  </td>
                  <td className="px-2.5 py-2 text-right font-mono">
                    {resumoQuimicos.kgTotal.toFixed(3)} kg
                  </td>
                  <td className="px-2.5 py-2 text-right font-mono">
                    {resumoQuimicos.kgTotalMargem.toFixed(3)} kg
                  </td>
                  <td className="px-2.5 py-2 text-right">
                    {resumoQuimicos.embalagensTotalMargem > 0
                      ? `${resumoQuimicos.embalagensTotalMargem} emb.`
                      : "—"}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default QuimicosModule;
