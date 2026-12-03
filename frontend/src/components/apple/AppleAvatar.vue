<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    name: string
    secondaryName?: string
    size?: 'sm' | 'md' | 'lg' | 'xl'
  }>(),
  {
    secondaryName: '',
    size: 'md',
  },
)

const PALETTE = [
  ['#007AFF', '#5856D6'],
  ['#34C759', '#30B0C7'],
  ['#FF9500', '#FF3B30'],
  ['#AF52DE', '#FF2D55'],
  ['#30B0C7', '#007AFF'],
  ['#FF2D55', '#FF9500'],
  ['#5856D6', '#AF52DE'],
]

function initialsFor(raw: string): string {
  const parts = raw.trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '?'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function gradientFor(raw: string): string {
  let hash = 0
  for (let i = 0; i < raw.length; i++) {
    hash = (hash * 31 + raw.charCodeAt(i)) >>> 0
  }
  const [c1, c2] = PALETTE[hash % PALETTE.length]
  return `linear-gradient(135deg, ${c1}, ${c2})`
}

const primaryInitials = computed(() => initialsFor(props.name))
const primaryBg = computed(() => gradientFor(props.name))
const secondaryInitials = computed(() =>
  props.secondaryName ? initialsFor(props.secondaryName) : '',
)
const secondaryBg = computed(() =>
  props.secondaryName ? gradientFor(props.secondaryName) : '',
)
</script>

<template>
  <div v-if="secondaryName" class="apple-avatar-stack" :class="`apple-avatar-stack--${size}`">
    <span class="apple-avatar" :class="`apple-avatar--${size}`" :style="{ background: primaryBg }">
      {{ primaryInitials }}
    </span>
    <span
      class="apple-avatar apple-avatar--stacked-second"
      :class="`apple-avatar--${size}`"
      :style="{ background: secondaryBg }"
    >
      {{ secondaryInitials }}
    </span>
  </div>
  <span
    v-else
    class="apple-avatar"
    :class="`apple-avatar--${size}`"
    :style="{ background: primaryBg }"
  >
    {{ primaryInitials }}
  </span>
</template>

<style scoped>
.apple-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  color: #ffffff;
  font-family: var(--font-rounded);
  font-weight: 700;
  letter-spacing: -0.02em;
  flex-shrink: 0;
  user-select: none;
}

.apple-avatar--sm {
  width: 28px;
  height: 28px;
  font-size: 11px;
}

.apple-avatar--md {
  width: 38px;
  height: 38px;
  font-size: 14px;
}

.apple-avatar--lg {
  width: 50px;
  height: 50px;
  font-size: 18px;
}

.apple-avatar--xl {
  width: 68px;
  height: 68px;
  font-size: 24px;
}

.apple-avatar-stack {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
}

.apple-avatar--stacked-second {
  margin-left: -10px;
  box-shadow: 0 0 0 2px var(--bg-grouped-secondary);
}

.apple-avatar-stack--sm .apple-avatar--stacked-second {
  margin-left: -8px;
}

.apple-avatar-stack--lg .apple-avatar--stacked-second {
  margin-left: -14px;
}
</style>
