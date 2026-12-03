<script setup lang="ts">
import { Minus, Plus } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    modelValue: number
    min?: number
    max?: number
    label?: string
  }>(),
  {
    min: 1,
    max: 100,
    label: '',
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: number]
}>()

function decrement() {
  if (props.modelValue > props.min) {
    emit('update:modelValue', props.modelValue - 1)
  }
}

function increment() {
  if (props.modelValue < props.max) {
    emit('update:modelValue', props.modelValue + 1)
  }
}
</script>

<template>
  <div class="apple-stepper-wrap">
    <span v-if="label" class="apple-stepper-label text-footnote">{{ label }}</span>
    <div class="apple-stepper">
      <button
        type="button"
        class="apple-stepper__btn tactile"
        :disabled="modelValue <= min"
        aria-label="Diminuir"
        @click="decrement"
      >
        <Minus :size="15" :stroke-width="2.4" />
      </button>
      <span class="apple-stepper__val num-rounded">{{ modelValue }}</span>
      <button
        type="button"
        class="apple-stepper__btn tactile"
        :disabled="modelValue >= max"
        aria-label="Aumentar"
        @click="increment"
      >
        <Plus :size="15" :stroke-width="2.4" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.apple-stepper-wrap {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.apple-stepper-label {
  color: var(--label-secondary);
}

.apple-stepper {
  display: inline-flex;
  align-items: center;
  height: 34px;
  border-radius: 10px;
  background: var(--fill-tertiary);
  padding: 2px;
}

.apple-stepper__btn {
  width: 34px;
  height: 30px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  color: var(--label-primary);
}

.apple-stepper__btn:hover:not(:disabled) {
  background: var(--fill-secondary);
}

.apple-stepper__btn:disabled {
  color: var(--label-tertiary);
}

.apple-stepper__val {
  min-width: 28px;
  text-align: center;
  font-size: 14px;
  font-weight: 600;
}
</style>
