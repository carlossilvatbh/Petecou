import type {
  AuthMeResponse,
  DashboardResponse,
  Dupla,
  DuplaStatsResponse,
  Jogador,
  JogadorStatsResponse,
  Partida,
  Premiacao,
  PremiacoesResponse,
  RankingDuplaItem,
  RankingIndividualItem,
} from '@/types'

export class ApiError extends Error {
  status: number
  code?: string
  data?: Record<string, unknown>

  constructor(message: string, status: number, data?: Record<string, unknown>) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = typeof data?.code === 'string' ? data.code : undefined
    this.data = data
  }
}

let unauthorizedHandler: (() => void) | null = null

export function setUnauthorizedHandler(handler: () => void) {
  unauthorizedHandler = handler
}

function getCookie(name: string): string {
  const cookies = document.cookie ? document.cookie.split('; ') : []
  for (const cookie of cookies) {
    const [key, ...rest] = cookie.split('=')
    if (key === name) {
      return decodeURIComponent(rest.join('='))
    }
  }
  return ''
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method || 'GET').toUpperCase()
  const headers = new Headers(options.headers || {})

  if (method !== 'GET' && method !== 'HEAD') {
    if (!headers.has('Content-Type') && options.body) {
      headers.set('Content-Type', 'application/json')
    }
    const csrfToken = getCookie('csrftoken')
    if (csrfToken) {
      headers.set('X-CSRFToken', csrfToken)
    }
  }

  const response = await fetch(url, {
    credentials: 'same-origin',
    ...options,
    method,
    headers,
  })

  const contentType = response.headers.get('content-type') || ''
  const isJson = contentType.includes('application/json')
  const payload = isJson ? ((await response.json()) as Record<string, unknown>) : {}

  if (!response.ok) {
    if (response.status === 401 && unauthorizedHandler) {
      unauthorizedHandler()
    }
    const msg =
      (typeof payload.error === 'string' && payload.error) ||
      (typeof payload.message === 'string' && payload.message) ||
      `Erro na requisição (${response.status}).`
    throw new ApiError(msg, response.status, payload)
  }

  return payload as T
}

function toQuery(params: Record<string, string | number | boolean | undefined | null>) {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') {
      sp.set(k, String(v))
    }
  }
  const qs = sp.toString()
  return qs ? `?${qs}` : ''
}

export const api = {
  // Auth OTT
  authMe: () => request<AuthMeResponse>('/api/auth/me/'),
  requestOtt: (email: string) =>
    request<{
      status: string
      message: string
      email?: string
      expiration_minutes?: number
      cooldown_seconds?: number
    }>('/api/auth/ott/request/', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  verifyOtt: (email: string, codigo: string) =>
    request<AuthMeResponse>('/api/auth/ott/verify/', {
      method: 'POST',
      body: JSON.stringify({ email, codigo }),
    }),
  inspectMagicLink: (token: string) =>
    request<{ valid: boolean; email: string | null }>(
      `/api/auth/ott/magic/${encodeURIComponent(token)}/`,
    ),
  consumeMagicLink: (token: string) =>
    request<AuthMeResponse>(`/api/auth/ott/magic/${encodeURIComponent(token)}/`, {
      method: 'POST',
    }),
  logout: () =>
    request<{ authenticated: boolean }>('/api/auth/logout/', {
      method: 'POST',
    }),

  // Dashboard & Rankings
  getDashboard: (ano?: number | 'todos') =>
    request<DashboardResponse>(`/api/dashboard/${toQuery({ ano })}`),
  getRankingIndividual: (params: {
    ano?: number | 'todos'
    trimestre?: string
    min_partidas?: number
  }) =>
    request<{
      ano: number | 'todos'
      trimestre: string
      partidas_minimas: number
      anos_disponiveis: number[]
      total: number
      ranking: RankingIndividualItem[]
    }>(`/api/rankings/individual/${toQuery(params)}`),
  getRankingDuplas: (params: {
    ano?: number | 'todos'
    trimestre?: string
    min_partidas?: number
  }) =>
    request<{
      ano: number | 'todos'
      trimestre: string
      partidas_minimas: number
      anos_disponiveis: number[]
      total: number
      ranking: RankingDuplaItem[]
    }>(`/api/rankings/duplas/${toQuery(params)}`),

  // Partidas, Duplas, Jogadores
  getPartidas: (params: {
    ano?: number | 'todos'
    trimestre?: string
    jogador_id?: number | null
    dupla_id?: number | null
    capotinho?: boolean
    vai_a_dois?: boolean
    limit?: number
    offset?: number
  }) =>
    request<{
      total: number
      limit: number
      offset: number
      has_more: boolean
      anos_disponiveis: number[]
      partidas: Partida[]
    }>(`/api/partidas/${toQuery(params)}`),
  createPartida: (payload: {
    dupla1: number
    dupla2: number
    pontos_dupla1: number
    pontos_dupla2: number
    vai_a_dois?: boolean
    data?: string
  }) =>
    request<{ partida: Partida; message: string }>('/api/partidas/', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getDuplas: () => request<{ duplas: Dupla[] }>('/api/duplas/'),
  createDupla: (jogador1_id: number, jogador2_id: number) =>
    request<{ dupla: Dupla; created: boolean; message: string }>('/api/duplas/', {
      method: 'POST',
      body: JSON.stringify({ jogador1_id, jogador2_id }),
    }),
  getJogadores: () => request<{ jogadores: Jogador[] }>('/api/jogadores/'),
  getJogadorStats: (id: number, params?: { ano?: number | 'todos'; trimestre?: string }) =>
    request<JogadorStatsResponse>(`/api/jogadores/${id}/stats/${toQuery(params || {})}`),
  getDuplaStats: (id: number, params?: { ano?: number | 'todos'; trimestre?: string }) =>
    request<DuplaStatsResponse>(`/api/duplas/${id}/stats/${toQuery(params || {})}`),

  // Premiações
  getPremiacoes: (params?: {
    ano?: number | 'todos'
    categoria?: string
    jogador_id?: number
  }) => request<PremiacoesResponse>(`/api/premiacoes/${toQuery(params || {})}`),
  createPremiacao: (payload: {
    ano: number
    categoria: string
    jogador_id: number
    descricao: string
  }) =>
    request<{ premiacao: Premiacao; message: string }>('/api/premiacoes/', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updatePremiacao: (
    id: number,
    payload: Partial<{
      ano: number
      categoria: string
      jogador_id: number
      descricao: string
    }>,
  ) =>
    request<{ premiacao: Premiacao; message: string }>(`/api/premiacoes/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deletePremiacao: (id: number) =>
    request<{ deleted: boolean; id: number }>(`/api/premiacoes/${id}/`, {
      method: 'DELETE',
    }),
}
