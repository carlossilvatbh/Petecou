import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type {
  CategoriaOption,
  MultiPremiadoItem,
  Premiacao,
  PremiacoesAnoBucket,
} from '@/types'

export const useAwardsStore = defineStore('awards', () => {
  const premiacoes = ref<Premiacao[]>([])
  const porAno = ref<PremiacoesAnoBucket[]>([])
  const multiPremiados = ref<MultiPremiadoItem[]>([])
  const anosDisponiveis = ref<number[]>([])
  const categorias = ref<CategoriaOption[]>([
    { value: 'juninho', label: 'Juninho' },
    { value: 'mane', label: 'Mané' },
    { value: 'pior_do_ano', label: 'Pior do Ano' },
  ])
  const loading = ref(false)

  const filterAno = ref<number | 'todos'>('todos')
  const filterCategoria = ref<string>('')

  async function fetchAwards() {
    loading.value = true
    try {
      const res = await api.getPremiacoes({
        ano: filterAno.value,
        categoria: filterCategoria.value,
      })
      premiacoes.value = res.premiacoes
      porAno.value = res.por_ano
      multiPremiados.value = res.multi_premiados
      anosDisponiveis.value = res.anos_disponiveis
      if (res.categorias?.length) {
        categorias.value = res.categorias
      }
    } finally {
      loading.value = false
    }
  }

  async function createAward(payload: {
    ano: number
    categoria: string
    jogador_id: number
    descricao: string
  }) {
    const res = await api.createPremiacao(payload)
    await fetchAwards()
    return res
  }

  async function updateAward(
    id: number,
    payload: Partial<{
      ano: number
      categoria: string
      jogador_id: number
      descricao: string
    }>,
  ) {
    const res = await api.updatePremiacao(id, payload)
    await fetchAwards()
    return res
  }

  async function deleteAward(id: number) {
    const res = await api.deletePremiacao(id)
    await fetchAwards()
    return res
  }

  return {
    premiacoes,
    porAno,
    multiPremiados,
    anosDisponiveis,
    categorias,
    loading,
    filterAno,
    filterCategoria,
    fetchAwards,
    createAward,
    updateAward,
    deleteAward,
  }
})
