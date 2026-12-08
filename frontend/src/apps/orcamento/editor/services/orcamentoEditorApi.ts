import type {
  OpcaoMaterial,
  OrcamentoEditorPayload,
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
