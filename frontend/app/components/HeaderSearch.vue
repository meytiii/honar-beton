<script setup lang="ts">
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

const suggestionItems = computed(() =>
  liveResults.value.map((p) => ({
    id: p.id,
    to: `/products/${p.slug}`,
    title: p.name,
    subtitle: p.category?.name,
    image: resultImage(p),
  })),
)

async function ensureCatalog() {
  if (catalogLoaded.value || catalogLoading.value) return
  catalogLoading.value = true
  catalogError.value = false
  try {
    catalog.value = await api.getProducts({ page_size: 100 })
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
    <SearchSuggestions
      :id-prefix="idPrefix"
      :show="open && !!search.trim()"
      :query="search.trim()"
      :items="suggestionItems"
      :active-index="activeResult"
      :loading="catalogLoading && !catalogLoaded"
      :error="catalogError"
      error-label="دریافت محصولات ناموفق بود."
      :layout="panelWidth"
      @hover="activeResult = $event"
      @select="
        () => {
          closeSearch()
          emit('navigate')
        }
      "
    />
  </SearchPill>
</template>
