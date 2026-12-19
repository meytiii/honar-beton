<script setup lang="ts">
import { X } from 'lucide-vue-next'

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

const panel = ref<HTMLElement | null>(null)
const titleId = useId()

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

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.open) emit('close')
}

watch(
  () => props.open,
  (open) => {
    if (typeof document === 'undefined') return
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) {
      nextTick(() => {
        const el = panel.value?.querySelector<HTMLElement>('input, select, textarea, button:not([aria-label="بستن"])')
        el?.focus()
      })
    }
  },
  { immediate: true },
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  if (typeof document !== 'undefined') document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="fixed inset-0 z-[70] flex items-end justify-center p-0 sm:items-center sm:p-6" role="presentation">
        <div class="absolute inset-0 bg-brand-dark/55" aria-hidden="true" @click="emit('close')" />
        <div
          ref="panel"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="title ? titleId : undefined"
          class="relative z-10 flex max-h-[94svh] w-full flex-col overflow-hidden rounded-t-2xl bg-surface shadow-[0_24px_60px_-12px_rgba(15,41,58,0.35)] sm:rounded-2xl"
          :class="sizeClass"
        >
          <div v-if="title || $slots.header" class="flex items-center justify-between gap-4 border-b border-line px-5 py-3.5">
            <slot name="header">
              <h2 :id="titleId" class="text-lg font-bold text-ink">{{ title }}</h2>
            </slot>
            <button
              type="button"
              class="grid h-9 w-9 shrink-0 place-items-center rounded-lg text-ink-2 transition-colors hover:bg-muted hover:text-ink"
              :aria-label="closeLabel"
              @click="emit('close')"
            >
              <X :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </div>
          <div class="overflow-y-auto px-5 py-4">
            <slot />
          </div>
          <div v-if="$slots.footer" class="border-t border-line bg-canvas/60 px-5 py-3">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1);
}
.modal-enter-active > div:last-child,
.modal-leave-active > div:last-child {
  transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms cubic-bezier(0.22, 1, 0.36, 1);
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-from > div:last-child,
.modal-leave-to > div:last-child {
  transform: translateY(8px);
  opacity: 0;
}
</style>
