<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { Plus, User } from 'lucide-vue-next'
import AppleAvatar from './AppleAvatar.vue'
import { useAuthStore } from '@/stores/auth'

defineProps<{
  title: string
  subtitle?: string
}>()

const emit = defineEmits<{
  openMatchSheet: []
  openAccount: []
}>()

const auth = useAuthStore()
const sentinelRef = ref<HTMLElement | null>(null)
const isCollapsed = ref(false)
let observer: IntersectionObserver | null = null

onMounted(() => {
  if (!sentinelRef.value) return
  observer = new IntersectionObserver(
    ([entry]) => {
      isCollapsed.value = !entry.isIntersecting
    },
    { threshold: 0 },
  )
  observer.observe(sentinelRef.value)
})

onBeforeUnmount(() => {
  observer?.disconnect()
})
</script>

<template>
  <header
    class="apple-navbar material-chrome"
    :class="{ 'is-collapsed hairline-bottom': isCollapsed }"
  >
    <div class="apple-navbar__inner">
      <div class="apple-navbar__left">
        <slot name="left" />
      </div>
      <span class="apple-navbar__inline-title text-headline" :class="{ 'is-visible': isCollapsed }">
        {{ title }}
      </span>
      <div class="apple-navbar__right">
        <slot name="actions" />
        <button
          type="button"
          class="apple-navbar__icon-btn apple-navbar__add tactile"
          aria-label="Lançar Resultado"
          title="Lançar Resultado"
          @click="emit('openMatchSheet')"
        >
          <Plus :size="19" :stroke-width="2.5" />
        </button>
        <button
          type="button"
          class="apple-navbar__account tactile"
          :aria-label="auth.authenticated ? 'Conta' : 'Entrar'"
          @click="emit('openAccount')"
        >
          <AppleAvatar v-if="auth.authenticated" :name="auth.displayName" size="sm" />
          <span v-else class="apple-navbar__login-pill text-footnote">
            <User :size="14" :stroke-width="2.2" />
            Entrar
          </span>
        </button>
      </div>
    </div>
  </header>

  <div class="apple-large-title-wrap">
    <div class="apple-large-title-row">
      <div>
        <h1 class="text-large-title">{{ title }}</h1>
        <p v-if="subtitle" class="text-subheadline apple-large-title__sub">
          {{ subtitle }}
        </p>
      </div>
      <div v-if="$slots['header-extra']" class="apple-large-title__extra">
        <slot name="header-extra" />
      </div>
    </div>
    <div ref="sentinelRef" class="apple-navbar__sentinel" aria-hidden="true" />
  </div>
</template>

<style scoped>
.apple-navbar {
  position: sticky;
  top: 0;
  z-index: 40;
  padding-top: env(safe-area-inset-top);
  transition: background-color 200ms ease, border-color 200ms ease;
}

.apple-navbar:not(.is-collapsed) {
  background: transparent;
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}

.apple-navbar__inner {
  height: 52px;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: 0 16px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 8px;
}

.apple-navbar__left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.apple-navbar__inline-title {
  opacity: 0;
  transform: translateY(4px);
  transition: opacity 180ms ease, transform 180ms var(--ease-ios);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.apple-navbar__inline-title.is-visible {
  opacity: 1;
  transform: translateY(0);
}

.apple-navbar__right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
}

.apple-navbar__icon-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.apple-navbar__add {
  background: var(--apple-blue);
  color: #ffffff;
}

.apple-navbar__login-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 11px;
  border-radius: var(--radius-pill);
  background: var(--fill-tertiary);
  color: var(--apple-blue);
  font-weight: 600;
}

.apple-large-title-wrap {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: 4px 16px 14px;
}

.apple-large-title-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.apple-large-title__sub {
  color: var(--label-secondary);
  margin-top: 2px;
}

.apple-navbar__sentinel {
  height: 1px;
  width: 100%;
}

@media (min-width: 1024px) {
  .apple-navbar__inner {
    padding: 0 28px;
  }

  .apple-large-title-wrap {
    padding: 6px 28px 18px;
  }

  .apple-navbar__add {
    display: none;
  }
}
</style>
