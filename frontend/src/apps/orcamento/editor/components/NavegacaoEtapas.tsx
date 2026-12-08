import { ArrowLeft, ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import type { EtapaId } from "../../editorTypes";

interface NavegacaoEtapasProps {
  etapa: EtapaId;
  etapaIdx: number;
  podeAvancar: boolean;
  salvando: boolean;
  qtdSetores: number;
  qtdItensAtivos: number;
  onVoltar: () => void;
  onAvancar: () => void;
  onSalvar: () => void;
}

export function NavegacaoEtapas({
  etapa,
  etapaIdx,
  podeAvancar,
  salvando,
  qtdSetores,
  qtdItensAtivos,
  onVoltar,
  onAvancar,
  onSalvar,
}: NavegacaoEtapasProps) {
  return (
    <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-5">
      <button
        type="button"
        onClick={onVoltar}
        disabled={etapaIdx === 0}
        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
      >
        <ArrowLeft className="h-4 w-4" />
        Etapa Anterior
      </button>

      <div className="text-xs text-slate-500">
        Setores: <strong>{qtdSetores}</strong> • Itens selecionados:{" "}
        <strong>{qtdItensAtivos}</strong>
      </div>

      {etapa !== "resultados" ? (
        <button
          type="button"
          onClick={onAvancar}
          disabled={!podeAvancar}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-40"
        >
          Próxima Etapa
          <ArrowRight className="h-4 w-4" />
        </button>
      ) : (
        <button
          type="button"
          onClick={onSalvar}
          disabled={salvando}
          className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
        >
          {salvando ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
          Finalizar e Salvar Orçamento
        </button>
      )}
    </div>
  );
}
