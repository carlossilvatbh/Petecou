<script setup lang="ts">
import { ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    length?: number
    disabled?: boolean
  }>(),
  {
    length: 6,
    disabled: false,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
  complete: [value: string]
}>()

const digits = ref<string[]>(Array.from({ length: props.length }, () => ''))
const inputs = ref<Array<HTMLInputElement | null>>([])

watch(
  () => props.modelValue,
  (val) => {
    const clean = (val || '').replace(/\D/g, '').slice(0, props.length)
    digits.value = Array.from({ length: props.length }, (_, i) => clean[i] || '')
  },
  { immediate: true },
)

function syncEmit() {
  const joined = digits.value.join('')
  emit('update:modelValue', joined)
  if (joined.length === props.length) {
    emit('complete', joined)
  }
}

function handleInput(index: number, e: Event) {
  const target = e.target as HTMLInputElement
  const raw = target.value.replace(/\D/g, '')

  if (!raw) {
    digits.value[index] = ''
    syncEmit()
    return
  }

  if (raw.length > 1) {
    const chars = raw.slice(0, props.length - index).split('')
    chars.forEach((ch, offset) => {
      digits.value[index + offset] = ch
    })
    const nextIdx = Math.min(props.length - 1, index + chars.length)
    inputs.value[nextIdx]?.focus()
    syncEmit()
    return
  }

  digits.value[index] = raw
  if (index < props.length - 1) {
    inputs.value[index + 1]?.focus()
  }
  syncEmit()
}

function handleKeydown(index: number, e: KeyboardEvent) {
  if (e.key === 'Backspace' && !digits.value[index] && index > 0) {
    digits.value[index - 1] = ''
    inputs.value[index - 1]?.focus()
    syncEmit()
  } else if (e.key === 'ArrowLeft' && index > 0) {
    inputs.value[index - 1]?.focus()
  } else if (e.key === 'ArrowRight' && index < props.length - 1) {
    inputs.value[index + 1]?.focus()
  }
}

function handlePaste(e: ClipboardEvent) {
  const text = e.clipboardData?.getData('text') || ''
  const clean = text.replace(/\D/g, '').slice(0, props.length)
  if (!clean) return
  e.preventDefault()
  for (let i = 0; i < props.length; i++) {
    digits.value[i] = clean[i] || ''
  }
  const focusIdx = Math.min(props.length - 1, clean.length)
  inputs.value[focusIdx]?.focus()
  syncEmit()
}
</script>

<template>
  <div class="apple-otp" @paste="handlePaste">
    <input
      v-for="(_, index) in length"
      :key="index"
      :ref="(el) => (inputs[index] = el as HTMLInputElement | null)"
      type="text"
      inputmode="numeric"
      maxlength="6"
      :autocomplete="index === 0 ? 'one-time-code' : 'off'"
      :disabled="disabled"
      :value="digits[index]"
      :aria-label="`Dígito ${index + 1}`"
      class="apple-otp__box num-rounded"
      :class="{ 'is-filled': Boolean(digits[index]) }"
      @input="handleInput(index, $event)"
      @keydown="handleKeydown(index, $event)"
    />
  </div>
</template>

<style scoped>
.apple-otp {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 8px;
}

.apple-otp__box {
  width: 100%;
  height: 54px;
  text-align: center;
  font-size: 24px;
  font-weight: 700;
  border-radius: 12px;
  background: var(--fill-tertiary);
  border: 1.5px solid transparent;
  color: var(--label-primary);
  transition: border-color 160ms ease, background-color 160ms ease, transform 140ms ease;
}

.apple-otp__box:focus {
  outline: none;
  border-color: var(--apple-blue);
  background: var(--bg-grouped-secondary);
  transform: translateY(-1px);
}

.apple-otp__box.is-filled {
  background: var(--bg-grouped-secondary);
  box-shadow: var(--shadow-card);
}
</style>
