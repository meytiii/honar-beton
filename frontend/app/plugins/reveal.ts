import type { DirectiveBinding } from 'vue'

export type RevealVariant = 'card' | 'panel' | 'step' | 'item'

export interface RevealOptions {
  variant?: RevealVariant
  delay?: number
}

type RevealValue = RevealVariant | RevealOptions | undefined

interface RevealMeta {
  variant: RevealVariant
  explicitDelay?: number
  done: boolean
}

const META = new WeakMap<HTMLElement, RevealMeta>()
const BATCH_STEP_MS = 70
const MAX_BATCH_DELAY_MS = 350

function parseBinding(binding: DirectiveBinding<RevealValue>): { variant: RevealVariant; explicitDelay?: number } {
  const v = binding.value
  if (!v) return { variant: 'card' }
  if (typeof v === 'string') return { variant: v }
  return {
    variant: v.variant ?? 'card',
    explicitDelay: typeof v.delay === 'number' ? v.delay : undefined,
  }
}

export default defineNuxtPlugin((nuxtApp) => {
  const pendingElements = new Set<HTMLElement>()
  let sharedObserver: IntersectionObserver | null = null
  let scrollBound = false
  let rafId: number | null = null

  function prefersReducedMotion(): boolean {
    if (typeof window === 'undefined' || !window.matchMedia) return true
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  }

  function sweepVisible() {
    rafId = null
    if (!pendingElements.size || typeof window === 'undefined') return

    const thresholdY = window.innerHeight * 0.96
    const ready: { el: HTMLElement; rect: DOMRect }[] = []

    for (const el of pendingElements) {
      // Route transitions can mount nodes before they are attached to the document;
      // keep them pending so they reveal once connected (unmounted hook cleans up).
      if (!el.isConnected) continue
      const rect = el.getBoundingClientRect()
      if (rect.top <= thresholdY) {
        ready.push({ el, rect })
      }
    }

    if (!ready.length) return

    // Sort entering elements top-to-bottom, then right-to-left (RTL reading order)
    ready.sort((a, b) => {
      if (Math.abs(a.rect.top - b.rect.top) > 24) return a.rect.top - b.rect.top
      return b.rect.right - a.rect.right
    })

    let staggerIdx = 0
    for (const { el, rect } of ready) {
      const meta = META.get(el)
      if (!meta || meta.done) {
        pendingElements.delete(el)
        continue
      }

      meta.done = true
      pendingElements.delete(el)
      sharedObserver?.unobserve(el)

      const skippedAbove = rect.bottom < 0
      if (skippedAbove) {
        el.style.removeProperty('--reveal-delay')
        el.classList.add('reveal-visible', 'reveal-settled')
        continue
      }

      const delay = meta.explicitDelay ?? Math.min(staggerIdx * BATCH_STEP_MS, MAX_BATCH_DELAY_MS)
      if (meta.explicitDelay === undefined) staggerIdx += 1

      if (delay > 0) {
        el.style.setProperty('--reveal-delay', `${delay}ms`)
      } else {
        el.style.removeProperty('--reveal-delay')
      }

      const onEnd = (event: TransitionEvent) => {
        if (event.target !== el) return
        el.classList.add('reveal-settled')
        el.removeEventListener('transitionend', onEnd)
      }
      el.addEventListener('transitionend', onEnd)

      el.classList.add('reveal-visible')
      window.setTimeout(() => {
        el.classList.add('reveal-settled')
      }, delay + 640)
    }
  }

  function scheduleSweep() {
    if (rafId !== null || typeof window === 'undefined') return
    rafId = window.requestAnimationFrame(sweepVisible)
  }

  function ensureObserver(): IntersectionObserver | null {
    if (typeof window === 'undefined' || typeof IntersectionObserver === 'undefined') return null
    if (!scrollBound) {
      scrollBound = true
      window.addEventListener('scroll', scheduleSweep, { passive: true })
      window.addEventListener('resize', scheduleSweep, { passive: true })
    }
    if (sharedObserver) return sharedObserver

    sharedObserver = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting || entry.boundingClientRect.top <= window.innerHeight * 0.96) {
            scheduleSweep()
            break
          }
        }
      },
      {
        threshold: 0.02,
        rootMargin: '0px 0px -16px 0px',
      },
    )

    return sharedObserver
  }

  nuxtApp.vueApp.directive('reveal', {
    getSSRProps() {
      return {}
    },

    mounted(el: HTMLElement, binding: DirectiveBinding<RevealValue>) {
      if (typeof window === 'undefined') return
      if (prefersReducedMotion()) return

      const { variant, explicitDelay } = parseBinding(binding)
      const rect = el.getBoundingClientRect()

      // Elements already scrolled above the viewport stay immediately visible.
      if (rect.bottom < 0) return

      const observer = ensureObserver()
      if (!observer) return

      el.dataset.reveal = variant
      el.classList.add('reveal-init')
      META.set(el, { variant, explicitDelay, done: false })
      pendingElements.add(el)

      observer.observe(el)
      scheduleSweep()
    },

    unmounted(el: HTMLElement) {
      pendingElements.delete(el)
      sharedObserver?.unobserve(el)
      META.delete(el)
    },
  })
})
