<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { AlertCircle, ArrowLeft, CheckCircle2, Link2 } from 'lucide-vue-next'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import { ApiError, api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

const token = String(route.params.token || '')
const checking = ref(true)
const valid = ref(false)
const email = ref<string | null>(null)
const submitting = ref(false)
const errorMsg = ref('')

onMounted(async () => {
  try {
    const res = await api.inspectMagicLink(token)
    valid.value = res.valid
    email.value = res.email
  } catch {
    valid.value = false
  } finally {
    checking.value = false
  }
})

async function handleConfirm() {
  submitting.value = true
  errorMsg.value = ''
  try {
    await auth.consumeMagicLink(token)
    ui.showToast('Login confirmado!', 'success', auth.displayName)
    await router.push('/')
  } catch (err) {
    errorMsg.value =
      err instanceof ApiError
        ? err.message
        : 'Este link expirou ou já foi utilizado.'
    valid.value = false
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="magic-page">
    <div class="magic-wrap">
      <button type="button" class="magic-back text-subheadline tactile" @click="router.push('/')">
        <ArrowLeft :size="17" />
        Voltar ao início
      </button>

      <AppleCard padding="lg" class="magic-card">
        <div v-if="checking" class="magic-center text-subheadline">
          Validando link único...
        </div>

        <template v-else-if="valid">
          <div class="magic-icon magic-icon--blue">
            <Link2 :size="24" />
          </div>
          <h1 class="text-title-2">Confirmar Acesso Único</h1>
          <p class="text-subheadline magic-sub">
            Você está prestes a entrar no Peteca Scout com o email:
          </p>
          <div class="magic-email text-headline">{{ email }}</div>
          <AppleButton size="lg" block :loading="submitting" @click="handleConfirm">
            <CheckCircle2 :size="18" />
            Confirmar e Entrar
          </AppleButton>
        </template>

        <template v-else>
          <div class="magic-icon magic-icon--red">
            <AlertCircle :size="24" />
          </div>
          <h1 class="text-title-2">Link inválido ou expirado</h1>
          <p class="text-subheadline magic-sub">
            {{ errorMsg || 'Este link de acesso único expirou ou já foi utilizado.' }}
          </p>
          <AppleButton size="lg" block @click="router.push('/login')">
            Solicitar novo código
          </AppleButton>
        </template>
      </AppleCard>
    </div>
  </div>
</template>

<style scoped>
.magic-page {
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
}

.magic-wrap {
  width: 100%;
  max-width: 420px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.magic-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--apple-blue);
  font-weight: 600;
  align-self: flex-start;
}

.magic-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
}

.magic-center {
  padding: 24px 0;
  color: var(--label-secondary);
}

.magic-icon {
  width: 54px;
  height: 54px;
  border-radius: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.magic-icon--blue {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
}

.magic-icon--red {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.magic-sub {
  color: var(--label-secondary);
}

.magic-email {
  padding: 10px 14px;
  border-radius: 12px;
  background: var(--fill-tertiary);
  color: var(--apple-blue);
  word-break: break-all;
  width: 100%;
}
</style>
