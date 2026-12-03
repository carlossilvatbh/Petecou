import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import type { ThemePreference } from '@/types'

export interface ToastItem {
  id: number
  title: string
  message?: string
  variant: 'success' | 'info' | 'warning' | 'error'
}

const THEME_KEY = 'peteca_scout_theme'

export const useUiStore = defineStore('ui', () => {
  const saved = (localStorage.getItem(THEME_KEY) as ThemePreference | null) || 'system'
  const theme = ref<ThemePreference>(saved)

  const toasts = ref<ToastItem[]>([])
  const matchSheetOpen = ref(false)
  const accountSheetOpen = ref(false)
  const selectedPlayerId = ref<number | null>(null)
  const selectedDuplaId = ref<number | null>(null)
  const pendingPostLoginAction = ref<(() => void) | null>(null)
  let nextToastId = 1

  function applyTheme(value: ThemePreference) {
    const root = document.documentElement
    if (value === 'system') {
      root.removeAttribute('data-theme')
    } else {
      root.setAttribute('data-theme', value)
    }
  }

  applyTheme(theme.value)

  watch(theme, (value) => {
    localStorage.setItem(THEME_KEY, value)
    applyTheme(value)
  })

  function setTheme(value: ThemePreference) {
    theme.value = value
  }

  function showToast(
    title: string,
    variant: ToastItem['variant'] = 'info',
    message?: string,
    duration = 3800,
  ) {
    const id = nextToastId++
    toasts.value.push({ id, title, message, variant })
    if (duration > 0) {
      window.setTimeout(() => {
        dismissToast(id)
      }, duration)
    }
  }

  function dismissToast(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  function openPlayerDetail(id: number) {
    selectedDuplaId.value = null
    selectedPlayerId.value = id
  }

  function openDuplaDetail(id: number) {
    selectedPlayerId.value = null
    selectedDuplaId.value = id
  }

  function closeDetailSheets() {
    selectedPlayerId.value = null
    selectedDuplaId.value = null
  }

  function setPendingAction(action: (() => void) | null) {
    pendingPostLoginAction.value = action
  }

  function consumePendingAction() {
    const action = pendingPostLoginAction.value
    pendingPostLoginAction.value = null
    if (action) action()
  }

  return {
    theme,
    toasts,
    matchSheetOpen,
    accountSheetOpen,
    selectedPlayerId,
    selectedDuplaId,
    pendingPostLoginAction,
    setTheme,
    showToast,
    dismissToast,
    openPlayerDetail,
    openDuplaDetail,
    closeDetailSheets,
    setPendingAction,
    consumePendingAction,
  }
})
