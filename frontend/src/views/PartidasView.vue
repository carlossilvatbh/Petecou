<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { CalendarDays, Plus } from 'lucide-vue-next'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleNavigationBar from '@/components/apple/AppleNavigationBar.vue'
import AppleSegmentedControl from '@/components/apple/AppleSegmentedControl.vue'
import MatchScoreCard from '@/components/domain/MatchScoreCard.vue'
import { useMatchesStore } from '@/stores/matches'
import { useUiStore } from '@/stores/ui'
import type { Partida } from '@/types'
import { formatFullDate } from '@/utils/formatters'

const matches = useMatchesStore()
const ui = useUiStore()

const filterMode = computed({
  get: () => {
    if (matches.filterCapotinho) return 'capotinho'
    if (matches.filterVaiADois) return 'vai_a_dois'
    return 'all'
  },
  set: (v: string) => {
    matches.filterCapotinho = v === 'capotinho'
    matches.filterVaiADois = v === 'vai_a_dois'
  },
})

const modeOptions = [
  { value: 'all', label: 'Todas' },
  { value: 'capotinho', label: 'Capotinhos' },
  { value: 'vai_a_dois', label: 'Vai a 2' },
]

onMounted(async () => {
  await Promise.all([matches.fetchDuplasAndJogadores(), matches.fetchPartidas()])
})

watch(
  [
    () => matches.filterAno,
    () => matches.filterTrimestre,
    () => matches.filterJogadorId,
    () => matches.filterCapotinho,
    () => matches.filterVaiADois,
  ],
  () => {
    void matches.fetchPartidas(false)
  },
)

const groupedByDate = computed(() => {
  const groups: Array<{ date: string; label: string; items: Partida[] }> = []
  for (const p of matches.partidas) {
    const last = groups[groups.length - 1]
    if (last && last.date === p.data) {
      last.items.push(p)
    } else {
      groups.push({ date: p.data, label: formatFullDate(p.data), items: [p] })
    }
  }
  return groups
})

function onAnoChange(e: Event) {
  const val = (e.target as HTMLSelectElement).value
  matches.filterAno = val === 'todos' ? 'todos' : Number(val)
}

function onJogadorChange(e: Event) {
  const val = (e.target as HTMLSelectElement).value
  matches.filterJogadorId = val ? Number(val) : null
}
</script>

<template>
  <div class="page-wrap">
    <AppleNavigationBar
      title="Partidas"
      :subtitle="`${matches.total} jogos registrados`"
      @open-match-sheet="ui.matchSheetOpen = true"
      @open-account="ui.accountSheetOpen = true"
    >
      <template #header-extra>
        <AppleButton size="sm" variant="tinted" @click="ui.matchSheetOpen = true">
          <Plus :size="15" /> Novo Placar
        </AppleButton>
      </template>
    </AppleNavigationBar>

    <main class="page-content">
      <AppleCard padding="sm" class="filters-bar">
        <AppleSegmentedControl
          v-model="filterMode"
          :options="modeOptions"
          aria-label="Filtrar partidas"
        />
        <div class="filters-bar__selects">
          <select
            :value="matches.filterAno"
            aria-label="Ano"
            class="apple-filter-select text-footnote"
            @change="onAnoChange"
          >
            <option value="todos">Todos os anos</option>
            <option v-for="y in matches.anosDisponiveis" :key="y" :value="y">
              {{ y }}
            </option>
          </select>

          <select
            v-model="matches.filterTrimestre"
            aria-label="Trimestre"
            class="apple-filter-select text-footnote"
          >
            <option value="">Todos os trimestres</option>
            <option value="1">1º Trimestre</option>
            <option value="2">2º Trimestre</option>
            <option value="3">3º Trimestre</option>
            <option value="4">4º Trimestre</option>
          </select>

          <select
            :value="matches.filterJogadorId ?? ''"
            aria-label="Jogador"
            class="apple-filter-select text-footnote"
            @change="onJogadorChange"
          >
            <option value="">Todos jogadores</option>
            <option v-for="j in matches.jogadores" :key="j.id" :value="j.id">
              {{ j.nome }}
            </option>
          </select>
        </div>
      </AppleCard>

      <AppleCard v-if="matches.loading && !matches.partidas.length" padding="lg">
        <p class="empty-msg text-subheadline">Carregando histórico de partidas...</p>
      </AppleCard>

      <AppleCard v-else-if="!groupedByDate.length" padding="lg">
        <div class="empty-box">
          <CalendarDays :size="28" class="empty-box__icon" />
          <div class="text-headline">Nenhuma partida encontrada</div>
          <p class="text-footnote empty-box__sub">
            Tente limpar os filtros ou registrar uma nova partida.
          </p>
        </div>
      </AppleCard>

      <div v-else class="timeline">
        <section v-for="group in groupedByDate" :key="group.date" class="timeline-group">
          <h2 class="timeline-group__date text-footnote">{{ group.label }}</h2>
          <div class="timeline-group__grid">
            <MatchScoreCard
              v-for="m in group.items"
              :key="m.id"
              :partida="m"
              :show-date="false"
            />
          </div>
        </section>

        <div v-if="matches.hasMore" class="load-more">
          <AppleButton
            variant="gray"
            :loading="matches.loadingMore"
            @click="matches.fetchPartidas(true)"
          >
            Carregar mais partidas
          </AppleButton>
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
.page-content {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: 0 16px 32px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

@media (min-width: 1024px) {
  .page-content {
    padding: 0 28px 40px;
  }
}

.filters-bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

@media (min-width: 820px) {
  .filters-bar {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }
}

.filters-bar__selects {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.apple-filter-select {
  height: 36px;
  padding: 0 10px;
  border: none;
  border-radius: 10px;
  background: var(--fill-tertiary);
  font-weight: 500;
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.timeline-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.timeline-group__date {
  text-transform: uppercase;
  letter-spacing: 0.4px;
  color: var(--label-secondary);
  font-weight: 600;
  padding-left: 4px;
}

.timeline-group__grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
}

@media (min-width: 720px) {
  .timeline-group__grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.load-more {
  display: flex;
  justify-content: center;
  padding-top: 4px;
}

.empty-msg,
.empty-box {
  text-align: center;
  color: var(--label-secondary);
}

.empty-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 16px 8px;
}

.empty-box__icon {
  color: var(--label-tertiary);
  margin-bottom: 4px;
}

.empty-box__sub {
  color: var(--label-secondary);
}
</style>
