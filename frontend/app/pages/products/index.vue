<script setup lang="ts">
import { Search, X, SlidersHorizontal, ChevronRight, ChevronLeft } from 'lucide-vue-next'
import { useQuery, useQueryClient, keepPreviousData } from '@tanstack/vue-query'
import type { CategoryTree, Paginated, PublicProduct } from '~/types/api'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'

usePageSeo({
  title: 'کاتالوگ محصولات و مصالح ساختمانی',
  description:
    'خرید و استعلام قیمت مصالح ساختمانی: بتن آماده، میلگرد، سیمان، پودر سنگ، سنگ‌های رنگی، افزودنی‌های بتن و پوشش‌های نانوی نما با قیمت روز.',
  path: '/products',
  image: '/images/Product_OG_Cover_Template.webp',
})

const route = useRoute()
const router = useRouter()

function str(v: unknown): string | undefined {
  if (Array.isArray(v)) return str(v[0])
  return typeof v === 'string' && v !== '' ? v : undefined
}

const flatQuery = computed<Record<string, string>>(() => {
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(route.query)) {
    const s = str(v)
    if (s !== undefined) out[k] = s
  }
  return out
})

const PAGE_SIZE = 20

const currentPage = computed(() => {
  const n = Number(flatQuery.value.page)
  return Number.isInteger(n) && n > 0 ? n : 1
})

const productQuery = computed<api.ProductQuery>(() => {
  const out: api.ProductQuery = { page: currentPage.value, page_size: PAGE_SIZE }
  for (const [k, v] of Object.entries(flatQuery.value)) {
    if (['category', 'pricing_type', 'search'].includes(k) || k.startsWith('attr_')) out[k] = v
  }
  return out
})

const queryClient = useQueryClient()

const categoriesKey = queryKeys.categories.tree()
const { data: categoriesData } = useQuery({ queryKey: categoriesKey, queryFn: () => api.getCategories() })
const categories = computed<CategoryTree[]>(() => categoriesData.value ?? [])
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: categoriesKey, queryFn: () => api.getCategories() })

const categorySlug = computed(() => flatQuery.value.category ?? '')
const filtersKey = computed(() => queryKeys.categories.filters(categorySlug.value))
const { data: filtersData } = useQuery({
  queryKey: filtersKey,
  queryFn: () => api.getCategoryFilters(categorySlug.value),
  enabled: computed(() => !!categorySlug.value),
})
const filters = computed(() => filtersData.value ?? [])
if (import.meta.server && categorySlug.value) {
  await queryClient.prefetchQuery({ queryKey: filtersKey.value, queryFn: () => api.getCategoryFilters(categorySlug.value) })
}

async function fetchProductPage(query: api.ProductQuery): Promise<Paginated<PublicProduct>> {
  const page = await api.getProductsPage(query)
  const q = query.search?.trim()
  if (!q || page.results.length) return page
  // Server search is substring-based; fall back to fuzzy matching over the filtered catalog.
  const rest: api.ProductQuery = { ...query, page: 1, page_size: 100 }
  delete rest.search
  const pool = await api.getProducts(rest)
  const matches = fuzzySearch(pool, q, productSearchFields, pool.length)
  return { count: matches.length, next: null, previous: null, results: matches }
}

const productsKey = computed(() => queryKeys.products.list({ ...productQuery.value }))
const { data: productPage, isPending, isPlaceholderData } = useQuery({
  queryKey: productsKey,
  queryFn: () => fetchProductPage(productQuery.value),
  placeholderData: keepPreviousData,
})
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: productsKey.value, queryFn: () => fetchProductPage(productQuery.value) })

const products = computed(() => productPage.value?.results ?? [])
const totalCount = computed(() => productPage.value?.count ?? products.value.length)
const totalPages = computed(() => Math.max(1, Math.ceil(totalCount.value / PAGE_SIZE)))

function goToPage(page: number) {
  if (page < 1 || page > totalPages.value || page === currentPage.value) return
  updateQuery({ page: page === 1 ? undefined : String(page) })
  if (typeof window !== 'undefined') window.scrollTo({ top: 0, behavior: 'smooth' })
}

const searchInput = ref(flatQuery.value.search ?? '')
const searchOpen = ref(!!flatQuery.value.search)
watch(
  () => flatQuery.value.search,
  (s) => {
    searchInput.value = s ?? ''
  },
)

