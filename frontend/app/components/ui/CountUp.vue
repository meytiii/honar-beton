<script setup lang="ts">
// Tweens a real number and renders it with the page's own formatter (Persian digits, Toman, etc.).
const props = withDefaults(
  defineProps<{
    value: number
    format: (n: number) => string
    duration?: number
  }>(),
  { duration: 0.5 },
)

const display = ref(props.value)
let tween: { kill: () => void } | undefined

function animate(from: number, to: number) {
  if (from === to) return
  void import('gsap').then(({ gsap }) => {
    tween?.kill()
    const state = { v: from }
    tween = gsap.to(state, {
      v: to,
      duration: props.duration,
      ease: 'power3.out',
      onUpdate: () => (display.value = state.v),
      onComplete: () => (display.value = to),
    })
  })
}

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  display.value = 0
  animate(0, props.value)
})

watch(
  () => props.value,
  (to, from) => animate(from, to),
)

onBeforeUnmount(() => tween?.kill())
</script>

<template>
  <span class="tabular">{{ format(display) }}</span>
</template>
