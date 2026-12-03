<script setup lang="ts">
withDefaults(
  defineProps<{
    interactive?: boolean
    padding?: 'none' | 'sm' | 'md' | 'lg'
  }>(),
  {
    interactive: false,
    padding: 'md',
  },
)
</script>

<template>
  <div
    class="apple-card material-card"
    :class="[
      `apple-card--pad-${padding}`,
      { 'apple-card--interactive tactile': interactive },
    ]"
  >
    <slot />
  </div>
</template>

<style scoped>
.apple-card {
  position: relative;
  overflow: hidden;
}

.apple-card--pad-none {
  padding: 0;
}

.apple-card--pad-sm {
  padding: 12px 14px;
}

.apple-card--pad-md {
  padding: 16px 18px;
}

.apple-card--pad-lg {
  padding: 20px 22px;
}

.apple-card--interactive {
  cursor: pointer;
}

.apple-card--interactive:hover {
  box-shadow: var(--shadow-elevated);
}
</style>
