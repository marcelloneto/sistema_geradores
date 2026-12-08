import React from "react";
import type { InstanciaFitaInput, ResumoFitas } from "../tipos";

export interface FitasModuleProps {
  margemFitasPct: string;
  onChangeMargemFitasPct: (valor: string) => void;
  roloPadraoM: string;
  onChangeRoloPadraoM: (valor: string) => void;
  instanciasFita: InstanciaFitaInput[];
  resumoFitas: ResumoFitas;
  onAdicionarInstanciaFita: (preset?: Partial<InstanciaFitaInput>) => void;
  onRemoverInstanciaFita: (id: string) => void;
  onAtualizarCampoFita: (
    id: string,
    campo: keyof Omit<InstanciaFitaInput, "id">,
    valor: string
  ) => void;
}

export const FitasModule: React.FC<FitasModuleProps> = ({
  margemFitasPct,
  onChangeMargemFitasPct,
  roloPadraoM,
  onChangeRoloPadraoM,
  instanciasFita,
  resumoFitas,
  onAdicionarInstanciaFita,
  onRemoverInstanciaFita,
  onAtualizarCampoFita,
}) => {
  return (
    <div className="space-y-4">
      {/* Parâmetros globais das fitas */}
      <div className="grid grid-cols-1 items-end gap-3 rounded-md border border-gray-200 bg-gray-50 p-3 sm:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs font-medium text-gray-700">
            Margem de Segurança (%)
          </label>
          <input
            type="text"
            inputMode="decimal"
            value={margemFitasPct}
            onChange={(e) => onChangeMargemFitasPct(e.target.value)}
            placeholder="10"
            className="w-full rounded border border-gray-300 bg-white px-2.5 py-1.5 text-xs text-gray-900 focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-gray-700">
            Comp. Rolo Padrão (m)
          </label>
          <input
            type="text"
            inputMode="decimal"
            value={roloPadraoM}
            onChange={(e) => onChangeRoloPadraoM(e.target.value)}
            placeholder="50"
            className="w-full rounded border border-gray-300 bg-white px-2.5 py-1.5 text-xs text-gray-900 focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center justify-end gap-1.5 sm:col-span-2">
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaFita({
                identificacao: "Fita Isolante Principal",
                sobreposicao_pct: "50",
              })
            }
            className="rounded bg-indigo-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
          >
            + Fita Isolante
          </button>
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaFita({
                identificacao: "Fita Condutiva",
                sobreposicao_pct: "50",
                camadas_manual: "1",
              })
            }
            className="rounded border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            + Condutiva
          </button>
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaFita({
                identificacao: "Fita Semicondutiva",
                sobreposicao_pct: "30",
                camadas_manual: "1",
              })
            }
            className="rounded border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            + Semicondutiva
          </button>
          <button
            type="button"
            onClick={() =>
              onAdicionarInstanciaFita({
                identificacao: "Fita de Acabamento",
                sobreposicao_pct: "30",
                camadas_manual: "1",
              })
            }
            className="rounded border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            + Acabamento
          </button>
        </div>
      </div>

      {/* Instâncias genéricas de fita */}
      <div className="space-y-3">
        {instanciasFita.map((inst, idx) => {
          const calc = resumoFitas.linhas[idx];
          return (
            <div
              key={inst.id}
              className="rounded-md border border-gray-200 bg-white p-3 shadow-2xs"
            >
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex max-w-xs flex-1 items-center gap-2">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-indigo-50 text-[11px] font-bold text-indigo-700">
                    {idx + 1}
                  </span>
                  <input
                    type="text"
                    value={inst.identificacao}
                    onChange={(e) => onAtualizarCampoFita(inst.id, "identificacao", e.target.value)}
                    placeholder={`Fita ${idx + 1}`}
                    className="w-full rounded border border-gray-300 px-2 py-1 text-xs font-semibold text-gray-800 focus:border-indigo-500 focus:outline-none"
                  />
                </div>

                <div className="flex items-center gap-3 text-[11px]">
                  {calc?.valida && (
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 font-mono font-bold text-indigo-700">
                      {calc.camadas} cam. · Perím. {calc.perimetro_mm.toFixed(1)} mm ·{" "}
                      {calc.metros_total_margem.toFixed(2)} m c/ margem
                      {calc.comprimento_rolo_m > 0
                        ? ` (${calc.rolos_total_margem} rolo${calc.rolos_total_margem === 1 ? "" : "s"})`
                        : ""}
                    </span>
                  )}
                  {instanciasFita.length > 1 && (
                    <button
                      type="button"
                      onClick={() => onRemoverInstanciaFita(inst.id)}
                      className="rounded px-2 py-1 text-xs text-red-600 hover:bg-red-50"
                    >
                      Remover
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Qtd. Peças *
                  </label>
                  <input
                    type="text"
                    inputMode="numeric"
                    value={inst.quantidade_pecas}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "quantidade_pecas", e.target.value)
                    }
                    placeholder="Ex.: 36"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Comp. Aplicado/Peça (mm) *
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.comprimento_aplicado_mm}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "comprimento_aplicado_mm", e.target.value)
                    }
                    placeholder="Ex.: 2400"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Largura Seção (mm) *
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.largura_secao_mm}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "largura_secao_mm", e.target.value)
                    }
                    placeholder="Ex.: 14"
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
                      onAtualizarCampoFita(inst.id, "altura_secao_mm", e.target.value)
                    }
                    placeholder="Ex.: 32"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Parede Isol. (mm) <span className="text-gray-400">opc.</span>
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.espessura_isolamento_mm}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "espessura_isolamento_mm", e.target.value)
                    }
                    placeholder="Ex.: 2,5"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Largura Fita (mm) *
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.largura_fita_mm}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "largura_fita_mm", e.target.value)
                    }
                    placeholder="25"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Esp. Fita (mm) <span className="text-gray-400">opc.</span>
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.espessura_fita_mm}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "espessura_fita_mm", e.target.value)
                    }
                    placeholder="0,18"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Sobreposição (%) *
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.sobreposicao_pct}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "sobreposicao_pct", e.target.value)
                    }
                    placeholder="50"
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Camadas <span className="text-gray-400">auto/manual</span>
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.camadas_manual}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "camadas_manual", e.target.value)
                    }
                    placeholder={calc?.valida ? `Auto (${calc.camadas})` : "Auto"}
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-medium text-gray-600">
                    Rolo (m) <span className="text-gray-400">opc.</span>
                  </label>
                  <input
                    type="text"
                    inputMode="decimal"
                    value={inst.comprimento_rolo_m}
                    onChange={(e) =>
                      onAtualizarCampoFita(inst.id, "comprimento_rolo_m", e.target.value)
                    }
                    placeholder={roloPadraoM || "—"}
                    className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs"
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Resultado consolidado das fitas na sessão */}
      {resumoFitas.validas > 0 && (
        <div className="space-y-3 rounded-md border border-indigo-200 bg-indigo-50/40 p-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-indigo-900">
              Resultado Consolidado — Fitas (Margem {resumoFitas.margemPct}%)
            </h3>
            <span className="text-[11px] text-indigo-800">
              {resumoFitas.validas} item(ns) calculado(s)
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 border border-gray-200 bg-white text-xs">
              <thead className="bg-gray-50 text-left text-[11px] font-medium text-gray-600">
                <tr>
                  <th className="px-2.5 py-2">Identificação</th>
                  <th className="px-2.5 py-2 text-right">Peças</th>
                  <th className="px-2.5 py-2 text-right">Perím. Méd. (mm)</th>
                  <th className="px-2.5 py-2 text-right">Camadas</th>
                  <th className="px-2.5 py-2 text-right">Sobrep.</th>
                  <th className="px-2.5 py-2 text-right">m / Peça</th>
                  <th className="px-2.5 py-2 text-right">Metros Líq.</th>
                  <th className="px-2.5 py-2 text-right">Metros c/ Margem</th>
                  <th className="px-2.5 py-2 text-right">Rolos c/ Margem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-gray-800">
                {resumoFitas.linhas
                  .filter((l) => l.valida)
                  .map((row) => (
                    <tr key={row.id}>
                      <td className="px-2.5 py-1.5 font-medium">{row.identificacao}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.quantidade_pecas}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.perimetro_mm.toFixed(2)}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.camadas}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.sobreposicao_pct}%</td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {row.metros_por_peca.toFixed(2)} m
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {row.metros_total.toFixed(2)} m
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono font-semibold text-indigo-700">
                        {row.metros_total_margem.toFixed(2)} m
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-semibold">
                        {row.comprimento_rolo_m > 0
                          ? `${row.rolos_total_margem} (${row.comprimento_rolo_m}m)`
                          : "—"}
                      </td>
                    </tr>
                  ))}
              </tbody>
              <tfoot className="bg-gray-100 font-semibold text-gray-900">
                <tr>
                  <td colSpan={6} className="px-2.5 py-2">
                    Total Fitas
                  </td>
                  <td className="px-2.5 py-2 text-right font-mono">
                    {resumoFitas.metrosTotal.toFixed(2)} m
                  </td>
                  <td className="px-2.5 py-2 text-right font-mono">
                    {resumoFitas.metrosTotalMargem.toFixed(2)} m
                  </td>
                  <td className="px-2.5 py-2 text-right">
                    {resumoFitas.rolosTotalMargem > 0
                      ? `${resumoFitas.rolosTotalMargem} rolo(s)`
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

export default FitasModule;
