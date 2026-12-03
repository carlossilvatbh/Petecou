<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, KeyRound, Mail, ShieldCheck } from 'lucide-vue-next'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleOtpInput from '@/components/apple/AppleOtpInput.vue'
import { ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

const step = ref<'email' | 'code'>('email')
const email = ref('')
const codigo = ref('')
const loading = ref(false)
const errorMsg = ref('')
const infoMsg = ref('')
const cooldown = ref(0)
let timer: number | null = null

function startCooldown(seconds: number) {
  if (timer) window.clearInterval(timer)
  cooldown.value = seconds
  timer = window.setInterval(() => {
    cooldown.value -= 1
    if (cooldown.value <= 0 && timer) {
      window.clearInterval(timer)
      timer = null
    }
  }, 1000)
}

onBeforeUnmount(() => {
  if (timer) window.clearInterval(timer)
})

async function handleRequestCode() {
  errorMsg.value = ''
  infoMsg.value = ''
  loading.value = true
  try {
    const res = await auth.requestOtt(email.value)
    infoMsg.value = res.message
    step.value = 'code'
    startCooldown(res.cooldown_seconds || 60)
  } catch (err) {
    if (err instanceof ApiError) {
      errorMsg.value = err.message
      if (err.status === 429) {
        step.value = 'code'
        startCooldown(Number(err.data?.cooldown_seconds || 60))
      }
    } else {
      errorMsg.value = 'Não foi possível enviar o código agora.'
    }
  } finally {
    loading.value = false
  }
}

async function handleVerifyCode() {
  if (codigo.value.length !== 6) {
    errorMsg.value = 'Informe os 6 dígitos do código.'
    return
  }
  errorMsg.value = ''
  loading.value = true
  try {
    await auth.verifyOtt(email.value, codigo.value)
    ui.showToast('Bem-vindo de volta!', 'success', auth.displayName)
    const redirect = typeof route.query.next === 'string' ? route.query.next : '/'
    await router.push(redirect)
    ui.consumePendingAction()
  } catch (err) {
    errorMsg.value = err instanceof ApiError ? err.message : 'Código inválido.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card-wrap">
      <button type="button" class="auth-back text-subheadline tactile" @click="router.push('/')">
        <ArrowLeft :size="17" />
        Voltar ao início
      </button>

      <AppleCard padding="lg" class="auth-card">
        <div class="auth-card__head">
          <div class="auth-card__badge">
            <KeyRound v-if="step === 'email'" :size="24" />
            <ShieldCheck v-else :size="24" />
          </div>
          <h1 class="text-title-2">
            {{ step === 'email' ? 'Entrar no Peteca Scout' : 'Digite o código de 6 dígitos' }}
          </h1>
          <p class="text-footnote auth-card__sub">
            {{
              step === 'email'
                ? 'Acesso exclusivo para emails pré-cadastrados da turma via código único (OTT).'
                : `Enviado para ${email || 'seu email'}`
            }}
          </p>
        </div>

        <div v-if="infoMsg" class="auth-alert auth-alert--info text-footnote">
          {{ infoMsg }}
        </div>
        <div v-if="errorMsg" class="auth-alert auth-alert--error text-footnote">
          {{ errorMsg }}
        </div>

        <form v-if="step === 'email'" class="auth-form" @submit.prevent="handleRequestCode">
          <label class="auth-field">
            <span class="text-footnote auth-field__label">Email cadastrado</span>
            <div class="auth-input-wrap">
              <Mail :size="17" class="auth-input-wrap__icon" />
              <input
                v-model="email"
                type="email"
                required
                autocomplete="email"
                placeholder="seuemail@exemplo.com"
                class="auth-input"
              />
            </div>
          </label>

          <AppleButton type="submit" size="lg" block :loading="loading">
            Enviar Código de Acesso
          </AppleButton>

          <button
            type="button"
            class="auth-link text-footnote"
            @click="step = 'code'"
          >
            Já tenho um código de 6 dígitos
          </button>
        </form>

        <form v-else class="auth-form" @submit.prevent="handleVerifyCode">
          <label class="auth-field">
            <span class="text-footnote auth-field__label">Email</span>
            <input
              v-model="email"
              type="email"
              required
              autocomplete="email"
              placeholder="seuemail@exemplo.com"
              class="auth-input auth-input--plain"
            />
          </label>

          <div class="auth-field">
            <span class="text-footnote auth-field__label">Código único (OTT)</span>
            <AppleOtpInput
              v-model="codigo"
              :disabled="loading"
              @complete="handleVerifyCode"
            />
          </div>

          <AppleButton
            type="submit"
            size="lg"
            block
            :loading="loading"
            :disabled="codigo.length !== 6"
          >
            Verificar e Entrar
          </AppleButton>

          <div class="auth-secondary-actions">
            <button
              type="button"
              class="auth-link text-footnote"
              :disabled="cooldown > 0 || loading"
              @click="handleRequestCode"
            >
              {{
                cooldown > 0
                  ? `Reenviar código em ${cooldown}s`
                  : 'Reenviar novo código'
              }}
            </button>
            <button
              type="button"
              class="auth-link text-footnote"
              @click="step = 'email'"
            >
              Trocar email
            </button>
          </div>
        </form>
      </AppleCard>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
}

.auth-card-wrap {
  width: 100%;
  max-width: 420px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.auth-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--apple-blue);
  font-weight: 600;
  align-self: flex-start;
}

.auth-card {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.auth-card__head {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
}

.auth-card__badge {
  width: 52px;
  height: 52px;
  border-radius: 15px;
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 4px;
}

.auth-card__sub {
  color: var(--label-secondary);
}

.auth-alert {
  padding: 10px 12px;
  border-radius: 10px;
}

.auth-alert--info {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
}

.auth-alert--error {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.auth-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.auth-field__label {
  color: var(--label-secondary);
  font-weight: 600;
}

.auth-input-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 44px;
  padding: 0 12px;
  border-radius: 12px;
  background: var(--fill-tertiary);
}

.auth-input-wrap:focus-within {
  box-shadow: 0 0 0 2px var(--apple-blue-soft);
}

.auth-input-wrap__icon {
  color: var(--label-secondary);
  flex-shrink: 0;
}

.auth-input {
  width: 100%;
  border: none;
  background: transparent;
  outline: none;
  font-size: 16px;
}

.auth-input--plain {
  height: 42px;
  padding: 0 12px;
  border-radius: 12px;
  background: var(--fill-tertiary);
}

.auth-secondary-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.auth-link {
  color: var(--apple-blue);
  font-weight: 600;
  text-align: center;
}

.auth-link:disabled {
  color: var(--label-tertiary);
}
</style>
