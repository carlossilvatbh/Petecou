<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Award,
  ChevronRight,
  Flame,
  Plus,
  Sparkles,
  Trophy,
  Users,
} from 'lucide-vue-next'
import AppleActivityRing from '@/components/apple/AppleActivityRing.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleNavigationBar from '@/components/apple/AppleNavigationBar.vue'
import MatchScoreCard from '@/components/domain/MatchScoreCard.vue'
import RulesDisclosureCard from '@/components/domain/RulesDisclosureCard.vue'
import { useRankingsStore } from '@/stores/rankings'
import { useUiStore } from '@/stores/ui'
import { AWARD_META } from '@/utils/formatters'

const router = useRouter()
const rankings = useRankingsStore()
const ui = useUiStore()
const selectedYear = ref<number | 'todos'>(new Date().getFullYear())

onMounted(async () => {
  await rankings.fetchDashboard(selectedYear.value)
})

async function onYearChange(e: Event) {
  const val = (e.target as HTMLSelectElement).value
  selectedYear.value = val === 'todos' ? 'todos' : Number(val)
  await rankings.fetchDashboard(selectedYear.value)
}
</script>

<template>
  <div class="page-wrap">
    <AppleNavigationBar
      title="Peteca Scout"
      subtitle="Temporada, rankings e resenha da turma"
      @open-match-sheet="ui.matchSheetOpen = true"
      @open-account="ui.accountSheetOpen = true"
    >
      <template #header-extra>
        <select
          :value="selectedYear"
          aria-label="Selecionar temporada"
          class="year-pill-select text-footnote"
          @change="onYearChange"
        >
          <option v-for="y in rankings.anosDisponiveis" :key="y" :value="y">
            Temporada {{ y }}
          </option>
          <option value="todos">Todos os anos</option>
        </select>
      </template>
    </AppleNavigationBar>

    <main class="page-content">
      <!-- Bento KPIs -->
      <section class="bento-grid">
        <AppleCard padding="md" class="bento-kpi">
          <div class="bento-kpi__head">
            <span class="bento-kpi__icon bento-kpi__icon--blue">
              <Trophy :size="16" />
            </span>
            <span class="text-caption-1 bento-kpi__label">Partidas</span>
          </div>
          <div class="bento-kpi__value num-rounded">
            {{ rankings.dashboard?.kpis.total_partidas ?? '—' }}
          </div>
          <div class="text-caption-1 bento-kpi__sub">
            {{ rankings.dashboard?.kpis.total_jogadores_ativos ?? 0 }} jogadores ativos
          </div>
        </AppleCard>

        <AppleCard padding="md" class="bento-kpi">
          <div class="bento-kpi__head">
            <span class="bento-kpi__icon bento-kpi__icon--orange">
              <Flame :size="16" />
            </span>
            <span class="text-caption-1 bento-kpi__label">Capotinhos</span>
          </div>
          <div class="bento-kpi__value num-rounded">
            {{ rankings.dashboard?.kpis.total_capotinhos ?? '—' }}
          </div>
          <div class="text-caption-1 bento-kpi__sub">Placares com ≤ 10 pts</div>
        </AppleCard>

        <AppleCard
          v-if="rankings.dashboard?.lider_individual"
          interactive
          padding="md"
          class="bento-leader"
          @click="ui.openPlayerDetail(rankings.dashboard.lider_individual.jogador.id)"
        >
          <div class="bento-leader__top">
            <span class="apple-pill apple-pill-green">Líder Individual</span>
            <ChevronRight :size="16" class="bento-chevron" />
          </div>
          <div class="bento-leader__body">
            <div class="bento-leader__who">
              <AppleAvatar
                :name="rankings.dashboard.lider_individual.jogador.nome"
                size="md"
              />
              <div class="bento-leader__text">
                <div class="text-headline truncate">
                  {{ rankings.dashboard.lider_individual.jogador.nome }}
                </div>
                <div class="text-caption-1 bento-kpi__sub">
                  {{ rankings.dashboard.lider_individual.vitorias }}/{{
                    rankings.dashboard.lider_individual.partidas
                  }}
                  vitórias · {{ rankings.dashboard.lider_individual.media_pontos.toFixed(1) }} pts/jogo
                </div>
              </div>
            </div>
            <AppleActivityRing
              :value="rankings.dashboard.lider_individual.eficiencia"
              :size="46"
              :stroke-width="4.5"
            />
          </div>
        </AppleCard>

        <AppleCard
          v-if="rankings.dashboard?.lider_dupla"
          interactive
          padding="md"
          class="bento-leader"
          @click="ui.openDuplaDetail(rankings.dashboard.lider_dupla.dupla.id)"
        >
          <div class="bento-leader__top">
            <span class="apple-pill apple-pill-blue">Melhor Dupla</span>
            <ChevronRight :size="16" class="bento-chevron" />
          </div>
          <div class="bento-leader__body">
            <div class="bento-leader__who">
              <AppleAvatar
                :name="rankings.dashboard.lider_dupla.dupla.jogadores[0]?.nome || 'D'"
                :secondary-name="rankings.dashboard.lider_dupla.dupla.jogadores[1]?.nome"
                size="md"
              />
              <div class="bento-leader__text">
                <div class="text-headline truncate">
                  {{ rankings.dashboard.lider_dupla.dupla.nome }}
                </div>
                <div class="text-caption-1 bento-kpi__sub">
                  {{ rankings.dashboard.lider_dupla.vitorias }} vitórias em
                  {{ rankings.dashboard.lider_dupla.partidas }} jogos
                </div>
              </div>
            </div>
            <AppleActivityRing
              :value="rankings.dashboard.lider_dupla.eficiencia"
              :size="46"
              :stroke-width="4.5"
            />
          </div>
        </AppleCard>
      </section>

      <!-- Action Banner + Premiações Teaser -->
      <section class="home-actions-grid">
        <AppleCard padding="lg" class="hero-launch-card">
          <div class="hero-launch-card__copy">
            <span class="apple-pill apple-pill-blue">
              <Sparkles :size="12" /> Na quadra agora?
            </span>
            <h2 class="text-title-2">Registre o placar na hora</h2>
            <p class="text-subheadline hero-launch-card__sub">
              Escolha as duplas, monte novas parcerias na hora e marque os capotinhos sem sair da quadra.
            </p>
          </div>
          <div class="hero-launch-card__cta">
            <AppleButton size="lg" @click="ui.matchSheetOpen = true">
              <Plus :size="18" :stroke-width="2.5" />
              Lançar Resultado
            </AppleButton>
            <AppleButton variant="tinted" @click="router.push('/ranking/individual')">
              <Users :size="17" />
              Rankings
            </AppleButton>
          </div>
        </AppleCard>

        <AppleCard
          interactive
          padding="lg"
          class="awards-teaser"
          @click="router.push('/premiacoes')"
        >
          <div class="awards-teaser__head">
            <div class="awards-teaser__title">
              <span class="awards-teaser__icon">
                <Award :size="18" />
              </span>
              <div>
                <div class="text-headline">Premiações Históricas</div>
                <div class="text-caption-1 bento-kpi__sub">
                  {{
                    rankings.dashboard?.ultimo_ano_premiacoes
                      ? `Destaques de ${rankings.dashboard.ultimo_ano_premiacoes}`
                      : 'Juninho, Mané & Pior do Ano'
                  }}
                </div>
              </div>
            </div>
            <ChevronRight :size="18" class="bento-chevron" />
          </div>

          <div v-if="rankings.dashboard?.ultimas_premiacoes.length" class="awards-teaser__list">
            <div
              v-for="pr in rankings.dashboard.ultimas_premiacoes.slice(0, 3)"
              :key="pr.id"
              class="awards-teaser__row"
            >
              <span class="apple-pill" :class="AWARD_META[pr.categoria].pillClass">
                {{ pr.categoria_label }}
              </span>
              <span class="text-subheadline awards-teaser__winner">
                {{ pr.jogador.nome }}
              </span>
            </div>
          </div>
          <p v-else class="text-footnote bento-kpi__sub">
            Veja quem levou o Juninho, o Mané e o Pior do Ano nos anos anteriores.
          </p>
        </AppleCard>
      </section>

      <!-- Últimas Partidas -->
      <section class="home-section">
        <div class="section-header">
          <h2 class="text-title-3">Últimas Partidas</h2>
          <button
            type="button"
            class="section-link text-subheadline"
            @click="router.push('/partidas')"
          >
            Ver todas
            <ChevronRight :size="16" />
          </button>
        </div>

        <div
          v-if="rankings.dashboard?.ultimas_partidas.length"
          class="matches-grid"
        >
          <MatchScoreCard
            v-for="m in rankings.dashboard.ultimas_partidas"
            :key="m.id"
            :partida="m"
          />
        </div>
        <AppleCard v-else padding="lg" class="empty-state">
          <p class="text-subheadline">Nenhuma partida registrada nesta temporada ainda.</p>
        </AppleCard>
      </section>

      <RulesDisclosureCard />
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
  gap: 20px;
}

