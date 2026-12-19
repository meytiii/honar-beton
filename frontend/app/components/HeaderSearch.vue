<script setup lang="ts">
import { Loader2, Search, X } from 'lucide-vue-next'
import type { PublicProduct } from '~/types/api'
import * as api from '~/services/api'

// Expanding site search with live product suggestions. Shared by the desktop navbar (dark)
// and the mobile menu (light).
const props = withDefaults(
  defineProps<{
    variant?: 'dark' | 'light'
    idPrefix?: string
    panelWidth?: 'fixed' | 'full'
  }>(),
  { variant: 'dark', idPrefix: 'header-search', panelWidth: 'fixed' },
)

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ navigate: [] }>()

const dark = computed(() => props.variant === 'dark')

const search = ref('')
const searchRoot = ref<HTMLElement | null>(null)
const searchInput = ref<HTMLInputElement | null>(null)
const catalog = ref<PublicProduct[]>([])
const catalogLoading = ref(false)
const catalogLoaded = ref(false)
const catalogError = ref(false)
const activeResult = ref(-1)

const liveResults = computed(() => fuzzySearch(catalog.value, search.value, productSearchFields, 5))

function resultImage(p: PublicProduct) {
  const media = p.media.find((m) => m.is_primary) ?? p.media[0]
  return mediaUrl(media?.file_key, '/images/product_placeholder.webp')
}

async function ensureCatalog() {
  if (catalogLoaded.value || catalogLoading.value) return
  catalogLoading.value = true
  catalogError.value = false
  try {
    catalog.value = await api.getProducts()
    catalogLoaded.value = true
  } catch {
    catalogError.value = true
  } finally {
    catalogLoading.value = false
  }
}

function openSearch() {
  open.value = true
  void ensureCatalog()
  nextTick(() => searchInput.value?.focus())
}

function closeSearch() {
  open.value = false
  activeResult.value = -1
  search.value = ''
}

function onSearchIconClick() {
  if (open.value) searchInput.value?.focus()
  else openSearch()
}

function clearSearch() {
  search.value = ''
  activeResult.value = -1
  nextTick(() => searchInput.value?.focus())
}

function goToProduct(product: PublicProduct) {
  closeSearch()
  emit('navigate')
  navigateTo(`/products/${product.slug}`)
}

function onSearchKeydown(e: KeyboardEvent) {
  const count = liveResults.value.length
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    if (!open.value) openSearch()
    if (count) activeResult.value = (activeResult.value + 1) % count
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    if (count) activeResult.value = activeResult.value <= 0 ? count - 1 : activeResult.value - 1
  } else if (e.key === 'Enter' && activeResult.value >= 0) {
    const product = liveResults.value[activeResult.value]
    if (product) {
      e.preventDefault()
      goToProduct(product)
    }
  } else if (e.key === 'Escape') {
    e.preventDefault()
    // Keep Escape from also closing the mobile menu this search can live in.
    e.stopPropagation()
    closeSearch()
    searchInput.value?.blur()
  }
}

function onDocumentPointerDown(e: MouseEvent) {
  if (!open.value) return
  const target = e.target as Node | null
  if (target && searchRoot.value?.contains(target)) return
  closeSearch()
}

function submitSearch() {
  const q = search.value.trim()
  closeSearch()
  emit('navigate')
  navigateTo({ path: '/products', query: q ? { search: q } : {} })
}

watch(search, () => {
  activeResult.value = -1
  if (open.value && search.value.trim()) void ensureCatalog()
})

onMounted(() => document.addEventListener('mousedown', onDocumentPointerDown))
onBeforeUnmount(() => document.removeEventListener('mousedown', onDocumentPointerDown))
</script>

