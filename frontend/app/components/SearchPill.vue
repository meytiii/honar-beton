<script setup lang="ts">
import { Search, X } from 'lucide-vue-next'

// Expanding search pill: collapsed it shows a magnifier + «جستجو» label; clicking expands it into
// an input and closing brings the label back. Used by HeaderSearch and the listing-page searches.
const props = withDefaults(
  defineProps<{
    variant?: 'dark' | 'light'
    idPrefix?: string
    placeholder?: string
    label?: string
    combobox?: boolean
    // Whether the suggestion panel is actually visible (combobox aria-expanded when the owner gates it).
    panelOpen?: boolean
    activeDescendant?: string
    // Below xl the open pill overlays the whole header row (navbar search with no room to grow).
    overlayOnNarrow?: boolean
  }>(),
  {
    variant: 'dark',
    idPrefix: 'search',
    placeholder: 'جست‌وجوی محصولات',
    label: 'جست‌وجوی محصولات',
    combobox: false,
    panelOpen: undefined,
    activeDescendant: undefined,
    overlayOnNarrow: false,
  },
)

const open = defineModel<boolean>('open', { default: false })
const query = defineModel<string>('query', { default: '' })
const emit = defineEmits<{ submit: [q: string]; close: [] }>()

const dark = computed(() => props.variant === 'dark')
const root = ref<HTMLElement | null>(null)
const input = ref<HTMLInputElement | null>(null)
// Keeps the header-row overlay applied while the close animation runs (below xl).
const holdOverlay = ref(false)

const rootClass = computed(() => {
  if (props.overlayOnNarrow) {
    // Width transitions only at xl (inline); below xl the JS morph follows the header-row overlay.
    const xlTransition = 'xl:transition-[width] xl:duration-[380ms] xl:ease-[var(--ease-brand)]'
    if (open.value) {
      return `xl:w-64 ${xlTransition} max-xl:absolute max-xl:inset-x-4 max-xl:inset-y-0 max-xl:z-20 max-xl:flex max-xl:items-center sm:max-xl:inset-x-6 lg:max-xl:inset-x-8`
    }
    if (holdOverlay.value) {
      return `w-[6.5rem] max-[359px]:w-10 pointer-events-none ${xlTransition} max-xl:absolute max-xl:inset-x-4 max-xl:inset-y-0 max-xl:z-20 max-xl:flex max-xl:items-center sm:max-xl:inset-x-6 lg:max-xl:inset-x-8`
    }
    return `w-[6.5rem] max-[359px]:w-10 ${xlTransition}`
  }
  return open.value
    ? 'w-64 transition-[width] duration-[380ms] ease-[var(--ease-brand)]'
    : 'w-[6.5rem] transition-[width] duration-[380ms] ease-[var(--ease-brand)]'
})

const NARROW_QUERY = '(max-width: 1279px)'
let morphAnim: Animation | null = null

