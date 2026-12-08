import { Check } from "lucide-react";
import type { EtapaDefinicao, EtapaId } from "../../editorTypes";

interface StepperEtapasProps {
  etapas: EtapaDefinicao[];
  etapaAtual: EtapaId;
  etapaIdx: number;
  onSelecionarEtapa: (destino: EtapaId) => void;
}

export function StepperEtapas({
  etapas,
  etapaAtual,
  etapaIdx,
  onSelecionarEtapa,
}: StepperEtapasProps) {
  return (
    <div className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-5">
      {etapas.map((st, idx) => {
        const ativo = st.id === etapaAtual;
        const concluido = idx < etapaIdx;
        return (
          <button
            key={st.id}
            type="button"
            onClick={() => onSelecionarEtapa(st.id)}
            className={`flex items-start gap-2.5 rounded-xl border p-3 text-left transition ${
              ativo
                ? "border-blue-600 bg-blue-50/70 shadow-sm"
                : concluido
                  ? "border-emerald-200 bg-white hover:border-emerald-300"
                  : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <span
              className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                ativo
                  ? "bg-blue-600 text-white"
                  : concluido
                    ? "bg-emerald-600 text-white"
                    : "bg-slate-200 text-slate-600"
              }`}
            >
              {concluido ? <Check className="h-3.5 w-3.5" /> : st.num}
            </span>
            <div className="min-w-0">
              <div className={`truncate text-xs font-bold ${ativo ? "text-blue-700" : "text-slate-800"}`}>
                {st.label}
              </div>
              <div className="truncate text-[11px] text-slate-500">{st.sub}</div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
