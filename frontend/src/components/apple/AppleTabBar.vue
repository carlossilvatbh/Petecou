<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { Award, CalendarDays, Home, Trophy, Users } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const tabs = [
  { name: 'home', path: '/', label: 'Início', icon: Home },
  { name: 'ranking-individual', path: '/ranking/individual', label: 'Individual', icon: Trophy },
  { name: 'ranking-duplas', path: '/ranking/duplas', label: 'Duplas', icon: Users },
  { name: 'partidas', path: '/partidas', label: 'Partidas', icon: CalendarDays },
  { name: 'premiacoes', path: '/premiacoes', label: 'Prêmios', icon: Award },
]
</script>

<template>
  <div class="apple-tabbar-wrap">
    <nav class="apple-tabbar material-glass" aria-label="Abas principais">
      <button
        v-for="tab in tabs"
        :key="tab.name"
        type="button"
        class="apple-tabbar__item tactile"
        :class="{ 'is-active': route.name === tab.name }"
        @click="router.push(tab.path)"
      >
        <component
          :is="tab.icon"
          :size="20"
          :stroke-width="route.name === tab.name ? 2.4 : 1.9"
        />
        <span class="apple-tabbar__label">{{ tab.label }}</span>
      </button>
    </nav>
  </div>
</template>

<style scoped>
.apple-tabbar-wrap {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 45;
  padding: 0 12px calc(10px + env(safe-area-inset-bottom));
  pointer-events: none;
  display: flex;
  justify-content: center;
}

.apple-tabbar {
  pointer-events: auto;
  width: 100%;
  max-width: 480px;
  height: var(--tabbar-height);
  border-radius: 9999px;
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  padding: 4px;
}

.apple-tabbar__item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  border-radius: 9999px;
  color: var(--label-secondary);
}

.apple-tabbar__item.is-active {
  color: var(--apple-blue);
  background: var(--apple-blue-soft);
}

.apple-tabbar__label {
  font-size: 10.5px;
  font-weight: 600;
  line-height: 12px;
}

@media (min-width: 1024px) {
  .apple-tabbar-wrap {
    display: none;
  }
}
</style>
