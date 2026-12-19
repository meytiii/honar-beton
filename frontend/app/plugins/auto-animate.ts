import { createVAutoAnimate } from '@formkit/auto-animate/vue'

// Layout transitions for live lists (v-auto-animate). Auto-animate already skips under prefers-reduced-motion.
export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive(
    'auto-animate',
    createVAutoAnimate({ duration: 220, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }),
  )
})
