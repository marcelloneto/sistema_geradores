import type { OrcamentoEditorInitialData, OrcamentoFormState } from "../../editorTypes";

interface EtapaCadastroProps {
  dadosGerais: OrcamentoFormState["dados_gerais"];
  isMultiespira: boolean;
  clientes: OrcamentoEditorInitialData["clientes"];
  maquinas: OrcamentoEditorInitialData["maquinas"];
  usinas: OrcamentoEditorInitialData["usinas"];
  tiposPlanta: OrcamentoEditorInitialData["tipos_planta"];
  tiposAcionamento: OrcamentoEditorInitialData["tipos_acionamento"];
  tiposBobina: OrcamentoEditorInitialData["tipos_bobina"];
  tiposBobinado: OrcamentoEditorInitialData["tipos_bobinado"];
  statusChoices: OrcamentoEditorInitialData["status_choices"];
  onChange: (campo: keyof OrcamentoFormState["dados_gerais"], valor: string) => void;
  onImportarMateriais: () => void;
  importandoMaquina: boolean;
  mensagemImportacaoMaquina: string;
}

export function EtapaCadastro({
  dadosGerais,
  isMultiespira,
  clientes,
  maquinas,
  usinas,
  tiposPlanta,
  tiposAcionamento,
  tiposBobina,
  tiposBobinado,
  statusChoices,
  onChange,
  onImportarMateriais,
  importandoMaquina,
  mensagemImportacaoMaquina,
}: EtapaCadastroProps) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-slate-900">1. Informações Cadastrais</h2>
        <p className="text-sm text-slate-500">
          Defina cliente, equipamento, tipo construtivo e parâmetros gerais do orçamento.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Cliente *</label>
          <select
            value={dadosGerais.cliente}
            onChange={(e) => {
              onChange("cliente", e.target.value)
              onChange("maquina", "")
            }}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="">Selecionar cliente...</option>
            {clientes.map((c) => (
              <option key={c.id} value={String(c.id)}>
                {c.nome}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Tipo de Planta</label>
          <select
            value={dadosGerais.tipo_planta}
            onChange={(e) => onChange("tipo_planta", e.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            {tiposPlanta.map((tp) => (
              <option key={tp.value} value={tp.value}>
                {tp.label}
              </option>
            ))}
          </select>
        </div>

        {dadosGerais.tipo_planta === "usina" ? (
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Usina</label>
            <select
              value={dadosGerais.usina}
              onChange={(e) => onChange("usina", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">Selecionar usina...</option>
              {usinas.map((u) => (
                <option key={u.id} value={String(u.id)}>
                  {u.nome}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Unidade / Planta Fabril</label>
            <input
              type="text"
              value={dadosGerais.unidade_fabril}
              onChange={(e) => onChange("unidade_fabril", e.target.value)}
              placeholder="Ex.: Planta Industrial Sul"
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>
        )}

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">TAG / Equipamento</label>
          <input
            type="text"
            value={dadosGerais.tag_equipamento}
            onChange={(e) => onChange("tag_equipamento", e.target.value)}
            placeholder="Ex.: UG-01 / Motor M-102"
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Máquina cadastrada</label>
          <select
            value={dadosGerais.maquina}
            onChange={(e) => onChange("maquina", e.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="">Sem vínculo com máquina</option>
            {maquinas
              .filter((m) => !dadosGerais.cliente || !m.cliente_id || String(m.cliente_id) === dadosGerais.cliente)
              .map((m) => (
                <option key={m.id} value={String(m.id)}>
                  {m.numero_serie + (m.cliente__nome ? " \u2014 " + m.cliente__nome : "")}
                </option>
              ))}
          </select>
          <p className="mt-1 text-[10px] text-slate-500">
            A associação carrega a ranhura, cunha, canal e calços do prontuário para o desenho.
          </p>
          <button
            type="button"
            onClick={onImportarMateriais}
            disabled={!dadosGerais.maquina || importandoMaquina}
            className="mt-2 rounded-md border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {importandoMaquina ? "Importando dados..." : "Importar materiais e ferramentas da m\u00e1quina"}
          </button>
          {mensagemImportacaoMaquina && (
            <p className="mt-1 text-[10px] text-slate-600">{mensagemImportacaoMaquina}</p>
          )}
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Tipo de Acionamento</label>
          <select
            value={dadosGerais.tipo_acionamento}
            onChange={(e) => onChange("tipo_acionamento", e.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          >
            <option value="">Opcional...</option>
            {tiposAcionamento.map((ta) => (
              <option key={ta.value} value={ta.value}>
                {ta.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Tensão nominal (V)</label>
          <input
            type="number"
            min={1}
            step="any"
            value={dadosGerais.tensao_nominal_v}
            onChange={(e) => onChange("tensao_nominal_v", e.target.value)}
            placeholder="Ex.: 13800, 6600, 4160"
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          />
          <p className="mt-1 text-[10px] text-slate-500">
            Define a política de impregnação da isolação principal (opcional fora desse escopo).
          </p>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-700">Validade</label>
          <input
            type="date"
            value={dadosGerais.data_validade}
            onChange={(e) => onChange("data_validade", e.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          />
        </div>
      </div>

      <div className="border-t border-slate-200 pt-5">
        <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-blue-700">
          Tipo Construtivo e Quantidades
        </h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Tipo de Bobina *</label>
            <select
              value={dadosGerais.tipo_bobina}
              onChange={(e) => onChange("tipo_bobina", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium"
            >
              {tiposBobina.map((tb) => (
                <option key={tb.value} value={tb.value}>
                  {tb.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Tipo de Bobinado</label>
            <select
              value={dadosGerais.tipo_bobinado}
              onChange={(e) => onChange("tipo_bobinado", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">Selecionar...</option>
              {tiposBobinado
                .filter((tb) => isMultiespira || tb.value !== "cavalete")
                .map((tb) => (
                  <option key={tb.value} value={tb.value}>
                    {tb.label}
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Status</label>
            <select
              value={dadosGerais.status}
              onChange={(e) => onChange("status", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              {statusChoices.map((st) => (
                <option key={st.value} value={st.value}>
                  {st.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Quantidade de {isMultiespira ? "Bobinas" : "Barras"} *
            </label>
            <input
              type="number"
              min={1}
              step={1}
              value={dadosGerais.quantidade_barras}
              onChange={(e) => onChange("quantidade_barras", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Sobressalente ({isMultiespira ? "bobinas" : "barras"})
            </label>
            <input
              type="number"
              min={0}
              step={1}
              value={dadosGerais.sobressalente_bobinas}
              onChange={(e) => onChange("sobressalente_bobinas", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Coeficiente de Segurança (ex.: 1.10 = +10%)
            </label>
            <input
              type="number"
              min={1}
              step={0.05}
              value={dadosGerais.coeficiente_seguranca_bobinas}
              onChange={(e) => onChange("coeficiente_seguranca_bobinas", e.target.value)}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </div>
        </div>
      </div>

      <div>
        <label className="mb-1 block text-xs font-semibold text-slate-700">Observações</label>
        <textarea
          rows={2}
          value={dadosGerais.observacoes}
          onChange={(e) => onChange("observacoes", e.target.value)}
          placeholder="Notas técnicas ou comerciais deste orçamento..."
          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
        />
      </div>
    </div>
  );
}
