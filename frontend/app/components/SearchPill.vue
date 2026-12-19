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
    activeDescendant?: string
    // Below xl the open pill overlays the whole header row (navbar search with no room to grow).
    overlayOnNarrow?: boolean
    // The open pill fills its flex context (capped at 16rem) and the form takes 16rem from sm up.
    fill?: boolean
  }>(),
  {
    variant: 'dark',
    idPrefix: 'search',
    placeholder: 'جست‌وجوی محصولات',
    label: 'جست‌وجوی محصولات',
    combobox: false,
    activeDescendant: undefined,
    overlayOnNarrow: false,
    fill: false,
  },
)

const open = defineModel<boolean>('open', { default: false })
const query = defineModel<string>('query', { default: '' })
const emit = defineEmits<{ submit: [q: string]; close: [] }>()

const dark = computed(() => props.variant === 'dark')
const root = ref<HTMLElement | null>(null)
const input = ref<HTMLInputElement | null>(null)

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
  <form
    ref="root"
    role="search"
    class="relative"
    :class="[
      open && overlayOnNarrow ? 'max-xl:absolute max-xl:inset-x-4 max-xl:inset-y-0 max-xl:z-20 max-xl:flex max-xl:items-center sm:max-xl:inset-x-6 lg:max-xl:inset-x-8' : '',
      open && fill ? 'sm:w-64' : '',
    ]"
    @submit.prevent="onSubmit"
    @mousedown.self="closeSearch"
    @keydown="onKeydown"
  >
    <div
      class="relative z-10 h-10 overflow-hidden rounded-lg border transition-[width,border-color,background-color] duration-300 ease-[var(--ease-brand)]"
      :class="[
        open ? (fill ? 'w-full max-w-64' : overlayOnNarrow ? 'w-full xl:w-64' : 'w-64') : 'w-[6.5rem] max-[359px]:w-10',
        open ? (dark ? (overlayOnNarrow ? 'border-white/40 bg-brand-dark-2 xl:bg-white/15' : 'border-white/40 bg-white/15') : 'border-brand bg-surface') : 'border-transparent bg-transparent',
        !open && (dark ? 'hover:bg-white/10' : 'hover:bg-muted'),
      ]"
    >
      <div class="flex h-full items-center">
        <button
          type="button"
          class="flex h-10 shrink-0 items-center rounded-lg transition-colors"
          :class="[
            dark ? 'text-white/80 hover:text-white' : 'text-ink-2 hover:text-ink',
            open ? 'w-10 justify-center' : 'w-full gap-2 px-3 max-[359px]:justify-center max-[359px]:gap-0 max-[359px]:px-0',
          ]"
          :aria-label="open ? label : 'باز کردن جست‌وجو'"
          :aria-expanded="open"
          :aria-controls="`${idPrefix}-input`"
          @click="onIconClick"
        >
          <Search :size="18" :stroke-width="1.75" class="shrink-0" aria-hidden="true" />
          <span v-if="!open" class="whitespace-nowrap text-sm max-[359px]:hidden">جستجو</span>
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
          :aria-expanded="combobox ? open && !!query.trim() : undefined"
          :aria-activedescendant="combobox ? activeDescendant : undefined"
          :tabindex="open ? 0 : -1"
          class="search-input h-full min-w-0 flex-1 bg-transparent pe-1 text-sm transition-opacity duration-200 focus:outline-none"
          :class="[
            dark ? 'text-white placeholder:text-white/60' : 'text-ink placeholder:text-ink-3',
            open ? 'opacity-100' : 'pointer-events-none opacity-0',
          ]"
        />
        <button
          v-if="query"
          type="button"
          class="grid h-10 w-8 shrink-0 place-items-center transition-colors"
          :class="dark ? 'text-white/60 hover:text-white' : 'text-ink-3 hover:text-ink'"
          aria-label="پاک کردن جست‌وجو"
          :tabindex="open ? 0 : -1"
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
