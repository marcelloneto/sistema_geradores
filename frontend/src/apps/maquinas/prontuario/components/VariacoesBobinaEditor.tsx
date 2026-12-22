import type { BobinaVariacao } from "../types";

interface Props {
  value: BobinaVariacao[];
  onChange: (value: BobinaVariacao[]) => void;
  modo: "passos" | "medidas";
  totalBobinas: string;
  tipoBobinado: string;
  erros?: Record<string, string[]>;
}

const NOVA_BOBINA: Omit<BobinaVariacao, "ordem"> = {
  id: null,
  passo: "",
  quantidade: "",
  parte_reta_mm: "",
  cabeceira_a_mm: "",
  cabeceira_b_mm: "",
  raio_cabeceira_mm: "",
  ponta_mm: "",
};

export function VariacoesBobinaEditor({ value, onChange, modo, totalBobinas, tipoBobinado, erros = {} }: Props) {
  const soma = value.reduce((total, item) => total + (Number(item.quantidade) || 0), 0);
  const total = Number(totalBobinas);
  const totalValido = Number.isInteger(total) && total > 0;
  const quantidadeFecha = totalValido && soma === total;
  function atualizar(index: number, campo: keyof BobinaVariacao, campoValor: string) {
    onChange(value.map((item, i) => i === index ? { ...item, [campo]: campoValor } : item));
  }
  function adicionar() {
    if (value.length < 100) onChange([...value, { ...NOVA_BOBINA, ordem: value.length + 1 }]);
  }
  function remover(index: number) {
    onChange(value.filter((_, i) => i !== index).map((item, i) => ({ ...item, ordem: i + 1 })));
  }
  const mensagensGerais = [...(erros.variacoes_bobina ?? []), ...(erros["variacoes_bobina.quantidade"] ?? [])];
  return (
    <section className="space-y-3 rounded-xl border border-blue-200 bg-blue-50/40 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wide text-blue-800">{modo === "passos" ? "Passo e quantidade por tamanho" : "Medidas por tamanho de bobina"}</h4>
          <p className="mt-1 text-[11px] text-slate-600">Cada linha representa bobinas com o mesmo passo e as mesmas medidas.</p>
        </div>
        {modo === "passos" && <button type="button" onClick={adicionar} disabled={value.length >= 100} className="rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">Adicionar tamanho</button>}
      </div>
      {modo === "passos" && <div className={`rounded-lg px-3 py-2 text-xs font-semibold ${quantidadeFecha ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>
        {totalValido ? `${soma} / ${total} bobinas${quantidadeFecha ? " | Total conferido" : soma < total ? ` | Faltam ${total - soma}` : ` | Excedem ${soma - total}`}` : `Informe o total de bobinas para conferir a soma (${soma} cadastradas).`}
      </div>}
      {mensagensGerais.map((mensagem, i) => <p key={i} className="text-xs text-rose-700">{mensagem}</p>)}
      {value.map((item, index) => {
        const prefixo = "variacoes_bobina." + (index + 1);
        const mensagens = Object.entries(erros)
          .filter(([chave]) => chave === prefixo || chave.startsWith(prefixo + "."))
          .flatMap(([, lista]) => lista);
        return (
          <div key={item.id ?? `nova-${index}`} className="space-y-3 rounded-lg border border-slate-200 bg-white p-3">
            <div className="flex items-center justify-between gap-2"><strong className="text-xs text-slate-800">Bobina {index + 1}{modo === "medidas" && item.passo ? ` | Passo ${item.passo} | ${item.quantidade || 0} un.` : ""}</strong>
              {modo === "passos" && value.length > 1 && <button type="button" onClick={() => remover(index)} className="text-xs font-semibold text-rose-600">Remover</button>}</div>
            {modo === "passos" ? <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <label className="text-xs font-semibold text-slate-700">Passo *<input value={item.passo} onChange={(e) => atualizar(index, "passo", e.target.value)} maxLength={30} className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal" /></label>
              <label className="text-xs font-semibold text-slate-700">Quantidade de bobinas *<input type="number" min={1} step={1} value={item.quantidade} onChange={(e) => atualizar(index, "quantidade", e.target.value)} className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal" /></label>
            </div> : <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <Medida label={tipoBobinado === "cavalete" ? "Parte reta A (mm)" : "Parte reta (mm)"} value={item.parte_reta_mm} onChange={(v) => atualizar(index, "parte_reta_mm", v)} />
              {tipoBobinado === "cavalete" ? <Medida label="Comprimento da cabeceira (mm)" value={item.cabeceira_a_mm} onChange={(v) => atualizar(index, "cabeceira_a_mm", v)} /> : <>
                <Medida label="Cabeceira de ligação J (mm)" value={item.cabeceira_a_mm} onChange={(v) => atualizar(index, "cabeceira_a_mm", v)} />
                <Medida label="Cabeceira oposta L (mm)" value={item.cabeceira_b_mm} onChange={(v) => atualizar(index, "cabeceira_b_mm", v)} />
              </>}
              {tipoBobinado === "cavalete" && <Medida label="Raio da cabeceira (mm) (informativo)" value={item.raio_cabeceira_mm} onChange={(v) => atualizar(index, "raio_cabeceira_mm", v)} />}
              <Medida label={tipoBobinado === "cavalete" ? "Comprimento da ponta (mm)" : "Pontas (mm)"} value={item.ponta_mm} onChange={(v) => atualizar(index, "ponta_mm", v)} />
            </div>}
            {mensagens.map((mensagem, i) => <p key={i} className="text-xs text-rose-700">{mensagem}</p>)}
          </div>
        );
      })}
      {modo === "medidas" && value.length > 1 && <button type="button" onClick={() => onChange(value.map((item, index) => index === 0 ? item : { ...item, parte_reta_mm: value[0].parte_reta_mm }))} className="rounded-lg border border-blue-200 px-3 py-2 text-xs font-semibold text-blue-800">Aplicar parte reta da Bobina 1 nas demais</button>}
    </section>
  );
}

function Medida({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="text-xs font-semibold text-slate-700">{label}<input type="number" min={0} step="0.01" value={value} onChange={(e) => onChange(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal" /></label>;
}
