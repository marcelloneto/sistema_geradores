import { Layers } from "lucide-react";
import type { ItemCatalogo, SetorCatalogo } from "../../editorTypes";

interface EtapaItensProps {
  itensDisponiveisPorSetor: { setor: SetorCatalogo; itens: ItemCatalogo[] }[];
  itensAtivosSet: Set<string>;
  onToggleItem: (itemId: string) => void;
  onMarcarTodosDoSetor: (setorId: string, marcar: boolean) => void;
}

export function EtapaItens({
  itensDisponiveisPorSetor,
  itensAtivosSet,
  onToggleItem,
  onMarcarTodosDoSetor,
}: EtapaItensProps) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">3. Seleção de Itens a Apresentar</h2>
        <p className="text-sm text-slate-500">
          Marque exatamente quais itens de cada setor selecionado entrarão no cálculo e na apresentação final.
        </p>
      </div>

      {itensDisponiveisPorSetor.length === 0 ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-800">
          Nenhum setor selecionado. Volte à <strong>Etapa 2 (Seleção de Setores)</strong> para escolher ao menos um setor.
        </div>
      ) : (
        <div className="space-y-5">
          {itensDisponiveisPorSetor.map(({ setor, itens }) => {
            const todosMarcados = itens.every((i) => itensAtivosSet.has(i.id));
            return (
              <div key={setor.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-2.5">
                  <div className="flex items-center gap-2">
                    <Layers className="h-4 w-4 text-blue-600" />
                    <h3 className="text-sm font-bold text-slate-900">{setor.nome}</h3>
                  </div>
                  <button
                    type="button"
                    onClick={() => onMarcarTodosDoSetor(setor.id, !todosMarcados)}
                    className="text-xs font-semibold text-blue-600 hover:underline"
                  >
                    {todosMarcados ? "Desmarcar todos" : "Marcar todos"}
                  </button>
                </div>

                <div className="grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  {itens.map((item) => {
                    const marcado = itensAtivosSet.has(item.id);
                    return (
                      <label
                        key={item.id}
                        className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition ${
                          marcado
                            ? "border-blue-500 bg-white shadow-xs"
                            : "border-slate-200 bg-white/60 hover:bg-white"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={marcado}
                          onChange={() => onToggleItem(item.id)}
                          className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                        />
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-bold text-slate-800">{item.nome}</span>
                            <span
                              className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                                item.modo_calculo === "automatico"
                                  ? "bg-emerald-50 text-emerald-700"
                                  : "bg-slate-100 text-slate-600"
                              }`}
                            >
                              {item.modo_calculo === "automatico" ? "Cálculo auto" : "Qtd. manual"}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[11px] text-slate-500">{item.descricao}</p>
                        </div>
                      </label>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default EtapaItens;
