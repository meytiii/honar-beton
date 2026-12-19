<script setup lang="ts">
import { X } from 'lucide-vue-next'
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'

const props = withDefaults(
  defineProps<{
    open: boolean
    title?: string
    size?: 'sm' | 'md' | 'lg' | 'xl' | '2xl'
    closeLabel?: string
  }>(),
  { size: 'md', title: undefined, closeLabel: 'بستن' },
)

const emit = defineEmits<{ close: [] }>()

const sizeClass = computed(() => {
  switch (props.size) {
    case 'sm':
      return 'max-w-sm'
    case 'lg':
      return 'max-w-3xl'
    case 'xl':
      return 'max-w-5xl'
    case '2xl':
      return 'max-w-6xl'
    default:
      return 'max-w-lg'
  }
})

function onOpenChange(open: boolean) {
  if (!open) emit('close')
}

// Keep the old behaviour: focus the first field (not the close button) when a modal opens.
function onOpenAutoFocus(e: Event) {
  const root = e.target as HTMLElement | null
  const el = root?.querySelector<HTMLElement>(`input, select, textarea, button:not([aria-label="${props.closeLabel}"])`)
  if (!el) return
  e.preventDefault()
  el.focus()
}
</script>

<template>
  <DialogRoot :open="open" @update:open="onOpenChange">
    <DialogPortal>
      <DialogOverlay class="modal-overlay fixed inset-0 z-[70] bg-brand-dark/55" />
      <DialogContent
        aria-modal="true"
        class="modal-content fixed bottom-0 left-1/2 z-[70] flex max-h-[94svh] w-full -translate-x-1/2 flex-col overflow-hidden rounded-t-2xl bg-surface shadow-[0_24px_60px_-12px_rgba(15,41,58,0.35)] focus:outline-none sm:bottom-auto sm:top-1/2 sm:w-[calc(100%-3rem)] sm:-translate-y-1/2 sm:rounded-2xl"
        :class="sizeClass"
        @open-auto-focus="onOpenAutoFocus"
      >
        <div v-if="title || $slots.header" class="flex items-center justify-between gap-4 border-b border-line px-5 py-3.5">
          <slot name="header">
            <DialogTitle as="h2" class="text-lg font-bold text-ink">{{ title }}</DialogTitle>
          </slot>
          <DialogClose as-child>
            <button
              type="button"
              class="grid h-9 w-9 shrink-0 place-items-center rounded-lg text-ink-2 transition-colors hover:bg-muted hover:text-ink"
              :aria-label="closeLabel"
            >
              <X :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </DialogClose>
        </div>
        <DialogTitle v-else class="sr-only">{{ closeLabel }}</DialogTitle>
        <DialogDescription class="sr-only" />
        <div class="overflow-y-auto px-5 py-4">
          <slot />
        </div>
        <div v-if="$slots.footer" class="border-t border-line bg-canvas/60 px-5 py-3">
          <slot name="footer" />
        </div>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.modal-overlay[data-state='open'] {
  animation: modal-overlay-in 180ms cubic-bezier(0.22, 1, 0.36, 1);
}
.modal-overlay[data-state='closed'] {
  animation: modal-overlay-out 180ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.modal-content[data-state='open'] {
  animation: modal-content-in 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
.modal-content[data-state='closed'] {
  animation: modal-content-out 180ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
@keyframes modal-overlay-in {
  from {
    opacity: 0;
  }
}
@keyframes modal-overlay-out {
  to {
    opacity: 0;
  }
}
@keyframes modal-content-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
}
@keyframes modal-content-out {
  to {
    opacity: 0;
    transform: translateY(8px);
  }
}
</style>
