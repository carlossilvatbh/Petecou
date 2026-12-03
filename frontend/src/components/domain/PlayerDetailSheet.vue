<script setup lang="ts">
import { ref, watch } from 'vue'
import { Award, Flame, Trophy } from 'lucide-vue-next'
import AppleActivityRing from '@/components/apple/AppleActivityRing.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleGroupedList from '@/components/apple/AppleGroupedList.vue'
import AppleListRow from '@/components/apple/AppleListRow.vue'
import AppleSheet from '@/components/apple/AppleSheet.vue'
import MatchScoreCard from '@/components/domain/MatchScoreCard.vue'
import { api } from '@/services/api'
import { useUiStore } from '@/stores/ui'
import type { JogadorStatsResponse } from '@/types'
import { AWARD_META, efficiencyClass } from '@/utils/formatters'

const ui = useUiStore()
const loading = ref(false)
const data = ref<JogadorStatsResponse | null>(null)

watch(
  () => ui.selectedPlayerId,
  async (id) => {
    if (!id) {
      data.value = null
      return
    }
    loading.value = true
    try {
      data.value = await api.getJogadorStats(id)
    } catch {
      ui.showToast('Erro ao carregar estatísticas do jogador', 'error')
      ui.selectedPlayerId = null
    } finally {
      loading.value = false
    }
  },
)
</script>

<template>
  <AppleSheet
    :open="Boolean(ui.selectedPlayerId)"
    :title="data?.jogador.nome || 'Jogador'"
    subtitle="Histórico completo da carreira"
    width="lg"
    @close="ui.selectedPlayerId = null"
  >
    <div v-if="loading" class="detail-loading text-subheadline">
      Carregando estatísticas...
    </div>

    <template v-else-if="data">
      <div class="detail-hero">
        <div class="detail-hero__left">
          <AppleAvatar :name="data.jogador.nome" size="xl" />
          <div>
            <div class="text-title-2">{{ data.jogador.nome }}</div>
            <div class="text-footnote detail-hero__sub">
              {{ data.stats.partidas }} partidas · {{ data.stats.vitorias }} vitórias
            </div>
          </div>
        </div>
        <AppleActivityRing :value="data.stats.eficiencia" :size="62" :stroke-width="6" />
      </div>

      <div class="detail-kpis">
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Pontos</span>
          <span class="text-title-2 num-rounded">{{ data.stats.pontos }}</span>
        </AppleCard>
        <AppleCard padding="sm" class="detail-kpi">
          <span class="text-caption-1 detail-kpi__label">Média</span>
          <span class="text-title-2 num-rounded">{{ data.stats.media_pontos.toFixed(1) }}</span>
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

      <!-- Premiações históricas do jogador -->
      <AppleGroupedList
        v-if="data.premiacoes.length"
        header="Premiações Recebidas"
      >
        <AppleListRow v-for="pr in data.premiacoes" :key="pr.id">
          <template #leading>
            <Award :size="18" :style="{ color: AWARD_META[pr.categoria].accentVar }" />
          </template>
          <div>
            <div class="text-subheadline detail-row-title">
              {{ pr.ano }} · {{ pr.categoria_label }}
            </div>
            <div v-if="pr.descricao" class="text-footnote detail-row-sub">
              {{ pr.descricao }}
            </div>
          </div>
          <template #trailing>
            <span class="apple-pill" :class="AWARD_META[pr.categoria].pillClass">
              {{ pr.ano }}
            </span>
          </template>
        </AppleListRow>
      </AppleGroupedList>

      <!-- Parceiros frequentes -->
      <AppleGroupedList v-if="data.parceiros.length" header="Parceiros na Quadra">
        <AppleListRow v-for="p in data.parceiros.slice(0, 6)" :key="p.jogador.id">
          <template #leading>
            <AppleAvatar :name="p.jogador.nome" size="sm" />
          </template>
          <div>
            <div class="text-subheadline detail-row-title">{{ p.jogador.nome }}</div>
            <div class="text-footnote detail-row-sub">
              {{ p.vitorias }}/{{ p.partidas }} vitórias
            </div>
          </div>
          <template #trailing>
            <span class="apple-pill num-rounded" :class="efficiencyClass(p.eficiencia)">
              {{ p.eficiencia.toFixed(0) }}%
            </span>
          </template>
        </AppleListRow>
      </AppleGroupedList>

      <!-- Últimas partidas -->
      <div v-if="data.ultimas_partidas.length" class="detail-matches">
        <div class="detail-section-title text-footnote">
          <Trophy :size="14" />
          <span>Últimas Partidas</span>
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
        Nenhuma partida registrada para este jogador ainda.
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

.detail-row-title {
  font-weight: 600;
}

.detail-row-sub {
  color: var(--label-secondary);
  margin-top: 2px;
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
