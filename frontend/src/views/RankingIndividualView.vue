<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ArrowUpDown, Flame, Trophy } from 'lucide-vue-next'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleGroupedList from '@/components/apple/AppleGroupedList.vue'
import AppleListRow from '@/components/apple/AppleListRow.vue'
import AppleNavigationBar from '@/components/apple/AppleNavigationBar.vue'
import AppleSearchField from '@/components/apple/AppleSearchField.vue'
import AppleSegmentedControl from '@/components/apple/AppleSegmentedControl.vue'
import AppleStepper from '@/components/apple/AppleStepper.vue'
import PodiumCards, { type PodiumEntry } from '@/components/domain/PodiumCards.vue'
import { useRankingsStore } from '@/stores/rankings'
import { useUiStore } from '@/stores/ui'
import { efficiencyClass } from '@/utils/formatters'

const rankings = useRankingsStore()
const ui = useUiStore()
const search = ref('')

type SortKey =
  | 'posicao'
  | 'partidas'
  | 'pontos'
  | 'vitorias'
  | 'media_pontos'
  | 'eficiencia'
  | 'capotinhos_dados'
const sortKey = ref<SortKey>('posicao')
const sortAsc = ref(true)

const quarterOptions = [
  { value: '', label: 'Ano' },
  { value: '1', label: '1ºT' },
  { value: '2', label: '2ºT' },
  { value: '3', label: '3ºT' },
  { value: '4', label: '4ºT' },
]

onMounted(() => {
  void rankings.fetchIndividual()
})

watch(
  [() => rankings.indAno, () => rankings.indTrimestre, () => rankings.indMinPartidas],
  () => {
    void rankings.fetchIndividual()
  },
)

const filteredList = computed(() => {
  const q = search.value.trim().toLowerCase()
  const base = q
    ? rankings.individual.filter((item) =>
        item.jogador.nome.toLowerCase().includes(q),
      )
    : rankings.individual

  if (sortKey.value === 'posicao' && sortAsc.value) return base

  return [...base].sort((a, b) => {
    const dir = sortAsc.value ? 1 : -1
    return (a[sortKey.value] - b[sortKey.value]) * dir
  })
})

const podiumEntries = computed<PodiumEntry[]>(() => {
  if (search.value.trim()) return []
  return rankings.individual.slice(0, 3).map((item) => ({
    id: item.jogador.id,
    posicao: item.posicao,
    title: item.jogador.nome,
    primaryName: item.jogador.nome,
    subtitle: `${item.vitorias}/${item.partidas} vit · ${item.media_pontos.toFixed(1)} pts/j`,
    eficiencia: item.eficiencia,
    capotinhosDados: item.capotinhos_dados,
  }))
})

function toggleSort(key: SortKey) {
  if (sortKey.value === key) {
    sortAsc.value = !sortAsc.value
  } else {
    sortKey.value = key
    sortAsc.value = key === 'posicao'
  }
}

function onAnoChange(e: Event) {
  const val = (e.target as HTMLSelectElement).value
  rankings.indAno = val === 'todos' ? 'todos' : Number(val)
}
</script>

