<script setup lang="ts">
import { computed } from 'vue'

export interface SegmentedOption {
  value: string
  label: string
}

const props = withDefaults(
  defineProps<{
    modelValue: string
    options: SegmentedOption[]
    size?: 'sm' | 'md'
    ariaLabel?: string
  }>(),
  {
    size: 'md',
    ariaLabel: 'Seletor de segmento',
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const activeIndex = computed(() =>
  Math.max(
    0,
    props.options.findIndex((o) => o.value === props.modelValue),
  ),
)

const thumbStyle = computed(() => {
  const count = Math.max(1, props.options.length)
  return {
    width: `calc((100% - 4px) / ${count})`,
    transform: `translateX(${activeIndex.value * 100}%)`,
  }
})
</script>

<template>
  <div
    class="apple-segmented"
    :class="`apple-segmented--${size}`"
    role="tablist"
    :aria-label="ariaLabel"
  >
    <div class="apple-segmented__thumb" :style="thumbStyle" aria-hidden="true" />
    <button
      v-for="opt in options"
      :key="opt.value"
      type="button"
      role="tab"
      :aria-selected="opt.value === modelValue"
      class="apple-segmented__item"
      :class="{ 'is-active': opt.value === modelValue }"
      @click="emit('update:modelValue', opt.value)"
    >
      {{ opt.label }}
    </button>
  </div>
</template>

<style scoped>
.apple-segmented {
  position: relative;
  display: inline-grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  padding: 2px;
  border-radius: 10px;
  background: var(--fill-tertiary);
  user-select: none;
  min-width: 0;
}

.apple-segmented--sm {
  height: 32px;
}

.apple-segmented--md {
  height: 36px;
}

.apple-segmented__thumb {
  position: absolute;
  top: 2px;
  bottom: 2px;
  left: 2px;
  border-radius: 8px;
  background: var(--segmented-thumb-bg);
  box-shadow: var(--segmented-thumb-shadow);
  transition: transform 280ms var(--ease-spring);
  pointer-events: none;
}

.apple-segmented__item {
  position: relative;
  z-index: 1;
  padding: 0 12px;
  font-size: 13px;
  font-weight: 500;
  color: var(--label-primary);
  white-space: nowrap;
  border-radius: 8px;
  transition: font-weight 120ms ease, color 150ms ease;
}

.apple-segmented__item.is-active {
  font-weight: 600;
}
</style>
