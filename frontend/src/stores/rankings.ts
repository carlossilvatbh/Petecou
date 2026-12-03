import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type {
  DashboardResponse,
  RankingDuplaItem,
  RankingIndividualItem,
} from '@/types'

export const useRankingsStore = defineStore('rankings', () => {
  const currentYear = new Date().getFullYear()

  const dashboard = ref<DashboardResponse | null>(null)
  const dashboardLoading = ref(false)

  const individual = ref<RankingIndividualItem[]>([])
  const individualTotal = ref(0)
  const individualLoading = ref(false)
  const indAno = ref<number | 'todos'>(currentYear)
  const indTrimestre = ref<string>('')
  const indMinPartidas = ref<number>(3)

  const duplas = ref<RankingDuplaItem[]>([])
  const duplasTotal = ref(0)
  const duplasLoading = ref(false)
  const dupAno = ref<number | 'todos'>(currentYear)
  const dupTrimestre = ref<string>('')
  const dupMinPartidas = ref<number>(2)

  const anosDisponiveis = ref<number[]>([currentYear])

  async function fetchDashboard(ano?: number | 'todos') {
    dashboardLoading.value = true
    try {
      const res = await api.getDashboard(ano)
      dashboard.value = res
      if (res.anos_disponiveis?.length) {
        anosDisponiveis.value = res.anos_disponiveis
      }
    } finally {
      dashboardLoading.value = false
    }
  }

  async function fetchIndividual() {
    individualLoading.value = true
    try {
      const res = await api.getRankingIndividual({
        ano: indAno.value,
        trimestre: indTrimestre.value,
        min_partidas: indMinPartidas.value,
      })
      individual.value = res.ranking
      individualTotal.value = res.total
      if (res.anos_disponiveis?.length) {
        anosDisponiveis.value = res.anos_disponiveis
      }
    } finally {
      individualLoading.value = false
    }
  }

  async function fetchDuplas() {
    duplasLoading.value = true
    try {
      const res = await api.getRankingDuplas({
        ano: dupAno.value,
        trimestre: dupTrimestre.value,
        min_partidas: dupMinPartidas.value,
      })
      duplas.value = res.ranking
      duplasTotal.value = res.total
      if (res.anos_disponiveis?.length) {
        anosDisponiveis.value = res.anos_disponiveis
      }
    } finally {
      duplasLoading.value = false
    }
  }

  async function refreshAll() {
    await Promise.allSettled([fetchDashboard(), fetchIndividual(), fetchDuplas()])
  }

  return {
    dashboard,
    dashboardLoading,
    individual,
    individualTotal,
    individualLoading,
    indAno,
    indTrimestre,
    indMinPartidas,
    duplas,
    duplasTotal,
    duplasLoading,
    dupAno,
    dupTrimestre,
    dupMinPartidas,
    anosDisponiveis,
    fetchDashboard,
    fetchIndividual,
    fetchDuplas,
    refreshAll,
  }
})
