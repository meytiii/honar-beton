<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { Trash2 } from 'lucide-vue-next'

const props = withDefaults(defineProps<{
  label?: string
  busyLabel?: string
  hintLabel?: string
  loading?: boolean
  disabled?: boolean
  holdMs?: number
  size?: 'sm' | 'md' | 'lg' | 'icon'
  tone?: 'soft' | 'solid'
  /** `ghost` mirrors the admin table's `.btn-danger-ghost` buttons; `pill` is the account-area pill. */
  variant?: 'pill' | 'ghost'
  ariaLabel?: string
}>(), {
  label: 'حذف (نگه دارید)',
  busyLabel: 'در حال حذف...',
  hintLabel: '',
  loading: false,
  disabled: false,
  holdMs: 850,
  size: 'sm',
  tone: 'soft',
  variant: 'pill',
  ariaLabel: '',
})

const emit = defineEmits<{ confirm: []; cancel: [] }>()

const HOLD_FALLBACK_RESET = 2200
const HINT_RESET = 1600
// Releasing before this share of the hold teaches the gesture instead of doing nothing.
const HINT_BELOW = 0.6

const holding = ref(false)
const fired = ref(false)
const hint = ref(false)

let holdTimer: ReturnType<typeof setTimeout> | null = null
let resetTimer: ReturnType<typeof setTimeout> | null = null
let hintTimer: ReturnType<typeof setTimeout> | null = null
let holdStartedAt = 0

const busy = computed(() => fired.value || props.loading)
const isDisabled = computed(() => props.disabled || busy.value)
const showsBusyLabel = computed(() => busy.value)
const hintText = computed(() => (hint.value && !busy.value ? props.hintLabel : ''))

const sizeClass = computed(() => {
  switch (props.size) {
    case 'md':
      return 'h-11 px-4 text-sm gap-1.5'
    case 'lg':
      return 'h-12 px-6 text-sm gap-2'
    case 'icon':
      return 'h-9 w-9 justify-center p-0'
    default:
      return 'h-8 px-2.5 text-xs gap-1'
  }
})

const toneClass = computed(() => props.tone === 'solid'
  ? 'bg-[var(--color-danger)] text-white'
  : 'bg-[var(--color-danger-bg)] text-[var(--color-danger)]')

const rootClass = computed(() => {
  if (props.variant === 'ghost') {
    return [
      'hold-confirm hold-confirm--ghost relative isolate select-none overflow-hidden disabled:cursor-not-allowed',
      props.size === 'icon' ? 'btn btn-danger-ghost grid h-9 w-9 place-items-center p-0' : 'btn btn-danger-ghost btn-sm',
    ]
  }
  return [
    'hold-confirm relative isolate inline-flex select-none items-center overflow-hidden rounded-full border font-semibold transition-[background-color,color,border-color,transform] duration-200 ease-[var(--ease-out)] active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-60',
    sizeClass.value,
    toneClass.value,
  ]
})

function clearHoldTimer() {
  if (holdTimer) {
    clearTimeout(holdTimer)
    holdTimer = null
  }
}

function clearResetTimer() {
  if (resetTimer) {
    clearTimeout(resetTimer)
    resetTimer = null
  }
}

function clearHintTimer() {
  if (hintTimer) {
    clearTimeout(hintTimer)
    hintTimer = null
  }
}

function showHint() {
  if (!props.hintLabel || props.size === 'icon') return
  hint.value = true
  clearHintTimer()
  hintTimer = setTimeout(() => {
    hintTimer = null
    hint.value = false
  }, HINT_RESET)
}

function detachGlobalListeners() {
  window.removeEventListener('pointerup', onGlobalRelease, true)
  window.removeEventListener('pointercancel', onGlobalRelease, true)
  window.removeEventListener('blur', onGlobalBlur)
}

function onGlobalRelease() {
  stopHold()
}

function onGlobalBlur() {
  stopHold(false)
}

function attachGlobalListeners() {
  window.addEventListener('pointerup', onGlobalRelease, true)
  window.addEventListener('pointercancel', onGlobalRelease, true)
  window.addEventListener('blur', onGlobalBlur)
}

function startHold() {
  if (isDisabled.value || holding.value) return
  clearHoldTimer()
  clearResetTimer()
  clearHintTimer()
  hint.value = false
  holding.value = true
  holdStartedAt = performance.now()
  attachGlobalListeners()
  holdTimer = setTimeout(() => {
    holdTimer = null
    detachGlobalListeners()
    holding.value = false
    fired.value = true
    if (typeof navigator.vibrate === 'function') navigator.vibrate(16)
    emit('confirm')
    resetTimer = setTimeout(() => {
      resetTimer = null
      fired.value = false
    }, HOLD_FALLBACK_RESET)
  }, props.holdMs)
}

