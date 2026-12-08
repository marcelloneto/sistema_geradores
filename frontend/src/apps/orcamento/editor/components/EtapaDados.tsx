import type {
  AbaDadosSetor,
  ItemManualConfig,
  OpcaoMaterial,
  OrcamentoFormState,
} from "../../editorTypes";
import { GeometriaFields } from "../dados/GeometriaFields";
import { MateriaisSetor } from "../dados/MateriaisSetor";

interface EtapaDadosProps {
  qtdItensAtivos: number;
  setoresAtivosDados: AbaDadosSetor[];
  subAbaDados: string;
  onSelectSubAba: (id: string) => void;
  precisaBlocoGeometria: boolean;
  geometria: OrcamentoFormState["geometria"];
  isRoebel: boolean;
  isMultiespira: boolean;
  itensAtivosSet: Set<string>;
  requisitosAtivos: Set<string>;
  temCondutorNoEscopo: boolean;
  materiaisSelecionados: Record<string, string>;
  parametros: OrcamentoFormState["parametros"];
  itensManuais: Record<string, ItemManualConfig>;
  catalogoMateriais: Record<string, OpcaoMaterial[]>;
  onChangeGeometria: (campo: keyof OrcamentoFormState["geometria"], valor: string) => void;
  onCopiarFundoParaTopo: () => void;
  onChangeMaterial: (campo: string, valor: string) => void;
  onChangeParametro: (campo: keyof OrcamentoFormState["parametros"], valor: string) => void;
  onChangeItemManual: (itemId: string, campo: "quantidade" | "observacao", valor: string) => void;
}

export function EtapaDados({
  qtdItensAtivos,
  setoresAtivosDados,
  subAbaDados,
  onSelectSubAba,
  precisaBlocoGeometria,
  geometria,
  isRoebel,
  isMultiespira,
  itensAtivosSet,
  requisitosAtivos,
  temCondutorNoEscopo,
  materiaisSelecionados,
  parametros,
  itensManuais,
  catalogoMateriais,
  onChangeGeometria,
  onCopiarFundoParaTopo,
  onChangeMaterial,
  onChangeParametro,
  onChangeItemManual,
}: EtapaDadosProps) {
  const abaSetorAtiva = setoresAtivosDados.find(
    (a) => a.id !== "geometria" && a.id === subAbaDados
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">4. Entrada de Dados por Setor</h2>
        <p className="text-sm text-slate-500">
          Exibindo apenas as medidas e materiais necessários para os <strong>{qtdItensAtivos}</strong> itens selecionados.
        </p>
      </div>

      {setoresAtivosDados.length === 0 ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-800">
          Nenhum item selecionado. Volte à <strong>Etapa 3</strong> e marque ao menos um item.
        </div>
      ) : (
        <>
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
            {setoresAtivosDados.map((aba) => (
              <button
                key={aba.id}
                type="button"
                onClick={() => onSelectSubAba(aba.id)}
                className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                  subAbaDados === aba.id
                    ? "bg-blue-600 text-white shadow-xs"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {aba.nome}
              </button>
            ))}
          </div>

          {subAbaDados === "geometria" && precisaBlocoGeometria && (
            <GeometriaFields
              geometria={geometria}
              isRoebel={isRoebel}
              isMultiespira={isMultiespira}
              itensAtivosSet={itensAtivosSet}
              requisitosAtivos={requisitosAtivos}
              temCondutorNoEscopo={temCondutorNoEscopo}
              opcoesCondutores={catalogoMateriais.condutores || []}
              onChangeGeometria={onChangeGeometria}
              onCopiarFundoParaTopo={onCopiarFundoParaTopo}
            />
          )}

          {abaSetorAtiva && (
            <MateriaisSetor
              aba={abaSetorAtiva}
              itensAtivosSet={itensAtivosSet}
              materiaisSelecionados={materiaisSelecionados}
              parametros={parametros}
              itensManuais={itensManuais}
              catalogoMateriais={catalogoMateriais}
              onChangeMaterial={onChangeMaterial}
              onChangeParametro={onChangeParametro}
              onChangeItemManual={onChangeItemManual}
            />
          )}
        </>
      )}
    </div>
  );
}
