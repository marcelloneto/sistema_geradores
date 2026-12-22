import type { BobinaVariacaoOrcamento } from "../../editorTypes";

interface Props {
  value: BobinaVariacaoOrcamento[];
  total: string;
  passo: string;
  cavalete: boolean;
  onChange: (value: BobinaVariacaoOrcamento[]) => void;
}

const VAZIA: Omit<BobinaVariacaoOrcamento, "ordem"> = {
  id: null,
  passo: "",
  quantidade: "",
  parte_reta_mm: "",
  cabeceira_a_mm: "",
  cabeceira_b_mm: "",
  raio_cabeceira_mm: "",
  ponta_mm: "",
};

export function VariacoesBobinaFields({ value, total, passo, cavalete, onChange }: Props) {
  const soma = value.reduce((acc, item) => acc + (Number(item.quantidade) || 0), 0);
  const totalNum = Number(total);
  const valido = Number.isInteger(totalNum) && totalNum > 0 && soma === totalNum;

  function alterar(index: number, campo: keyof BobinaVariacaoOrcamento, novoValor: string) {
    onChange(value.map((item, i) => i === index ? { ...item, [campo]: novoValor } : item));
  }

  function adicionar() {
    if (value.length < 100) onChange([...value, { ...VAZIA, ordem: value.length + 1 }]);
  }

  function remover(index: number) {
    onChange(value.filter((_, i) => i !== index).map((item, i) => ({ ...item, ordem: i + 1 })));
  }

  const totalTexto = totalNum > 0
    ? String(soma) + " / " + String(totalNum) + " bobinas" + (valido ? " - total conferido" : soma < totalNum ? " - faltam " + String(totalNum - soma) : " - excedem " + String(soma - totalNum))
    : "Informe a quantidade total de bobinas para conferir a soma (" + String(soma) + " cadastradas).";

  return (
    <section className="mt-4 space-y-3 rounded-xl border border-blue-200 bg-blue-50/50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wide text-blue-800">Passo, quantidade e medidas por bobina</h4>
          <p className="mt-1 text-[11px] text-slate-600">Informe uma linha por grupo de bobinas com o mesmo passo e dimensoes.</p>
        </div>
        <button type="button" onClick={adicionar} disabled={value.length >= 100} className="rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">Adicionar tamanho</button>
      </div>
      <div className={"rounded-lg px-3 py-2 text-xs font-semibold " + (valido ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800")}>
        {totalTexto}
      </div>
      {value.map((item, index) => (
        <div key={item.id ?? "nova-" + String(index)} className="space-y-3 rounded-lg border border-slate-200 bg-white p-3">
          <div className="flex items-center justify-between gap-2">
            <strong className="text-xs text-slate-800">Bobina {index + 1}</strong>
            {value.length > 1 && <button type="button" onClick={() => remover(index)} className="text-xs font-semibold text-rose-600">Remover</button>}
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Campo label="Passo *" value={item.passo} onChange={(v) => alterar(index, "passo", v)} placeholder={index === 0 ? passo : ""} />
            <Campo label="Quantidade *" value={item.quantidade} onChange={(v) => alterar(index, "quantidade", v)} tipo="number" min={1} />
            <Campo label="Parte reta (mm) *" value={item.parte_reta_mm} onChange={(v) => alterar(index, "parte_reta_mm", v)} tipo="number" />
            <Campo label={cavalete ? "Comprimento da cabeceira (mm) *" : "Cabeceira J (mm) *"} value={item.cabeceira_a_mm} onChange={(v) => alterar(index, "cabeceira_a_mm", v)} tipo="number" />
            {!cavalete && <Campo label="Cabeceira oposta L (mm) *" value={item.cabeceira_b_mm} onChange={(v) => alterar(index, "cabeceira_b_mm", v)} tipo="number" />}
            {cavalete && <Campo label="Raio da cabeceira (mm) (informativo)" value={item.raio_cabeceira_mm} onChange={(v) => alterar(index, "raio_cabeceira_mm", v)} tipo="number" />}
            <Campo label="Pontas (mm)" value={item.ponta_mm} onChange={(v) => alterar(index, "ponta_mm", v)} tipo="number" />
          </div>
        </div>
      ))}
      {value.length > 1 && <button type="button" onClick={() => onChange(value.map((item, i) => i === 0 ? item : { ...item, parte_reta_mm: value[0].parte_reta_mm }))} className="rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-800">Aplicar parte reta da Bobina 1 nas demais</button>}
    </section>
  );
}

function Campo({ label, value, onChange, tipo = "text", min, placeholder }: { label: string; value: string; onChange: (value: string) => void; tipo?: string; min?: number; placeholder?: string }) {
  return <label className="text-xs font-semibold text-slate-700">{label}<input type={tipo} min={min} step={tipo === "number" ? "0.01" : undefined} value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal" /></label>;
}