<template>
  <div class="page-wrap">
    <AppleNavigationBar
      title="Ranking Individual"
      :subtitle="`${rankings.individualTotal} jogadores qualificados`"
      @open-match-sheet="ui.matchSheetOpen = true"
      @open-account="ui.accountSheetOpen = true"
    >
      <template #header-extra>
        <select
          :value="rankings.indAno"
          aria-label="Ano do ranking"
          class="filter-select text-footnote"
          @change="onAnoChange"
        >
          <option v-for="y in rankings.anosDisponiveis" :key="y" :value="y">
            {{ y }}
          </option>
          <option value="todos">Todos os anos</option>
        </select>
      </template>
    </AppleNavigationBar>

    <main class="page-content">
      <!-- Barra de filtros -->
      <AppleCard padding="sm" class="filters-bar">
        <AppleSegmentedControl
          v-model="rankings.indTrimestre"
          :options="quarterOptions"
          aria-label="Trimestre"
        />
        <div class="filters-bar__right">
          <AppleStepper
            v-model="rankings.indMinPartidas"
            :min="1"
            :max="50"
            label="Mín. jogos"
          />
          <div class="filters-bar__search">
            <AppleSearchField v-model="search" placeholder="Buscar jogador" />
          </div>
        </div>
      </AppleCard>

      <!-- Top 3 Pódio -->
      <PodiumCards
        :entries="podiumEntries"
        @select="ui.openPlayerDetail($event)"
      />

      <!-- Empty / Loading -->
      <AppleCard v-if="rankings.individualLoading && !rankings.individual.length" padding="lg">
        <p class="empty-msg text-subheadline">Carregando ranking individual...</p>
      </AppleCard>

      <AppleCard v-else-if="!filteredList.length" padding="lg">
        <div class="empty-box">
          <Trophy :size="28" class="empty-box__icon" />
          <div class="text-headline">Nenhum jogador encontrado</div>
          <p class="text-footnote empty-box__sub">
            Tente diminuir o mínimo de partidas ou escolher outro trimestre.
          </p>
        </div>
      </AppleCard>

      <template v-else>
        <!-- Desktop Table -->
        <AppleCard padding="none" class="desktop-table-card">
          <div class="table-scroll">
            <table class="apple-table">
              <thead>
                <tr>
                  <th>
                    <button type="button" class="th-sort" @click="toggleSort('posicao')">
                      # <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th>Jogador</th>
                  <th class="num">
                    <button type="button" class="th-sort" @click="toggleSort('partidas')">
                      Jogos <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th class="num">
                    <button type="button" class="th-sort" @click="toggleSort('vitorias')">
                      Vitórias <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th class="num">
                    <button type="button" class="th-sort" @click="toggleSort('pontos')">
                      Pontos <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th class="num">
                    <button type="button" class="th-sort" @click="toggleSort('media_pontos')">
                      Média <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th class="num">
                    <button type="button" class="th-sort" @click="toggleSort('eficiencia')">
                      Eficiência <ArrowUpDown :size="12" />
                    </button>
                  </th>
                  <th class="num">
                    <button
                      type="button"
                      class="th-sort"
                      @click="toggleSort('capotinhos_dados')"
                    >
                      Capotinhos <ArrowUpDown :size="12" />
                    </button>
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="item in filteredList"
                  :key="item.jogador.id"
                  class="apple-table__row"
                  @click="ui.openPlayerDetail(item.jogador.id)"
                >
                  <td class="num-rounded pos-cell">{{ item.posicao }}º</td>
                  <td>
                    <div class="player-cell">
                      <AppleAvatar :name="item.jogador.nome" size="sm" />
                      <span class="text-subheadline player-cell__name">
                        {{ item.jogador.nome }}
                      </span>
                    </div>
                  </td>
                  <td class="num num-rounded">{{ item.partidas }}</td>
                  <td class="num num-rounded">{{ item.vitorias }}</td>
                  <td class="num num-rounded">{{ item.pontos }}</td>
                  <td class="num num-rounded">{{ item.media_pontos.toFixed(2) }}</td>
                  <td class="num">
                    <span
                      class="apple-pill num-rounded"
                      :class="efficiencyClass(item.eficiencia)"
                    >
                      {{ item.eficiencia.toFixed(1) }}%
                    </span>
                  </td>
                  <td class="num">
                    <span class="cap-pair num-rounded">
                      <span class="cap-given">+{{ item.capotinhos_dados }}</span>
                      <span class="cap-sep">/</span>
                      <span class="cap-taken">−{{ item.capotinhos_tomados }}</span>
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </AppleCard>

        <!-- Mobile Inset Grouped List -->
        <div class="mobile-list-wrap">
          <AppleGroupedList
            header="Classificação Completa"
            footer="Toque em qualquer jogador para ver parceiros, histórico e premiações."
          >
            <AppleListRow
              v-for="item in filteredList"
              :key="item.jogador.id"
              clickable
              chevron
              @click="ui.openPlayerDetail(item.jogador.id)"
            >
              <template #leading>
                <span class="mobile-pos num-rounded">{{ item.posicao }}º</span>
                <AppleAvatar :name="item.jogador.nome" size="sm" />
              </template>
              <div>
                <div class="text-subheadline mobile-name">{{ item.jogador.nome }}</div>
                <div class="text-caption-1 mobile-sub">
                  {{ item.vitorias }}/{{ item.partidas }} vit · {{ item.media_pontos.toFixed(1) }} pts/j
                  <template v-if="item.capotinhos_dados || item.capotinhos_tomados">
                    · <Flame :size="11" class="inline-flame" /> +{{ item.capotinhos_dados }}/−{{
                      item.capotinhos_tomados
                    }}
                  </template>
                </div>
              </div>
              <template #trailing>
                <span
                  class="apple-pill num-rounded"
                  :class="efficiencyClass(item.eficiencia)"
                >
                  {{ item.eficiencia.toFixed(0) }}%
                </span>
              </template>
            </AppleListRow>
          </AppleGroupedList>
        </div>
      </template>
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

.filter-select {
  height: 34px;
  padding: 0 12px;
  border-radius: var(--radius-pill);
  border: none;
  background: var(--fill-tertiary);
  font-weight: 600;
}

.filters-bar {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

@media (min-width: 820px) {
  .filters-bar {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }
}

.filters-bar__right {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.filters-bar__search {
  flex: 1;
  min-width: 180px;
}

.desktop-table-card {
  display: none;
}

@media (min-width: 768px) {
  .desktop-table-card {
    display: block;
  }

  .mobile-list-wrap {
    display: none;
  }
}

.table-scroll {
  overflow-x: auto;
}

.apple-table {
  width: 100%;
  border-collapse: collapse;
}

.apple-table th {
  padding: 12px 16px;
  text-align: left;
  font-size: 12px;
  font-weight: 600;
  color: var(--label-secondary);
  text-transform: uppercase;
  letter-spacing: 0.3px;
  border-bottom: var(--hairline) solid var(--separator);
}

.apple-table th.num,
.apple-table td.num {
  text-align: right;
}

.th-sort {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: inherit;
  font-weight: inherit;
  text-transform: inherit;
}

.apple-table td {
  padding: 12px 16px;
  border-bottom: var(--hairline) solid var(--separator);
  font-size: 15px;
}

.apple-table__row {
  cursor: pointer;
  transition: background-color 140ms ease;
}

.apple-table__row:hover {
  background: var(--fill-quaternary);
}

.apple-table__row:last-child td {
  border-bottom: none;
}

.pos-cell {
  font-weight: 700;
  color: var(--label-secondary);
  width: 48px;
}

.player-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.player-cell__name {
  font-weight: 600;
}

.cap-pair {
  font-size: 13px;
  font-weight: 600;
}

.cap-given {
  color: var(--apple-green-text);
}

.cap-sep {
  color: var(--label-tertiary);
  margin: 0 2px;
}

.cap-taken {
  color: var(--apple-red-text);
}

.mobile-pos {
  width: 26px;
  font-size: 13px;
  font-weight: 700;
  color: var(--label-secondary);
  margin-right: 6px;
}

.mobile-name {
  font-weight: 600;
}

.mobile-sub {
  color: var(--label-secondary);
  display: flex;
  align-items: center;
  gap: 3px;
}

.inline-flame {
  color: var(--apple-orange);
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
