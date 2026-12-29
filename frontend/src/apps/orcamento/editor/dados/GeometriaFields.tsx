import { SeletorMaterial } from "../../../../components/selecionarMaterial/SeletorMaterial";
import type { BobinaVariacaoOrcamento, OpcaoMaterial, OrcamentoFormState } from "../../editorTypes";
import { VariacoesBobinaFields } from "./VariacoesBobinaFields";

interface GeometriaFieldsProps {
  geometria: OrcamentoFormState["geometria"];
  isRoebel: boolean;
  isMultiespira: boolean;
  itensAtivosSet: Set<string>;
  requisitosAtivos: Set<string>;
  temCondutorNoEscopo: boolean;
  opcoesCondutores: OpcaoMaterial[];
  apiSelecaoUrl?: string;
  onChangeGeometria: (campo: keyof OrcamentoFormState["geometria"], valor: string) => void;
  onChangeVariacoes: (value: BobinaVariacaoOrcamento[]) => void;
  onToggleVariacoes: (ativo: boolean) => void;
  quantidadeBobinas: string;
  tipoBobinado: string;
  onCopiarFundoParaTopo: () => void;
}

function SelectCondutor({
  opcoes,
  valor,
  apiSelecaoUrl,
  ladoLabel,
  onChange,
}: {
  opcoes: OpcaoMaterial[];
  valor: string;
  apiSelecaoUrl?: string;
  ladoLabel?: string;
  onChange: (v: string) => void;
}) {
  return (
    <SeletorMaterial
      valor={valor}
      valorVazio=""
      aplicacaoLabel="Condutor"
      ladoLabel={ladoLabel}
      placeholder="Buscar condutor por nome, código ou medidas..."
      opcoes={opcoes}
      contexto="condutor"
      apiSelecaoUrl={apiSelecaoUrl}
      suportaBuscaMedidas
      onChange={(novoValor) => onChange(novoValor)}
    />
  );
}

