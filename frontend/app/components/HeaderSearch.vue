<script setup lang="ts">
import { Loader2 } from 'lucide-vue-next'
import type { PublicProduct } from '~/types/api'
import * as api from '~/services/api'

// Site search with live product suggestions, built on SearchPill. Shared by the navbar (dark)
// and the mobile menu (light).
const props = withDefaults(
  defineProps<{
    variant?: 'dark' | 'light'
    idPrefix?: string
    panelWidth?: 'fixed' | 'full'
    overlayOnNarrow?: boolean
  }>(),
  { variant: 'dark', idPrefix: 'header-search', panelWidth: 'fixed', overlayOnNarrow: false },
)

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ navigate: [] }>()

const search = ref('')
const catalog = ref<PublicProduct[]>([])
const catalogLoading = ref(false)
const catalogLoaded = ref(false)
const catalogError = ref(false)
const activeResult = ref(-1)

const liveResults = computed(() => fuzzySearch(catalog.value, search.value, productSearchFields, 5))
const activeDescendant = computed(() => (activeResult.value >= 0 ? `${props.idPrefix}-opt-${activeResult.value}` : undefined))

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

function closeSearch() {
  open.value = false
  activeResult.value = -1
  search.value = ''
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
    if (!open.value) open.value = true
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
  }
}

function submitSearch(q: string) {
  closeSearch()
  emit('navigate')
  navigateTo({ path: '/products', query: q ? { search: q } : {} })
}

watch(open, (isOpen) => {
  if (isOpen) void ensureCatalog()
})

watch(search, () => {
  activeResult.value = -1
  if (open.value && search.value.trim()) void ensureCatalog()
})
</script>

<template>
  <SearchPill
    v-model:open="open"
    v-model:query="search"
    :variant="variant"
    :id-prefix="idPrefix"
    :overlay-on-narrow="overlayOnNarrow"
    :active-descendant="activeDescendant"
    combobox
    @submit="submitSearch"
    @close="
      () => {
        activeResult = -1
        search = ''
      }
    "
    @keydown="onSearchKeydown"
  >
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
  </SearchPill>
</template>
