import type {
  OpcaoMaterial,
  OrcamentoEditorPayload,
  OrcamentoFormState,
  SalvarOrcamentoResponse,
  SimulacaoOrcamentoResult,
} from "../../editorTypes";

export function getCsrfToken(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

export async function simularOrcamentoApi(
  url: string,
  payload: OrcamentoEditorPayload
): Promise<
  | { ok: true; data: SimulacaoOrcamentoResult }
  | { ok: false; erro: string; erros_campos?: Record<string, string> }
> {
  try {
    const resp = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    if (!resp.ok) {
      return {
        ok: false,
        erro: data.erro || "Erro ao calcular prévia do orçamento.",
        erros_campos: data.erros_campos,
      };
    }
    return { ok: true, data: data as SimulacaoOrcamentoResult };
  } catch {
    return { ok: false, erro: "Falha de conexão ao simular o orçamento." };
  }
}

export async function salvarOrcamentoApi(
  url: string,
  payload: OrcamentoEditorPayload
): Promise<
  | { ok: true; data: SalvarOrcamentoResponse }
  | { ok: false; erro: string; erros_campos?: Record<string, string> }
> {
  try {
    const resp = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      body: JSON.stringify(payload),
    });
    const data = (await resp.json()) as SalvarOrcamentoResponse;
    if (!resp.ok) {
      return {
        ok: false,
        erro: data.erro || "Não foi possível salvar o orçamento.",
        erros_campos: data.erros_campos,
      };
    }
    return { ok: true, data };
  } catch {
    return { ok: false, erro: "Erro de comunicação ao salvar o orçamento." };
  }
}

export async function buscarMateriaisEditorApi(
  url: string,
  listas: string[],
  signal?: AbortSignal
): Promise<
  | { ok: true; materiais: Record<string, OpcaoMaterial[]> }
  | { ok: false; erro: string; abortado?: boolean }
> {
  try {
    const query = encodeURIComponent(listas.join(","));
    const sep = url.includes("?") ? "&" : "?";
    const resp = await fetch(`${url}${sep}listas=${query}`, {
      method: "GET",
      credentials: "same-origin",
      signal,
    });
    const data = await resp.json();
    if (!resp.ok) {
      return { ok: false, erro: data.erro || "Não foi possível carregar as listas de materiais." };
    }
    return {
      ok: true,
      materiais: (data.materiais || {}) as Record<string, OpcaoMaterial[]>,
    };
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return { ok: false, erro: "", abortado: true };
    }
    return { ok: false, erro: "Falha de conexão ao carregar listas de materiais." };
  }
}


export interface ImportacaoMaquinaResult {
  materiais: Record<string, string>;
  parametros: Partial<OrcamentoFormState["parametros"]>;
  dados_gerais: Partial<OrcamentoFormState["dados_gerais"]>;
  ferramentas_fabricacao: OrcamentoFormState["ferramentas_fabricacao"];
  avisos: string[];
}

export async function importarMateriaisMaquinaApi(
  url: string,
  maquinaId: string,
  clienteId: string
): Promise<{ ok: true; data: ImportacaoMaquinaResult } | { ok: false; erro: string }> {
  try {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrfToken() },
      body: JSON.stringify({ maquina_id: maquinaId, cliente_id: clienteId }),
    });
    const data = await resp.json();
    if (!resp.ok) return { ok: false, erro: data.erro || "N\u00e3o foi poss\u00edvel importar os dados da m\u00e1quina." };
    return { ok: true, data: data as ImportacaoMaquinaResult };
  } catch {
    return { ok: false, erro: "Falha de conex\u00e3o ao importar os dados da m\u00e1quina." };
  }
}
