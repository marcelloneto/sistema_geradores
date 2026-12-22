import { Check, Sparkles } from "lucide-react";
import type { ItemCatalogo, PresetEscopo, SetorCatalogo } from "../../editorTypes";

interface EtapaSetoresProps {
  isRoebel: boolean;
  setoresCatalogo: SetorCatalogo[];
  itensCompativeis: ItemCatalogo[];
  setoresSelecionadosSet: Set<string>;
  presetsVisiveis: PresetEscopo[];
  onAplicarPreset: (preset: PresetEscopo) => void;
  onLimparEscopo: () => void;
  onToggleSetor: (setorId: string) => void;
}

export function EtapaSetores({
  isRoebel,
  setoresCatalogo,
  itensCompativeis,
  setoresSelecionadosSet,
  presetsVisiveis,
  onAplicarPreset,
  onLimparEscopo,
  onToggleSetor,
}: EtapaSetoresProps) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">2. Seleção de Setores</h2>
        <p className="text-sm text-slate-500">
          Escolha quais setores compõem este orçamento. Na próxima etapa você selecionará os itens exatos de cada setor marcado.
        </p>
      </div>

      {/* Atalhos / Presets */}
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
        <div className="mb-2.5 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
          <Sparkles className="h-4 w-4 text-blue-600" />
          Modelos Prontos (Atalhos)
        </div>
        <div className="flex flex-wrap gap-2">
          {presetsVisiveis.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onAplicarPreset(p)}
              className="rounded-lg border border-blue-200 bg-white px-3 py-1.5 text-xs font-semibold text-blue-700 transition hover:bg-blue-50"
              title={p.descricao}
            >
              {p.nome}
            </button>
          ))}
          <button
            type="button"
            onClick={onLimparEscopo}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
          >
            Limpar seleção
          </button>
        </div>
      </div>

      {/* Grid de Setores */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {setoresCatalogo.map((setor) => {
          const marcado = setoresSelecionadosSet.has(setor.id);
          const qtdItensSetor = itensCompativeis.filter((i) => i.setor === setor.id).length;
          return (
            <button
              key={setor.id}
              type="button"
              onClick={() => onToggleSetor(setor.id)}
              className={`flex items-start gap-3.5 rounded-xl border p-4 text-left transition ${
                marcado
                  ? "border-blue-600 bg-blue-50/60 shadow-sm"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div
                className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border ${
                  marcado
                    ? "border-blue-600 bg-blue-600 text-white"
                    : "border-slate-300 bg-white"
                }`}
              >
                {marcado && <Check className="h-3.5 w-3.5" />}
              </div>
              <div className="flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-bold text-slate-900">{setor.nome}</span>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                    {qtdItensSetor} itens
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {setor.id === "isolacao" && !isRoebel
                    ? "Isolação principal (Mica/Prepreg), isolação da panqueca e isolação entre espiras."
                    : setor.descricao}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default EtapaSetores;
