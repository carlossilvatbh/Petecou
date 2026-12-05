<script setup lang="ts">
import { ref } from 'vue'
import { ChevronDown, Flame, Scale, Trophy, Zap } from 'lucide-vue-next'
import AppleCard from '@/components/apple/AppleCard.vue'

const expanded = ref(false)
</script>

<template>
  <AppleCard padding="none" class="rules-card">
    <button
      type="button"
      class="rules-card__trigger tactile"
      :aria-expanded="expanded"
      @click="expanded = !expanded"
    >
      <div class="rules-card__title-wrap">
        <span class="rules-card__badge">
          <Scale :size="16" :stroke-width="2.2" />
        </span>
        <div>
          <div class="text-headline">Regras Oficiais da Peteca</div>
          <div class="text-footnote rules-card__sub">
            Partidas até 20 pontos, Vai a 2 (19×19) e Capotinho
          </div>
        </div>
      </div>
      <ChevronDown
        :size="18"
        class="rules-card__chevron"
        :class="{ 'is-open': expanded }"
      />
    </button>

    <div v-if="expanded" class="rules-card__body hairline-top">
      <div class="rules-card__item">
        <span class="rules-card__icon rules-card__icon--blue"><Trophy :size="15" /></span>
        <div>
          <div class="text-subheadline rules-card__item-title">Toda partida termina em 20 pontos</div>
          <div class="text-footnote rules-card__item-desc">
            A dupla vencedora sempre fecha em 20 pontos (de 20×0 até 20×19). Não há empates.
          </div>
        </div>
      </div>

      <div class="rules-card__item">
        <span class="rules-card__icon rules-card__icon--indigo"><Zap :size="15" /></span>
        <div>
          <div class="text-subheadline rules-card__item-title">Vai a 2 (19 × 19)</div>
          <div class="text-footnote rules-card__item-desc">
            Quando o jogo fica 19 × 19, quem fizer 2 pontos seguidos vence. Registre 20 × 19 e marque a opção <strong>Vai a 2</strong>.
          </div>
        </div>
      </div>

      <div class="rules-card__item">
        <span class="rules-card__icon rules-card__icon--orange"><Flame :size="15" /></span>
        <div>
          <div class="text-subheadline rules-card__item-title">Capotinho (≤ 10 pontos)</div>
          <div class="text-footnote rules-card__item-desc">
            Se a dupla perdedora somar 10 pontos ou menos, contabiliza capotinho dado para os vencedores e tomado para os perdedores.
          </div>
        </div>
      </div>

      <div class="rules-card__item">
        <span class="rules-card__icon rules-card__icon--green"><Zap :size="15" /></span>
        <div>
          <div class="text-subheadline rules-card__item-title">Critérios de Ranking</div>
          <div class="text-footnote rules-card__item-desc">
            Individual ordena por eficiência e média de pontos; Duplas ordena por vitórias e eficiência.
          </div>
        </div>
      </div>
    </div>
  </AppleCard>
</template>

<style scoped>
.rules-card__trigger {
  width: 100%;
  padding: 16px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  text-align: left;
}

.rules-card__title-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
}

.rules-card__badge {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.rules-card__sub {
  color: var(--label-secondary);
}

.rules-card__chevron {
  color: var(--label-tertiary);
  transition: transform 220ms var(--ease-ios);
  flex-shrink: 0;
}

.rules-card__chevron.is-open {
  transform: rotate(180deg);
}

.rules-card__body {
  padding: 14px 18px 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.rules-card__item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.rules-card__icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.rules-card__icon--blue {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
}

.rules-card__icon--orange {
  background: var(--apple-orange-soft);
  color: var(--apple-orange);
}

.rules-card__icon--green {
  background: var(--apple-green-soft);
  color: var(--apple-green);
}

.rules-card__icon--indigo {
  background: var(--apple-indigo-soft);
  color: var(--apple-indigo);
}

.rules-card__item-title {
  font-weight: 600;
}

.rules-card__item-desc {
  color: var(--label-secondary);
  margin-top: 2px;
}
</style>
