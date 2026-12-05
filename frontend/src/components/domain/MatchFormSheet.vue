<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertCircle,
  Check,
  Flame,
  LogIn,
  Minus,
  Plus,
  Trophy,
  UserPlus,
  Zap,
} from 'lucide-vue-next'
import AppleAlertDialog from '@/components/apple/AppleAlertDialog.vue'
import AppleAvatar from '@/components/apple/AppleAvatar.vue'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleCard from '@/components/apple/AppleCard.vue'
import AppleSheet from '@/components/apple/AppleSheet.vue'
import { ApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useMatchesStore } from '@/stores/matches'
import { useRankingsStore } from '@/stores/rankings'
import { useUiStore } from '@/stores/ui'
import type { Dupla } from '@/types'

const router = useRouter()
const auth = useAuthStore()
const matches = useMatchesStore()
const rankings = useRankingsStore()
const ui = useUiStore()

function isoToday(offsetDays = 0): string {
  const d = new Date()
  d.setDate(d.getDate() + offsetDays)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

const dupla1Id = ref<number | ''>('')
const dupla2Id = ref<number | ''>('')
const pontos1 = ref<number>(20)
const pontos2 = ref<number>(15)
const vaiADois = ref(false)
const dataPartida = ref<string>(isoToday(0))

const creatingSlot = ref<1 | 2 | null>(null)
const newJ1 = ref<number | ''>('')
const newJ2 = ref<number | ''>('')
const creatingDupla = ref(false)

const submitting = ref(false)
const confirmCapotinhoOpen = ref(false)
const serverError = ref('')

watch(
  () => ui.matchSheetOpen,
  async (open) => {
    if (!open) {
      creatingSlot.value = null
      serverError.value = ''
      vaiADois.value = false
      return
    }
    try {
      await matches.fetchDuplasAndJogadores()
    } catch {
      ui.showToast('Erro ao carregar duplas e jogadores', 'error')
    }
  },
)

const isTwentyNineteen = computed(() => {
  const p1 = Number(pontos1.value)
  const p2 = Number(pontos2.value)
  return (p1 === 20 && p2 === 19) || (p1 === 19 && p2 === 20)
})

watch(isTwentyNineteen, (val) => {
  if (!val) {
    vaiADois.value = false
  }
})

const dupla1Obj = computed<Dupla | undefined>(() =>
  matches.duplas.find((d) => d.id === Number(dupla1Id.value)),
)
const dupla2Obj = computed<Dupla | undefined>(() =>
  matches.duplas.find((d) => d.id === Number(dupla2Id.value)),
)

function sharesPlayerWith(candidate: Dupla, other?: Dupla): boolean {
  if (!other) return false
  if (candidate.id === other.id) return true
  const otherIds = new Set(other.jogadores.map((j) => j.id))
  return candidate.jogadores.some((j) => otherIds.has(j.id))
}

const validation = computed(() => {
  if (!dupla1Obj.value || !dupla2Obj.value) {
    return { valid: false, reason: 'Escolha as duas duplas para continuar.' }
  }
  if (sharesPlayerWith(dupla1Obj.value, dupla2Obj.value)) {
    return {
      valid: false,
      reason: 'Um jogador não pode atuar nas duas duplas da mesma partida.',
    }
  }
  const p1 = Number(pontos1.value)
  const p2 = Number(pontos2.value)
  if (!Number.isInteger(p1) || !Number.isInteger(p2) || p1 < 0 || p2 < 0) {
    return { valid: false, reason: 'Informe pontuações válidas.' }
  }
  if (p1 > 20 || p2 > 20) {
    return { valid: false, reason: 'A pontuação máxima é 20 pontos.' }
  }
  if (p1 === p2) {
    return { valid: false, reason: 'Não pode haver empate na peteca.' }
  }
  const maxP = Math.max(p1, p2)
  const minP = Math.min(p1, p2)
  if (maxP !== 20) {
    return {
      valid: false,
      reason: 'Toda partida deve terminar em 20 pontos para a dupla vencedora.',
    }
  }

  const vencedor = p1 > p2 ? dupla1Obj.value : dupla2Obj.value
  const perdedor = p1 < p2 ? dupla1Obj.value : dupla2Obj.value
  const isCapotinho = minP <= 10
  const isVaiADois = isTwentyNineteen.value && vaiADois.value
  return {
    valid: true,
    reason: '',
    vencedor,
    perdedor,
    minP,
    isCapotinho,
    isTwentyNineteen: isTwentyNineteen.value,
    isVaiADois,
  }
})

function adjustScore(team: 1 | 2, delta: number) {
  const target = team === 1 ? pontos1 : pontos2
  target.value = Math.max(0, Math.min(20, Number(target.value || 0) + delta))
}

function setScore(team: 1 | 2, value: number) {
  if (team === 1) pontos1.value = value
  else pontos2.value = value
}

function toggleCreateDupla(slot: 1 | 2) {
  if (creatingSlot.value === slot) {
    creatingSlot.value = null
    return
  }
  creatingSlot.value = slot
  newJ1.value = ''
  newJ2.value = ''
}

async function handleCreateDupla() {
  if (!newJ1.value || !newJ2.value || newJ1.value === newJ2.value) {
    ui.showToast('Escolha dois jogadores diferentes', 'warning')
    return
  }
  creatingDupla.value = true
  try {
    const res = await matches.createDupla(Number(newJ1.value), Number(newJ2.value))
    if (creatingSlot.value === 1) {
      dupla1Id.value = res.dupla.id
    } else if (creatingSlot.value === 2) {
      dupla2Id.value = res.dupla.id
    }
    creatingSlot.value = null
    ui.showToast(
      res.created ? 'Dupla criada!' : 'Dupla selecionada',
      res.created ? 'success' : 'info',
      res.dupla.nome,
    )
  } catch (err) {
    const msg = err instanceof ApiError ? err.message : 'Não foi possível criar a dupla.'
    ui.showToast(msg, 'error')
  } finally {
    creatingDupla.value = false
  }
}

function handleSubmitClick() {
  serverError.value = ''
  if (!validation.value.valid) return
  if (validation.value.isCapotinho) {
    confirmCapotinhoOpen.value = true
    return
  }
  void persistMatch()
}

async function persistMatch() {
  if (!dupla1Obj.value || !dupla2Obj.value) return
  submitting.value = true
  serverError.value = ''
  try {
    const res = await matches.createPartida({
      dupla1: dupla1Obj.value.id,
      dupla2: dupla2Obj.value.id,
      pontos_dupla1: Number(pontos1.value),
      pontos_dupla2: Number(pontos2.value),
      vai_a_dois: validation.value.isVaiADois,
      data: dataPartida.value || undefined,
    })
    confirmCapotinhoOpen.value = false
    ui.matchSheetOpen = false
    const toastTitle = res.partida.tem_capotinho
      ? 'Partida + Capotinho registrados!'
      : res.partida.vai_a_dois
        ? 'Partida no Vai a 2 registrada!'
        : 'Partida registrada!'
    ui.showToast(
      toastTitle,
      'success',
      `${res.partida.dupla1.nome} ${res.partida.pontos_dupla1} × ${res.partida.pontos_dupla2} ${res.partida.dupla2.nome}`,
    )
    void rankings.refreshAll()
  } catch (err) {
    confirmCapotinhoOpen.value = false
    serverError.value =
      err instanceof ApiError ? err.message : 'Erro ao registrar partida.'
  } finally {
    submitting.value = false
  }
}

function goLoginFromSheet() {
  ui.setPendingAction(() => {
    ui.matchSheetOpen = true
  })
  ui.matchSheetOpen = false
  router.push('/login')
}
</script>

<template>
  <AppleSheet
    :open="ui.matchSheetOpen"
    title="Lançar Resultado"
    subtitle="Toda partida termina em 20 pontos"
    width="lg"
    @close="ui.matchSheetOpen = false"
  >
    <div v-if="!auth.authenticated" class="match-auth-gate">
      <div class="match-auth-gate__icon">
        <LogIn :size="24" />
      </div>
      <div class="text-title-3">Entre para registrar placares</div>
      <p class="text-subheadline match-auth-gate__desc">
        Somente jogadores da turma autenticados via código único (OTT) podem lançar resultados.
      </p>
      <AppleButton size="lg" block @click="goLoginFromSheet">
        <LogIn :size="18" />
        Entrar com Email (OTT)
      </AppleButton>
    </div>

    <form v-else class="match-form" @submit.prevent="handleSubmitClick">
      <div v-if="serverError" class="match-banner match-banner--error">
        <AlertCircle :size="17" />
        <span class="text-footnote">{{ serverError }}</span>
      </div>

      <div class="match-teams-grid">
        <!-- Dupla 1 -->
        <AppleCard padding="md" class="team-panel team-panel--blue">
          <div class="team-panel__header">
            <span class="apple-pill apple-pill-blue">Dupla 1</span>
            <button
              type="button"
              class="team-panel__new-btn text-footnote"
              @click="toggleCreateDupla(1)"
            >
              <UserPlus :size="14" />
              {{ creatingSlot === 1 ? 'Fechar' : 'Nova Dupla' }}
            </button>
          </div>

          <div v-if="creatingSlot === 1" class="quick-dupla-box">
            <div class="text-caption-1 quick-dupla-box__title">Criar dupla rápida</div>
            <select v-model="newJ1" class="apple-select">
              <option value="">Jogador 1...</option>
              <option v-for="j in matches.jogadores" :key="j.id" :value="j.id">
                {{ j.nome }}
              </option>
            </select>
            <select v-model="newJ2" class="apple-select">
              <option value="">Jogador 2...</option>
              <option
                v-for="j in matches.jogadores"
                :key="j.id"
                :value="j.id"
                :disabled="j.id === Number(newJ1)"
              >
                {{ j.nome }}
              </option>
            </select>
            <AppleButton
              size="sm"
              block
              :loading="creatingDupla"
              @click="handleCreateDupla"
            >
              <Check :size="15" />
              Criar e selecionar
            </AppleButton>
          </div>

          <select v-model="dupla1Id" class="apple-select">
            <option value="">Selecione a Dupla 1...</option>
            <option
              v-for="d in matches.duplas"
              :key="d.id"
              :value="d.id"
              :disabled="sharesPlayerWith(d, dupla2Obj)"
            >
              {{ d.nome }}
            </option>
          </select>

          <div v-if="dupla1Obj" class="team-panel__preview">
            <AppleAvatar
              :name="dupla1Obj.jogadores[0]?.nome || dupla1Obj.nome"
              :secondary-name="dupla1Obj.jogadores[1]?.nome"
              size="sm"
            />
            <span class="text-footnote">{{ dupla1Obj.nome }}</span>
          </div>

          <div class="score-control">
            <button
              type="button"
              class="score-control__btn tactile"
              aria-label="Diminuir pontos Dupla 1"
              @click="adjustScore(1, -1)"
            >
              <Minus :size="18" :stroke-width="2.6" />
            </button>
            <input
              v-model.number="pontos1"
              type="number"
              min="0"
              max="20"
              inputmode="numeric"
              class="score-control__input num-rounded"
              aria-label="Pontos Dupla 1"
            />
            <button
              type="button"
              class="score-control__btn tactile"
              aria-label="Aumentar pontos Dupla 1"
              @click="adjustScore(1, 1)"
            >
              <Plus :size="18" :stroke-width="2.6" />
            </button>
            <button
              type="button"
              class="score-control__twenty num-rounded tactile"
              @click="setScore(1, 20)"
            >
              20
            </button>
          </div>
        </AppleCard>

        <!-- Dupla 2 -->
        <AppleCard padding="md" class="team-panel team-panel--red">
          <div class="team-panel__header">
            <span class="apple-pill apple-pill-red">Dupla 2</span>
            <button
              type="button"
              class="team-panel__new-btn text-footnote"
              @click="toggleCreateDupla(2)"
            >
              <UserPlus :size="14" />
              {{ creatingSlot === 2 ? 'Fechar' : 'Nova Dupla' }}
            </button>
          </div>

          <div v-if="creatingSlot === 2" class="quick-dupla-box">
            <div class="text-caption-1 quick-dupla-box__title">Criar dupla rápida</div>
            <select v-model="newJ1" class="apple-select">
              <option value="">Jogador 1...</option>
              <option v-for="j in matches.jogadores" :key="j.id" :value="j.id">
                {{ j.nome }}
              </option>
            </select>
            <select v-model="newJ2" class="apple-select">
              <option value="">Jogador 2...</option>
              <option
                v-for="j in matches.jogadores"
                :key="j.id"
                :value="j.id"
                :disabled="j.id === Number(newJ1)"
              >
                {{ j.nome }}
              </option>
            </select>
            <AppleButton
              size="sm"
              block
              :loading="creatingDupla"
              @click="handleCreateDupla"
            >
              <Check :size="15" />
              Criar e selecionar
            </AppleButton>
          </div>

          <select v-model="dupla2Id" class="apple-select">
            <option value="">Selecione a Dupla 2...</option>
            <option
              v-for="d in matches.duplas"
              :key="d.id"
              :value="d.id"
              :disabled="sharesPlayerWith(d, dupla1Obj)"
            >
              {{ d.nome }}
            </option>
          </select>

          <div v-if="dupla2Obj" class="team-panel__preview">
            <AppleAvatar
              :name="dupla2Obj.jogadores[0]?.nome || dupla2Obj.nome"
              :secondary-name="dupla2Obj.jogadores[1]?.nome"
              size="sm"
            />
            <span class="text-footnote">{{ dupla2Obj.nome }}</span>
          </div>

          <div class="score-control">
            <button
              type="button"
              class="score-control__btn tactile"
              aria-label="Diminuir pontos Dupla 2"
              @click="adjustScore(2, -1)"
            >
              <Minus :size="18" :stroke-width="2.6" />
            </button>
            <input
              v-model.number="pontos2"
              type="number"
              min="0"
              max="20"
              inputmode="numeric"
              class="score-control__input num-rounded"
              aria-label="Pontos Dupla 2"
            />
            <button
              type="button"
              class="score-control__btn tactile"
              aria-label="Aumentar pontos Dupla 2"
              @click="adjustScore(2, 1)"
            >
              <Plus :size="18" :stroke-width="2.6" />
            </button>
            <button
              type="button"
              class="score-control__twenty num-rounded tactile"
              @click="setScore(2, 20)"
            >
              20
            </button>
          </div>
        </AppleCard>
      </div>

      <!-- Vai a 2 (quando 20 x 19) -->
      <div v-if="isTwentyNineteen" class="vai-a-dois-card">
        <div class="vai-a-dois-card__info">
          <div class="vai-a-dois-card__title">
            <Zap :size="15" />
            <span class="text-subheadline">Decidido no Vai a 2</span>
          </div>
          <p class="text-caption-1 vai-a-dois-card__desc">
            Empatou em 19 × 19 e o vencedor fez 2 pontos seguidos.
          </p>
        </div>
        <button
          type="button"
          role="switch"
          :aria-checked="vaiADois"
          aria-label="Marcar partida como Vai a 2"
          class="ios-switch"
          :class="{ 'is-on': vaiADois }"
          @click="vaiADois = !vaiADois"
        >
          <span class="ios-switch__thumb" />
        </button>
      </div>

      <!-- Data da partida -->
      <div class="match-date-row">
        <div class="match-date-row__chips">
          <span class="text-footnote match-date-row__label">Data:</span>
          <button
            type="button"
            class="apple-pill tactile"
            :class="dataPartida === isoToday(0) ? 'apple-pill-blue' : 'apple-pill-gray'"
            @click="dataPartida = isoToday(0)"
          >
            Hoje
          </button>
          <button
            type="button"
            class="apple-pill tactile"
            :class="dataPartida === isoToday(-1) ? 'apple-pill-blue' : 'apple-pill-gray'"
            @click="dataPartida = isoToday(-1)"
          >
            Ontem
          </button>
        </div>
        <input v-model="dataPartida" type="date" class="apple-date-input" />
      </div>

      <!-- Status ao vivo -->
      <div v-if="!validation.valid" class="match-banner match-banner--muted">
        <AlertCircle :size="16" />
        <span class="text-footnote">{{ validation.reason }}</span>
      </div>
      <div
        v-else-if="validation.isCapotinho"
        class="match-banner match-banner--capotinho"
      >
        <Flame :size="18" />
        <div class="text-footnote">
          <strong>CAPOTINHO!</strong> {{ validation.vencedor?.nome }} vence e
          {{ validation.perdedor?.nome }} fica com {{ validation.minP }} pontos.
        </div>
      </div>
      <div
        v-else-if="validation.isVaiADois"
        class="match-banner match-banner--vai-a-dois"
      >
        <Zap :size="18" />
        <div class="text-footnote">
          <strong>VAI A 2!</strong> {{ validation.vencedor?.nome }} fechou
          {{ pontos1 }} × {{ pontos2 }} após empate em 19 × 19.
        </div>
      </div>
      <div v-else class="match-banner match-banner--ok">
        <Trophy :size="17" />
        <span class="text-footnote">
          Vitória de <strong>{{ validation.vencedor?.nome }}</strong>
          ({{ pontos1 }} × {{ pontos2 }})
        </span>
      </div>

      <AppleButton
        type="submit"
        size="lg"
        block
        :disabled="!validation.valid"
        :loading="submitting"
      >
        <Trophy :size="18" />
        Registrar Partida
      </AppleButton>
    </form>

    <AppleAlertDialog
      :open="confirmCapotinhoOpen"
      title="Confirmar Capotinho!"
      :message="`${validation.perdedor?.nome || 'A dupla perdedora'} fez apenas ${validation.minP ?? ''} pontos. Confirmar registro com capotinho?`"
      confirm-label="Registrar"
      cancel-label="Revisar"
      :loading="submitting"
      @confirm="persistMatch"
      @cancel="confirmCapotinhoOpen = false"
    />
  </AppleSheet>
</template>

<style scoped>
.match-auth-gate {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
  padding: 16px 8px;
}

.match-auth-gate__icon {
  width: 54px;
  height: 54px;
  border-radius: 16px;
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.match-auth-gate__desc {
  color: var(--label-secondary);
  max-width: 340px;
  margin-bottom: 6px;
}

.match-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.match-teams-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 640px) {
  .match-teams-grid {
    grid-template-columns: 1fr 1fr;
  }
}

.team-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.team-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.team-panel__new-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--apple-blue);
  font-weight: 600;
}

