import React from "react";
import type { InstanciaCondutorInput } from "../../types";
import type { ResumoLocalCondutor } from "../tipos";

interface CondutorFormProps {
  densidadeGlobal: string;
  onChangeDensidadeGlobal: (valor: string) => void;
  instancias: InstanciaCondutorInput[];
  resumoLocal: ResumoLocalCondutor;
  erro: string | null;
  onAdicionarInstancia: () => void;
  onRemoverInstancia: (id: string) => void;
  onAtualizarCampo: (
    id: string,
    campo: keyof Omit<InstanciaCondutorInput, "id">,
    valor: string
  ) => void;
}

export const CondutorForm: React.FC<CondutorFormProps> = ({
  densidadeGlobal,
  onChangeDensidadeGlobal,
  instancias,
  resumoLocal,
  erro,
  onAdicionarInstancia,
  onRemoverInstancia,
  onAtualizarCampo,
}) => {
  return (
    <>
      {/* Parâmetro global */}
      <div className="grid grid-cols-1 items-end gap-3 rounded-md border border-gray-200 bg-gray-50 p-3 sm:grid-cols-3">
        <div>
          <label className="mb-1 block text-xs font-medium text-gray-700">
            Densidade Global (g/cm³)
          </label>
          <input
            type="text"
            inputMode="decimal"
            value={densidadeGlobal}
            onChange={(e) => onChangeDensidadeGlobal(e.target.value)}
            placeholder="Informe a densidade"
            className="w-full rounded border border-gray-300 bg-white px-2.5 py-1.5 text-sm text-gray-900 focus:border-blue-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-gray-600 sm:col-span-2">
          <span>
            Instâncias configuradas: <strong>{instancias.length}</strong> (
            {resumoLocal.instanciasValidas} válidas)
          </span>
          <button
            type="button"
            onClick={onAdicionarInstancia}
            disabled={instancias.length >= 100}
            className="rounded bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            + Adicionar Instância
          </button>
        </div>
      </div>

      {erro && (
        <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {erro}
        </div>
      )}

      {/* Lista de instâncias de condutor */}
      <div className="space-y-3">
        {instancias.map((inst, idx) => (
          <div
            key={inst.id}
            className="rounded-md border border-gray-200 bg-white p-3 shadow-2xs"
          >
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <div className="flex max-w-xs flex-1 items-center gap-2">
                <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-gray-100 text-[11px] font-semibold text-gray-700">
                  {idx + 1}
                </span>
                <input
                  type="text"
                  value={inst.identificacao}
                  onChange={(e) => onAtualizarCampo(inst.id, "identificacao", e.target.value)}
                  placeholder={`Instância ${idx + 1}`}
                  className="w-full rounded border border-gray-300 px-2 py-1 text-xs font-medium text-gray-800 focus:border-blue-500 focus:outline-none"
                />
              </div>

              {instancias.length > 1 && (
                <button
                  type="button"
                  onClick={() => onRemoverInstancia(inst.id)}
                  className="rounded px-2 py-1 text-xs text-red-600 hover:bg-red-50"
                >
                  Remover
                </button>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-6">
              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Qtd. Bobinas
                </label>
                <input
                  type="text"
                  inputMode="numeric"
                  value={inst.quantidade_bobinas}
                  onChange={(e) =>
                    onAtualizarCampo(inst.id, "quantidade_bobinas", e.target.value)
                  }
                  placeholder="Informe a quantidade"
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Comp. Condutor (m)
                </label>
                <input
                  type="text"
                  inputMode="decimal"
                  value={inst.comprimento_condutor_m}
                  onChange={(e) =>
                    onAtualizarCampo(inst.id, "comprimento_condutor_m", e.target.value)
                  }
                  placeholder="Informe o comprimento"
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Largura (mm)
                </label>
                <input
                  type="text"
                  inputMode="decimal"
                  value={inst.largura_mm}
                  onChange={(e) => onAtualizarCampo(inst.id, "largura_mm", e.target.value)}
                  placeholder="Informe a largura"
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Espessura (mm)
                </label>
                <input
                  type="text"
                  inputMode="decimal"
                  value={inst.espessura_mm}
                  onChange={(e) => onAtualizarCampo(inst.id, "espessura_mm", e.target.value)}
                  placeholder="Informe a espessura"
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Cond./Bobina
                </label>
                <input
                  type="text"
                  inputMode="numeric"
                  value={inst.condutores_por_bobina}
                  onChange={(e) =>
                    onAtualizarCampo(inst.id, "condutores_por_bobina", e.target.value)
                  }
                  placeholder="Informe a quantidade"
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-[11px] font-medium text-gray-600">
                  Dens. (g/cm³) <span className="text-gray-400">opc.</span>
                </label>
                <input
                  type="text"
                  inputMode="decimal"
                  value={inst.densidade_g_cm3}
                  onChange={(e) =>
                    onAtualizarCampo(inst.id, "densidade_g_cm3", e.target.value)
                  }
                  placeholder={densidadeGlobal || "—"}
                  className="w-full rounded border border-gray-300 px-2 py-1.5 text-xs text-gray-900 focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Prévia rápida */}
      <div className="grid grid-cols-2 gap-2 rounded-md border border-gray-200 bg-gray-50 p-3 text-xs sm:grid-cols-4">
        <div>
          <span className="block text-gray-500">Bobinas (prévia)</span>
          <span className="font-semibold text-gray-900">{resumoLocal.totalBobinas}</span>
        </div>
        <div>
          <span className="block text-gray-500">Comp. Total (prévia)</span>
          <span className="font-semibold text-gray-900">
            {resumoLocal.comprimentoTotalM.toFixed(4)} m
          </span>
        </div>
        <div>
          <span className="block text-gray-500">Volume Total (prévia)</span>
          <span className="font-semibold text-gray-900">
            {resumoLocal.volumeTotalCm3.toFixed(4)} cm³
          </span>
        </div>
        <div>
          <span className="block text-gray-500">Massa Total (prévia)</span>
          <span className="font-semibold text-gray-900">
            {resumoLocal.massaTotalKg.toFixed(4)} kg
          </span>
        </div>
      </div>
    </>
  );
};
