export interface Jogador {
  id: number
  nome: string
}

export interface Dupla {
  id: number
  nome: string
  jogadores: Jogador[]
}

export interface Partida {
  id: number
  data: string
  dupla1: Dupla
  dupla2: Dupla
  pontos_dupla1: number
  pontos_dupla2: number
  vai_a_dois: boolean
  vencedor_id: number
  perdedor_id: number
  tem_capotinho: boolean
  dupla_capotinho_id: number | null
}

export type CategoriaPremiacao = 'juninho' | 'mane' | 'pior_do_ano'

export interface Premiacao {
  id: number
  ano: number
  categoria: CategoriaPremiacao
  categoria_label: string
  jogador: Jogador
  descricao: string
  criado_em: string | null
}

export interface PremiacoesAnoBucket {
  ano: number
  categorias: Record<CategoriaPremiacao, Premiacao[]>
}

export interface MultiPremiadoItem {
  jogador: Jogador
  total: number
  juninho: number
  mane: number
  pior_do_ano: number
}

export interface CategoriaOption {
  value: CategoriaPremiacao
  label: string
}

export interface PremiacoesResponse {
  premiacoes: Premiacao[]
  por_ano: PremiacoesAnoBucket[]
  multi_premiados: MultiPremiadoItem[]
  anos_disponiveis: number[]
  categorias: CategoriaOption[]
}

export interface AuthUser {
  id: number
  username: string
  first_name: string
  last_name: string
  email: string
  is_staff: boolean
  jogador: Jogador | null
}

export interface AuthMeResponse {
  authenticated: boolean
  user: AuthUser | null
}

export interface RankingIndividualItem {
  posicao: number
  jogador: Jogador
  partidas: number
  pontos: number
  vitorias: number
  derrotas: number
  media_pontos: number
  eficiencia: number
  capotinhos_dados: number
  capotinhos_tomados: number
}

export interface RankingDuplaItem {
  posicao: number
  dupla: Dupla
  partidas: number
  vitorias: number
  derrotas: number
  eficiencia: number
  capotinhos_dados: number
  capotinhos_tomados: number
}

export interface DashboardResponse {
  ano: number | 'todos'
  anos_disponiveis: number[]
  trimestre_atual: number
  kpis: {
    total_partidas: number
    total_jogadores_ativos: number
    total_duplas_ativas: number
    total_capotinhos: number
  }
  lider_individual: {
    jogador: Jogador
    partidas: number
    vitorias: number
    pontos: number
    media_pontos: number
    eficiencia: number
    capotinhos_dados: number
  } | null
  lider_dupla: {
    dupla: Dupla
    partidas: number
    vitorias: number
    eficiencia: number
    capotinhos_dados: number
  } | null
  ultimas_partidas: Partida[]
  ultimo_ano_premiacoes: number | null
  ultimas_premiacoes: Premiacao[]
}

export interface JogadorStatsResponse {
  jogador: Jogador
  ano: number | 'todos'
  trimestre: string
  stats: {
    partidas: number
    pontos: number
    vitorias: number
    derrotas: number
    media_pontos: number
    eficiencia: number
    capotinhos_dados: number
    capotinhos_tomados: number
  }
  parceiros: Array<{
    jogador: Jogador
    partidas: number
    vitorias: number
    eficiencia: number
  }>
  ultimas_partidas: Partida[]
  premiacoes: Premiacao[]
}

export interface DuplaStatsResponse {
  dupla: Dupla
  ano: number | 'todos'
  trimestre: string
  stats: {
    partidas: number
    vitorias: number
    derrotas: number
    eficiencia: number
    capotinhos_dados: number
    capotinhos_tomados: number
  }
  ultimas_partidas: Partida[]
}

export type ThemePreference = 'system' | 'light' | 'dark'
