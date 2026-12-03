<script setup lang="ts">
defineProps<{
  header?: string
  footer?: string
}>()
</script>

<template>
  <section class="apple-grouped-section">
    <div v-if="header || $slots.header" class="apple-grouped-header text-footnote">
      <slot name="header">{{ header }}</slot>
    </div>
    <div class="apple-grouped-list material-card">
      <slot />
    </div>
    <div v-if="footer || $slots.footer" class="apple-grouped-footer text-footnote">
      <slot name="footer">{{ footer }}</slot>
    </div>
  </section>
</template>

<style scoped>
.apple-grouped-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.apple-grouped-header {
  padding: 0 16px;
  color: var(--label-secondary);
  text-transform: uppercase;
  letter-spacing: 0.4px;
  font-weight: 500;
}

.apple-grouped-list {
  overflow: hidden;
}

.apple-grouped-footer {
  padding: 0 16px;
  color: var(--label-secondary);
}
</style>
