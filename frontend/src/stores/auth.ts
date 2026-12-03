import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import type { AuthUser } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<AuthUser | null>(null)
  const authenticated = ref(false)
  const initialized = ref(false)
  const loading = ref(false)

  const displayName = computed(() => {
    if (!user.value) return ''
    if (user.value.jogador?.nome) return user.value.jogador.nome
    const full = `${user.value.first_name} ${user.value.last_name}`.trim()
    return full || user.value.username
  })

  const initials = computed(() => {
    const name = displayName.value || 'PS'
    const parts = name.trim().split(/\s+/)
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
  })

  async function fetchMe() {
    loading.value = true
    try {
      const res = await api.authMe()
      authenticated.value = res.authenticated
      user.value = res.user
    } catch {
      authenticated.value = false
      user.value = null
    } finally {
      initialized.value = true
      loading.value = false
    }
  }

  async function requestOtt(email: string) {
    return api.requestOtt(email)
  }

  async function verifyOtt(email: string, codigo: string) {
    const res = await api.verifyOtt(email, codigo)
    authenticated.value = res.authenticated
    user.value = res.user
    return res
  }

  async function consumeMagicLink(token: string) {
    const res = await api.consumeMagicLink(token)
    authenticated.value = res.authenticated
    user.value = res.user
    return res
  }

  async function logout() {
    await api.logout()
    authenticated.value = false
    user.value = null
  }

  function clearSession() {
    authenticated.value = false
    user.value = null
  }

  return {
    user,
    authenticated,
    initialized,
    loading,
    displayName,
    initials,
    fetchMe,
    requestOtt,
    verifyOtt,
    consumeMagicLink,
    logout,
    clearSession,
  }
})
