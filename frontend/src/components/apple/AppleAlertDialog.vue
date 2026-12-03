<script setup lang="ts">
withDefaults(
  defineProps<{
    open: boolean
    title: string
    message: string
    confirmLabel?: string
    cancelLabel?: string
    destructive?: boolean
    loading?: boolean
  }>(),
  {
    confirmLabel: 'Confirmar',
    cancelLabel: 'Cancelar',
    destructive: false,
    loading: false,
  },
)

const emit = defineEmits<{
  confirm: []
  cancel: []
}>()
</script>

<template>
  <Teleport to="body">
    <Transition name="ios-backdrop">
      <div v-if="open" class="apple-alert-backdrop" @click.self="emit('cancel')">
        <Transition name="ios-alert" appear>
          <div v-if="open" class="apple-alert material-glass" role="alertdialog" aria-modal="true">
            <div class="apple-alert__content">
              <h3 class="text-headline">{{ title }}</h3>
              <p class="text-footnote apple-alert__message">{{ message }}</p>
            </div>
            <div class="apple-alert__actions hairline-top">
              <button
                type="button"
                class="apple-alert__btn tactile"
                :disabled="loading"
                @click="emit('cancel')"
              >
                {{ cancelLabel }}
              </button>
              <button
                type="button"
                class="apple-alert__btn apple-alert__btn--confirm tactile"
                :class="{ 'is-destructive': destructive }"
                :disabled="loading"
                @click="emit('confirm')"
              >
                {{ loading ? 'Aguarde...' : confirmLabel }}
              </button>
            </div>
          </div>
        </Transition>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.apple-alert-backdrop {
  position: fixed;
  inset: 0;
  z-index: 120;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.apple-alert {
  width: 100%;
  max-width: 300px;
  border-radius: 16px;
  overflow: hidden;
  text-align: center;
  background: var(--bg-grouped-secondary);
}

.apple-alert__content {
  padding: 20px 18px 18px;
}

.apple-alert__message {
  color: var(--label-secondary);
  margin-top: 6px;
  line-height: 1.4;
}

.apple-alert__actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
}

.apple-alert__btn {
  height: 44px;
  font-size: 16px;
  color: var(--apple-blue);
  border-right: var(--hairline) solid var(--separator);
}

.apple-alert__btn:last-child {
  border-right: none;
}

.apple-alert__btn:hover:not(:disabled) {
  background: var(--fill-quaternary);
}

.apple-alert__btn--confirm {
  font-weight: 600;
}

.apple-alert__btn--confirm.is-destructive {
  color: var(--apple-red-text);
}
</style>
