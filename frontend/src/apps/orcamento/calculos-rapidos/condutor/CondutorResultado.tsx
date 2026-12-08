import React from "react";
import type { RespostaCalculoCondutor } from "../../types";

interface CondutorResultadoProps {
  resultado: RespostaCalculoCondutor;
}

export const CondutorResultado: React.FC<CondutorResultadoProps> = ({ resultado }) => {
  return (
    <div className="space-y-3 rounded-md border border-emerald-200 bg-emerald-50/40 p-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-emerald-900">
          Resultado Consolidado — Condutor
        </h3>
        <span className="text-[11px] text-emerald-800">
          {resultado.totais.quantidade_instancias} instância(s) ·{" "}
          {resultado.totais.quantidade_bobinas} bobina(s)
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200 border border-gray-200 bg-white text-xs">
          <thead className="bg-gray-50 text-left text-[11px] font-medium text-gray-600">
            <tr>
              <th className="px-2.5 py-2">Instância</th>
              <th className="px-2.5 py-2 text-right">Bobinas</th>
              <th className="px-2.5 py-2 text-right">Comp. Condutor (m)</th>
              <th className="px-2.5 py-2 text-right">Cond./Bobina</th>
              <th className="px-2.5 py-2 text-right">Largura (mm)</th>
              <th className="px-2.5 py-2 text-right">Espessura (mm)</th>
              <th className="px-2.5 py-2 text-right">Densidade (g/cm³)</th>
              <th className="px-2.5 py-2 text-right">Seção (mm²)</th>
              <th className="px-2.5 py-2 text-right">Comp. Total (m)</th>
              <th className="px-2.5 py-2 text-right">Volume (cm³)</th>
              <th className="px-2.5 py-2 text-right">Massa (kg)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100 text-gray-800">
            {resultado.instancias.map((row) => (
              <tr key={row.indice}>
                <td className="px-2.5 py-1.5 font-medium">{row.identificacao}</td>
                <td className="px-2.5 py-1.5 text-right">{row.quantidade_bobinas}</td>
                <td className="px-2.5 py-1.5 text-right">{row.comprimento_condutor_m}</td>
                <td className="px-2.5 py-1.5 text-right">{row.condutores_por_bobina}</td>
                <td className="px-2.5 py-1.5 text-right">{row.largura_mm}</td>
                <td className="px-2.5 py-1.5 text-right">{row.espessura_mm}</td>
                <td className="px-2.5 py-1.5 text-right">{row.densidade_g_cm3}</td>
                <td className="px-2.5 py-1.5 text-right">{row.area_secao_mm2}</td>
                <td className="px-2.5 py-1.5 text-right">{row.comprimento_total_m}</td>
                <td className="px-2.5 py-1.5 text-right">{row.volume_total_cm3}</td>
                <td className="px-2.5 py-1.5 text-right font-semibold">{row.massa_total_kg}</td>
              </tr>
            ))}
          </tbody>
          <tfoot className="bg-gray-100 font-semibold text-gray-900">
            <tr>
              <td className="px-2.5 py-2">Total</td>
              <td className="px-2.5 py-2 text-right">{resultado.totais.quantidade_bobinas}</td>
              <td colSpan={6} className="px-2.5 py-2 text-right">
                —
              </td>
              <td className="px-2.5 py-2 text-right">{resultado.totais.comprimento_total_m} m</td>
              <td className="px-2.5 py-2 text-right">{resultado.totais.volume_total_cm3} cm³</td>
              <td className="px-2.5 py-2 text-right">{resultado.totais.massa_total_kg} kg</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
};