const {
  items: suggestionItems,
  show: suggestionsShown,
  trimmedQuery: suggestionQuery,
  loading: suggestionsLoading,
  error: suggestionsError,
  activeIndex: suggestionIndex,
  activeDescendant: suggestionActiveDescendant,
  onKeydown: onSearchKeydown,
  activate: activateSearch,
  dismiss: dismissSearch,
} = useListingSearch({
  open: searchOpen,
  query: searchInput,
  idPrefix: 'product-search',
  loader: () => api.getProducts({ page_size: 100 }),
  fields: productSearchFields,
  toItem: (p) => {
    const media = p.media.find((m) => m.is_primary) ?? p.media[0]
    return {
      id: p.id,
      to: `/products/${p.slug}`,
      title: p.name,
      subtitle: p.category?.name,
      image: mediaUrl(media?.file_key, '/images/product_placeholder.webp'),
    }
  },
})

function updateQuery(patch: Record<string, string | undefined>) {
  const next: Record<string, string> = { ...flatQuery.value }
  if (!('page' in patch)) delete next.page
  if ('category' in patch && patch.category !== next.category) {
    for (const key of Object.keys(next)) {
      if (key.startsWith('attr_')) delete next[key]
    }
  }
  for (const [k, v] of Object.entries(patch)) {
    if (v === undefined || v === '') delete next[k]
    else next[k] = v
  }
  void router.replace({ query: next })
}

function clearFilters() {
  const search = flatQuery.value.search
  updateQuery({ ...Object.fromEntries(Object.keys(flatQuery.value).map((k) => [k, undefined])), search })
  // keep search if present
  if (search) void router.replace({ query: { search } })
}

function applySearch() {
  dismissSearch()
  updateQuery({ search: searchInput.value.trim() || undefined })
}

const sort = ref('newest')
const sortOptions = [
  { value: 'newest', label: 'جدیدترین' },
  { value: 'price-asc', label: 'ارزان‌ترین' },
  { value: 'price-desc', label: 'گران‌ترین' },
  { value: 'name', label: 'نام محصول' },
]

function defaultVariant(p: (typeof products.value)[number]) {
  return p.variants.find((v) => v.is_default) ?? p.variants[0]
}

function priceOf(p: (typeof products.value)[number]): number {
  const v = defaultVariant(p)
  return v?.pricing_type === 'FIXED' && v.fixed_price != null ? v.fixed_price : Number.POSITIVE_INFINITY
}

const sorted = computed(() => {
  const list = [...(products.value ?? [])]
  switch (sort.value) {
    case 'price-asc':
      list.sort((a, b) => priceOf(a) - priceOf(b))
      break
    case 'price-desc':
      list.sort((a, b) => priceOf(b) - priceOf(a))
      break
    case 'name':
      list.sort((a, b) => a.name.localeCompare(b.name, 'fa'))
      break
    default:
      list.sort((a, b) => b.created_at.localeCompare(a.created_at))
  }
  return list
})

function flattenCategoryTree(nodes: CategoryTree[]): CategoryTree[] {
  return nodes.flatMap((node) => [node, ...(node.children?.length ? flattenCategoryTree(node.children) : [])])
}

function categoryName(slug: string): string {
  return flattenCategoryTree(categories.value ?? []).find((c) => c.slug === slug)?.name ?? slug
}

function attrLabel(code: string): string {
  const f = (filters.value ?? []).find((x) => x.code === code)
  return f ? f.name : code
}

const activeChips = computed(() => {
  const chips: { key: string; label: string; value: string; remove: () => void }[] = []
  const q = flatQuery.value
  if (q.category) chips.push({ key: 'category', label: 'دسته', value: categoryName(q.category), remove: () => updateQuery({ category: undefined }) })
  if (q.pricing_type) {
    chips.push({
      key: 'pricing_type',
      label: 'نوع قیمت',
      value: q.pricing_type === 'FIXED' ? 'قیمت ثابت' : 'استعلام قیمت',
      remove: () => updateQuery({ pricing_type: undefined }),
    })
  }
  for (const [k, v] of Object.entries(q)) {
    if (!k.startsWith('attr_')) continue
    const code = k.slice(5)
    chips.push({ key: k, label: attrLabel(code), value: v === 'true' ? 'بله' : v === 'false' ? 'خیر' : toFaDigits(v), remove: () => updateQuery({ [k]: undefined }) })
  }
  return chips
})

