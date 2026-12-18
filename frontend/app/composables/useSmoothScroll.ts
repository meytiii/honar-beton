// Smooth scroll to a field/section, leaving room for the sticky header; falls back to native scroll.
export function useSmoothScroll() {
  const nuxtApp = useNuxtApp()

  function scrollTo(target: string | HTMLElement | number, offset = -84) {
    if (nuxtApp.$lenis) {
      nuxtApp.$lenis.scrollTo(target, { offset, duration: 0.8 })
      return
    }
    if (typeof target === 'number') {
      window.scrollTo({ top: target, behavior: 'smooth' })
      return
    }
    const el = typeof target === 'string' ? document.querySelector<HTMLElement>(target) : target
    el?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return { scrollTo }
}
