<script setup lang="ts">
import { AlertCircle, CheckCircle2, Info, AlertTriangle, X } from 'lucide-vue-next'
import { useUiStore } from '@/stores/ui'

const ui = useUiStore()
</script>

<template>
  <Teleport to="body">
    <div class="apple-toast-stack" aria-live="polite">
      <TransitionGroup name="ios-toast">
        <div
          v-for="toast in ui.toasts"
          :key="toast.id"
          class="apple-toast material-glass"
          :class="`apple-toast--${toast.variant}`"
        >
          <span class="apple-toast__icon">
            <CheckCircle2 v-if="toast.variant === 'success'" :size="18" />
            <AlertTriangle v-else-if="toast.variant === 'warning'" :size="18" />
            <AlertCircle v-else-if="toast.variant === 'error'" :size="18" />
            <Info v-else :size="18" />
          </span>
          <div class="apple-toast__text">
            <p class="text-footnote apple-toast__title">{{ toast.title }}</p>
            <p v-if="toast.message" class="text-caption-1 apple-toast__msg">
              {{ toast.message }}
            </p>
          </div>
          <button
            type="button"
            class="apple-toast__close"
            aria-label="Fechar aviso"
            @click="ui.dismissToast(toast.id)"
          >
            <X :size="14" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.apple-toast-stack {
  position: fixed;
  top: calc(12px + env(safe-area-inset-top));
  left: 50%;
  transform: translateX(-50%);
  z-index: 150;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  width: min(420px, calc(100vw - 24px));
  pointer-events: none;
}

.apple-toast {
  pointer-events: auto;
  width: 100%;
  border-radius: var(--radius-pill);
  padding: 10px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
}

.apple-toast__icon {
  display: flex;
  flex-shrink: 0;
}

.apple-toast--success .apple-toast__icon {
  color: var(--apple-green);
}

.apple-toast--warning .apple-toast__icon {
  color: var(--apple-orange);
}

.apple-toast--error .apple-toast__icon {
  color: var(--apple-red);
}

.apple-toast--info .apple-toast__icon {
  color: var(--apple-blue);
}

.apple-toast__text {
  flex: 1;
  min-width: 0;
}

.apple-toast__title {
  font-weight: 600;
  color: var(--label-primary);
}

.apple-toast__msg {
  color: var(--label-secondary);
}

.apple-toast__close {
  color: var(--label-tertiary);
  padding: 4px;
  display: flex;
}
</style>
