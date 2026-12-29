import { Suspense, lazy } from "react";
import { Loader2 } from "lucide-react";
import type { OrcamentoEditorInitialData } from "./editorTypes";
import { ETAPAS, useOrcamentoEditor } from "./editor/hooks/useOrcamentoEditor";
import { EditorHeader } from "./editor/components/EditorHeader";
import { StepperEtapas } from "./editor/components/StepperEtapas";
import { NavegacaoEtapas } from "./editor/components/NavegacaoEtapas";
import { EtapaCadastro } from "./editor/components/EtapaCadastro";

const EtapaSetores = lazy(() => import("./editor/components/EtapaSetores"));
const EtapaItens = lazy(() => import("./editor/components/EtapaItens"));
const EtapaDados = lazy(() => import("./editor/components/EtapaDados"));
const EtapaResultados = lazy(() => import("./editor/components/EtapaResultados"));

function CarregandoEtapa() {
  return (
    <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
      <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
      <span>Carregando etapa...</span>
    </div>
  );
}

export function OrcamentoEditorApp({ initialData }: { initialData: OrcamentoEditorInitialData }) {
  const editor = useOrcamentoEditor(initialData);

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-6 text-slate-800 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <EditorHeader
          modo={initialData.modo}
          codigo={editor.form.codigo}
          listaUrl={initialData.urls.lista}
          salvando={editor.salvando}
          erroSalvar={editor.erroSalvar}
          onSalvar={editor.handleSalvar}
        />

        <StepperEtapas
          etapas={ETAPAS}
          etapaAtual={editor.etapa}
          etapaIdx={editor.etapaIdx}
          onSelecionarEtapa={editor.irParaEtapa}
        />

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          {editor.etapa === "cadastro" && (
            <EtapaCadastro
              dadosGerais={editor.form.dados_gerais}
              isMultiespira={editor.isMultiespira}
              clientes={initialData.clientes}
              maquinas={initialData.maquinas}
              usinas={initialData.usinas}
              tiposPlanta={initialData.tipos_planta}
              tiposAcionamento={initialData.tipos_acionamento}
              tiposBobina={initialData.tipos_bobina}
              tiposBobinado={initialData.tipos_bobinado}
              statusChoices={initialData.status_choices}
              onChange={editor.setDadosGerais}
              onImportarMateriais={editor.importarMateriaisDaMaquina}
              importandoMaquina={editor.importandoMaquina}
              mensagemImportacaoMaquina={editor.mensagemImportacaoMaquina}
            />
          )}

          <Suspense fallback={<CarregandoEtapa />}>
            {editor.etapa === "setores" && (
              <EtapaSetores
                isRoebel={editor.isRoebel}
                setoresCatalogo={editor.setoresCatalogo}
                itensCompativeis={editor.itensCompativeis}
                setoresSelecionadosSet={editor.setoresSelecionadosSet}
                presetsVisiveis={editor.presetsVisiveis}
                onAplicarPreset={editor.aplicarPreset}
                onLimparEscopo={editor.limparEscopo}
                onToggleSetor={editor.toggleSetor}
              />
            )}

            {editor.etapa === "itens" && (
              <EtapaItens
                isRoebel={editor.isRoebel}
                itensDisponiveisPorSetor={editor.itensDisponiveisPorSetor}
                itensAtivosSet={editor.itensAtivosSet}
                onToggleItem={editor.toggleItem}
                onMarcarTodosDoSetor={editor.marcarTodosDoSetor}
              />
            )}

            {editor.etapa === "dados" && (
              <EtapaDados
                qtdItensAtivos={editor.itensAtivos.length}
                setoresAtivosDados={editor.setoresAtivosDados}
                subAbaDados={editor.subAbaDados}
                onSelectSubAba={editor.setSubAbaDados}
                precisaBlocoGeometria={editor.precisaBlocoGeometria}
                geometria={editor.form.geometria}
                isRoebel={editor.isRoebel}
                isMultiespira={editor.isMultiespira}
                itensAtivosSet={editor.itensAtivosSet}
                requisitosAtivos={editor.requisitosAtivos}
                temCondutorNoEscopo={editor.temCondutorNoEscopo}
                materiaisSelecionados={editor.form.materiais}
                selecoesLegadas={editor.form.selecoes_legadas || {}}
                errosCamposMateriais={editor.errosCamposMateriais}
                parametros={editor.form.parametros}
                itensManuais={editor.form.itens_manuais}
                ferramentasFabricacao={editor.form.ferramentas_fabricacao}
                quantidadePecas={Math.max(0, Number(editor.form.dados_gerais.quantidade_barras || 0) + Number(editor.form.dados_gerais.sobressalente_bobinas || 0))}
                catalogoMateriais={editor.materiaisCache}
                apiSelecaoUrl={initialData.urls.api_selecao_material}
                carregandoMateriais={editor.carregandoMateriais}
                erroMateriais={editor.erroMateriais}
                onRecarregarMateriais={() => void editor.recarregarMateriais()}
                onChangeGeometria={editor.setGeometria}
                onChangeVariacoes={editor.setVariacoesBobina}
                onToggleVariacoes={editor.setPossuiVariosTamanhosBobina}
                quantidadeBobinas={editor.form.dados_gerais.quantidade_barras}
                tipoBobinado={editor.form.dados_gerais.tipo_bobinado}
                dadosGerais={editor.form.dados_gerais}
                maquinas={initialData.maquinas}
                onChangeDadoGeral={editor.setDadosGerais}
                onCopiarFundoParaTopo={editor.copiarFundoParaTopo}
                onChangeMaterial={editor.setMaterial}
                onChangeParametro={editor.setParametro}
                onChangeItemManual={editor.setItemManual}
                onChangeFerramenta={editor.setFerramenta}
                onChangeFixacoes={editor.setFixacoesCura}
              />
            )}

            {editor.etapa === "resultados" && (
              <EtapaResultados
                qtdItensAtivos={editor.itensAtivos.length}
                isMultiespira={editor.isMultiespira}
                simulacao={editor.simulacao}
                simulando={editor.simulando}
                erroSimulacao={editor.erroSimulacao}
                onRecalcular={() => void editor.executarSimulacao()}
              />
            )}
          </Suspense>

          <NavegacaoEtapas
            etapa={editor.etapa}
            etapaIdx={editor.etapaIdx}
            podeAvancar={editor.podeAvancar}
            salvando={editor.salvando}
            qtdSetores={editor.form.escopo_setores.length}
            qtdItensAtivos={editor.itensAtivos.length}
            onVoltar={editor.voltarEtapa}
            onAvancar={editor.avancarEtapa}
            onSalvar={editor.handleSalvar}
          />
        </div>
      </div>
    </div>
  );
}
