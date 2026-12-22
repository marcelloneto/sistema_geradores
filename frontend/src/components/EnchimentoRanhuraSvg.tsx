import { useState } from "react";
import { baixarDxfEnchimentoRanhura } from "./bobinagemDxf";
import type { BobinagemVisualSecao, EnchimentoRanhura, EnchimentoRanhuraComponente } from "./BobinagemSecaoSvg";

const RAIO = 0.25;
const fmtMm = (n?: number) => n == null || !Number.isFinite(n) ? "\u2014" : n.toLocaleString("pt-BR", { maximumFractionDigits: 3 }) + " mm";

function Secao({ secao }: { secao: BobinagemVisualSecao }) {
  const e = secao.envelope;
  if (!e) return null;
  const w = Math.max(e.width, 1), h = Math.max(e.height, 1), sw = Math.max(w, h) * 0.002;
  const raioExterno = Math.min(w / 2, h / 2, RAIO + Math.max(0, secao.paredes_mm));
  return <g>
    <rect x={0} y={0} width={w} height={h} rx={secao.isolacao_principal ? raioExterno : 0} fill={secao.isolacao_principal ? "#dbeafe" : "#fff"} />
    {e.inner_width > 0 && e.inner_height > 0 && <rect x={e.inner_x} y={e.inner_y} width={e.inner_width} height={e.inner_height} rx={secao.isolacao_principal ? Math.min(RAIO, e.inner_width / 2, e.inner_height / 2) : 0} fill="#fff" />}
    {secao.isolacoes.map((i, n) => <rect key={"iso-" + n} x={i.x} y={i.y} width={i.width} height={i.height} fill={i.tipo === "entre_espiras" ? "#86efac" : i.tipo === "transposicao" ? "#c4b5fd" : "#67e8f9"} stroke="#0f172a" strokeOpacity={0.28} strokeWidth={sw} />)}
    {secao.condutores.map((c, n) => {
      const gap = Math.max(0, Math.min((c.width - c.copper_width) / 2, (c.height - c.copper_height) / 2));
      return <g key={"cond-" + n}>
        <rect x={c.x} y={c.y} width={c.width} height={c.height} rx={Math.min(c.width / 2, c.height / 2, RAIO + gap)} fill="#fff7ed" stroke="#f59e0b" strokeWidth={sw} />
        <rect x={c.copper_x} y={c.copper_y} width={c.copper_width} height={c.copper_height} rx={Math.min(RAIO, c.copper_width / 2, c.copper_height / 2)} fill="#b87333" />
      </g>;
    })}
    <rect x={0} y={0} width={w} height={h} rx={secao.isolacao_principal ? raioExterno : 0} fill="none" stroke="#2563eb" strokeWidth={Math.max(w, h) * 0.003} />
  </g>;
}

function Componente({ item }: { item: EnchimentoRanhuraComponente }) {
  if (item.tipo === "calco") return <rect x={item.x_mm} y={item.y_mm} width={item.largura_mm} height={item.altura_desenho_mm} fill="#fbbf24" stroke="#92400e" strokeWidth="0.08" />;
  if (!item.secao?.envelope) return null;
  return <g transform={"translate(" + item.x_mm + " " + item.y_mm + ")"}><Secao secao={item.secao} /></g>;
}

function Desenho({ dados, ampliado = false }: { dados: EnchimentoRanhura; ampliado?: boolean }) {
  const w = dados.largura_mm || 1, h = dados.altura_total_mm || 1, c = dados.cunha;
  const componentes = dados.componentes || [];
  const pontos = dados.contorno_ranhura || [];
  const minX = Math.min(0, c?.x_mm || 0, ...componentes.map((item) => item.x_mm), ...pontos.map((ponto) => ponto.x));
  const maxX = Math.max(w, (c?.x_mm || 0) + (c?.largura_mm || 0), ...componentes.map((item) => item.x_mm + item.largura_mm), ...pontos.map((ponto) => ponto.x));
  const minY = Math.min(0, c?.y_mm || 0, ...componentes.map((item) => item.y_mm), ...pontos.map((ponto) => ponto.y));
  const maxY = Math.max(h, ...componentes.map((item) => item.y_mm + item.altura_desenho_mm), ...pontos.map((ponto) => ponto.y));
  const viewW = Math.max(maxX - minX, 1), viewH = Math.max(maxY - minY, 1);
  const p = Math.max(viewW, viewH) * 0.06, box = (minX - p) + " " + (minY - p) + " " + (viewW + 2 * p) + " " + (viewH + 2 * p);
  const sw = Math.max(w, h) * 0.004;
  const caminho = pontos.map((ponto, n) => (n === 0 ? "M " : " L ") + ponto.x + " " + ponto.y).join("");
  const preenchimento = pontos.length > 2 ? caminho + " Z" : "";
  return <svg role="img" aria-label={"Enchimento da ranhura, canal " + dados.tipo_canal} viewBox={box} className={ampliado ? "h-auto max-h-[78vh] max-w-full" : "h-auto max-h-[480px] max-w-full"} style={{ width: "100%", aspectRatio: viewW + " / " + viewH }}>
    {preenchimento
      ? <path d={preenchimento} fill="#e2e8f0" />
      : <rect x={0} y={dados.inicio_util_y_mm || 0} width={w} height={dados.altura_util_mm || 0} fill="#e2e8f0" />}
    {c && (c.tipo === "oblongo" ? <rect x={c.x_mm} y={c.y_mm} width={c.largura_mm} height={c.altura_mm} rx={c.raio_mm} fill="#c4b5fd" stroke="#6d28d9" strokeWidth={sw} /> : c.pontos.length > 2 ? <polygon points={c.pontos.map((v) => v.x + "," + v.y).join(" ")} fill="#c4b5fd" stroke="#6d28d9" strokeWidth={sw} /> : null)}
    {componentes.map((item, n) => <Componente key={item.tipo + "-" + item.posicao + "-" + n} item={item} />)}
    {pontos.length > 1
      ? <path d={caminho} fill="none" stroke="#0f172a" strokeWidth={sw} strokeLinejoin="round" />
      : <path d={"M 0 0 L 0 " + h + " L " + w + " " + h + " L " + w + " 0"} fill="none" stroke="#0f172a" strokeWidth={sw} strokeLinejoin="round" />}
    {dados.altura_ombro_mm ? <path d={"M 0 " + dados.altura_ombro_mm + " L " + w + " " + dados.altura_ombro_mm} fill="none" stroke="#475569" strokeWidth={sw / 2} strokeDasharray="0.4 0.3" /> : null}
  </svg>;
}

