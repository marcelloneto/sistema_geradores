import type { OrcamentoEditorInitialData } from "./editorTypes";
import { ETAPAS, useOrcamentoEditor } from "./editor/hooks/useOrcamentoEditor";
import { EditorHeader } from "./editor/components/EditorHeader";
import { StepperEtapas } from "./editor/components/StepperEtapas";
import { NavegacaoEtapas } from "./editor/components/NavegacaoEtapas";
import { EtapaCadastro } from "./editor/components/EtapaCadastro";
import { EtapaSetores } from "./editor/components/EtapaSetores";
import { EtapaItens } from "./editor/components/EtapaItens";
import { EtapaDados } from "./editor/components/EtapaDados";
import { EtapaResultados } from "./editor/components/EtapaResultados";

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
              usinas={initialData.usinas}
              tiposPlanta={initialData.tipos_planta}
              tiposAcionamento={initialData.tipos_acionamento}
              tiposBobina={initialData.tipos_bobina}
              tiposBobinado={initialData.tipos_bobinado}
              statusChoices={initialData.status_choices}
              onChange={editor.setDadosGerais}
            />
          )}

          {editor.etapa === "setores" && (
            <EtapaSetores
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
              parametros={editor.form.parametros}
              itensManuais={editor.form.itens_manuais}
              catalogoMateriais={initialData.materiais}
              onChangeGeometria={editor.setGeometria}
              onCopiarFundoParaTopo={editor.copiarFundoParaTopo}
              onChangeMaterial={editor.setMaterial}
              onChangeParametro={editor.setParametro}
              onChangeItemManual={editor.setItemManual}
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
