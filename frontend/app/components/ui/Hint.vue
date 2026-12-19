<script setup lang="ts">
// Port of GooseUI Hint (MIT, https://github.com/goosen-x/gooseui):
// native `interestfor` + `popover="hint"` when supported, JS popover fallback,
// and plain CSS :hover/:focus-visible fallback without the Popover API or anchor positioning.
type HintSide = 'top' | 'bottom' | 'left' | 'right'

const props = withDefaults(
  defineProps<{
    /** Plain text hint only (nothing interactive). */
    content: string
    /** Side relative to the trigger element. */
    side?: HintSide
    /** Delay before showing, in ms. */
    delay?: number
    /** Extra classes for the hint bubble. */
    bubbleClass?: string
  }>(),
  {
    side: 'top',
    delay: 500,
    bubbleClass: '',
  },
)

const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '')
const tipId = `goose-hint-${uid}`
const rootRef = ref<HTMLSpanElement | null>(null)
const tipRef = ref<HTMLSpanElement | null>(null)

let cleanup: (() => void) | undefined

function setupTrigger() {
  cleanup?.()
  cleanup = undefined

  const node = rootRef.value
  const bubble = tipRef.value
  const target = node?.querySelector<HTMLElement>(':scope > :not([data-goose-hint])')
  if (!node || !bubble || !target) return

  const prevInterestFor = target.getAttribute('interestfor')
  const prevDescribedBy = target.getAttribute('aria-describedby')
  const describedByTokens = (prevDescribedBy ?? '').split(/\s+/).filter(Boolean)
  if (!describedByTokens.includes(tipId)) describedByTokens.push(tipId)
  target.setAttribute('aria-describedby', describedByTokens.join(' '))
  target.setAttribute('interestfor', tipId)

  const restoreAttrs = () => {
    if (prevInterestFor === null) target.removeAttribute('interestfor')
    else target.setAttribute('interestfor', prevInterestFor)
    if (prevDescribedBy === null) target.removeAttribute('aria-describedby')
    else target.setAttribute('aria-describedby', prevDescribedBy)
  }

  // 1. Native: browser handles interestfor + popover="hint" (Escape included).
  const isNative =
    typeof CSS !== 'undefined' &&
    CSS.supports('interest-delay', '0s') &&
    target.matches('button, a[href], area')
  if (isNative) {
    cleanup = restoreAttrs
    return
  }

  const reset = () => node.removeAttribute('data-dismissed')

  // 2. JS-triggered top-layer popover (no clipping by overflow/masks).
  if (
    typeof bubble.showPopover === 'function' &&
    typeof CSS !== 'undefined' &&
    CSS.supports('anchor-name', '--a')
  ) {
    node.setAttribute('data-mode', 'popover')
    let timer: ReturnType<typeof setTimeout> | undefined
    const show = () => {
      clearTimeout(timer)
      timer = setTimeout(() => {
        if (!bubble.matches(':popover-open')) {
          try {
            bubble.showPopover()
          } catch {
            // Ignore if already open or detached.
          }
        }
      }, props.delay)
    }
    const hide = () => {
      clearTimeout(timer)
      if (bubble.matches(':popover-open')) {
        try {
          bubble.hidePopover()
        } catch {
          // Ignore if already closed.
        }
      }
    }
    const onEnter = (event: PointerEvent) => {
      if (event.pointerType !== 'touch') show()
    }
    const onFocus = () => {
      if (target.matches(':focus-visible')) show()
    }
    const onEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') hide()
    }
    target.addEventListener('pointerenter', onEnter)
    target.addEventListener('pointerleave', hide)
    target.addEventListener('focus', onFocus)
    target.addEventListener('blur', hide)
    document.addEventListener('keydown', onEscape)
    cleanup = () => {
      clearTimeout(timer)
      hide()
      node.removeAttribute('data-mode')
      target.removeEventListener('pointerenter', onEnter)
      target.removeEventListener('pointerleave', hide)
      target.removeEventListener('focus', onFocus)
      target.removeEventListener('blur', hide)
      document.removeEventListener('keydown', onEscape)
      restoreAttrs()
    }
    return
  }

  // 3. Plain CSS fallback (:hover / :focus-visible) with Escape dismiss.
  const onDismiss = (event: KeyboardEvent) => {
    if (event.key === 'Escape' && (node.matches(':hover') || node.matches(':has(:focus-visible)'))) {
      node.setAttribute('data-dismissed', '')
    }
  }
  document.addEventListener('keydown', onDismiss)
  node.addEventListener('pointerleave', reset)
  node.addEventListener('focusout', reset)
  cleanup = () => {
    document.removeEventListener('keydown', onDismiss)
    node.removeEventListener('pointerleave', reset)
    node.removeEventListener('focusout', reset)
    restoreAttrs()
  }
}