.team-panel__preview {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--label-secondary);
}

.quick-dupla-box {
  background: var(--bg-grouped-tertiary);
  border-radius: 12px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-dupla-box__title {
  color: var(--label-secondary);
}

.apple-select {
  width: 100%;
  height: 40px;
  border-radius: 10px;
  border: none;
  background: var(--fill-tertiary);
  padding: 0 10px;
  font-size: 14px;
  font-weight: 500;
  color: var(--label-primary);
}

.score-control {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: auto;
  padding-top: 4px;
}

.score-control__btn {
  width: 40px;
  height: 44px;
  border-radius: 12px;
  background: var(--fill-tertiary);
  color: var(--label-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.score-control__btn:hover {
  background: var(--fill-secondary);
}

.score-control__input {
  flex: 1;
  min-width: 0;
  height: 48px;
  text-align: center;
  font-size: 28px;
  font-weight: 700;
  border: none;
  border-radius: 12px;
  background: var(--bg-grouped-tertiary);
}

.score-control__twenty {
  height: 44px;
  padding: 0 12px;
  border-radius: 12px;
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
  font-size: 15px;
  font-weight: 700;
}

.match-date-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  padding: 10px 14px;
  border-radius: 14px;
  background: var(--bg-grouped-secondary);
  box-shadow: var(--shadow-card);
}

.match-date-row__chips {
  display: flex;
  align-items: center;
  gap: 8px;
}

.match-date-row__label {
  color: var(--label-secondary);
}

.apple-date-input {
  height: 34px;
  border: none;
  border-radius: 9px;
  padding: 0 10px;
  background: var(--fill-tertiary);
  font-size: 14px;
}

.match-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 14px;
  border-radius: 12px;
}

.match-banner--muted {
  background: var(--fill-tertiary);
  color: var(--label-secondary);
}

.match-banner--ok {
  background: var(--apple-green-soft);
  color: var(--apple-green-text);
}

.match-banner--capotinho {
  background: var(--apple-orange-soft);
  color: var(--apple-orange-text);
}

.match-banner--vai-a-dois {
  background: var(--apple-indigo-soft);
  color: var(--apple-indigo);
}

.vai-a-dois-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--bg-grouped-secondary);
  box-shadow: var(--shadow-card);
}

.vai-a-dois-card__info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.vai-a-dois-card__title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: var(--apple-indigo);
}

.vai-a-dois-card__desc {
  color: var(--label-secondary);
}

.ios-switch {
  position: relative;
  width: 50px;
  height: 30px;
  border-radius: 9999px;
  background: var(--fill-secondary);
  transition: background-color 180ms var(--ease-ios);
  flex-shrink: 0;
  padding: 2px;
}

.ios-switch.is-on {
  background: var(--apple-indigo);
}

.ios-switch__thumb {
  display: block;
  width: 26px;
  height: 26px;
  border-radius: 9999px;
  background: #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.22);
  transform: translateX(0);
  transition: transform 180ms var(--ease-ios);
}

.ios-switch.is-on .ios-switch__thumb {
  transform: translateX(20px);
}

.match-banner--error {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}
</style>
