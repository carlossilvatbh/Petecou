import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type { Dupla, Jogador, Partida } from '@/types'

export const useMatchesStore = defineStore('matches', () => {
  const partidas = ref<Partida[]>([])
  const total = ref(0)
  const hasMore = ref(false)
  const loading = ref(false)
  const loadingMore = ref(false)
  const anosDisponiveis = ref<number[]>([new Date().getFullYear()])

  const duplas = ref<Dupla[]>([])
  const jogadores = ref<Jogador[]>([])

  const filterAno = ref<number | 'todos'>('todos')
  const filterTrimestre = ref<string>('')
  const filterJogadorId = ref<number | null>(null)
  const filterCapotinho = ref(false)
  const filterVaiADois = ref(false)

  async function fetchPartidas(append = false) {
    if (append) {
      loadingMore.value = true
    } else {
      loading.value = true
    }

    try {
      const offset = append ? partidas.value.length : 0
      const res = await api.getPartidas({
        ano: filterAno.value,
        trimestre: filterTrimestre.value,
        jogador_id: filterJogadorId.value,
        capotinho: filterCapotinho.value || undefined,
        vai_a_dois: filterVaiADois.value || undefined,
        limit: 40,
        offset,
      })
      partidas.value = append ? [...partidas.value, ...res.partidas] : res.partidas
      total.value = res.total
      hasMore.value = res.has_more
      if (res.anos_disponiveis?.length) {
        anosDisponiveis.value = res.anos_disponiveis
      }
    } finally {
      loading.value = false
      loadingMore.value = false
    }
  }

  async function fetchDuplasAndJogadores(force = false) {
    if (!force && duplas.value.length > 0 && jogadores.value.length > 0) return
    const [dRes, jRes] = await Promise.all([api.getDuplas(), api.getJogadores()])
    duplas.value = dRes.duplas
    jogadores.value = jRes.jogadores
  }

  async function createDupla(jogador1Id: number, jogador2Id: number) {
    const res = await api.createDupla(jogador1Id, jogador2Id)
    const exists = duplas.value.some((d) => d.id === res.dupla.id)
    if (!exists) {
      duplas.value = [...duplas.value, res.dupla].sort((a, b) =>
        a.nome.localeCompare(b.nome, 'pt-BR'),
      )
    }
    return res
  }

  async function createPartida(payload: {
    dupla1: number
    dupla2: number
    pontos_dupla1: number
    pontos_dupla2: number
    vai_a_dois?: boolean
    data?: string
  }) {
    const res = await api.createPartida(payload)
    partidas.value = [res.partida, ...partidas.value]
    total.value += 1
    return res
  }

  return {
    partidas,
    total,
    hasMore,
    loading,
    loadingMore,
    anosDisponiveis,
    duplas,
    jogadores,
    filterAno,
    filterTrimestre,
    filterJogadorId,
    filterCapotinho,
    filterVaiADois,
    fetchPartidas,
    fetchDuplasAndJogadores,
    createDupla,
    createPartida,
  }
})
