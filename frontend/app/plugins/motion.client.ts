import Lenis from 'lenis'

declare module '#app' {
  interface NuxtApp {
    $lenis?: Lenis
  }
}

// Smooth wheel scrolling wired into GSAP's ticker so ScrollTrigger scenes stay in sync.
export default defineNuxtPlugin((nuxtApp) => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return

  // Anchor links scroll smoothly and stop clear of the sticky header.
  const lenis = new Lenis({ duration: 0.9, smoothWheel: true, syncTouch: false, anchors: { offset: -84 } })
  nuxtApp.provide('lenis', lenis)

  void (async () => {
    const [{ gsap }, { ScrollTrigger }] = await Promise.all([import('gsap'), import('gsap/ScrollTrigger')])
    gsap.registerPlugin(ScrollTrigger)
    lenis.on('scroll', ScrollTrigger.update)
    gsap.ticker.add((time) => lenis.raf(time * 1000))
    gsap.ticker.lagSmoothing(0)
  })()

  // Dialogs lock page scroll through inline body overflow; pause smoothing while they do.
  const syncLock = () => (document.body.style.overflow === 'hidden' ? lenis.stop() : lenis.start())
  new MutationObserver(syncLock).observe(document.body, { attributes: true, attributeFilter: ['style'] })

  nuxtApp.hook('page:finish', () => {
    // Runs after Nuxt's scrollBehavior, so triggers re-measure against the new route.
    requestAnimationFrame(() => {
      void import('gsap/ScrollTrigger').then(({ ScrollTrigger }) => ScrollTrigger.refresh())
    })
  })
})
