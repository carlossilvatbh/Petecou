<script setup lang="ts">
import { onBeforeUnmount, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    open: boolean
    title?: string
    subtitle?: string
    width?: 'md' | 'lg'
  }>(),
  {
    title: '',
    subtitle: '',
    width: 'md',
  },
)

const emit = defineEmits<{
  close: []
}>()

function onKeyDown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.open) {
    emit('close')
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      document.body.style.overflow = 'hidden'
      window.addEventListener('keydown', onKeyDown)
    } else {
      document.body.style.overflow = ''
      window.removeEventListener('keydown', onKeyDown)
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  document.body.style.overflow = ''
  window.removeEventListener('keydown', onKeyDown)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="ios-backdrop">
      <div
        v-if="open"
        class="apple-sheet-backdrop"
        @click.self="emit('close')"
      >
        <Transition name="ios-sheet" appear>
          <div
            v-if="open"
            class="apple-sheet"
            :class="`apple-sheet--${width}`"
            role="dialog"
            aria-modal="true"
            :aria-label="title"
          >
            <div class="apple-sheet__grabber-wrap">
              <div class="apple-sheet__grabber" />
            </div>
            <header v-if="title || $slots.header" class="apple-sheet__header hairline-bottom">
              <div class="apple-sheet__titles">
                <h2 class="text-headline">{{ title }}</h2>
                <p v-if="subtitle" class="text-footnote apple-sheet__subtitle">
                  {{ subtitle }}
                </p>
              </div>
              <button
                type="button"
                class="apple-sheet__close tactile"
                aria-label="Fechar"
                @click="emit('close')"
              >
                <X :size="16" :stroke-width="2.5" />
              </button>
            </header>
            <div class="apple-sheet__body">
              <slot />
            </div>
          </div>
        </Transition>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.apple-sheet-backdrop {
  position: fixed;
  inset: 0;
  z-index: 90;
  background: rgba(0, 0, 0, 0.42);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.apple-sheet {
  width: 100%;
  max-height: 92dvh;
  background: var(--bg-grouped-primary);
  border-radius: 24px 24px 0 0;
  box-shadow: var(--shadow-elevated);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding-bottom: env(safe-area-inset-bottom);
}

.apple-sheet__grabber-wrap {
  display: flex;
  justify-content: center;
  padding: 8px 0 2px;
}

.apple-sheet__grabber {
  width: 36px;
  height: 5px;
  border-radius: 9999px;
  background: var(--fill-primary);
}

.apple-sheet__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 18px 14px;
  background: var(--bg-chrome);
}

.apple-sheet__titles {
  min-width: 0;
}

.apple-sheet__subtitle {
  color: var(--label-secondary);
  margin-top: 2px;
}

.apple-sheet__close {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--fill-tertiary);
  color: var(--label-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.apple-sheet__close:hover {
  background: var(--fill-secondary);
  color: var(--label-primary);
}

.apple-sheet__body {
  overflow-y: auto;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

@media (min-width: 768px) {
  .apple-sheet-backdrop {
    align-items: center;
    padding: 24px;
  }

  .apple-sheet {
    border-radius: 22px;
    max-height: 88dvh;
    padding-bottom: 0;
    border: 0.5px solid var(--glass-inner-border);
  }

  .apple-sheet--md {
    max-width: 540px;
  }

  .apple-sheet--lg {
    max-width: 680px;
  }

  .apple-sheet__grabber-wrap {
    display: none;
  }

  .apple-sheet__header {
    padding: 16px 22px;
  }

  .apple-sheet__body {
    padding: 22px;
  }
}
</style>
