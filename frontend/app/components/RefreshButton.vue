<script setup lang="ts">
import { Check, RefreshCw } from 'lucide-vue-next'

// Refresh pill ported from beUI's RefreshButton: the icon winds back and spins while refresh()
// runs, coasts upright, then a check takes its place for a moment. The label swap is plain.
const props = withDefaults(
  defineProps<{
    refresh?: () => unknown
    label?: string
    busyLabel?: string
    doneLabel?: string
  }>(),
  { refresh: undefined, label: 'به‌روزرسانی', busyLabel: 'در حال به‌روزرسانی…', doneLabel: 'به‌روزرسانی شد' },
)

type Phase = 'idle' | 'refreshing' | 'settling' | 'updated'
// Spins at least this long, so a quick refresh still reads as one.
const REFRESHING_MS = 1100
const UPDATED_MS = 1600
const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)' // --ease-brand
const EASE_IN = 'cubic-bezier(0.55, 0, 1, 0.45)'

const phase = ref<Phase>('idle')
const spinning = ref<HTMLElement | null>(null)
let spin: Animation | null = null
let runId = 0
let timer: ReturnType<typeof setTimeout> | undefined

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Where the icon is drawn right now, mid-spin included.
function angleOf(el: HTMLElement) {
  const t = getComputedStyle(el).transform
  if (!t || t === 'none') return 0
  const m = new DOMMatrixReadOnly(t)
  return ((Math.atan2(m.b, m.a) * 180) / Math.PI + 360) % 360
}

function stopSpin() {
  spin?.cancel()
  spin = null
}

async function step(el: HTMLElement, id: number, frames: Keyframe[], options: KeyframeAnimationOptions) {
  if (id !== runId) return false
  spin = el.animate(frames, { ...options, fill: 'forwards' })
  try {
    await spin.finished
  } catch {
    return false
  }
  return id === runId
}

// Driven by the phase so a parent re-render never restarts the spin.
watch(phase, (p) => {
  const el = spinning.value
  if (p === 'refreshing') {
    if (!el || reducedMotion()) return
    const id = ++runId
    stopSpin()
    void (async () => {
      // Wind back, spin up from rest, then turn evenly until settled.
      if (!(await step(el, id, [{ transform: 'rotate(0deg)' }, { transform: 'rotate(-40deg)' }], { duration: 180, easing: EASE_OUT }))) return
      if (!(await step(el, id, [{ transform: 'rotate(-40deg)' }, { transform: 'rotate(360deg)' }], { duration: 500, easing: EASE_IN }))) return
      if (id !== runId) return
      spin = el.animate([{ transform: 'rotate(360deg)' }, { transform: 'rotate(720deg)' }], { duration: 600, easing: 'linear', iterations: Infinity })
    })()
  } else if (p === 'settling') {
    if (!el || reducedMotion()) {
      phase.value = 'updated'
      return
    }
    // At least half a turn more, so the stop always reads as coasting to upright.
    const from = angleOf(el)
    stopSpin()
    const id = ++runId
    const target = Math.ceil((from + 180) / 360) * 360
    spin = el.animate([{ transform: `rotate(${from}deg)` }, { transform: `rotate(${target}deg)` }], { duration: 650, easing: EASE_OUT, fill: 'forwards' })
    spin.finished.then(
      () => {
        if (id === runId && phase.value === 'settling') phase.value = 'updated'
      },
      () => undefined,
    )
  } else if (p === 'updated') {
    timer = setTimeout(() => {
      if (phase.value === 'updated') phase.value = 'idle'
    }, UPDATED_MS)
  } else {
    runId++
    stopSpin()
  }
})

async function onClick() {
  if (phase.value !== 'idle') return
  phase.value = 'refreshing'
  const started = Date.now()
  try {
    await props.refresh?.()
  } catch {
    if (phase.value === 'refreshing') phase.value = 'idle'
    return
  }
  const wait = Math.max(0, REFRESHING_MS - (Date.now() - started))
  timer = setTimeout(() => {
    if (phase.value === 'refreshing') phase.value = 'settling'
  }, wait)
}

onBeforeUnmount(() => {
  clearTimeout(timer)
  runId++
  stopSpin()
})

const labelText = computed(() => (phase.value === 'idle' ? props.label : phase.value === 'updated' ? props.doneLabel : props.busyLabel))
const working = computed(() => phase.value === 'refreshing' || phase.value === 'settling')
</script>

<template>
  <button
    type="button"
    class="btn btn-outline btn-sm"
    :class="phase === 'updated' ? 'border-brand bg-brand-tint text-brand' : working ? 'text-ink-2' : ''"
    :aria-busy="working || undefined"
    @click="onClick"
  >
    <span v-if="phase === 'updated'" class="inline-flex" aria-hidden="true">
      <Check :size="16" :stroke-width="2.25" class="refresh-check" />
    </span>
    <span v-else ref="spinning" class="inline-flex" aria-hidden="true">
      <RefreshCw :size="16" :stroke-width="1.75" />
    </span>
    <span>{{ labelText }}</span>
  </button>
</template>

<style scoped>
.refresh-check {
  animation: refresh-check-in 240ms var(--ease-brand) both;
}
@keyframes refresh-check-in {
  from { opacity: 0; transform: scale(0.5); }
  to { opacity: 1; transform: scale(1); }
}
</style>
