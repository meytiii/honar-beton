<script setup lang="ts">
import { Motion } from 'motion-v'

const props = withDefaults(
  defineProps<{
    text: string
    duration?: number
    wave?: boolean
    paused?: boolean
  }>(),
  {
    duration: 1.4,
    wave: true,
    paused: false,
  },
)

const rootRef = ref<HTMLElement | null>(null)
const inView = ref(true)
const reduceMotion = ref(false)

let observer: IntersectionObserver | null = null
let mediaQuery: MediaQueryList | null = null

const isCursiveScript = computed(() =>
  /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]/.test(props.text),
)

function splitGraphemes(input: string): string[] {
  if (typeof Intl !== 'undefined' && 'Segmenter' in Intl) {
    const segmenter = new Intl.Segmenter(undefined, { granularity: 'grapheme' })
    return Array.from(segmenter.segment(input), (entry) => entry.segment)
  }
  return Array.from(input)
}

// Keep Persian/Arabic words intact so cursive glyph shaping never breaks.
const units = computed(() => {
  const parts = isCursiveScript.value
    ? props.text.split(/(\s+)/).filter((part) => part.length > 0)
    : splitGraphemes(props.text)
  let wordIndex = 0
  return parts.map((text) => {
    const isSpace = !text.trim()
    const order = isSpace ? -1 : wordIndex++
    return { text, isSpace, order }
  })
})

const playing = computed(() => inView.value && !reduceMotion.value && !props.paused)
const span = computed(() => Math.max(0.4, props.duration))
const activeCount = computed(() => Math.max(1, units.value.filter((u) => !u.isSpace).length))
const repeatDelay = computed(() => (isCursiveScript.value ? Math.max(0.6, activeCount.value * 0.25) : units.value.length * 0.045))
const cycleDuration = computed(() => span.value + repeatDelay.value)

function unitDelay(order: number) {
  if (order < 0) return 0
  const step = isCursiveScript.value
    ? (span.value * 0.45) / activeCount.value
    : span.value / Math.max(1, activeCount.value)
  return order * step
}

function handleMotionPreference(event: MediaQueryListEvent) {
  reduceMotion.value = event.matches
}

onMounted(() => {
  if (typeof window === 'undefined') return
  mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
  reduceMotion.value = mediaQuery.matches
  mediaQuery.addEventListener('change', handleMotionPreference)

  if ('IntersectionObserver' in window && rootRef.value) {
    observer = new IntersectionObserver(
      ([entry]) => {
        if (entry) inView.value = entry.isIntersecting
      },
      { threshold: 0.05 },
    )
    observer.observe(rootRef.value)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
  mediaQuery?.removeEventListener('change', handleMotionPreference)
})
</script>

<template>
  <span ref="rootRef" data-slot="shimmering-text" class="relative inline-block align-baseline">
    <span class="sr-only">{{ text }}</span>
    <span aria-hidden="true" class="inline-block" :dir="isCursiveScript ? undefined : 'ltr'">
      <template v-for="(unit, index) in units" :key="`${unit.text}-${index}`">
        <span v-if="unit.isSpace" class="whitespace-pre">{{ unit.text }}</span>
        <Motion
          v-else-if="!isCursiveScript"
          as="span"
          class="inline-block whitespace-pre will-change-transform"
          :initial="false"
          :animate="
            playing
              ? {
                  opacity: [0.32, 1, 0.32],
                  ...(wave ? { y: [0, -6, 0], scale: [1, 1.08, 1] } : {}),
                }
              : { opacity: 1, ...(wave ? { y: 0, scale: 1 } : {}) }
          "
          :transition="
            playing
              ? {
                  duration: span,
                  repeat: Infinity,
                  repeatDelay,
                  delay: unitDelay(unit.order),
                  ease: 'easeInOut',
                }
              : { duration: 0 }
          "
        >
          {{ unit.text }}
        </Motion>
        <Motion
          v-else
          as="span"
          class="shimmer-word inline-block will-change-transform"
          :class="playing && 'shimmer-word--active'"
          :style="{
            '--shimmer-cycle': `${cycleDuration}s`,
            '--shimmer-delay': `${unitDelay(unit.order)}s`,
          }"
          :initial="false"
          :animate="
            playing && wave
              ? { y: [0, -2.5, 0], scale: [1, 1.04, 1] }
              : { y: 0, scale: 1 }
          "
          :transition="
            playing && wave
              ? {
                  duration: span,
                  repeat: Infinity,
                  repeatDelay,
                  delay: unitDelay(unit.order),
                  ease: 'easeInOut',
                }
              : { duration: 0 }
          "
        >
          {{ unit.text }}
        </Motion>
      </template>
    </span>
  </span>
</template>

<style scoped>
.shimmer-word--active {
  background-image: linear-gradient(
    110deg,
    rgba(255, 255, 255, 0.62) 0%,
    rgba(255, 255, 255, 0.62) 34%,
    #b8f2ef 46%,
    #ffffff 50%,
    #b8f2ef 54%,
    rgba(255, 255, 255, 0.62) 66%,
    rgba(255, 255, 255, 0.62) 100%
  );
  background-size: 260% 100%;
  background-position: 100% 0;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: hb-shimmer-sweep var(--shimmer-cycle, 2.2s) ease-in-out var(--shimmer-delay, 0s) infinite;
}

@keyframes hb-shimmer-sweep {
  0% {
    background-position: 140% 0;
  }
  58%,
  100% {
    background-position: -140% 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .shimmer-word--active {
    background-image: none;
    color: inherit;
    animation: none;
  }
}
</style>
