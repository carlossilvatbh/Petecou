<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Award } from 'lucide-vue-next'
import AppleButton from '@/components/apple/AppleButton.vue'
import AppleSegmentedControl from '@/components/apple/AppleSegmentedControl.vue'
import AppleSheet from '@/components/apple/AppleSheet.vue'
import AppleStepper from '@/components/apple/AppleStepper.vue'
import { ApiError } from '@/services/api'
import { useAwardsStore } from '@/stores/awards'
import { useMatchesStore } from '@/stores/matches'
import { useUiStore } from '@/stores/ui'
import type { CategoriaPremiacao, Premiacao } from '@/types'
import { AWARD_META } from '@/utils/formatters'

const props = defineProps<{
  open: boolean
  editing: Premiacao | null
  defaultAno?: number
  defaultCategoria?: CategoriaPremiacao
}>()

const emit = defineEmits<{
  close: []
  saved: []
}>()

const awards = useAwardsStore()
const matches = useMatchesStore()
const ui = useUiStore()

const currentYear = new Date().getFullYear()
const ano = ref(currentYear - 1)
const categoria = ref<CategoriaPremiacao>('juninho')
const jogadorId = ref<number | ''>('')
const descricao = ref('')
const saving = ref(false)
const errorMsg = ref('')

const categoriaOptions = [
  { value: 'juninho', label: 'Juninho' },
  { value: 'mane', label: 'Mané' },
  { value: 'pior_do_ano', label: 'Pior do Ano' },
]

watch(
  () => props.open,
  async (isOpen) => {
    if (!isOpen) return
    errorMsg.value = ''
    try {
      await matches.fetchDuplasAndJogadores()
    } catch {
      ui.showToast('Erro ao carregar jogadores', 'error')
    }

    if (props.editing) {
      ano.value = props.editing.ano
      categoria.value = props.editing.categoria
      jogadorId.value = props.editing.jogador.id
      descricao.value = props.editing.descricao
    } else {
      ano.value = props.defaultAno || currentYear - 1
      categoria.value = props.defaultCategoria || 'juninho'
      jogadorId.value = ''
      descricao.value = ''
    }
  },
)

const selectedMeta = computed(() => AWARD_META[categoria.value])

async function handleSubmit() {
  errorMsg.value = ''
  if (!jogadorId.value) {
    errorMsg.value = 'Selecione o jogador premiado.'
    return
  }

  saving.value = true
  try {
    if (props.editing) {
      await awards.updateAward(props.editing.id, {
        ano: ano.value,
        categoria: categoria.value,
        jogador_id: Number(jogadorId.value),
        descricao: descricao.value,
      })
      ui.showToast('Premiação atualizada!', 'success')
    } else {
      await awards.createAward({
        ano: ano.value,
        categoria: categoria.value,
        jogador_id: Number(jogadorId.value),
        descricao: descricao.value,
      })
      ui.showToast('Premiação registrada!', 'success')
    }
    emit('saved')
    emit('close')
  } catch (err) {
    errorMsg.value =
      err instanceof ApiError ? err.message : 'Não foi possível salvar a premiação.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <AppleSheet
    :open="open"
    :title="editing ? 'Editar Premiação' : 'Registrar Premiação'"
    subtitle="Galeria histórica dos anos anteriores"
    @close="emit('close')"
  >
    <form class="award-form" @submit.prevent="handleSubmit">
      <div v-if="errorMsg" class="award-form__error text-footnote">
        {{ errorMsg }}
      </div>

      <div class="award-form__field">
        <span class="text-footnote award-form__label">Categoria</span>
        <AppleSegmentedControl
          v-model="categoria"
          :options="categoriaOptions"
          aria-label="Categoria da premiação"
        />
        <p class="text-caption-1 award-form__hint">
          {{ selectedMeta.tagline }}
        </p>
      </div>

      <div class="award-form__row">
        <div class="award-form__field">
          <span class="text-footnote award-form__label">Ano da Temporada</span>
          <AppleStepper v-model="ano" :min="2000" :max="currentYear + 1" />
        </div>

        <div class="award-form__field award-form__field--grow">
          <label for="award-jogador" class="text-footnote award-form__label">
            Jogador Premiado
          </label>
          <select id="award-jogador" v-model="jogadorId" class="award-form__select">
            <option value="">Selecione um jogador...</option>
            <option v-for="j in matches.jogadores" :key="j.id" :value="j.id">
              {{ j.nome }}
            </option>
          </select>
        </div>
      </div>

      <div class="award-form__field">
        <label for="award-desc" class="text-footnote award-form__label">
          Resenha / Motivo (opcional)
        </label>
        <textarea
          id="award-desc"
          v-model="descricao"
          rows="3"
          placeholder="Conte por que esse prêmio foi merecido..."
          class="award-form__textarea"
        />
      </div>

      <AppleButton type="submit" size="lg" block :loading="saving">
        <Award :size="18" />
        {{ editing ? 'Salvar Alterações' : 'Confirmar Premiação' }}
      </AppleButton>
    </form>
  </AppleSheet>
</template>

<style scoped>
.award-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.award-form__error {
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.award-form__field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.award-form__field--grow {
  flex: 1;
  min-width: 180px;
}

.award-form__label {
  color: var(--label-secondary);
  font-weight: 600;
}

.award-form__hint {
  color: var(--label-secondary);
}

.award-form__row {
  display: flex;
  align-items: flex-end;
  gap: 14px;
  flex-wrap: wrap;
}

.award-form__select,
.award-form__textarea {
  width: 100%;
  border: none;
  border-radius: 12px;
  background: var(--fill-tertiary);
  padding: 10px 12px;
  font-size: 15px;
  color: var(--label-primary);
}

.award-form__select {
  height: 42px;
}

.award-form__textarea {
  resize: vertical;
  min-height: 84px;
}
</style>
