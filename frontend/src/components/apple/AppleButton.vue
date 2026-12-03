<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    variant?: 'filled' | 'tinted' | 'gray' | 'plain' | 'destructive'
    size?: 'sm' | 'md' | 'lg'
    block?: boolean
    loading?: boolean
    disabled?: boolean
    type?: 'button' | 'submit' | 'reset'
  }>(),
  {
    variant: 'filled',
    size: 'md',
    block: false,
    loading: false,
    disabled: false,
    type: 'button',
  },
)

const classes = computed(() => [
  'apple-btn',
  'tactile',
  `apple-btn--${props.variant}`,
  `apple-btn--${props.size}`,
  { 'apple-btn--block': props.block, 'apple-btn--loading': props.loading },
])
</script>

<template>
  <button :type="type" :class="classes" :disabled="disabled || loading">
    <span v-if="loading" class="apple-spinner" aria-hidden="true" />
    <span class="apple-btn__content">
      <slot />
    </span>
  </button>
</template>

<style scoped>
.apple-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-family: var(--font-sans);
  font-weight: 600;
  border-radius: var(--radius-md);
  white-space: nowrap;
  user-select: none;
  position: relative;
}

.apple-btn--sm {
  height: 34px;
  padding: 0 14px;
  font-size: 14px;
  border-radius: 10px;
}

.apple-btn--md {
  height: 44px;
  padding: 0 18px;
  font-size: 16px;
}

.apple-btn--lg {
  height: 50px;
  padding: 0 22px;
  font-size: 17px;
  border-radius: 14px;
}

.apple-btn--block {
  width: 100%;
}

.apple-btn--filled {
  background: var(--apple-blue);
  color: #ffffff;
}

.apple-btn--filled:hover:not(:disabled) {
  filter: brightness(1.06);
}

.apple-btn--tinted {
  background: var(--apple-blue-soft);
  color: var(--apple-blue);
}

.apple-btn--tinted:hover:not(:disabled) {
  background: rgba(0, 122, 255, 0.2);
}

.apple-btn--gray {
  background: var(--fill-tertiary);
  color: var(--label-primary);
}

.apple-btn--gray:hover:not(:disabled) {
  background: var(--fill-secondary);
}

.apple-btn--plain {
  background: transparent;
  color: var(--apple-blue);
  padding-inline: 8px;
}

.apple-btn--destructive {
  background: var(--apple-red-soft);
  color: var(--apple-red-text);
}

.apple-btn--destructive:hover:not(:disabled) {
  background: rgba(255, 59, 48, 0.2);
}

.apple-btn:disabled {
  opacity: 0.45;
}

.apple-btn__content {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

.apple-spinner {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-right-color: transparent;
  animation: apple-spin 0.75s linear infinite;
}

@keyframes apple-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
