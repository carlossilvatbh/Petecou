<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppleSidebar from '@/components/apple/AppleSidebar.vue'
import AppleTabBar from '@/components/apple/AppleTabBar.vue'
import AppleToast from '@/components/apple/AppleToast.vue'
import AccountSheet from '@/components/domain/AccountSheet.vue'
import DuplaDetailSheet from '@/components/domain/DuplaDetailSheet.vue'
import MatchFormSheet from '@/components/domain/MatchFormSheet.vue'
import PlayerDetailSheet from '@/components/domain/PlayerDetailSheet.vue'
import { setUnauthorizedHandler } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

const isFullscreen = computed(() => Boolean(route.meta.fullscreen))

function openMatchFlow() {
  if (auth.authenticated) {
    ui.matchSheetOpen = true
    return
  }
  ui.setPendingAction(() => {
    ui.matchSheetOpen = true
  })
  ui.showToast('Entre com seu email para lançar o placar', 'info')
  void router.push('/login')
}

onMounted(async () => {
  setUnauthorizedHandler(() => {
    auth.clearSession()
    ui.showToast('Sessão expirada. Entre novamente para continuar.', 'warning')
  })
  await auth.fetchMe()
})
</script>

<template>
  <div class="app-shell" :class="{ 'app-shell--with-chrome': !isFullscreen }">
    <AppleSidebar
      v-if="!isFullscreen"
      @open-match-sheet="openMatchFlow"
      @open-account="ui.accountSheetOpen = true"
    />

    <div class="app-main">
      <RouterView v-slot="{ Component }">
        <Transition name="ios-page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </div>

    <AppleTabBar v-if="!isFullscreen" />

    <!-- Global Sheets & Notifications -->
    <MatchFormSheet />
    <AccountSheet />
    <PlayerDetailSheet />
    <DuplaDetailSheet />
    <AppleToast />
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100dvh;
}

.app-shell--with-chrome .app-main {
  padding-bottom: calc(var(--tabbar-height) + 28px + env(safe-area-inset-bottom));
}

@media (min-width: 1024px) {
  .app-shell--with-chrome .app-main {
    padding-left: var(--sidebar-width);
    padding-bottom: 24px;
  }
}
</style>
