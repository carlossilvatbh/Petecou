<script setup lang="ts">
import { ChevronRight } from 'lucide-vue-next'

withDefaults(
  defineProps<{
    clickable?: boolean
    chevron?: boolean
  }>(),
  {
    clickable: false,
    chevron: false,
  },
)
</script>

<template>
  <component
    :is="clickable ? 'button' : 'div'"
    :type="clickable ? 'button' : undefined"
    class="apple-list-row"
    :class="{ 'apple-list-row--clickable tactile': clickable }"
  >
    <div v-if="$slots.leading" class="apple-list-row__leading">
      <slot name="leading" />
    </div>
    <div class="apple-list-row__body">
      <div class="apple-list-row__main">
        <slot />
      </div>
      <div v-if="$slots.trailing || chevron" class="apple-list-row__trailing">
        <slot name="trailing" />
        <ChevronRight
          v-if="chevron"
          :size="17"
          :stroke-width="2.2"
          class="apple-list-row__chevron"
        />
      </div>
    </div>
  </component>
</template>

<style scoped>
.apple-list-row {
  display: flex;
  align-items: center;
  width: 100%;
  text-align: left;
  padding-left: 16px;
  min-height: 52px;
  background: transparent;
  position: relative;
}

.apple-list-row--clickable {
  cursor: pointer;
}

.apple-list-row--clickable:hover {
  background: var(--fill-quaternary);
}

.apple-list-row__leading {
  margin-right: 12px;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.apple-list-row__body {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 16px 12px 0;
  border-bottom: var(--hairline) solid var(--separator);
}

.apple-list-row:last-child .apple-list-row__body {
  border-bottom: none;
}

.apple-list-row__main {
  flex: 1;
  min-width: 0;
}

.apple-list-row__trailing {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.apple-list-row__chevron {
  color: var(--label-tertiary);
}
</style>
