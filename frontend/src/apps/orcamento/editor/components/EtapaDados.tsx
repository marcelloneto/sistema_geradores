import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import type {
  AbaDadosSetor,
  ItemManualConfig,
  FixacaoCuraOrcamento,
  FerramentasFabricacaoState,
  OpcaoMaterial,
  OrcamentoEditorInitialData,
  OrcamentoFormState,
  SelecaoLegadaMaterial,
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
  selecoesLegadas: Record<string, SelecaoLegadaMaterial>;
  errosCamposMateriais: Record<string, string>;
  parametros: OrcamentoFormState["parametros"];
  itensManuais: Record<string, ItemManualConfig>;
  ferramentasFabricacao: FerramentasFabricacaoState;
  quantidadePecas: number;
  onChangeFerramenta: (campo: string, valor: string) => void;
  onChangeFixacoes: (fixacoes: FixacaoCuraOrcamento[]) => void;
  catalogoMateriais: Record<string, OpcaoMaterial[]>;
  apiSelecaoUrl?: string;
  carregandoMateriais: boolean;
  erroMateriais: string;
  onRecarregarMateriais: () => void;
  onChangeGeometria: (campo: keyof OrcamentoFormState["geometria"], valor: string) => void;
  onChangeVariacoes: (value: OrcamentoFormState["geometria"]["variacoes_bobinas"]) => void;
  onToggleVariacoes: (ativo: boolean) => void;
  quantidadeBobinas: string;
  tipoBobinado: string;
  dadosGerais: OrcamentoFormState["dados_gerais"];
  maquinas: OrcamentoEditorInitialData["maquinas"];
  onChangeDadoGeral: (campo: keyof OrcamentoFormState["dados_gerais"], valor: string) => void;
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
  selecoesLegadas,
  errosCamposMateriais,
  parametros,
  itensManuais,
  ferramentasFabricacao,
  quantidadePecas,
  onChangeFerramenta,
  onChangeFixacoes,
  catalogoMateriais,
  apiSelecaoUrl,
  carregandoMateriais,
  erroMateriais,
  onRecarregarMateriais,
  onChangeGeometria,
  onChangeVariacoes,
  onToggleVariacoes,
  quantidadeBobinas,
  tipoBobinado,
  dadosGerais,
  maquinas,
  onChangeDadoGeral,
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

      {carregandoMateriais && (
        <div className="flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50/70 px-4 py-2.5 text-xs font-medium text-blue-700">
          <Loader2 className="h-3.5 w-3.5 animate-spin shrink-0" />
          <span>Carregando listas de materiais do escopo selecionado...</span>
        </div>
      )}

      {erroMateriais && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{erroMateriais}</span>
          </div>
          <button
            type="button"
            onClick={onRecarregarMateriais}
            className="inline-flex items-center gap-1 rounded-lg border border-red-300 bg-white px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-50"
          >
            <RefreshCw className="h-3 w-3" />
            Tentar novamente
          </button>
        </div>
      )}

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
              apiSelecaoUrl={apiSelecaoUrl}
              onChangeGeometria={onChangeGeometria}
              onChangeVariacoes={onChangeVariacoes}
              onToggleVariacoes={onToggleVariacoes}
              quantidadeBobinas={quantidadeBobinas}
              tipoBobinado={tipoBobinado}
              onCopiarFundoParaTopo={onCopiarFundoParaTopo}
            />
          )}

          {abaSetorAtiva && (
            <MateriaisSetor
              aba={abaSetorAtiva}
              isRoebel={isRoebel}
              itensAtivosSet={itensAtivosSet}
              materiaisSelecionados={materiaisSelecionados}
              selecoesLegadas={selecoesLegadas}
              errosCamposMateriais={errosCamposMateriais}
              parametros={parametros}
              itensManuais={itensManuais}
              ferramentasFabricacao={ferramentasFabricacao}
              quantidadePecas={quantidadePecas}
              isMultiespira={isMultiespira}
              catalogoMateriais={catalogoMateriais}
              geometria={geometria}
              dadosGerais={dadosGerais}
              maquinas={maquinas}
              apiSelecaoUrl={apiSelecaoUrl}
              onChangeDadoGeral={onChangeDadoGeral}
              onChangeMaterial={onChangeMaterial}
              onChangeParametro={onChangeParametro}
              onChangeItemManual={onChangeItemManual}
              onChangeFerramenta={onChangeFerramenta}
              onChangeFixacoes={onChangeFixacoes}
            />
          )}
        </>
      )}
    </div>
  );
}

export default EtapaDados;