onMounted(setupTrigger)
watch(() => props.delay, setupTrigger)
onBeforeUnmount(() => cleanup?.())
</script>

<template>
  <span
    ref="rootRef"
    data-goose-hint-root=""
    :style="{
      '--goose-hint-anchor': `--${tipId}`,
      '--goose-hint-delay': `${delay}ms`,
    }"
  >
    <slot />
    <span
      ref="tipRef"
      :id="tipId"
      role="tooltip"
      data-goose-hint=""
      :data-side="side"
      popover="hint"
      class="overflow-visible rounded-md border-0 bg-brand-dark px-2.5 py-1 text-xs leading-4 font-medium text-white shadow-card"
      :class="bubbleClass"
    >
      {{ content }}
    </span>
  </span>
</template>

<style>
[data-goose-hint-root] {
  display: inline-flex;
  position: relative;
  max-width: 100%;
  min-width: 0;
}
[data-goose-hint] {
  width: max-content;
  max-width: min(20rem, calc(100vw - 1rem));
  margin: 0;
  inset: auto;
  pointer-events: none;
  z-index: 80;
  text-align: start;
}

@supports (anchor-name: --a) {
  [data-goose-hint-root] {
    display: contents;
  }
  [data-goose-hint-root] > :not([data-goose-hint]) {
    anchor-name: var(--goose-hint-anchor);
  }
  [data-goose-hint] {
    position: fixed;
    position-anchor: var(--goose-hint-anchor);
  }
  [data-goose-hint][data-side='top'] {
    position-area: top;
    margin-bottom: 6px;
    position-try-fallbacks: flip-block, top span-right, top span-left;
  }
  [data-goose-hint][data-side='bottom'] {
    position-area: bottom;
    margin-top: 6px;
    position-try-fallbacks: flip-block, bottom span-right, bottom span-left;
  }
  [data-goose-hint][data-side='left'] {
    position-area: left;
    margin-right: 6px;
    position-try-fallbacks: flip-inline;
  }
  [data-goose-hint][data-side='right'] {
    position-area: right;
    margin-left: 6px;
    position-try-fallbacks: flip-inline;
  }
}

@supports not (anchor-name: --a) {
  [data-goose-hint] {
    position: absolute;
  }
  [data-goose-hint][data-side='top'] {
    bottom: calc(100% + 6px);
    left: 50%;
    translate: -50% 0;
  }
  [data-goose-hint][data-side='bottom'] {
    top: calc(100% + 6px);
    left: 50%;
    translate: -50% 0;
  }
  [data-goose-hint][data-side='left'] {
    right: calc(100% + 6px);
    top: 50%;
    translate: 0 -50%;
  }
  [data-goose-hint][data-side='right'] {
    left: calc(100% + 6px);
    top: 50%;
    translate: 0 -50%;
  }
}

