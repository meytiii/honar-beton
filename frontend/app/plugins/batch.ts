import type { DirectiveBinding } from 'vue'

type BatchEl = HTMLElement & { __batch?: { kill: () => void }[] }

// v-batch on a grid container: its direct children revealed together per row with ScrollTrigger.batch.
export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive('batch', {
    getSSRProps() {
      return {}
    },

    async mounted(el: BatchEl, _binding: DirectiveBinding) {
      if (typeof window === 'undefined') return
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

      const [{ gsap }, { ScrollTrigger }] = await Promise.all([import('gsap'), import('gsap/ScrollTrigger')])
      gsap.registerPlugin(ScrollTrigger)
      if (!el.isConnected) return

      const items = [...el.children] as HTMLElement[]
      if (!items.length) return

      const fold = window.innerHeight * 0.94
      const above: HTMLElement[] = []
      const below: HTMLElement[] = []
      for (const item of items) (item.getBoundingClientRect().top < fold ? above : below).push(item)

      if (above.length) {
        gsap.fromTo(
          above,
          { opacity: 0, y: 16 },
          { opacity: 1, y: 0, duration: 0.5, ease: 'power3.out', stagger: 0.05, clearProps: 'transform,opacity' },
        )
      }

      if (below.length) {
        gsap.set(below, { opacity: 0, y: 18 })
        el.__batch = ScrollTrigger.batch(below, {
          start: 'top 94%',
          once: true,
          onEnter: (batch) =>
            gsap.to(batch, {
              opacity: 1,
              y: 0,
              duration: 0.55,
              ease: 'power3.out',
              stagger: 0.06,
              overwrite: true,
              clearProps: 'transform,opacity',
            }),
        })
      }
    },

    unmounted(el: BatchEl) {
      el.__batch?.forEach((trigger) => trigger.kill())
    },
  })
})