export function GeometriaFields({
  geometria,
  isRoebel,
  isMultiespira,
  itensAtivosSet,
  requisitosAtivos,
  temCondutorNoEscopo,
  opcoesCondutores,
  apiSelecaoUrl,
  onChangeGeometria,
  onChangeVariacoes,
  onToggleVariacoes,
  quantidadeBobinas,
  tipoBobinado,
  onCopiarFundoParaTopo,
}: GeometriaFieldsProps) {
  return (
    <div className="space-y-6">
      {/* ROEBEL: Barra de Fundo / Croqui Base */}
      {isRoebel &&
        (requisitosAtivos.has("croqui_roebel_fundo") || requisitosAtivos.has("croqui_base")) && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
            <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-blue-700">
              {itensAtivosSet.has("condutor_fundo")
                ? "Barra de Fundo — Condutor e Croqui (mm)"
                : "Dimensões da Barra — Comprimentos de Aplicação (mm)"}
            </h3>

            <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Construcao Roebel</label>
                <select value={geometria.fundo_tipo_construcao_roebel} onChange={(e) => onChangeGeometria("fundo_tipo_construcao_roebel", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
                  <option value="simples">Simples</option><option value="dupla">Dupla</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Comprimento por transposicao (mm)</label>
                <input type="number" min={0} step="0.01" value={geometria.fundo_comprimento_transposicao_mm} onChange={(e) => onChangeGeometria("fundo_comprimento_transposicao_mm", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">N de transposicoes</label>
                <input type="number" min={0} step="1" value={geometria.fundo_n_transposicao !== "" ? geometria.fundo_n_transposicao : (geometria.fundo_num_condutores ? String(Number(geometria.fundo_num_condutores) * 2) : "")} onChange={(e) => onChangeGeometria("fundo_n_transposicao", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
              </div>
            </div>
            {itensAtivosSet.has("condutor_fundo") && (
              <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-3">
                <div className="md:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Condutor (Barra de Fundo) *
                  </label>
                  <SelectCondutor
                    opcoes={opcoesCondutores}
                    valor={geometria.fundo_condutor}
                    apiSelecaoUrl={apiSelecaoUrl}
                    ladoLabel="Barra de Fundo"
                    onChange={(v) => onChangeGeometria("fundo_condutor", v)}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Nº de Condutores *
                  </label>
                  <input
                    type="number"
                    min={1}
                    value={geometria.fundo_num_condutores}
                    onChange={(e) => onChangeGeometria("fundo_num_condutores", e.target.value)}
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                  />
                </div>
              </div>
            )}

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Parte Reta L (mm)</label>
                <input
                  type="number"
                  step="0.01"
                  value={geometria.fundo_l}
                  onChange={(e) => onChangeGeometria("fundo_l", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Cabeceira Sup. A (mm)</label>
                <input
                  type="number"
                  step="0.01"
                  value={geometria.fundo_a}
                  onChange={(e) => onChangeGeometria("fundo_a", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Cabeceira Inf. B (mm)</label>
                <input
                  type="number"
                  step="0.01"
                  value={geometria.fundo_b}
                  onChange={(e) => onChangeGeometria("fundo_b", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                />
              </div>
              {(itensAtivosSet.has("condutor_fundo") || itensAtivosSet.has("isolacao_entre_colunas")) && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">Ponta Inf. C (mm)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={geometria.fundo_c}
                      onChange={(e) => onChangeGeometria("fundo_c", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">Ponta Sup. D (mm)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={geometria.fundo_d}
                      onChange={(e) => onChangeGeometria("fundo_d", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                    />
                  </div>
                </>
              )}
            </div>
          </div>
        )}

      {/* ROEBEL: Barra de Topo */}
      {isRoebel && requisitosAtivos.has("croqui_roebel_topo") && (
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-blue-700">
              Barra de Topo — Condutor e Croqui (mm)
            </h3>
            {itensAtivosSet.has("condutor_fundo") && (
              <button
                type="button"
                onClick={onCopiarFundoParaTopo}
                className="rounded-md border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-blue-700 hover:bg-blue-50"
              >
                Copiar da Barra de Fundo
              </button>
            )}
          </div>



          <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Construcao Roebel</label>
              <select value={geometria.topo_tipo_construcao_roebel} onChange={(e) => onChangeGeometria("topo_tipo_construcao_roebel", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
                <option value="simples">Simples</option><option value="dupla">Dupla</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Comprimento por transposicao (mm)</label>
              <input type="number" min={0} step="0.01" value={geometria.topo_comprimento_transposicao_mm} onChange={(e) => onChangeGeometria("topo_comprimento_transposicao_mm", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">N de transposicoes</label>
              <input type="number" min={0} step="1" value={geometria.topo_n_transposicao !== "" ? geometria.topo_n_transposicao : (geometria.topo_num_condutores ? String(Number(geometria.topo_num_condutores) * 2) : "")} onChange={(e) => onChangeGeometria("topo_n_transposicao", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
            </div>
          </div>
          <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Condutor (Barra de Topo) *
              </label>
              <SelectCondutor
                opcoes={opcoesCondutores}
                valor={geometria.topo_condutor}
                apiSelecaoUrl={apiSelecaoUrl}
                ladoLabel="Barra de Topo"
                onChange={(v) => onChangeGeometria("topo_condutor", v)}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Nº de Condutores *
              </label>
              <input
                type="number"
                min={1}
                value={geometria.topo_num_condutores}
                onChange={(e) => onChangeGeometria("topo_num_condutores", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Parte Reta L (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.topo_l}
                onChange={(e) => onChangeGeometria("topo_l", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Cabeceira Sup. A (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.topo_a}
                onChange={(e) => onChangeGeometria("topo_a", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Cabeceira Inf. B (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.topo_b}
                onChange={(e) => onChangeGeometria("topo_b", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Ponta Inf. C (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.topo_c}
                onChange={(e) => onChangeGeometria("topo_c", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Ponta Sup. D (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.topo_d}
                onChange={(e) => onChangeGeometria("topo_d", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>
      )}

      {/* MULTIESPIRA: Condutor, passo e geometrias */}
      {isMultiespira &&
        (requisitosAtivos.has("croqui_multiespira") || requisitosAtivos.has("croqui_base")) && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
            <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-blue-700">
              Bobina Multiespira &mdash; Condutor e Croqui (mm)
            </h3>

            <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Lados por ranhura</label>
                <select value={geometria.tipo_canal} onChange={(e) => onChangeGeometria("tipo_canal", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
                  <option value="duplo">Canal duplo &mdash; duas pernas</option>
                  <option value="cheia">Ranhura cheia &mdash; uma perna</option>
                </select>
              </div>
              <label className="flex items-center gap-2 self-end rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700">
                <input type="checkbox" checked={geometria.possui_varios_tamanhos_bobina} onChange={(e) => {
                  const ativo = e.target.checked;
                  if (ativo && geometria.variacoes_bobinas.length === 0) {
                    onChangeVariacoes([{
                      id: null,
                      ordem: 1,
                      passo: geometria.passo || "",
                      quantidade: quantidadeBobinas,
                      parte_reta_mm: geometria.croqui_k,
                      cabeceira_a_mm: geometria.croqui_j,
                      cabeceira_b_mm: tipoBobinado === "cavalete" ? "0" : geometria.croqui_l,
                      raio_cabeceira_mm: "",
                      ponta_mm: geometria.croqui_ponta,
                    }]);
                  }
                  onToggleVariacoes(ativo);
                }} />
                Possui v&aacute;rios tamanhos de bobina?
              </label>
              {!geometria.possui_varios_tamanhos_bobina && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Passo</label>
                  <input value={geometria.passo} onChange={(e) => onChangeGeometria("passo", e.target.value)} maxLength={30} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
                </div>
              )}
            </div>

            {itensAtivosSet.has("condutor_multiespira") && (
              <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-4">
                <div className="md:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Condutor da Bobina *</label>
                  <SelectCondutor opcoes={opcoesCondutores} valor={geometria.fundo_condutor} onChange={(v) => onChangeGeometria("fundo_condutor", v)} apiSelecaoUrl={apiSelecaoUrl} ladoLabel="Bobina Multiespira" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Espiras / Bobina *</label>
                  <input type="number" min={1} value={geometria.numero_espiras} onChange={(e) => onChangeGeometria("numero_espiras", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">Condutores / Espira *</label>
                  <input type="number" min={1} value={geometria.condutores_por_espira} onChange={(e) => onChangeGeometria("condutores_por_espira", e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
                </div>
              </div>
            )}

            {!geometria.possui_varios_tamanhos_bobina ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <CampoMedida label={tipoBobinado === "cavalete" ? "Comprimento da cabeceira (mm)" : "Cabeceira J (mm)"} value={geometria.croqui_j} onChange={(v) => onChangeGeometria("croqui_j", v)} />
                <CampoMedida label="Parte Reta K (mm)" value={geometria.croqui_k} onChange={(v) => onChangeGeometria("croqui_k", v)} />
                {tipoBobinado !== "cavalete" && <CampoMedida label="Cabeceira Oposta L (mm)" value={geometria.croqui_l} onChange={(v) => onChangeGeometria("croqui_l", v)} />}
                <CampoMedida label="Pontas (mm)" value={geometria.croqui_ponta} onChange={(v) => onChangeGeometria("croqui_ponta", v)} />
              </div>
            ) : (
              <VariacoesBobinaFields
                value={geometria.variacoes_bobinas}
                total={quantidadeBobinas}
                passo={geometria.passo}
                cavalete={tipoBobinado === "cavalete"}
                onChange={onChangeVariacoes}
              />
            )}
          </div>
        )}

      {/* MODO SEM CONDUTOR: Seção Manual do Feixe */}
      {!temCondutorNoEscopo && requisitosAtivos.has("feixe_ou_condutor") && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4">
          <h3 className="mb-1 text-xs font-bold uppercase tracking-wider text-indigo-700">
            Seção do Feixe (Modo sem Fornecimento de Cobre)
          </h3>
          <p className="mb-3 text-xs text-slate-600">
            Como o setor de Condutor não foi incluído, informe diretamente a seção do feixe nu para calcular perímetros e fitas.
          </p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Largura do Feixe Nu (mm) *
              </label>
              <input
                type="number"
                step="0.01"
                value={geometria.feixe_largura_mm}
                onChange={(e) => onChangeGeometria("feixe_largura_mm", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Altura do Feixe Nu (mm) *
              </label>
              <input
                type="number"
                step="0.01"
                value={geometria.feixe_altura_mm}
                onChange={(e) => onChangeGeometria("feixe_altura_mm", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>
      )}

      {/* RANHURA / ESPESSURA DE ISOLAÇÃO */}
      {requisitosAtivos.has("ranhura") && (
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
          <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-blue-700">
            Ranhura e Isolação (mm)
          </h3>

          <div className="mb-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onChangeGeometria("tipo_parametro_ranhura", "folga")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                geometria.tipo_parametro_ranhura !== "isolacao"
                  ? "bg-blue-600 text-white"
                  : "border border-slate-200 bg-white text-slate-600"
              }`}
            >
              Calcular pela Largura da Ranhura + Folga
            </button>
            <button
              type="button"
              onClick={() => onChangeGeometria("tipo_parametro_ranhura", "isolacao")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                geometria.tipo_parametro_ranhura === "isolacao"
                  ? "bg-blue-600 text-white"
                  : "border border-slate-200 bg-white text-slate-600"
              }`}
            >
              Informar Espessura da Isolação Direta
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Largura Ranhura B (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.ranhura_b}
                onChange={(e) => onChangeGeometria("ranhura_b", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Altura Útil C (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.ranhura_c}
                onChange={(e) => onChangeGeometria("ranhura_c", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Altura Total A (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.ranhura_a}
                onChange={(e) => onChangeGeometria("ranhura_a", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Abertura D (mm)</label>
              <input
                type="number"
                step="0.01"
                value={geometria.ranhura_d}
                onChange={(e) => onChangeGeometria("ranhura_d", e.target.value)}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
              />
            </div>
            {geometria.tipo_parametro_ranhura === "isolacao" ? (
              <div>
                <label className="mb-1 block text-xs font-semibold text-blue-700">
                  Espessura Isolação (mm) *
                </label>
                <input
                  type="number"
                  step="0.05"
                  value={geometria.espessura_isolacao}
                  onChange={(e) => onChangeGeometria("espessura_isolacao", e.target.value)}
                  className="w-full rounded-lg border border-blue-300 bg-white px-3 py-2 text-sm"
                />
              </div>
            ) : (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  Folga Ranhura (mm)
                </label>
                <input
                  type="number"
                  step="0.05"
                  value={geometria.folga_ranhura}
                  onChange={(e) => onChangeGeometria("folga_ranhura", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
                />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function CampoMedida({ label, value, onChange }: { label: string; value: string; onChange: (valor: string) => void }) {
  return (
    <div>
      <label className="mb-1 block text-xs font-semibold text-slate-700">{label}</label>
      <input type="number" step="0.01" value={value} onChange={(e) => onChange(e.target.value)} className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm" />
    </div>
  );
}
