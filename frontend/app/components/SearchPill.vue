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
      return `xl:w-52 ${xlTransition} max-xl:absolute max-xl:inset-x-4 max-xl:inset-y-0 max-xl:z-20 max-xl:flex max-xl:items-center sm:max-xl:inset-x-6 lg:max-xl:inset-x-8`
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
  if (open.value) {
    if (query.value.trim()) onSubmit()
    else input.value?.focus()
  } else {
    openSearch()
  }
}

function onActionClick() {
  if (query.value) {
    query.value = ''
    nextTick(() => input.value?.focus())
  } else {
    closeSearch()
  }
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
  <form
    ref="root"
    role="search"
    class="emb-search relative"
    :class="[rootClass, dark ? 'emb-search--dark' : 'emb-search--light']"
    :data-open="open"
    @submit.prevent="onSubmit"
    @mousedown.self="closeSearch"
    @keydown="onKeydown"
  >
    <div class="emb-search__shell relative z-10 h-10 w-full overflow-hidden rounded-full">
      <div class="flex h-full items-center">
        <button
          type="button"
          class="emb-search__trigger flex h-10 shrink-0 items-center rounded-full"
          :aria-label="open ? label : 'باز کردن جست‌وجو'"
          :aria-expanded="open"
          :aria-controls="`${idPrefix}-input`"
          @click="onIconClick"
        >
          <span class="grid h-10 w-10 shrink-0 place-items-center">
            <Search :size="18" :stroke-width="2" class="emb-search__icon shrink-0" aria-hidden="true" />
          </span>
          <span
            class="emb-search__label flex shrink-0 items-center overflow-hidden whitespace-nowrap text-sm font-medium"
            :class="[
              open ? 'max-w-0 pe-0 opacity-0 duration-150 delay-0' : 'max-w-[4.25rem] pe-3 opacity-100 duration-300 delay-100',
              overlayOnNarrow ? 'max-[359px]:hidden' : '',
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
          enterkeyhint="search"
          :role="combobox ? 'combobox' : undefined"
          :aria-controls="combobox ? `${idPrefix}-panel` : undefined"
          :aria-expanded="combobox ? (panelOpen ?? (open && !!query.trim())) : undefined"
          :aria-activedescendant="combobox ? activeDescendant : undefined"
          :tabindex="open ? 0 : -1"
          class="search-input emb-search__input h-full min-w-0 flex-1 bg-transparent pe-1 text-sm focus:outline-none"
          :class="open ? 'opacity-100' : 'pointer-events-none opacity-0'"
        />
        <button
          v-if="open"
          type="button"
          class="emb-search__close grid h-10 w-9 shrink-0 place-items-center rounded-full"
          :aria-label="query ? 'پاک کردن جست‌وجو' : 'بستن جست‌وجو'"
          @click="onActionClick"
        >
          <X :size="15" :stroke-width="1.85" aria-hidden="true" />
        </button>
      </div>
    </div>

    <slot />
  </form>
</template>

<style scoped>
.emb-search {
  --emb-duration: 380ms;
  --emb-morph: var(--ease-brand);
  --emb-reveal: cubic-bezier(0.23, 1, 0.32, 1);
}

.emb-search--light {
  --emb-ink: var(--color-ink);
  --emb-icon: var(--color-ink-2);
  --emb-placeholder: var(--color-ink-3);
  --emb-focus: var(--color-brand);
  --emb-well: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-canvas), var(--color-brand-dark) 12%),
    color-mix(in srgb, var(--color-canvas), var(--color-brand-dark) 3%)
  );
  --emb-well-hover: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-canvas), var(--color-brand-dark) 15%),
    color-mix(in srgb, var(--color-canvas), var(--color-brand-dark) 5%)
  );
  --emb-well-open: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-canvas), var(--color-brand-dark) 9%),
    color-mix(in srgb, var(--color-surface), var(--color-brand-dark) 2%)
  );
  --emb-rim:
    inset 0 2px 4px color-mix(in srgb, var(--color-brand-dark) 26%, transparent),
    inset 0 1px 1px color-mix(in srgb, var(--color-brand-dark) 14%, transparent),
    inset 0 -1.5px 1px #ffffff,
    0 1px 0 rgba(255, 255, 255, 0.8);
  --emb-rim-open:
    inset 0 2px 4px color-mix(in srgb, var(--color-brand-dark) 22%, transparent),
    inset 0 1px 2px color-mix(in srgb, var(--color-brand-dark) 12%, transparent),
    inset 0 -1.5px 1px #ffffff,
    0 0 0 1.5px color-mix(in srgb, var(--color-brand) 38%, transparent);
}

