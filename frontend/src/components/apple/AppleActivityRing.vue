<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number
    size?: number
    strokeWidth?: number
    showLabel?: boolean
  }>(),
  {
    size: 48,
    strokeWidth: 5,
    showLabel: true,
  },
)

const clamped = computed(() => Math.max(0, Math.min(100, props.value)))
const radius = computed(() => (props.size - props.strokeWidth) / 2)
const circumference = computed(() => 2 * Math.PI * radius.value)
const dashOffset = computed(
  () => circumference.value * (1 - clamped.value / 100),
)

const strokeColor = computed(() => {
  if (clamped.value >= 70) return 'var(--apple-green)'
  if (clamped.value >= 50) return 'var(--apple-orange)'
  return 'var(--apple-red)'
})
</script>

<template>
  <div class="apple-ring" :style="{ width: `${size}px`, height: `${size}px` }">
    <svg :width="size" :height="size" :viewBox="`0 0 ${size} ${size}`">
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        stroke="var(--fill-tertiary)"
        :stroke-width="strokeWidth"
      />
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radius"
        fill="none"
        :stroke="strokeColor"
        :stroke-width="strokeWidth"
        stroke-linecap="round"
        :stroke-dasharray="circumference"
        :stroke-dashoffset="dashOffset"
        class="apple-ring__arc"
      />
    </svg>
    <span v-if="showLabel" class="apple-ring__label num-rounded">
      {{ Math.round(clamped) }}%
    </span>
  </div>
</template>

<style scoped>
.apple-ring {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.apple-ring svg {
  transform: rotate(-90deg);
}

.apple-ring__arc {
  transition: stroke-dashoffset 600ms var(--ease-ios), stroke 250ms ease;
}

.apple-ring__label {
  position: absolute;
  font-size: 11px;
  font-weight: 700;
  color: var(--label-primary);
}
</style>
