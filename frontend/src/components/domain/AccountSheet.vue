<script setup lang="ts">
import { useRouter } from 'vue-router'
import { Laptop, LogIn, LogOut, Moon, Shield, Sun } from 'lucide-vue-next'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleGroupedList from '@/components/apple/AppleGroupedList.vue'
import AppleListRow from '@/components/apple/AppleListRow.vue'
import AppleSegmentedControl from '@/components/apple/AppleSegmentedControl.vue'
import AppleSheet from '@/components/apple/AppleSheet.vue'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import type { ThemePreference } from '@/types'

const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

const themeOptions = [
  { value: 'system', label: 'Automático' },
  { value: 'light', label: 'Claro' },
  { value: 'dark', label: 'Escuro' },
]

function goToLogin() {
  ui.accountSheetOpen = false
  router.push('/login')
}

async function handleLogout() {
  await auth.logout()
  ui.accountSheetOpen = false
  ui.showToast('Sessão encerrada', 'info')
}
</script>

<template>
  <AppleSheet
    :open="ui.accountSheetOpen"
    title="Conta &amp; Aparência"
    @close="ui.accountSheetOpen = false"
  >
    <div class="account-profile">
      <AppleAvatar
        :name="auth.authenticated ? auth.displayName : 'Visitante'"
        size="xl"
      />
      <div v-if="auth.authenticated" class="account-profile__info">
        <div class="text-title-3">{{ auth.displayName }}</div>
        <div class="text-footnote account-profile__email">{{ auth.user?.email }}</div>
        <span v-if="auth.user?.is_staff" class="apple-pill apple-pill-blue">
          <Shield :size="12" /> Administrador
        </span>
      </div>
      <div v-else class="account-profile__info">
        <div class="text-title-3">Modo Leitura</div>
        <div class="text-footnote account-profile__email">
          Entre com seu email cadastrado via código único (OTT) para lançar placares e premiações.
        </div>
      </div>
    </div>

    <AppleGroupedList header="Aparência">
      <AppleListRow>
        <template #leading>
          <Laptop v-if="ui.theme === 'system'" :size="18" class="account-icon" />
          <Sun v-else-if="ui.theme === 'light'" :size="18" class="account-icon" />
          <Moon v-else :size="18" class="account-icon" />
        </template>
        <div class="account-theme-row">
          <span class="text-subheadline">Tema</span>
          <AppleSegmentedControl
            :model-value="ui.theme"
            :options="themeOptions"
            size="sm"
            aria-label="Escolher tema"
            @update:model-value="ui.setTheme($event as ThemePreference)"
          />
        </div>
      </AppleListRow>
    </AppleGroupedList>

    <AppleGroupedList v-if="auth.user?.is_staff" header="Administração">
      <a href="/admin/" class="account-admin-link">
        <AppleListRow clickable chevron>
          <template #leading>
            <Shield :size="18" class="account-icon" />
          </template>
          <span class="text-subheadline">Abrir Django Admin</span>
        </AppleListRow>
      </a>
    </AppleGroupedList>

    <div class="account-actions">
      <AppleButton
        v-if="!auth.authenticated"
        block
        size="lg"
        @click="goToLogin"
      >
        <LogIn :size="18" />
        Entrar com Email (OTT)
      </AppleButton>
      <AppleButton
        v-else
        variant="destructive"
        block
        size="lg"
        @click="handleLogout"
      >
        <LogOut :size="18" />
        Sair da Conta
      </AppleButton>
    </div>
  </AppleSheet>
</template>

<style scoped>
.account-profile {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
  padding: 8px 0 4px;
}

.account-profile__info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.account-profile__email {
  color: var(--label-secondary);
  max-width: 320px;
}

.account-icon {
  color: var(--apple-blue);
}

.account-theme-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.account-admin-link {
  display: block;
}

.account-actions {
  margin-top: 4px;
}
</style>