.emb-search--dark {
  --emb-ink: #ffffff;
  --emb-icon: rgba(255, 255, 255, 0.86);
  --emb-placeholder: rgba(255, 255, 255, 0.56);
  --emb-focus: var(--color-mint);
  --emb-well: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-brand-dark), #000000 36%),
    color-mix(in srgb, var(--color-brand-dark-2), #000000 16%)
  );
  --emb-well-hover: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-brand-dark), #000000 28%),
    color-mix(in srgb, var(--color-brand-dark-2), #000000 8%)
  );
  --emb-well-open: linear-gradient(
    180deg,
    color-mix(in srgb, var(--color-brand-dark), #000000 40%),
    color-mix(in srgb, var(--color-brand-dark-2), #000000 14%)
  );
  --emb-rim:
    inset 0 2px 4px rgba(2, 10, 16, 0.62),
    inset 0 1px 1px rgba(2, 10, 16, 0.35),
    inset 0 -1px 1px rgba(255, 255, 255, 0.14),
    0 1px 0 rgba(255, 255, 255, 0.08);
  --emb-rim-open:
    inset 0 2px 4px rgba(2, 10, 16, 0.66),
    inset 0 1px 2px rgba(2, 10, 16, 0.38),
    inset 0 -1px 1px rgba(255, 255, 255, 0.18),
    0 0 0 1.5px color-mix(in srgb, var(--color-mint) 48%, transparent);
}

.emb-search__shell {
  background: var(--emb-well);
  box-shadow: var(--emb-rim);
  transition:
    background var(--emb-duration) var(--emb-morph),
    box-shadow var(--emb-duration) var(--emb-morph);
}

.emb-search[data-open='false'] .emb-search__shell:hover {
  background: var(--emb-well-hover);
}

.emb-search[data-open='true'] .emb-search__shell {
  background: var(--emb-well-open);
  box-shadow: var(--emb-rim-open);
}

.emb-search__trigger {
  color: var(--emb-icon);
  transition: color 160ms var(--emb-reveal);
}

.emb-search__trigger:hover {
  color: var(--emb-ink);
}

.emb-search__trigger:focus-visible,
.emb-search__close:focus-visible {
  outline: 2px solid var(--emb-focus);
  outline-offset: -4px;
}

.emb-search__icon {
  transition: transform 160ms var(--emb-reveal);
}

.emb-search__trigger:active .emb-search__icon {
  transform: scale(0.92);
}

.emb-search__label {
  color: var(--emb-ink);
  transition-property: max-width, opacity;
  transition-timing-function: var(--emb-morph);
}

.emb-search__input {
  color: var(--emb-ink);
  caret-color: var(--emb-ink);
  transform: translateX(-10px);
  transition:
    transform var(--emb-duration) var(--emb-morph),
    opacity 110ms ease-out;
}

.emb-search__input::placeholder {
  color: var(--emb-placeholder);
}

.emb-search__close {
  color: var(--emb-icon);
  transform: translateX(8px);
  transition:
    color 160ms var(--emb-reveal),
    transform var(--emb-duration) var(--emb-morph),
    opacity 120ms ease-out;
}

.emb-search__close:hover {
  color: var(--emb-ink);
}

.emb-search[data-open='true'] .emb-search__input,
.emb-search[data-open='true'] .emb-search__close {
  transform: translateX(0);
  transition:
    color 160ms var(--emb-reveal),
    transform var(--emb-duration) var(--emb-morph),
    opacity 180ms 95ms ease-out;
}

.search-input::-webkit-search-cancel-button,
.search-input::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
}

@media (prefers-reduced-motion: reduce) {
  .emb-search,
  .emb-search__shell,
  .emb-search__icon,
  .emb-search__label,
  .emb-search__input,
  .emb-search__close {
    transition: none !important;
  }
}
</style>
