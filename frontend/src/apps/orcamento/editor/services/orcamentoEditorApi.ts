import type {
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
): Promise<{ ok: true; data: SimulacaoOrcamentoResult } | { ok: false; erro: string }> {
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
      return { ok: false, erro: data.erro || "Erro ao calcular prévia do orçamento." };
    }
    return { ok: true, data: data as SimulacaoOrcamentoResult };
  } catch {
    return { ok: false, erro: "Falha de conexão ao simular o orçamento." };
  }
}

export async function salvarOrcamentoApi(
  url: string,
  payload: OrcamentoEditorPayload
): Promise<{ ok: true; data: SalvarOrcamentoResponse } | { ok: false; erro: string }> {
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
      return { ok: false, erro: data.erro || "Não foi possível salvar o orçamento." };
    }
    return { ok: true, data };
  } catch {
    return { ok: false, erro: "Erro de comunicação ao salvar o orçamento." };
  }
}