@media (min-width: 1024px) {
  .page-content {
    padding: 0 28px 40px;
  }
}

.year-pill-select {
  height: 34px;
  padding: 0 12px;
  border-radius: var(--radius-pill);
  border: none;
  background: var(--fill-tertiary);
  font-weight: 600;
  color: var(--label-primary);
}

.bento-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

@media (min-width: 860px) {
  .bento-grid {
    grid-template-columns: 1fr 1fr 1.6fr 1.6fr;
  }
}

.bento-kpi {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
}

.bento-kpi__head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.bento-kpi__icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.bento-kpi__icon--blue {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
}

.bento-kpi__icon--orange {
  background: var(--apple-orange-soft);
  color: var(--apple-orange);
}

.bento-kpi__label,
.bento-kpi__sub {
  color: var(--label-secondary);
}

.bento-kpi__value {
  font-size: 30px;
  line-height: 34px;
  font-weight: 700;
}

.bento-leader {
  grid-column: span 2;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

@media (min-width: 860px) {
  .bento-leader {
    grid-column: span 1;
  }
}

.bento-leader__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.bento-leader__body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.bento-leader__who {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.bento-leader__text {
  min-width: 0;
}

.truncate {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.bento-chevron {
  color: var(--label-tertiary);
  flex-shrink: 0;
}

.home-actions-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 820px) {
  .home-actions-grid {
    grid-template-columns: 1.35fr 1fr;
  }
}

.hero-launch-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 16px;
  background: linear-gradient(
    145deg,
    var(--bg-grouped-secondary),
    var(--bg-grouped-secondary) 55%,
    var(--apple-blue-soft)
  );
}

.hero-launch-card__copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.hero-launch-card__sub {
  color: var(--label-secondary);
}

.hero-launch-card__cta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.awards-teaser {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
}

.awards-teaser__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.awards-teaser__title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.awards-teaser__icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--apple-orange-soft);
  color: var(--apple-orange);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.awards-teaser__list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.awards-teaser__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.awards-teaser__winner {
  font-weight: 600;
}

.home-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.section-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--apple-blue);
  font-weight: 600;
}

.matches-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 720px) {
  .matches-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.empty-state {
  text-align: center;
  color: var(--label-secondary);
}
</style>