<template>
  <form ref="searchRoot" class="relative" role="search" @submit.prevent="submitSearch">
    <div
      class="relative z-10 h-10 overflow-hidden rounded-lg border transition-[width,border-color,background-color] duration-300 ease-[var(--ease-brand)]"
      :class="[
        open ? 'w-64' : 'w-[6.5rem]',
        open ? (dark ? 'border-white/40 bg-white/15' : 'border-brand bg-surface') : 'border-transparent bg-transparent',
        !open && (dark ? 'hover:bg-white/10' : 'hover:bg-muted'),
      ]"
    >
      <div class="flex h-full items-center">
        <button
          type="button"
          class="flex h-10 shrink-0 items-center rounded-lg transition-colors"
          :class="[
            dark ? 'text-white/80 hover:text-white' : 'text-ink-2 hover:text-ink',
            open ? 'w-10 justify-center' : 'w-full gap-2 px-3',
          ]"
          :aria-label="open ? 'جست‌وجوی محصولات' : 'باز کردن جست‌وجو'"
          :aria-expanded="open"
          :aria-controls="`${idPrefix}-input`"
          @click="onSearchIconClick"
        >
          <Search :size="18" :stroke-width="1.75" class="shrink-0" aria-hidden="true" />
          <span v-if="!open" class="whitespace-nowrap text-sm">جستجو</span>
        </button>
        <input
          :id="`${idPrefix}-input`"
          ref="searchInput"
          v-model="search"
          type="search"
          placeholder="جست‌وجوی محصولات"
          aria-label="جست‌وجوی محصولات"
          autocomplete="off"
          role="combobox"
          :aria-controls="`${idPrefix}-panel`"
          :aria-expanded="open && !!search.trim()"
          :aria-activedescendant="activeResult >= 0 ? `${idPrefix}-opt-${activeResult}` : undefined"
          :tabindex="open ? 0 : -1"
          class="search-input h-full min-w-0 flex-1 bg-transparent pe-1 text-sm transition-opacity duration-200 focus:outline-none"
          :class="[
            dark ? 'text-white placeholder:text-white/60' : 'text-ink placeholder:text-ink-3',
            open ? 'opacity-100' : 'pointer-events-none opacity-0',
          ]"
          @keydown="onSearchKeydown"
        />
        <button
          v-if="search"
          type="button"
          class="grid h-10 w-8 shrink-0 place-items-center transition-colors"
          :class="dark ? 'text-white/60 hover:text-white' : 'text-ink-3 hover:text-ink'"
          aria-label="پاک کردن جست‌وجو"
          :tabindex="open ? 0 : -1"
          @click="clearSearch"
        >
          <X :size="15" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </div>
    </div>

    <Transition name="t-pop">
      <div
        v-if="open && search.trim()"
        :id="`${idPrefix}-panel`"
        class="absolute end-0 top-[calc(100%+0.5rem)] z-50 overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-dropdown"
        :class="panelWidth === 'full' ? 'w-full' : 'w-[22rem] max-w-[calc(100vw-2rem)]'"
        role="listbox"
        aria-label="نتیجه‌های جست‌وجو"
      >
        <div v-if="catalogError" class="px-3.5 py-3 text-sm text-ink-2">دریافت محصولات ناموفق بود.</div>
        <div v-else-if="catalogLoading && !catalogLoaded" class="flex items-center gap-2 px-3.5 py-3 text-sm text-ink-2">
          <Loader2 :size="16" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
          در حال جست‌وجو…
        </div>
        <p v-else-if="!liveResults.length" class="px-3.5 py-3 text-sm text-ink-2">
          نتیجه‌ای برای «{{ search.trim() }}» پیدا نشد.
        </p>
        <div v-else class="dropdown-stagger" role="presentation">
          <NuxtLink
            v-for="(product, index) in liveResults"
            :id="`${idPrefix}-opt-${index}`"
            :key="product.id"
            :to="`/products/${product.slug}`"
            role="option"
            :aria-selected="index === activeResult"
            :data-active="index === activeResult"
            :style="{ '--i': String(index) }"
            class="flex w-full items-center gap-3 border-b border-line px-3.5 py-2.5 text-start text-sm font-medium text-ink no-underline transition-colors duration-150 last:border-b-0"
            :class="index === activeResult ? 'bg-brand-tint/70' : 'hover:bg-canvas'"
            @mouseenter="activeResult = index"
            @click="
              () => {
                closeSearch()
                emit('navigate')
              }
            "
          >
            <span class="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-line bg-canvas">
              <SmartImage
                :src="resultImage(product)"
                alt=""
                :width="1600"
                :height="1200"
                loading="lazy"
                fallback-src="/images/product_placeholder.webp"
                img-class="h-full w-full object-cover"
              />
            </span>
            <span class="min-w-0 flex-1 truncate">{{ product.name }}</span>
            <span class="shrink-0 text-[11px] font-normal text-ink-3">{{ product.category?.name }}</span>
          </NuxtLink>
        </div>
      </div>
    </Transition>
  </form>
</template>

<style scoped>
.search-input::-webkit-search-cancel-button,
.search-input::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
}
</style>
