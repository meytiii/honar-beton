import type { DirectiveBinding } from 'vue'

interface ParallaxOptions {
  from?: number
  to?: number
  scale?: number
}

interface ParallaxHandle {
  kill: () => void
  scrollTrigger?: { kill: () => void }
}

type ParallaxEl = HTMLElement & { __parallax?: ParallaxHandle }

// v-parallax on an overflow-hidden media box: its <img> drifts and settles as the box leaves the viewport.
export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive('parallax', {
    getSSRProps() {
      return {}
    },

    async mounted(el: ParallaxEl, binding: DirectiveBinding<ParallaxOptions | undefined>) {
      if (typeof window === 'undefined') return
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

      const img = el.querySelector('img')
      if (!img) return

      const { from = -5, to = 5, scale = 1.12 } = binding.value ?? {}
      const [{ gsap }, { ScrollTrigger }] = await Promise.all([import('gsap'), import('gsap/ScrollTrigger')])
      gsap.registerPlugin(ScrollTrigger)
      if (!el.isConnected) return

      el.__parallax = gsap.fromTo(
        img,
        { yPercent: from, scale },
        {
          yPercent: to,
          scale,
          ease: 'none',
          scrollTrigger: { trigger: el, start: 'top top', end: 'bottom top', scrub: true },
        },
      )
    },

    unmounted(el: ParallaxEl) {
      el.__parallax?.scrollTrigger?.kill()
      el.__parallax?.kill()
    },
  })
})
