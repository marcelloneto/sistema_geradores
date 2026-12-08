import type { PcpInitialData } from './types'

function getCsrfToken(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : ''
}

async function postJson<T = { success: boolean; dados?: PcpInitialData; error?: string }>(
  url: string,
  payload: Record<string, unknown> = {}
): Promise<T> {
  const resp = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCsrfToken(),
      'X-Requested-With': 'XMLHttpRequest',
    },
    body: JSON.stringify(payload),
  })
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok || data.success === false) {
    throw new Error(data.error || `Erro na requisição (${resp.status}).`)
  }
  return data as T
}

export async function carregarPainelPcp(apiUrl: string): Promise<PcpInitialData> {
  const resp = await fetch(apiUrl, {
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  })
  const data = await resp.json().catch(() => ({}))
  if (!resp.ok || !data.success || !data.dados) {
    throw new Error(data.error || 'Falha ao atualizar o painel PCP.')
  }
  return data.dados as PcpInitialData
}

export async function programarEtapaPcp(
  etapaId: number,
  payload: Record<string, unknown>
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/etapas/${etapaId}/programar/`, payload)
  return data.dados!
}

export async function iniciarExecucaoPcp(
  etapaId: number,
  payload: {
    recurso_id?: number | null
    funcionario_id?: number | null
    quantidade_meta_execucao?: number | null
    tipo_evento?: string
    observacao?: string
  }
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/etapas/${etapaId}/iniciar/`, payload)
  return data.dados!
}

export async function pausarExecucaoPcp(
  etapaId: number,
  payload: {
    motivo?: string
    bloquear?: boolean
    quantidade_produzida?: number | null
    quantidade_refugo?: number | null
  }
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/etapas/${etapaId}/pausar/`, payload)
  return data.dados!
}

export async function concluirExecucaoPcp(
  etapaId: number,
  payload: {
    observacao?: string
    quantidade_produzida?: number | null
    quantidade_refugo?: number | null
  }
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/etapas/${etapaId}/concluir/`, payload)
  return data.dados!
}

export async function reabrirExecucaoPcp(etapaId: number): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/etapas/${etapaId}/reabrir/`, {})
  return data.dados!
}

export async function alterarStatusRecursoPcp(
  recursoId: number,
  payload: { status_operacional: string; observacoes?: string }
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/recursos/${recursoId}/status/`, payload)
  return data.dados!
}

export async function criarRecursoPcp(
  apiUrl: string,
  payload: Record<string, unknown>
): Promise<PcpInitialData> {
  const data = await postJson(apiUrl, payload)
  return data.dados!
}

export async function criarFuncionarioPcp(
  apiUrl: string,
  payload: Record<string, unknown>
): Promise<PcpInitialData> {
  const data = await postJson(apiUrl, payload)
  return data.dados!
}

export async function atualizarFuncionarioPcp(
  funcionarioId: number,
  payload: Record<string, unknown>
): Promise<PcpInitialData> {
  const data = await postJson(`/pcp/api/funcionarios/${funcionarioId}/atualizar/`, payload)
  return data.dados!
}