// Animated width stays anchored to the inline-start edge (right in RTL); `base` is that edge of the
// layout box while the animation runs.
function morph(from: DOMRect, to: DOMRect, base: number) {
  const el = root.value
  if (!el) return null
  const rtl = getComputedStyle(el).direction === 'rtl'
  const start = (r: DOMRect) => (rtl ? r.right : r.left)
  return el.animate(
    [
      { width: `${from.width}px`, transform: `translateX(${start(from) - base}px)` },
      { width: `${to.width}px`, transform: `translateX(${start(to) - base}px)` },
    ],
    { duration: 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
  )
}

// Where the form would sit inline while collapsed (measured without painting).
function inlineRect(el: HTMLElement) {
  const prev = el.getAttribute('style')
  el.style.position = 'relative'
  el.style.left = 'auto'
  el.style.right = 'auto'
  el.style.top = 'auto'
  el.style.bottom = 'auto'
  el.style.zIndex = 'auto'
  const rect = el.getBoundingClientRect()
  if (prev === null) el.removeAttribute('style')
  else el.setAttribute('style', prev)
  return rect
}

// Header row overlay (below xl) swaps between inline and absolute boxes, so the pill is morphed
// from its current rect to its new one instead of letting the layout jump.
watch(open, async (isOpen) => {
  if (!props.overlayOnNarrow || typeof window === 'undefined') return
  const el = root.value
  if (!el || !window.matchMedia(NARROW_QUERY).matches) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const startEdge = (r: DOMRect) => (getComputedStyle(el).direction === 'rtl' ? r.right : r.left)
  const from = el.getBoundingClientRect()
  el.getAnimations().forEach((a) => a.cancel())
  morphAnim = null
  if (isOpen) {
    holdOverlay.value = false
    await nextTick()
    const to = el.getBoundingClientRect()
    const anim = morph(from, to, startEdge(to))
    morphAnim = anim
    if (anim) {
      anim.finished
        .then(() => {
          if (morphAnim === anim) {
            morphAnim = null
            anim.cancel()
          }
        })
        .catch(() => {})
    }
    return
  }
  // Closing: keep the overlay box until the shrink finishes, then drop back to the inline pill.
  holdOverlay.value = true
  await nextTick()
  const overlay = el.getBoundingClientRect()
  const to = inlineRect(el)
  const anim = morph(from, to, startEdge(overlay))
  morphAnim = anim
  if (!anim) {
    holdOverlay.value = false
    return
  }
  try {
    await anim.finished
  } catch {
    return
  }
  if (open.value) return
  holdOverlay.value = false
  await nextTick()
  if (morphAnim === anim) morphAnim = null
  anim.cancel()
})

function openSearch() {
  open.value = true
  nextTick(() => input.value?.focus())
}

function closeSearch() {
  if (!open.value) return
  open.value = false
  emit('close')
}

function onIconClick() {
  if (open.value) input.value?.focus()
  else openSearch()
}

function clear() {
  query.value = ''
  nextTick(() => input.value?.focus())
}

function onKeydown(e: KeyboardEvent) {
  if (e.key !== 'Escape' || !open.value) return
  e.preventDefault()
  // Keep Escape from also closing the mobile menu this search can live in.
  e.stopPropagation()
  closeSearch()
  input.value?.blur()
}

function onSubmit() {
  emit('submit', query.value.trim())
}

function onDocumentPointerDown(e: MouseEvent) {
  if (!open.value) return
  const target = e.target as Node | null
  if (target && root.value?.contains(target)) return
  closeSearch()
}

onMounted(() => document.addEventListener('mousedown', onDocumentPointerDown))
onBeforeUnmount(() => document.removeEventListener('mousedown', onDocumentPointerDown))
</script>

<template>
  <form ref="root" role="search" class="relative" :class="rootClass" @submit.prevent="onSubmit" @mousedown.self="closeSearch" @keydown="onKeydown">
    <div
      class="relative z-10 h-10 w-full overflow-hidden rounded-lg border transition-[border-color,background-color] duration-300 ease-[var(--ease-brand)]"
      :class="[
        open ? (dark ? (overlayOnNarrow ? 'border-white/40 bg-brand-dark-2 xl:bg-white/15' : 'border-white/40 bg-white/15') : 'border-brand bg-surface') : 'border-transparent bg-transparent',
        !open && (dark ? 'hover:bg-white/10' : 'hover:bg-muted'),
      ]"
    >
      <div class="flex h-full items-center">
        <button
          type="button"
          class="flex h-10 shrink-0 items-center rounded-lg transition-colors"
          :class="dark ? 'text-white/80 hover:text-white' : 'text-ink-2 hover:text-ink'"
          :aria-label="open ? label : 'باز کردن جست‌وجو'"
          :aria-expanded="open"
          :aria-controls="`${idPrefix}-input`"
          @click="onIconClick"
        >
          <span class="grid h-10 w-10 shrink-0 place-items-center">
            <Search :size="18" :stroke-width="1.75" class="shrink-0" aria-hidden="true" />
          </span>
          <span
            class="flex shrink-0 items-center overflow-hidden whitespace-nowrap text-sm transition-[max-width,opacity] ease-[var(--ease-brand)]"
            :class="[
              open ? 'max-w-0 opacity-0 duration-150 delay-0' : 'max-w-[3.5rem] opacity-100 duration-300 delay-100',
              overlayOnNarrow ? 'max-[359px]:hidden' : '',
              dark ? 'text-white' : 'text-ink',
            ]"
            aria-hidden="true"
          >
            جستجو
          </span>
        </button>
        <input
          :id="`${idPrefix}-input`"
          ref="input"
          v-model="query"
          type="search"
          :placeholder="placeholder"
          :aria-label="label"
          autocomplete="off"
          :role="combobox ? 'combobox' : undefined"
          :aria-controls="combobox ? `${idPrefix}-panel` : undefined"
          :aria-expanded="combobox ? (panelOpen ?? (open && !!query.trim())) : undefined"
          :aria-activedescendant="combobox ? activeDescendant : undefined"
          :tabindex="open ? 0 : -1"
          class="search-input h-full min-w-0 flex-1 bg-transparent pe-1 text-sm transition-opacity ease-[var(--ease-brand)] focus:outline-none"
          :class="[
            dark ? 'text-white placeholder:text-white/60' : 'text-ink placeholder:text-ink-3',
            open ? 'opacity-100 duration-200 delay-100' : 'pointer-events-none opacity-0 duration-150 delay-0',
          ]"
        />
        <button
          v-if="query && open"
          type="button"
          class="grid h-10 w-8 shrink-0 place-items-center transition-colors"
          :class="dark ? 'text-white/60 hover:text-white' : 'text-ink-3 hover:text-ink'"
          aria-label="پاک کردن جست‌وجو"
          @click="clear"
        >
          <X :size="15" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </div>
    </div>

    <slot />
  </form>
</template>

<style scoped>
.search-input::-webkit-search-cancel-button,
.search-input::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
}
</style>
