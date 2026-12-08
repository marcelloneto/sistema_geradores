import type {
  ContextoProcessosItem,
  ModeloRota,
  ModoFornecimento,
  PayloadEtapaRota,
  PayloadNovoModeloRota,
  PayloadNovoProcessoCatalogo,
  ProcessoCatalogo,
  ProcessosUrls,
  TipoItemProjeto,
} from './types'

interface RespostaApiBase {
  success: boolean
  error?: string
  mensagem?: string
}

interface RespostaContexto extends RespostaApiBase {
  data?: ContextoProcessosItem
}

interface RespostaModelo extends RespostaApiBase {
  modelo?: ModeloRota
}

interface RespostaProcesso extends RespostaApiBase {
  processo?: ProcessoCatalogo
}

async function fetchJson<T extends RespostaApiBase>(
  url: string,
  options: RequestInit = {},
): Promise<T> {
  const resp = await fetch(url, {
    credentials: 'same-origin',
    ...options,
    headers: {
      Accept: 'application/json',
      'X-Requested-With': 'XMLHttpRequest',
      ...(options.headers || {}),
    },
  })
  let json: T
  try {
    json = (await resp.json()) as T
  } catch {
    throw new Error('Resposta inválida recebida do servidor.')
  }
  if (!resp.ok || !json.success) {
    throw new Error(json.error || `Erro na operação (HTTP ${resp.status}).`)
  }
  return json
}

export async function carregarProcessosItem(url: string): Promise<ContextoProcessosItem> {
  const res = await fetchJson<RespostaContexto>(url)
  if (!res.data) throw new Error('Dados de processos não retornados.')
  return res.data
}

export async function salvarConfigRota(
  urls: ProcessosUrls,
  csrfToken: string,
  payload: {
    modo_fornecimento: ModoFornecimento
    tipo_item_projeto: TipoItemProjeto
    quantidade_referencia: number
    observacoes: string
    ordem_servico_id?: number
  },
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(urls.config, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(payload),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Configuração salva.' }
}

export async function criarEtapaRota(
  urls: ProcessosUrls,
  csrfToken: string,
  payload: PayloadEtapaRota,
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(urls.etapaCriar, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(payload),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Etapa adicionada.' }
}

export async function atualizarEtapaRota(
  urls: ProcessosUrls,
  csrfToken: string,
  etapaId: number,
  payload: Partial<PayloadEtapaRota>,
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(`${urls.etapaBase}${etapaId}/atualizar/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(payload),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Etapa atualizada.' }
}

export async function removerEtapaRota(
  urls: ProcessosUrls,
  csrfToken: string,
  etapaId: number,
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(`${urls.etapaBase}${etapaId}/remover/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify({}),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Etapa removida.' }
}

export async function reordenarEtapasRota(
  urls: ProcessosUrls,
  csrfToken: string,
  etapaIds: number[],
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(urls.reordenar, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify({ etapa_ids: etapaIds }),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Ordem atualizada.' }
}

export async function aplicarModeloRota(
  urls: ProcessosUrls,
  csrfToken: string,
  modeloId: number,
  substituir: boolean,
): Promise<{ data: ContextoProcessosItem; mensagem: string }> {
  const res = await fetchJson<RespostaContexto>(urls.aplicarModelo, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify({ modelo_id: modeloId, substituir }),
  })
  return { data: res.data!, mensagem: res.mensagem || 'Modelo aplicado.' }
}

export async function criarModeloRota(
  urls: ProcessosUrls,
  csrfToken: string,
  payload: PayloadNovoModeloRota,
): Promise<{ modelo: ModeloRota; mensagem: string }> {
  const res = await fetchJson<RespostaModelo>(urls.modeloCriar, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(payload),
  })
  return { modelo: res.modelo!, mensagem: res.mensagem || 'Modelo criado.' }
}

export async function criarProcessoCatalogo(
  urls: ProcessosUrls,
  csrfToken: string,
  payload: PayloadNovoProcessoCatalogo,
): Promise<{ processo: ProcessoCatalogo; mensagem: string }> {
  const res = await fetchJson<RespostaProcesso>(urls.catalogoCriar, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
    body: JSON.stringify(payload),
  })
  return { processo: res.processo!, mensagem: res.mensagem || 'Processo cadastrado.' }
}
