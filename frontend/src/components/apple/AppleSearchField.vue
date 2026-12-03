<script setup lang="ts">
import { Search, X } from 'lucide-vue-next'

withDefaults(
  defineProps<{
    modelValue: string
    placeholder?: string
  }>(),
  {
    placeholder: 'Buscar',
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <div class="apple-search">
    <Search :size="16" :stroke-width="2.1" class="apple-search__icon" />
    <input
      type="search"
      class="apple-search__input"
      :value="modelValue"
      :placeholder="placeholder"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <button
      v-if="modelValue"
      type="button"
      class="apple-search__clear"
      aria-label="Limpar busca"
      @click="emit('update:modelValue', '')"
    >
      <X :size="12" :stroke-width="2.6" />
    </button>
  </div>
</template>

<style scoped>
.apple-search {
  position: relative;
  display: flex;
  align-items: center;
  height: 36px;
  border-radius: 10px;
  background: var(--fill-tertiary);
  padding: 0 10px;
  gap: 7px;
}

.apple-search:focus-within {
  box-shadow: 0 0 0 2px var(--apple-blue-soft);
}

.apple-search__icon {
  color: var(--label-secondary);
  flex-shrink: 0;
}

.apple-search__input {
  width: 100%;
  border: none;
  background: transparent;
  outline: none;
  font-size: 15px;
  color: var(--label-primary);
}

.apple-search__input::placeholder {
  color: var(--label-secondary);
}

.apple-search__input::-webkit-search-cancel-button {
  -webkit-appearance: none;
}

.apple-search__clear {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--label-tertiary);
  color: var(--bg-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
</style>
