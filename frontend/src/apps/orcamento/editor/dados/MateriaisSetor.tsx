import { Sliders } from "lucide-react";
import type {
  AbaDadosSetor,
  ItemManualConfig,
  OpcaoMaterial,
  OrcamentoFormState,
} from "../../editorTypes";

interface MateriaisSetorProps {
  aba: AbaDadosSetor;
  itensAtivosSet: Set<string>;
  materiaisSelecionados: Record<string, string>;
  parametros: OrcamentoFormState["parametros"];
  itensManuais: Record<string, ItemManualConfig>;
  catalogoMateriais: Record<string, OpcaoMaterial[]>;
  onChangeMaterial: (campo: string, valor: string) => void;
  onChangeParametro: (campo: keyof OrcamentoFormState["parametros"], valor: string) => void;
  onChangeItemManual: (itemId: string, campo: "quantidade" | "observacao", valor: string) => void;
}

export function MateriaisSetor({
  aba,
  itensAtivosSet,
  materiaisSelecionados,
  parametros,
  itensManuais,
  catalogoMateriais,
  onChangeMaterial,
  onChangeParametro,
  onChangeItemManual,
}: MateriaisSetorProps) {
  return (
    <div className="space-y-4">
      {/* Parâmetros de processo específicos do setor */}
      {aba.id === "isolacao" && itensAtivosSet.has("isolacao_principal") && (
        <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
            <Sliders className="h-3.5 w-3.5" />
            Parâmetros de Aplicação — Isolação Principal
          </div>
          <div className="max-w-xs">
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Sobreposição Isolação Principal (%)
            </label>
            <input
              type="number"
              step="1"
              value={parametros.sobreposicao_iso_principal}
              onChange={(e) => onChangeParametro("sobreposicao_iso_principal", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>
        </div>
      )}

      {aba.id === "condutivo_semicondutivo" && itensAtivosSet.has("fita_semicondutiva") && (
        <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
            <Sliders className="h-3.5 w-3.5" />
            Parâmetros de Aplicação — Fita Semicondutiva
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Sobreposição Semicondutiva (%)
              </label>
              <input
                type="number"
                step="1"
                value={parametros.sobreposicao_semicondutiva}
                onChange={(e) => onChangeParametro("sobreposicao_semicondutiva", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Comp. Semicondutiva por Cabeceira (mm)
              </label>
              <input
                type="number"
                step="10"
                value={parametros.comprimento_semicondutiva_cabeceira_mm}
                onChange={(e) =>
                  onChangeParametro("comprimento_semicondutiva_cabeceira_mm", e.target.value)
                }
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>
      )}

      {aba.id === "acabamento_processo" &&
        (itensAtivosSet.has("cadarco_fibra_vidro") || itensAtivosSet.has("fita_acabamento")) && (
          <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-blue-700">
              <Sliders className="h-3.5 w-3.5" />
              Parâmetros de Aplicação — Fibra de Vidro / Acabamento
            </div>
            <div className="max-w-xs">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Sobreposição Fibra de Vidro / Acabamento (%)
              </label>
              <input
                type="number"
                step="1"
                value={parametros.sobreposicao_fibra_vidro}
                onChange={(e) => onChangeParametro("sobreposicao_fibra_vidro", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        )}

      {/* Cards dos itens marcados neste setor */}
      <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
        {aba.itens.map((item) => {
          const campo = item.campo_material || item.id;
          const manualCfg = itensManuais[item.id] || { quantidade: "", observacao: "" };
          const opcoes = catalogoMateriais[item.lista_materiais] || [];
          return (
            <div
              key={item.id}
              className="rounded-xl border border-slate-200 bg-slate-50/60 p-4"
            >
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="text-sm font-bold text-slate-800">{item.nome}</span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    item.modo_calculo === "automatico"
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-slate-200 text-slate-700"
                  }`}
                >
                  {item.modo_calculo === "automatico" ? "Cálculo automático" : "Qtd. manual"}
                </span>
              </div>
              <p className="mb-2.5 text-xs text-slate-500">{item.descricao}</p>

              <div className="space-y-2.5">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Material</label>
                  <select
                    value={materiaisSelecionados[campo] || ""}
                    onChange={(e) => onChangeMaterial(campo, e.target.value)}
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:outline-none"
                  >
                    <option value="">Selecionar material...</option>
                    {opcoes.map((op) => (
                      <option key={op.id} value={String(op.id)}>
                        {op.label} {op.preco_fmt ? `(${op.preco_fmt})` : ""}
                      </option>
                    ))}
                  </select>
                </div>

                {item.modo_calculo === "manual_extensivel" && (
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Quantidade (para custo)
                      </label>
                      <input
                        type="number"
                        min={0}
                        step="0.01"
                        placeholder="Ex.: 12"
                        value={manualCfg.quantidade}
                        onChange={(e) => onChangeItemManual(item.id, "quantidade", e.target.value)}
                        className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Observação / Unidade
                      </label>
                      <input
                        type="text"
                        placeholder="Ex.: 6 un/estator"
                        value={manualCfg.observacao}
                        onChange={(e) => onChangeItemManual(item.id, "observacao", e.target.value)}
                        className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
