<script setup lang="ts">
import { Flame, Zap } from 'lucide-vue-next'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import { useUiStore } from '@/stores/ui'
import type { Dupla, Partida } from '@/types'
import { formatShortDate } from '@/utils/formatters'

withDefaults(
  defineProps<{
    partida: Partida
    showDate?: boolean
  }>(),
  {
    showDate: true,
  },
)

const ui = useUiStore()

function openDupla(dupla: Dupla) {
  ui.openDuplaDetail(dupla.id)
}
</script>

<template>
  <AppleCard padding="sm" class="match-card">
    <div class="match-card__meta">
      <span v-if="showDate" class="text-caption-1 match-card__date">
        {{ formatShortDate(partida.data) }}
      </span>
      <span v-else class="text-caption-1 match-card__date">Partida #{{ partida.id }}</span>
      <div class="match-card__badges">
        <span v-if="partida.vai_a_dois" class="apple-pill apple-pill-indigo">
          <Zap :size="12" :stroke-width="2.4" />
          Vai a 2
        </span>
        <span v-if="partida.tem_capotinho" class="apple-pill apple-pill-orange">
          <Flame :size="12" :stroke-width="2.4" />
          Capotinho
        </span>
      </div>
    </div>

    <div class="match-card__rows">
      <button
        type="button"
        class="match-card__team tactile"
        :class="{ 'is-winner': partida.vencedor_id === partida.dupla1.id }"
        @click="openDupla(partida.dupla1)"
      >
        <div class="match-card__team-info">
          <AppleAvatar
            :name="partida.dupla1.jogadores[0]?.nome || partida.dupla1.nome"
            :secondary-name="partida.dupla1.jogadores[1]?.nome"
            size="sm"
          />
          <span class="match-card__team-name text-subheadline">
            {{ partida.dupla1.nome }}
          </span>
          <span
            v-if="partida.dupla_capotinho_id === partida.dupla1.id"
            class="match-card__cap-tag text-caption-2"
          >
            Tomou
          </span>
        </div>
        <span class="match-card__score num-rounded">
          {{ partida.pontos_dupla1 }}
        </span>
      </button>

      <div class="match-card__divider hairline-bottom" />

      <button
        type="button"
        class="match-card__team tactile"
        :class="{ 'is-winner': partida.vencedor_id === partida.dupla2.id }"
        @click="openDupla(partida.dupla2)"
      >
        <div class="match-card__team-info">
          <AppleAvatar
            :name="partida.dupla2.jogadores[0]?.nome || partida.dupla2.nome"
            :secondary-name="partida.dupla2.jogadores[1]?.nome"
            size="sm"
          />
          <span class="match-card__team-name text-subheadline">
            {{ partida.dupla2.nome }}
          </span>
          <span
            v-if="partida.dupla_capotinho_id === partida.dupla2.id"
            class="match-card__cap-tag text-caption-2"
          >
            Tomou
          </span>
        </div>
        <span class="match-card__score num-rounded">
          {{ partida.pontos_dupla2 }}
        </span>
      </button>
    </div>
  </AppleCard>
</template>

<style scoped>
.match-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.match-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.match-card__date {
  color: var(--label-secondary);
}

.match-card__badges {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.match-card__rows {
  display: flex;
  flex-direction: column;
}

.match-card__team {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 6px 4px;
  border-radius: 10px;
  text-align: left;
}

.match-card__team:hover {
  background: var(--fill-quaternary);
}

.match-card__team-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.match-card__team-name {
  color: var(--label-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.match-card__team.is-winner .match-card__team-name {
  color: var(--label-primary);
  font-weight: 600;
}

.match-card__score {
  font-size: 20px;
  font-weight: 700;
  color: var(--label-secondary);
  min-width: 28px;
  text-align: right;
}

.match-card__team.is-winner .match-card__score {
  color: var(--label-primary);
}

.match-card__cap-tag {
  padding: 2px 6px;
  border-radius: var(--radius-pill);
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
  flex-shrink: 0;
}

.match-card__divider {
  margin: 2px 0 2px 44px;
}
</style>
