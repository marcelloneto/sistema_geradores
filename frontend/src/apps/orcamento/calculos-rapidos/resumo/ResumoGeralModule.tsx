import React from "react";
import type { RespostaCalculoCondutor } from "../../types";
import type {
  AbaCalculoRapido,
  ResumoFitas,
  ResumoLocalCondutor,
  ResumoQuimicos,
} from "../tipos";

export interface ResumoGeralModuleProps {
  resumoLocalCondutor: ResumoLocalCondutor;
  resultadoCondutor: RespostaCalculoCondutor | null;
  resumoFitas: ResumoFitas;
  resumoQuimicos: ResumoQuimicos;
  onIrParaAba: (aba: AbaCalculoRapido) => void;
}

export const ResumoGeralModule: React.FC<ResumoGeralModuleProps> = ({
  resumoLocalCondutor,
  resultadoCondutor,
  resumoFitas,
  resumoQuimicos,
  onIrParaAba,
}) => {
  return (
    <div className="space-y-5">
      {/* Resumo Condutor */}
      <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-900">
            Resumo — Condutor
          </h3>
          <button
            type="button"
            onClick={() => onIrParaAba("condutor")}
            className="text-xs font-semibold text-emerald-700 hover:underline"
          >
            Editar condutor
          </button>
        </div>
        {resumoLocalCondutor.instanciasValidas === 0 && !resultadoCondutor ? (
          <p className="text-xs text-gray-500">
            Nenhuma instância válida de condutor preenchida na sessão atual.
          </p>
        ) : (
          <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div>
              <span className="block text-gray-500">Total Bobinas</span>
              <strong className="text-sm text-gray-900">
                {resultadoCondutor
                  ? resultadoCondutor.totais.quantidade_bobinas
                  : resumoLocalCondutor.totalBobinas}
              </strong>
            </div>
            <div>
              <span className="block text-gray-500">Comp. Total</span>
              <strong className="font-mono text-sm text-gray-900">
                {resultadoCondutor
                  ? resultadoCondutor.totais.comprimento_total_m
                  : resumoLocalCondutor.comprimentoTotalM.toFixed(4)}{" "}
                m
              </strong>
            </div>
            <div>
              <span className="block text-gray-500">Volume Total</span>
              <strong className="font-mono text-sm text-gray-900">
                {resultadoCondutor
                  ? resultadoCondutor.totais.volume_total_cm3
                  : resumoLocalCondutor.volumeTotalCm3.toFixed(4)}{" "}
                cm³
              </strong>
            </div>
            <div>
              <span className="block text-gray-500">Massa Total</span>
              <strong className="font-mono text-sm text-emerald-800">
                {resultadoCondutor
                  ? resultadoCondutor.totais.massa_total_kg
                  : resumoLocalCondutor.massaTotalKg.toFixed(4)}{" "}
                kg
              </strong>
            </div>
          </div>
        )}
      </div>

      {/* Resumo Fitas */}
      <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-indigo-900">
            Resumo — Fitas Isolantes (Margem {resumoFitas.margemPct}%)
          </h3>
          <button
            type="button"
            onClick={() => onIrParaAba("fitas")}
            className="text-xs font-semibold text-indigo-700 hover:underline"
          >
            Editar fitas
          </button>
        </div>
        {resumoFitas.validas === 0 ? (
          <p className="text-xs text-gray-500">
            Nenhuma fita preenchida ainda. Acesse a aba <strong>Fita Isolante</strong> para informar
            medidas preliminares.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 border border-gray-200 bg-white text-xs">
              <thead className="bg-gray-50 text-left text-[11px] font-medium text-gray-600">
                <tr>
                  <th className="px-2.5 py-2">Fita</th>
                  <th className="px-2.5 py-2 text-right">Peças</th>
                  <th className="px-2.5 py-2 text-right">Camadas</th>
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
                      <td className="px-2.5 py-1.5 font-semibold">{row.identificacao}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.quantidade_pecas}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.camadas}</td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {row.metros_total.toFixed(2)} m
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono font-bold text-indigo-700">
                        {row.metros_total_margem.toFixed(2)} m
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-bold">
                        {row.comprimento_rolo_m > 0
                          ? `${row.rolos_total_margem} (${row.comprimento_rolo_m}m)`
                          : "—"}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Resumo Tintas / Resinas / Vernizes */}
      <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-amber-900">
            Resumo — Tintas / Resinas / Vernizes (Margem {resumoQuimicos.margemPct}%)
          </h3>
          <button
            type="button"
            onClick={() => onIrParaAba("quimicos")}
            className="text-xs font-semibold text-amber-700 hover:underline"
          >
            Editar químicos
          </button>
        </div>
        {resumoQuimicos.validas === 0 ? (
          <p className="text-xs text-gray-500">
            Nenhuma tinta, resina ou verniz preenchido ainda. Acesse a aba{" "}
            <strong>Tinta / Resina / Verniz</strong> para calcular.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 border border-gray-200 bg-white text-xs">
              <thead className="bg-gray-50 text-left text-[11px] font-medium text-gray-600">
                <tr>
                  <th className="px-2.5 py-2">Material</th>
                  <th className="px-2.5 py-2 text-right">Peças</th>
                  <th className="px-2.5 py-2 text-right">Demãos</th>
                  <th className="px-2.5 py-2 text-right">Massa Líq.</th>
                  <th className="px-2.5 py-2 text-right">Massa c/ Margem</th>
                  <th className="px-2.5 py-2 text-right">Embalagens</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-gray-800">
                {resumoQuimicos.linhas
                  .filter((l) => l.valida)
                  .map((row) => (
                    <tr key={row.id}>
                      <td className="px-2.5 py-1.5 font-semibold">{row.identificacao}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.quantidade_pecas}</td>
                      <td className="px-2.5 py-1.5 text-right">{row.demaos}</td>
                      <td className="px-2.5 py-1.5 text-right font-mono">
                        {row.kg_total.toFixed(3)} kg
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-mono font-bold text-amber-800">
                        {row.kg_total_margem.toFixed(3)} kg
                      </td>
                      <td className="px-2.5 py-1.5 text-right font-bold">
                        {row.embalagem_kg > 0
                          ? `${row.embalagens_total_margem} (${row.embalagem_kg}kg)`
                          : "—"}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default ResumoGeralModule;