export function EnchimentoRanhuraSvg({ dados }: { dados?: EnchimentoRanhura | null }) {
  const [ampliado, setAmpliado] = useState(false), [erroDxf, setErroDxf] = useState<string | null>(null);
  if (!dados) return null;
  return <section className="mt-5 rounded-xl border border-slate-200 bg-white p-4">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h3 className="text-sm font-bold text-slate-900">{"Enchimento da ranhura"}</h3>
        <p className="mt-1 text-xs text-slate-500">{"Medidas da m\u00e1quina, cal\u00e7os cadastrados e se\u00e7\u00e3o isolada calculada acima."}</p>
      </div>
      {dados.valido && <div className="flex gap-2">
        <button type="button" onClick={() => setAmpliado(true)} className="rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">{"Ampliar visualiza\u00e7\u00e3o"}</button>
        <button type="button" onClick={() => { try { baixarDxfEnchimentoRanhura(dados); setErroDxf(null); } catch (e) { setErroDxf(e instanceof Error ? e.message : "Falha ao gerar DXF."); } }} className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700">{"Baixar DXF"}</button>
      </div>}
    </div>
    {!dados.valido ? <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">{dados.aviso}</div> : <>
      <div className="flex min-h-48 items-center justify-center overflow-auto rounded-lg bg-slate-900 p-3"><Desenho dados={dados} /></div>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
        <span>{"Canal: "}<strong>{dados.tipo_canal === "duplo" ? "Duplo \u2014 duas pernas" : "Cheio \u2014 uma perna"}</strong></span>
        <span>A: <strong>{fmtMm(dados.altura_total_mm)}</strong></span>
        <span>B: <strong>{fmtMm(dados.largura_mm)}</strong></span>
        <span>{"C \u00fatil: "}<strong>{fmtMm(dados.altura_util_mm)}</strong></span>
        <span>{dados.tipo_ranhura === "ranhura2" || dados.tipo_ranhura === "2" ? "D (rampas): " : "D (encaixe): "}<strong>{fmtMm(dados.altura_ombro_mm ?? dados.abertura_mm)}</strong></span>
        <span>E (boca): <strong>{fmtMm(dados.largura_boca_mm)}</strong></span>
        {dados.largura_encaixe_mm != null && <span>F (encaixe): <strong>{fmtMm(dados.largura_encaixe_mm)}</strong></span>}
        <span>{"Empilhado: "}<strong>{fmtMm(dados.altura_empilhada_mm)}</strong></span>
        <span>{"Livre em C: "}<strong>{fmtMm(dados.altura_livre_mm)}</strong></span>
      </div>
      {dados.aviso && <p className="mt-2 text-xs text-amber-700" role="status">{dados.aviso}</p>}
      {erroDxf && <p className="mt-2 text-xs text-rose-700" role="alert">{erroDxf}</p>}
    </>}
    {ampliado && dados.valido && <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/80 p-3 sm:p-6" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget) setAmpliado(false); }}>
      <section role="dialog" aria-modal="true" aria-labelledby="enchimento-ranhura-ampliado" className="flex max-h-[96vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-2xl">
        <header className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
          <h2 id="enchimento-ranhura-ampliado" className="text-sm font-bold text-slate-900">{"Enchimento da ranhura \u2014 visualiza\u00e7\u00e3o ampliada"}</h2>
          <button type="button" onClick={() => setAmpliado(false)} className="rounded-lg px-2 py-1 text-xl text-slate-500">&times;</button>
        </header>
        <div className="min-h-0 flex-1 overflow-auto bg-slate-950 p-4 sm:p-8"><div className="mx-auto flex min-h-full w-full items-center justify-center"><Desenho dados={dados} ampliado /></div></div>
        <footer className="border-t border-slate-200 p-4">
          {erroDxf && <p className="text-xs text-rose-700">{erroDxf}</p>}
          <p className="text-xs text-slate-600">{"Canal " + dados.tipo_canal + " \u00b7 A " + fmtMm(dados.altura_total_mm) + " \u00b7 B " + fmtMm(dados.largura_mm) + " \u00b7 C " + fmtMm(dados.altura_util_mm)}</p>
        </footer>
      </section>
    </div>}
  </section>;
}
