<script setup lang="ts">
import { Flame, Medal } from 'lucide-vue-next'
import AppleActivityRing from '@/components/apple/AppleActivityRing.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleCard from '@/components/apple/AppleCard.vue'

export interface PodiumEntry {
  id: number
  posicao: number
  title: string
  primaryName: string
  secondaryName?: string
  subtitle: string
  eficiencia: number
  capotinhosDados: number
}

defineProps<{
  entries: PodiumEntry[]
}>()

const emit = defineEmits<{
  select: [id: number]
}>()

const MEDAL_LABELS: Record<number, { label: string; color: string; bg: string }> = {
  1: { label: '1º Lugar', color: 'var(--apple-yellow-text)', bg: 'var(--apple-yellow-soft)' },
  2: { label: '2º Lugar', color: 'var(--label-secondary)', bg: 'var(--fill-tertiary)' },
  3: { label: '3º Lugar', color: 'var(--apple-orange-text)', bg: 'var(--apple-orange-soft)' },
}
</script>

<template>
  <div v-if="entries.length" class="podium-grid">
    <AppleCard
      v-for="entry in entries"
      :key="entry.id"
      interactive
      padding="md"
      class="podium-card"
      :class="`podium-card--pos-${entry.posicao}`"
      @click="emit('select', entry.id)"
    >
      <div class="podium-card__top">
        <span
          class="apple-pill"
          :style="{
            color: MEDAL_LABELS[entry.posicao]?.color,
            background: MEDAL_LABELS[entry.posicao]?.bg,
          }"
        >
          <Medal :size="13" :stroke-width="2.4" />
          {{ MEDAL_LABELS[entry.posicao]?.label || `${entry.posicao}º` }}
        </span>
        <span
          v-if="entry.capotinhosDados > 0"
          class="apple-pill apple-pill-orange"
          title="Capotinhos dados"
        >
          <Flame :size="12" />
          {{ entry.capotinhosDados }}
        </span>
      </div>

      <div class="podium-card__body">
        <div class="podium-card__identity">
          <AppleAvatar
            :name="entry.primaryName"
            :secondary-name="entry.secondaryName"
            size="lg"
          />
          <div class="podium-card__text">
            <div class="text-headline podium-card__name">{{ entry.title }}</div>
            <div class="text-footnote podium-card__sub">{{ entry.subtitle }}</div>
          </div>
        </div>
        <AppleActivityRing :value="entry.eficiencia" :size="52" :stroke-width="5" />
      </div>
    </AppleCard>
  </div>
</template>

<style scoped>
.podium-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 720px) {
  .podium-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.podium-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.podium-card--pos-1 {
  background: linear-gradient(
    145deg,
    var(--bg-grouped-secondary),
    var(--bg-grouped-secondary) 60%,
    var(--apple-yellow-soft)
  );
}

.podium-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.podium-card__body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.podium-card__identity {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.podium-card__text {
  min-width: 0;
}

.podium-card__name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.podium-card__sub {
  color: var(--label-secondary);
  margin-top: 2px;
}
</style>
