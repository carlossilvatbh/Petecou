<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import {
  Award,
  CalendarDays,
  Home,
  Laptop,
  Moon,
  Plus,
  Shield,
  Sun,
  Trophy,
  Users,
} from 'lucide-vue-next'
import AppleAvatar from './AppleAvatar.vue'
import AppleButton from './AppleButton.vue'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import type { ThemePreference } from '@/types'

const emit = defineEmits<{
  openMatchSheet: []
  openAccount: []
}>()

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()
const logoSrc = `${import.meta.env.BASE_URL}icons/peteca-icon.svg`

const navItems = [
  { name: 'home', path: '/', label: 'Início', icon: Home },
  { name: 'ranking-individual', path: '/ranking/individual', label: 'Individual', icon: Trophy },
  { name: 'ranking-duplas', path: '/ranking/duplas', label: 'Duplas', icon: Users },
  { name: 'partidas', path: '/partidas', label: 'Partidas', icon: CalendarDays },
  { name: 'premiacoes', path: '/premiacoes', label: 'Premiações', icon: Award },
]

const themes: Array<{ value: ThemePreference; label: string; icon: typeof Sun }> = [
  { value: 'system', label: 'Auto', icon: Laptop },
  { value: 'light', label: 'Claro', icon: Sun },
  { value: 'dark', label: 'Escuro', icon: Moon },
]
</script>

<template>
  <aside class="apple-sidebar material-chrome hairline-right">
    <div class="apple-sidebar__brand" @click="router.push('/')">
      <div class="apple-sidebar__logo">
        <img :src="logoSrc" alt="" width="34" height="34" />
      </div>
      <div>
        <div class="text-headline">Peteca Scout</div>
        <div class="text-caption-1 apple-sidebar__tagline">Rankings &amp; Resenha</div>
      </div>
    </div>

    <div class="apple-sidebar__cta">
      <AppleButton block @click="emit('openMatchSheet')">
        <Plus :size="18" :stroke-width="2.5" />
        Lançar Resultado
      </AppleButton>
    </div>

    <nav class="apple-sidebar__nav" aria-label="Navegação principal">
      <button
        v-for="item in navItems"
        :key="item.name"
        type="button"
        class="apple-sidebar__link tactile"
        :class="{ 'is-active': route.name === item.name }"
        @click="router.push(item.path)"
      >
        <component :is="item.icon" :size="18" :stroke-width="2" />
        <span>{{ item.label }}</span>
      </button>

      <a
        v-if="auth.user?.is_staff"
        href="/admin/"
        class="apple-sidebar__link tactile"
      >
        <Shield :size="18" :stroke-width="2" />
        <span>Admin Django</span>
      </a>
    </nav>

    <div class="apple-sidebar__footer hairline-top">
      <div class="apple-sidebar__theme">
        <button
          v-for="t in themes"
          :key="t.value"
          type="button"
          class="apple-sidebar__theme-btn"
          :class="{ 'is-active': ui.theme === t.value }"
          :title="`Tema ${t.label}`"
          @click="ui.setTheme(t.value)"
        >
          <component :is="t.icon" :size="14" />
          <span>{{ t.label }}</span>
        </button>
      </div>

      <button
        type="button"
        class="apple-sidebar__account tactile"
        @click="emit('openAccount')"
      >
        <AppleAvatar
          :name="auth.authenticated ? auth.displayName : 'Visitante'"
          size="sm"
        />
        <div class="apple-sidebar__account-info">
          <div class="text-footnote apple-sidebar__account-name">
            {{ auth.authenticated ? auth.displayName : 'Entrar com OTT' }}
          </div>
          <div class="text-caption-2 apple-sidebar__account-sub">
            {{ auth.authenticated ? auth.user?.email : 'Acesso da turma' }}
          </div>
        </div>
      </button>
    </div>
  </aside>
</template>

<style scoped>
.apple-sidebar {
  display: none;
}

@media (min-width: 1024px) {
  .apple-sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: var(--sidebar-width);
    display: flex;
    flex-direction: column;
    padding: 20px 14px 16px;
    z-index: 50;
  }
}

.apple-sidebar__brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 4px 8px 18px;
  cursor: pointer;
}

.apple-sidebar__logo img {
  display: block;
  border-radius: 9px;
  box-shadow: 0 3px 10px rgba(0, 122, 255, 0.25);
}

.apple-sidebar__tagline {
  color: var(--label-secondary);
}

.apple-sidebar__cta {
  padding: 0 4px 18px;
}

.apple-sidebar__nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.apple-sidebar__link {
  display: flex;
  align-items: center;
  gap: 11px;
  height: 40px;
  padding: 0 12px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 500;
  color: var(--label-secondary);
  text-align: left;
}

.apple-sidebar__link:hover {
  background: var(--fill-quaternary);
  color: var(--label-primary);
}

.apple-sidebar__link.is-active {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
  font-weight: 600;
}

.apple-sidebar__footer {
  padding-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.apple-sidebar__theme {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 3px;
  padding: 3px;
  background: var(--fill-tertiary);
  border-radius: 10px;
}

.apple-sidebar__theme-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  height: 28px;
  border-radius: 7px;
  font-size: 12px;
  font-weight: 500;
  color: var(--label-secondary);
}

.apple-sidebar__theme-btn.is-active {
  background: var(--segmented-thumb-bg);
  color: var(--label-primary);
  box-shadow: var(--segmented-thumb-shadow);
  font-weight: 600;
}

.apple-sidebar__account {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border-radius: 12px;
  text-align: left;
}

.apple-sidebar__account:hover {
  background: var(--fill-quaternary);
}

.apple-sidebar__account-info {
  min-width: 0;
}

.apple-sidebar__account-name {
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.apple-sidebar__account-sub {
  color: var(--label-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