function stopHold(announce = true) {
  if (!holding.value) return
  const wasHolding = holdTimer !== null
  const held = performance.now() - holdStartedAt
  clearHoldTimer()
  detachGlobalListeners()
  holding.value = false
  if (wasHolding && announce) {
    if (held < props.holdMs * HINT_BELOW) showHint()
    emit('cancel')
  }
}

function onPointerDown(event: PointerEvent) {
  if (event.button !== 0) return
  startHold()
}

function onKeyDown(event: KeyboardEvent) {
  if (event.repeat) return
  if (event.key !== ' ' && event.key !== 'Enter') return
  event.preventDefault()
  startHold()
}

function onKeyUp(event: KeyboardEvent) {
  if (event.key !== ' ' && event.key !== 'Enter') return
  event.preventDefault()
  stopHold()
}

watch(() => props.loading, (value, previous) => {
  if (previous && !value) {
    clearResetTimer()
    fired.value = false
  }
})

watch(() => props.disabled, (value) => {
  if (value) stopHold(false)
})

onBeforeUnmount(() => {
  clearHoldTimer()
  clearResetTimer()
  clearHintTimer()
  detachGlobalListeners()
})
</script>

<template>
  <button
    type="button"
    :disabled="isDisabled"
    :aria-label="ariaLabel || (size === 'icon' ? label : showsBusyLabel ? busyLabel : label)"
    :aria-busy="showsBusyLabel ? 'true' : undefined"
    :data-tone="tone"
    :data-active="holding ? 'true' : 'false'"
    :style="{ '--hold': `${holdMs}ms` }"
    :class="rootClass"
    @pointerdown="onPointerDown"
    @pointerup="stopHold()"
    @pointerleave="stopHold()"
    @pointercancel="stopHold()"
    @keydown="onKeyDown"
    @keyup="onKeyUp"
    @blur="stopHold(false)"
    @click.prevent
    @contextmenu.prevent
  >
    <span class="hold-fill absolute inset-0" aria-hidden="true" />
    <span class="relative flex items-center" :class="size === 'icon' ? 'justify-center' : 'gap-1.5'" aria-hidden="true">
      <slot name="icon">
        <Trash2 :size="size === 'icon' ? 16 : 14" class="shrink-0" />
      </slot>
      <span v-if="size !== 'icon'" class="grid">
        <span class="col-start-1 row-start-1 whitespace-nowrap" :class="showsBusyLabel || hintText ? 'invisible' : 'visible'">{{ label }}</span>
        <span class="col-start-1 row-start-1 whitespace-nowrap" :class="showsBusyLabel ? 'visible' : 'invisible'">{{ busyLabel }}</span>
        <span v-if="hintText" class="col-start-1 row-start-1 whitespace-nowrap">{{ hintText }}</span>
      </span>
    </span>
  </button>
</template>

<style scoped>
.hold-confirm {
  border-color: color-mix(in srgb, var(--color-danger) 24%, transparent);
  -webkit-touch-callout: none;
  touch-action: manipulation;
}

.hold-confirm[data-tone='solid'] {
  border-color: transparent;
}

.hold-confirm[data-active='true'] {
  border-color: var(--color-danger);
}

.hold-fill {
  pointer-events: none;
  background: color-mix(in srgb, var(--color-danger) 20%, transparent);
  transform: scaleX(0);
  transform-origin: right center;
  transition: transform 140ms var(--ease-in, cubic-bezier(0.4, 0, 1, 1));
}

.hold-confirm[data-tone='solid'] .hold-fill {
  background: rgba(255, 255, 255, 0.22);
}

.hold-confirm[data-active='true'] .hold-fill {
  transform: scaleX(1);
  transition: transform var(--hold) linear;
}

/* Admin table ghost: keeps the `.btn-danger-ghost` look; the rising fill is the only tint. */
.hold-confirm--ghost,
.hold-confirm--ghost:hover,
.hold-confirm--ghost[data-active='true'] {
  border-color: transparent;
  background: transparent;
  color: var(--color-danger);
}

.hold-confirm--ghost:hover {
  background: color-mix(in srgb, var(--color-danger) 7%, transparent);
}

@media (prefers-reduced-motion: reduce) {
  .hold-fill {
    transition: none;
  }

  .hold-confirm {
    transition: none;
  }
}
</style>