const hasAnyFilter = computed(() => Boolean(flatQuery.value.category || flatQuery.value.pricing_type || Object.keys(flatQuery.value).some((k) => k.startsWith('attr_'))))

// Flip reflow on filter/sort changes; loaded lazily so SSR never evaluates GSAP.
const grid = ref<HTMLElement | null>(null)
let flipMod: { gsap: typeof import('gsap').gsap; Flip: typeof import('gsap/Flip').Flip } | null = null

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  void Promise.all([import('gsap'), import('gsap/Flip')]).then(([{ gsap }, { Flip }]) => {
    gsap.registerPlugin(Flip)
    flipMod = { gsap, Flip }
  })
})

watch(
  () => sorted.value.map((p) => p.id).join(','),
  async () => {
    if (!flipMod) return // still loading the chunk or reduced motion; list just updates
    const { gsap, Flip } = flipMod
    const before = grid.value ? Flip.getState(grid.value.children) : null
    await nextTick()
    const el = grid.value
    const targets = el ? ([...el.children] as HTMLElement[]) : []
    if (!targets.length) return
    if (!before) {
      // First paint after the skeleton: stagger the cards in.
      gsap.fromTo(targets, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.4, ease: 'power3.out', stagger: 0.04, clearProps: 'transform' })
      return
    }
    Flip.from(before, {
      targets,
      duration: 0.45,
      ease: 'power3.out',
      stagger: 0.02,
      absolute: true,
      nested: true,
      onEnter: (els) =>
        gsap.fromTo(els, { opacity: 0, scale: 0.97 }, { opacity: 1, scale: 1, duration: 0.35, ease: 'power3.out', stagger: 0.03 }),
    })
  },
)
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'محصولات' }]" />

    <header class="mt-4">
      <RevealText as="h1" immediate text="محصولات و مصالح ساختمانی" class="text-2xl font-bold text-ink sm:text-3xl" />
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        اقلام قیمت‌ثابت را مستقیم به سبد خرید اضافه کنید و برای اقلام استعلامی، درخواست قیمت ثبت کنید تا کارشناسان هنربتن قیمت روز را اعلام کنند.
      </p>
    </header>

    <div class="mt-6 grid gap-6 lg:grid-cols-[260px_1fr]">
      <aside class="hidden lg:block" aria-label="فیلتر محصولات">
        <div class="card sticky top-24 max-h-[calc(100svh-7rem)] overflow-y-auto p-5">
          <ProductFilters :categories="categories ?? []" :filters="filters ?? []" :query="flatQuery" @update="updateQuery" @clear="clearFilters" />
        </div>
      </aside>

      <div class="min-w-0">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-sm text-ink-2">
            <span class="tabular font-bold text-ink">{{ toFaDigits(totalCount) }}</span> محصول
            <template v-if="flatQuery.search"> برای «<span class="font-medium text-ink">{{ flatQuery.search }}</span>»</template>
          </p>

          <div class="flex items-center justify-between gap-2">
            <SearchPill
              v-model:open="searchOpen"
              v-model:query="searchInput"
              id-prefix="product-search"
              variant="light"
              placeholder="جست‌وجو در محصولات"
              label="جست‌وجو در محصولات"
              combobox
              :panel-open="suggestionsShown"
              :active-descendant="suggestionActiveDescendant"
              class="min-w-0 max-sm:max-w-[calc(100%-9.5rem)]"
              @submit="applySearch"
              @keydown="onSearchKeydown"
              @focusin="activateSearch"
              @input="activateSearch"
              @close="searchInput = flatQuery.search ?? ''"
            >
              <SearchSuggestions
                id-prefix="product-search"
                :show="suggestionsShown"
                :query="suggestionQuery"
                :items="suggestionItems"
                :active-index="suggestionIndex"
                :loading="suggestionsLoading"
                :error="suggestionsError"
                error-label="دریافت محصولات ناموفق بود."
                layout="page"
                @hover="suggestionIndex = $event"
                @select="searchOpen = false"
              />
            </SearchPill>
            <div>
              <label for="product-sort" class="sr-only">مرتب‌سازی</label>
              <AnimatedDropdown
                id="product-sort"
                v-model="sort"
                :options="sortOptions"
                label="مرتب‌سازی"
                align="end"
                class="w-36 sm:w-40"
              />
            </div>
          </div>
        </div>

        <!-- Mobile filters -->
        <details class="card mt-4 p-4 lg:hidden">
          <summary class="flex cursor-pointer list-none items-center gap-2 text-sm font-bold text-ink">
            <SlidersHorizontal :size="18" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
            فیلترها
            <span v-if="activeChips.length" class="tabular badge bg-brand-tint text-brand">{{ toFaDigits(activeChips.length) }}</span>
          </summary>
          <div class="mt-4 border-t border-line pt-4">
            <ProductFilters :categories="categories ?? []" :filters="filters ?? []" :query="flatQuery" @update="updateQuery" @clear="clearFilters" />
          </div>
        </details>

        <!-- Active chips -->
        <div v-if="activeChips.length" v-auto-animate class="mt-4 flex flex-wrap items-center gap-2">
          <span
            v-for="chip in activeChips"
            :key="chip.key"
            class="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface py-1 pe-1 ps-3 text-[13px] text-ink-2"
          >
            <span>{{ chip.label }}:</span>
            <span class="font-medium text-ink">{{ chip.value }}</span>
            <button
              type="button"
              class="grid h-5 w-5 place-items-center rounded-full text-ink-3 transition-colors hover:bg-muted hover:text-ink"
              :aria-label="`حذف فیلتر ${chip.label}`"
              @click="chip.remove()"
            >
              <X :size="13" :stroke-width="2" />
            </button>
          </span>
          <button v-if="hasAnyFilter" type="button" class="px-2 text-[13px] font-medium text-brand hover:text-brand-hover" @click="clearFilters">
            پاک کردن همه
          </button>
        </div>

        <!-- Loading skeleton -->
        <div v-if="isPending && !sorted.length" class="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3" aria-hidden="true">
          <div v-for="n in 6" :key="n" class="card overflow-hidden">
            <div class="aspect-[4/3] skeleton-shimmer" />
            <div class="space-y-2.5 p-4">
              <div class="h-3 w-20 rounded skeleton-shimmer" />
              <div class="h-4 w-3/4 rounded skeleton-shimmer" />
              <div class="h-4 w-1/2 rounded skeleton-shimmer" />
              <div class="mt-4 h-9 w-full rounded-lg skeleton-shimmer" />
            </div>
          </div>
        </div>

        <!-- Empty -->
        <div v-else-if="!sorted.length" class="card mt-5 flex flex-col items-center px-6 py-14 text-center">
          <span class="grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
            <Search :size="24" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h2 class="mt-4 text-base font-bold text-ink">محصولی با این مشخصات پیدا نشد</h2>
          <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">فیلترها یا عبارت جست‌وجو را تغییر دهید. اگر محصول مورد نیاز شما در کاتالوگ نیست، از طریق فرم استعلام با ما در میان بگذارید.</p>
          <div class="mt-5 flex flex-wrap justify-center gap-3">
            <button v-if="hasAnyFilter || flatQuery.search" type="button" class="btn btn-outline" @click="clearFilters">حذف فیلترها</button>
            <NuxtLink to="/contact" class="btn btn-ghost">تماس با هنربتن</NuxtLink>
          </div>
        </div>

        <div
          v-else
          ref="grid"
          class="relative mt-5 grid gap-4 transition-opacity duration-200 sm:grid-cols-2 xl:grid-cols-3"
          :class="isPlaceholderData ? 'opacity-60' : ''"
          :aria-busy="isPlaceholderData || undefined"
        >
          <ProductCard v-for="product in sorted" :key="product.id" :product="product" />
        </div>

        <nav
          v-if="totalPages > 1"
          class="mt-8 flex items-center justify-center gap-3"
          aria-label="صفحه‌بندی محصولات"
        >
          <button
            type="button"
            class="btn btn-outline btn-sm"
            :disabled="currentPage <= 1"
            @click="goToPage(currentPage - 1)"
          >
            <ChevronRight :size="16" :stroke-width="1.75" aria-hidden="true" />
            صفحه قبل
          </button>
          <span class="tabular text-sm text-ink-2">
            صفحه <strong class="text-ink">{{ toFaDigits(currentPage) }}</strong> از {{ toFaDigits(totalPages) }}
          </span>
          <button
            type="button"
            class="btn btn-outline btn-sm"
            :disabled="currentPage >= totalPages"
            @click="goToPage(currentPage + 1)"
          >
            صفحه بعد
            <ChevronLeft :size="16" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </nav>
      </div>
    </div>
  </div>
</template>