[data-goose-hint-root]:not([data-mode]):not(:has(> :is(button, a[href], area))) > [data-goose-hint] {
  display: block;
  visibility: hidden;
  opacity: 0;
  transition: opacity 0.12s ease, visibility 0s 0.12s;
}
@media (hover: hover) {
  [data-goose-hint-root]:not([data-mode]):not(:has(> :is(button, a[href], area))):not([data-dismissed]):hover > [data-goose-hint] {
    visibility: visible;
    opacity: 1;
    transition: opacity 0.12s ease var(--goose-hint-delay), visibility 0s var(--goose-hint-delay);
  }
}
[data-goose-hint-root]:not([data-mode]):not(:has(> :is(button, a[href], area))):not([data-dismissed]):has(:focus-visible) > [data-goose-hint] {
  visibility: visible;
  opacity: 1;
  transition: opacity 0.12s ease var(--goose-hint-delay), visibility 0s var(--goose-hint-delay);
}

@supports not (interest-delay: 0s) {
  [data-goose-hint-root]:not([data-mode]) > [data-goose-hint] {
    display: block;
    visibility: hidden;
    opacity: 0;
    transition: opacity 0.12s ease, visibility 0s 0.12s;
  }
  @media (hover: hover) {
    [data-goose-hint-root]:not([data-mode]):not([data-dismissed]):hover > [data-goose-hint] {
      visibility: visible;
      opacity: 1;
      transition: opacity 0.12s ease var(--goose-hint-delay), visibility 0s var(--goose-hint-delay);
    }
  }
  [data-goose-hint-root]:not([data-mode]):not([data-dismissed]):has(:focus-visible) > [data-goose-hint] {
    visibility: visible;
    opacity: 1;
    transition: opacity 0.12s ease var(--goose-hint-delay), visibility 0s var(--goose-hint-delay);
  }
}

[data-goose-hint-root][data-mode='popover'] > [data-goose-hint] {
  opacity: 0;
  transition: opacity 0.12s ease, translate 0.12s ease, display 0.12s allow-discrete, overlay 0.12s allow-discrete;
}
[data-goose-hint-root][data-mode='popover'] > [data-goose-hint]:popover-open {
  opacity: 1;
  translate: 0 0;
}
[data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='top'] {
  translate: 0 2px;
}
[data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='bottom'] {
  translate: 0 -2px;
}
[data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='left'] {
  translate: 2px 0;
}
[data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='right'] {
  translate: -2px 0;
}
@starting-style {
  [data-goose-hint-root][data-mode='popover'] > [data-goose-hint]:popover-open {
    opacity: 0;
  }
  [data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='top']:popover-open {
    translate: 0 2px;
  }
  [data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='bottom']:popover-open {
    translate: 0 -2px;
  }
  [data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='left']:popover-open {
    translate: 2px 0;
  }
  [data-goose-hint-root][data-mode='popover'] > [data-goose-hint][data-side='right']:popover-open {
    translate: -2px 0;
  }
}

@supports (interest-delay: 0s) {
  [data-goose-hint-root] > :is(button, a[href], area) {
    interest-delay: var(--goose-hint-delay) 100ms;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint] {
    opacity: 0;
    transition: opacity 0.12s ease, translate 0.12s ease, display 0.12s allow-discrete, overlay 0.12s allow-discrete;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint]:popover-open {
    opacity: 1;
    translate: 0 0;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='top'] {
    translate: 0 2px;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='bottom'] {
    translate: 0 -2px;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='left'] {
    translate: 2px 0;
  }
  [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='right'] {
    translate: -2px 0;
  }
  @starting-style {
    [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint]:popover-open {
      opacity: 0;
    }
    [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='top']:popover-open {
      translate: 0 2px;
    }
    [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='bottom']:popover-open {
      translate: 0 -2px;
    }
    [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='left']:popover-open {
      translate: 2px 0;
    }
    [data-goose-hint-root]:has(> :is(button, a[href], area)) > [data-goose-hint][data-side='right']:popover-open {
      translate: -2px 0;
    }
  }
}

@media (prefers-reduced-motion: reduce) {
  [data-goose-hint-root] > [data-goose-hint] {
    transition: none !important;
  }
}
</style>
