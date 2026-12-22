import { useEffect, useState } from "react";
import { baixarDxfBobinagem } from "./bobinagemDxf";
import { EnchimentoRanhuraSvg } from "./EnchimentoRanhuraSvg";

export interface BobinagemVisualRetangulo {
  x: number;
  y: number;
  width: number;
  height: number;
  copper_x: number;
  copper_y: number;
  copper_width: number;
  copper_height: number;
}

export interface BobinagemVisualIsolacao {
  tipo: "entre_espiras" | "transposicao" | "entre_colunas";
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface BobinagemVisualSecao {
  posicao: string;
  valido: boolean;
  aviso?: string | null;
  tipo_construcao?: string;
  condutor?: {
    codigo: string;
    nome: string;
    forma: string;
    largura_nua_mm: number;
    altura_nua_mm: number;
    largura_isolada_mm: number;
    altura_isolada_mm: number;
  };
  espiras?: number;
  n_condutores?: number;
  largura_mm: number;
  altura_mm: number;
  paredes_mm: number;
  isolacao_principal?: boolean;
  condutores: BobinagemVisualRetangulo[];
  isolacoes: BobinagemVisualIsolacao[];
  envelope?: {
    x: number;
    y: number;
    width: number;
    height: number;
    inner_x: number;
    inner_y: number;
    inner_width: number;
    inner_height: number;
  };
  resumo?: Record<string, string | number>;
}

export interface EnchimentoRanhuraComponente {
  tipo: "calco" | "perna";
  posicao: string;
  x_mm: number;
  y_mm: number;
  largura_mm: number;
  altura_desenho_mm: number;
  espessura_mm?: number;
  quantidade?: number;
  total_mm?: number;
  ordem?: number;
  secao?: BobinagemVisualSecao;
}

export interface EnchimentoRanhura {
  valido: boolean;
  aviso?: string | null;
  maquina_nome?: string | null;
  tipo_ranhura?: string;
  tipo_canal?: "cheia" | "duplo" | string;
  altura_total_mm?: number;
  largura_mm?: number;
  altura_util_mm?: number;
  abertura_mm?: number;
  altura_ombro_mm?: number;
  largura_boca_mm?: number;
  largura_encaixe_mm?: number;
  contorno_ranhura?: { x: number; y: number }[] | null;
  inicio_util_y_mm?: number;
  altura_livre_mm?: number;
  altura_empilhada_mm?: number;
  cunha?: {
    tipo: "trapezoidal" | "hexagonal" | "retangular" | "oblongo" | string;
    largura_mm: number;
    altura_mm: number;
    comprimento_mm: number;
    raio_mm: number;
    x_mm: number;
    y_mm: number;
    pontos: { x: number; y: number }[];
    base_mm: number;
    topo_mm: number;
  };
  grupos_calcos?: Record<"fundo" | "meio" | "topo", {
    id?: number;
    posicao: "fundo" | "meio" | "topo";
    ordem: number;
    espessura_mm: number;
    quantidade: number;
    total_mm: number;
  }[]>;
  componentes?: EnchimentoRanhuraComponente[];
}

export interface BobinagemVisualizacao {
  tipo?: "multiespiras" | "roebel";
  valido: boolean;
  espiras?: number;
  aviso?: string | null;
  secoes: BobinagemVisualSecao[];
  enchimento_ranhura?: EnchimentoRanhura | null;
}

const CORES_ISOLACAO: Record<BobinagemVisualIsolacao["tipo"], string> = {
  entre_espiras: "#86efac",
  transposicao: "#c4b5fd",
  entre_colunas: "#67e8f9",
};

const LABEL_ISOLACAO: Record<BobinagemVisualIsolacao["tipo"], string> = {
  entre_espiras: "Entre espiras",
  transposicao: "Transposi\u00e7\u00e3o",
  entre_colunas: "Entre colunas",
};

function formatarMm(valor: number): string {
  return String(valor.toLocaleString("pt-BR", { maximumFractionDigits: 2 })) + " mm";
}

function formatarResumo(chave: string, valor: string | number): string {
  if (typeof valor !== "number") return valor;
  if (chave.endsWith("_mm")) return formatarMm(valor);
  return valor.toLocaleString("pt-BR", { maximumFractionDigits: 2 });
}

function rotuloPosicao(posicao: string): string {
  if (posicao === "fundo") return "Barra de fundo";
  if (posicao === "topo") return "Barra de topo";
  if (posicao === "compartilhada") return "Se\u00e7\u00e3o compartilhada";
  return "Bobina multiespiras";
}

function ResumoSecao({ secao }: { secao: BobinagemVisualSecao }) {
  const resumo = secao.resumo ?? {};
  return (
    <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
      <span>Largura: <strong>{formatarMm(secao.largura_mm)}</strong></span>
      <span>Altura: <strong>{formatarMm(secao.altura_mm)}</strong></span>
      {Object.entries(resumo).map(([chave, valor]) => (
        <span key={chave} className="capitalize">
          {chave.replaceAll("_", " ")}: <strong>{formatarResumo(chave, valor)}</strong>
        </span>
      ))}
    </div>
  );
}

function DesenhoSecaoSvg({
  secao,
  ampliado = false,
}: {
  secao: BobinagemVisualSecao;
  ampliado?: boolean;
}) {
  const envelope = secao.envelope!;
  const w = Math.max(envelope.width, 1);
  const h = Math.max(envelope.height, 1);
  const contorno = Math.max(w, h) * 0.002;
  const ids = new Map<string, number>();

  return (
    <svg
      role="img"
      aria-label={rotuloPosicao(secao.posicao) + ", " + formatarMm(w) + " por " + formatarMm(h)}
      viewBox={`0 0 ${w} ${h}`}
      className={ampliado ? "h-auto max-h-[78vh] max-w-full" : "h-auto max-h-[520px] max-w-full"}
      style={{ width: "100%", aspectRatio: `${w} / ${h}` }}
    >
      <rect
        x={0}
        y={0}
        width={w}
        height={h}
        rx={secao.isolacao_principal ? Math.min(w / 2, h / 2, 0.25 + Math.max(0, secao.paredes_mm)) : 0}
        fill={secao.isolacao_principal ? "#dbeafe" : "#ffffff"}
      />
      {envelope.inner_width > 0 && envelope.inner_height > 0 && (
        <rect
          x={envelope.inner_x}
          y={envelope.inner_y}
          width={envelope.inner_width}
          height={envelope.inner_height}
          rx={secao.isolacao_principal ? Math.min(0.25, envelope.inner_width / 2, envelope.inner_height / 2) : 0}
          fill="#ffffff"
        />
      )}

      {secao.isolacoes.map((isolacao) => {
        const nth = ids.get(isolacao.tipo) ?? 0;
        ids.set(isolacao.tipo, nth + 1);
        return (
          <rect
            key={isolacao.tipo + "-" + nth}
            x={isolacao.x}
            y={isolacao.y}
            width={isolacao.width}
            height={isolacao.height}
            fill={CORES_ISOLACAO[isolacao.tipo]}
            stroke="#0f172a"
            strokeOpacity={0.28}
            strokeWidth={Math.max(w, h) * 0.001}
          />
        );
      })}

      {secao.condutores.map((condutor, index) => {
        const folgaFabrica = Math.max(0, Math.min(
          (condutor.width - condutor.copper_width) / 2,
          (condutor.height - condutor.copper_height) / 2,
        ));
        const raioIsolacao = Math.min(
          condutor.width / 2,
          condutor.height / 2,
          0.25 + folgaFabrica,
        );
        const raioCobre = Math.min(0.25, condutor.copper_width / 2, condutor.copper_height / 2);
        return (
          <g key={index}>
            <rect
              x={condutor.x}
              y={condutor.y}
              width={condutor.width}
              height={condutor.height}
              rx={raioIsolacao}
              fill="#fff7ed"
              stroke="#f59e0b"
              strokeWidth={contorno}
            />
            <rect
              x={condutor.copper_x}
              y={condutor.copper_y}
              width={condutor.copper_width}
              height={condutor.copper_height}
              rx={raioCobre}
              fill="#b87333"
            />
          </g>
        );
      })}

      <rect
        x={0}
        y={0}
        width={w}
        height={h}
        rx={secao.isolacao_principal ? Math.min(w / 2, h / 2, 0.25 + Math.max(0, secao.paredes_mm)) : 0}
        fill="none"
        stroke="#2563eb"
        strokeWidth={Math.max(w, h) * 0.003}
      />
    </svg>
  );
}

function BotaoDxf({
  secao,
  onErro,
}: {
  secao: BobinagemVisualSecao;
  onErro: (mensagem: string | null) => void;
}) {
  return (
    <button
      type="button"
      className="inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
      onClick={() => {
        try {
          baixarDxfBobinagem(secao);
          onErro(null);
        } catch (erro) {
          onErro(erro instanceof Error ? erro.message : "N\u00e3o foi poss\u00edvel gerar o DXF.");
        }
      }}
    >
      Baixar DXF
    </button>
  );
}

export function BobinagemSecaoSvg({ visualizacao }: { visualizacao?: BobinagemVisualizacao | null }) {
  const [secaoAmpliada, setSecaoAmpliada] = useState<BobinagemVisualSecao | null>(null);
  const [erroDxf, setErroDxf] = useState<string | null>(null);

  useEffect(() => {
    if (!secaoAmpliada) return;
    const fecharComEscape = (evento: KeyboardEvent) => {
      if (evento.key === "Escape") setSecaoAmpliada(null);
    };
    window.addEventListener("keydown", fecharComEscape);
    return () => window.removeEventListener("keydown", fecharComEscape);
  }, [secaoAmpliada]);

  if (!visualizacao) return null;
  if (!visualizacao.valido || visualizacao.secoes.length === 0) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
        {visualizacao.aviso || "Preencha os dados necess\u00e1rios para visualizar a se\u00e7\u00e3o."}
      </div>
    );
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-slate-900">{"Visualiza\u00e7\u00e3o da se\u00e7\u00e3o"}</h3>
        <p className="mt-1 text-xs text-slate-500">
          {"Representa os condutores e isolantes que afetam a se\u00e7\u00e3o final calculada."}
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {visualizacao.secoes.map((secao, index) => {
          if (!secao.valido || !secao.envelope) {
            return (
              <div key={secao.posicao + "-" + index} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                <strong>{rotuloPosicao(secao.posicao)}:</strong> {secao.aviso || "Geometria indispon\u00edvel."}
              </div>
            );
          }

          const identificador = secao.posicao + "-" + index;
          return (
            <div key={identificador} className="min-w-0 rounded-lg border border-slate-100 bg-slate-50 p-3">
              <div className="mb-2 flex items-center justify-between gap-2">
                <h4 className="text-xs font-bold text-slate-800">{rotuloPosicao(secao.posicao)}</h4>
                <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-blue-700">
                  {secao.tipo_construcao === "dupla" ? "Roebel dupla" : secao.tipo_construcao === "simples" ? "Roebel simples" : String(secao.espiras ?? 0) + " espiras"}
                </span>
              </div>

              <div className="flex min-h-40 items-center justify-center overflow-auto rounded-md bg-slate-900 p-3">
                <DesenhoSecaoSvg secao={secao} />
              </div>

              <div className="mt-2 flex flex-wrap gap-2">
                <button
                  type="button"
                  className="inline-flex items-center justify-center rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 transition hover:bg-blue-100"
                  onClick={() => { setErroDxf(null); setSecaoAmpliada(secao); }}
                >
                  {"Ampliar visualiza\u00e7\u00e3o"}
                </button>
                <BotaoDxf secao={secao} onErro={setErroDxf} />
              </div>
              {erroDxf && <p className="mt-2 text-xs text-rose-700" role="alert">{erroDxf}</p>}

              {secao.condutor && (
                <p className="mt-3 text-xs text-slate-600">
                  Condutor: <strong>{secao.condutor.codigo ? "[" + secao.condutor.codigo + "] " : ""}{secao.condutor.nome || secao.condutor.forma}</strong>
                  {" | se\u00e7\u00e3o nua "}{formatarMm(secao.condutor.largura_nua_mm)} x {formatarMm(secao.condutor.altura_nua_mm)}
                  {"; isolada "}{formatarMm(secao.condutor.largura_isolada_mm)} x {formatarMm(secao.condutor.altura_isolada_mm)}
                </p>
              )}
              <ResumoSecao secao={secao} />
              <div className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-[10px] text-slate-600" aria-label={"Legenda da se\u00e7\u00e3o"}>
                <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-[#b87333]" />Cobre</span>
                <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm border border-amber-500 bg-orange-50" />{"Isola\u00e7\u00e3o de f\u00e1brica"}</span>
                {(["entre_espiras", "transposicao", "entre_colunas"] as const).map((tipo) => (
                  secao.isolacoes.some((item) => item.tipo === tipo) && (
                    <span key={tipo} className="inline-flex items-center gap-1">
                      <i className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: CORES_ISOLACAO[tipo] }} />
                      {LABEL_ISOLACAO[tipo]}
                    </span>
                  )
                ))}
                {secao.isolacao_principal && (
                  <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm border-2 border-blue-600" />{"Isola\u00e7\u00e3o principal"}</span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {visualizacao.aviso && <p className="mt-3 text-xs text-amber-700">{visualizacao.aviso}</p>}

      <EnchimentoRanhuraSvg dados={visualizacao.enchimento_ranhura} />

      {secaoAmpliada && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/80 p-3 sm:p-6"
          role="presentation"
          onMouseDown={(evento) => { if (evento.target === evento.currentTarget) setSecaoAmpliada(null); }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="bobinagem-secao-ampliada-titulo"
            className="flex max-h-[96vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-2xl"
            onMouseDown={(evento) => evento.stopPropagation()}
          >
            <header className="flex items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 sm:px-6">
              <div>
                <h2 id="bobinagem-secao-ampliada-titulo" className="text-sm font-bold text-slate-900">{rotuloPosicao(secaoAmpliada.posicao)}</h2>
                <p className="mt-0.5 text-xs text-slate-500">{"Visualiza\u00e7\u00e3o ampliada da se\u00e7\u00e3o calculada"}</p>
              </div>
              <div className="flex items-center gap-2">
                <BotaoDxf secao={secaoAmpliada} onErro={setErroDxf} />
                <button
                  type="button"
                  aria-label={"Fechar visualiza\u00e7\u00e3o ampliada"}
                  className="rounded-lg p-2 text-lg font-semibold leading-none text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                  onClick={() => setSecaoAmpliada(null)}
                >
                  &times;
                </button>
              </div>
            </header>
            <div className="min-h-0 flex-1 overflow-auto bg-slate-950 p-4 sm:p-8">
              <div className="mx-auto flex min-h-full w-full items-center justify-center">
                <DesenhoSecaoSvg secao={secaoAmpliada} ampliado />
              </div>
            </div>
            <footer className="border-t border-slate-200 px-4 py-3 sm:px-6">
              {erroDxf && <p className="mb-2 text-xs text-rose-700" role="alert">{erroDxf}</p>}
              <ResumoSecao secao={secaoAmpliada} />
            </footer>
          </section>
        </div>
      )}
    </section>
  );
}
