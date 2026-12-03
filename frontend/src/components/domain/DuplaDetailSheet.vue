<script setup lang="ts">
import { ref, watch } from 'vue'
import { Flame, Trophy } from 'lucide-vue-next'
import AppleActivityRing from '@/components/apple/AppleActivityRing.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleSheet from '@/components/apple/AppleSheet.vue'
import MatchScoreCard from '@/components/domain/MatchScoreCard.vue'
import { api } from '@/services/api'
import { useUiStore } from '@/stores/ui'
import type { DuplaStatsResponse } from '@/types'

const ui = useUiStore()
const loading = ref(false)
const data = ref<DuplaStatsResponse | null>(null)

watch(
  () => ui.selectedDuplaId,
  async (id) => {
    if (!id) {
      data.value = null
      return
    }
    loading.value = true
    try {
      data.value = await api.getDuplaStats(id)
    } catch {
      ui.showToast('Erro ao carregar estatísticas da dupla', 'error')
      ui.selectedDuplaId = null
    } finally {
      loading.value = false
    }
  },
)
</script>

<template>
  <AppleSheet
    :open="Boolean(ui.selectedDuplaId)"
    :title="data?.dupla.nome || 'Dupla'"
    subtitle="Retrospecto conjunto"
    width="lg"
    @close="ui.selectedDuplaId = null"
  >
    <div v-if="loading" class="detail-loading text-subheadline">
      Carregando estatísticas...
    </div>

    <template v-else-if="data">
      <div class="detail-hero">
        <div class="detail-hero__left">
          <AppleAvatar
            :name="data.dupla.jogadores[0]?.nome || data.dupla.nome"
            :secondary-name="data.dupla.jogadores[1]?.nome"
            size="xl"
          />
          <div>
            <div class="text-title-2">{{ data.dupla.nome }}</div>
            <div class="text-footnote detail-hero__sub">
              {{ data.stats.partidas }} jogos juntos
            </div>
            <div class="detail-players-chips">
              <button
                v-for="j in data.dupla.jogadores"
                :key="j.id"
                type="button"
                class="apple-pill apple-pill-blue tactile"
                @click="ui.openPlayerDetail(j.id)"
              >
                Ver {{ j.nome }}
              </button>
            </div>
          </div>
        </div>
        <AppleActivityRing :value="data.stats.eficiencia" :size="62" :stroke-width="6" />
      </div>

      <div class="detail-kpis">
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Vitórias</span>
          <span class="text-title-2 num-rounded">{{ data.stats.vitorias }}</span>
        </AppleCard>
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Derrotas</span>
          <span class="text-title-2 num-rounded">{{ data.stats.derrotas }}</span>
        </AppleCard>
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Capotinhos +</span>
          <span class="text-title-2 num-rounded detail-kpi__green">
            {{ data.stats.capotinhos_dados }}
          </span>
        </AppleCard>
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Tomados −</span>
          <span class="text-title-2 num-rounded detail-kpi__red">
            {{ data.stats.capotinhos_tomados }}
          </span>
        </AppleCard>
      </div>

      <div v-if="data.ultimas_partidas.length" class="detail-matches">
        <div class="detail-section-title text-footnote">
          <Trophy :size="14" />
          <span>Últimos Jogos da Dupla</span>
        </div>
        <div class="detail-matches__list">
          <MatchScoreCard
            v-for="m in data.ultimas_partidas"
            :key="m.id"
            :partida="m"
          />
        </div>
      </div>

      <div v-else class="detail-empty text-footnote">
        <Flame :size="16" />
        Nenhuma partida registrada para esta dupla ainda.
      </div>
    </template>
  </AppleSheet>
</template>

<style scoped>
.detail-loading,
.detail-empty {
  padding: 28px 12px;
  text-align: center;
  color: var(--label-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.detail-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.detail-hero__left {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.detail-hero__sub {
  color: var(--label-secondary);
  margin-top: 2px;
}

.detail-players-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.detail-kpis {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

@media (min-width: 540px) {
  .detail-kpis {
    grid-template-columns: repeat(4, 1fr);
  }
}

.detail-kpi {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-kpi__label {
  color: var(--label-secondary);
}

.detail-kpi__green {
  color: var(--apple-green-text);
}

.detail-kpi__red {
  color: var(--apple-red-text);
}

.detail-section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 0 4px 8px;
  color: var(--label-secondary);
  text-transform: uppercase;
  letter-spacing: 0.4px;
  font-weight: 600;
}

.detail-matches__list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
</style>
