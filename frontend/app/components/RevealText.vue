<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    text: string
    as?: string
    // immediate: plays on mount (page titles); otherwise plays once when scrolled into view
    immediate?: boolean
    delay?: number
    // words: word-by-word rise inside line masks — use sparingly and only on a sentence or two
    split?: 'lines' | 'words'
  }>(),
  { as: 'h2', immediate: false, delay: 0, split: 'lines' },
)

const root = ref<HTMLElement | null>(null)
let cleanup: (() => void) | undefined

onMounted(async () => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

  const [{ gsap }, { SplitText }, { ScrollTrigger }] = await Promise.all([
    import('gsap'),
    import('gsap/SplitText'),
    import('gsap/ScrollTrigger'),
  ])
  gsap.registerPlugin(SplitText, ScrollTrigger)

  // Line breaks depend on the loaded font; splitting earlier reflows after the webfont swaps in.
  await document.fonts?.ready
  const el = root.value
  if (!el) return

  // Lines (and optionally words) only: splitting Persian into characters breaks the joined letterforms.
  const split = SplitText.create(el, {
    type: props.split === 'words' ? 'lines,words' : 'lines',
    mask: 'lines',
  })
  const tween = gsap.from(props.split === 'words' ? split.words : split.lines, {
    yPercent: 105,
    opacity: 0,
    duration: 0.9,
    ease: 'power4.out',
    stagger: props.split === 'words' ? 0.035 : 0.09,
    delay: props.delay,
    scrollTrigger: props.immediate ? undefined : { trigger: el, start: 'top 88%', once: true },
  })

  cleanup = () => {
    tween.scrollTrigger?.kill()
    tween.kill()
    split.revert()
  }
})

onBeforeUnmount(() => cleanup?.())
</script>

<template>
  <component :is="as" ref="root">{{ text }}</component>
</template>
