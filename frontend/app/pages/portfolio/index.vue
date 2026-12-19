<script setup lang="ts">
import { Loader2, X, Images } from 'lucide-vue-next'
import { useQuery, useQueryClient, keepPreviousData } from '@tanstack/vue-query'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'

usePageSeo({
  title: 'نمونه‌کارهای اجرای نما و پروژه‌ها',
  description: 'نمونه‌کارهای اجراشده هنربتن در زمینه نمای بتنی، نماهای ترکیبی، بازسازی نما و اجرای صفر تا صد پروژه‌های ساختمانی.',
  path: '/portfolio',
  image: '/images/Portfolio_Project_OG_Cover_Template.webp',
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

const query = computed<api.PortfolioQuery>(() => {
  const out: api.PortfolioQuery = {}
  if (flatQuery.value.category) out.category = flatQuery.value.category
  if (flatQuery.value.location) out.location = flatQuery.value.location
  if (flatQuery.value.year) out.year = flatQuery.value.year
  if (flatQuery.value.search) out.search = flatQuery.value.search
  return out
})

const queryClient = useQueryClient()
const allKey = queryKeys.portfolio.list({})
const { data: allData } = useQuery({ queryKey: allKey, queryFn: () => api.getPortfolio() })
const all = computed(() => allData.value ?? [])
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: allKey, queryFn: () => api.getPortfolio() })

const projectsKey = computed(() => queryKeys.portfolio.list({ ...query.value }))
const { data: projectsData, isPending, isPlaceholderData } = useQuery({
  queryKey: projectsKey,
  queryFn: () => api.getPortfolio(query.value),
  placeholderData: keepPreviousData,
})
const projects = computed(() => projectsData.value ?? [])
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: projectsKey.value, queryFn: () => api.getPortfolio(query.value) })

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
  idPrefix: 'portfolio-search',
  loader: () => api.getPortfolio(),
  fields: portfolioSearchFields,
  toItem: (p) => ({
    id: p.id,
    to: `/portfolio/${p.slug}`,
    title: p.title,
    subtitle: p.category_label,
    image: portfolioImage(p.media_keys[0]),
  }),
})

function updateQuery(patch: Record<string, string | undefined>) {
  const next: Record<string, string> = { ...flatQuery.value }
  for (const [k, v] of Object.entries(patch)) {
    if (v === undefined || v === '') delete next[k]
    else next[k] = v
  }
  void router.replace({ query: next })
}

function applySearch() {
  dismissSearch()
  updateQuery({ search: searchInput.value.trim() || undefined })
}

const categoryOptions = computed(() => Array.from(new Set((all.value ?? []).map((p) => p.category_label))))
const locationOptions = computed(() => Array.from(new Set((all.value ?? []).map((p) => p.location))))
const yearOptions = computed(() =>
  Array.from(new Set((all.value ?? []).map((p) => p.completion_year).filter((y): y is number => y != null))).sort((a, b) => b - a),
)

const hasFilters = computed(() => Object.keys(flatQuery.value).length > 0)

const categoryDropdownOptions = computed(() => [
  { value: '', label: 'همه دسته‌ها' },
  ...categoryOptions.value.map((c) => ({ value: c, label: c })),
])
const locationDropdownOptions = computed(() => [
  { value: '', label: 'همه مکان‌ها' },
  ...locationOptions.value.map((c) => ({ value: c, label: c })),
])
const yearDropdownOptions = computed(() => [
  { value: '', label: 'همه سال‌ها' },
  ...yearOptions.value.map((y) => ({ value: String(y), label: toFaDigits(y) })),
])

function clearFilters() {
  searchInput.value = ''
  void router.replace({ query: {} })
}
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'نمونه‌کارها' }]" />

    <header class="mt-4">
      <RevealText as="h1" immediate text="نمونه‌کارها" class="text-2xl font-bold text-ink sm:text-3xl" />
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        پروژه‌های اجراشده توسط تیم هنربتن؛ از نمای بتنی و ترکیبی تا بازسازی نما و اجرای صفر تا صد. برای پروژه مشابه می‌توانید درخواست اجرا ثبت کنید.
      </p>
    </header>

    <div class="card mt-5 p-4 sm:p-5">
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center">
        <SearchPill
          v-model:open="searchOpen"
          v-model:query="searchInput"
          id-prefix="portfolio-search"
          variant="light"
          placeholder="جست‌وجوی عنوان یا توضیح پروژه"
          label="جست‌وجو در نمونه‌کارها"
          combobox
          :panel-open="suggestionsShown"
          :active-descendant="suggestionActiveDescendant"
          class="min-w-0 max-w-full"
          @submit="applySearch"
          @keydown="onSearchKeydown"
          @focusin="activateSearch"
          @input="activateSearch"
          @close="searchInput = flatQuery.search ?? ''"
        >
          <SearchSuggestions
            id-prefix="portfolio-search"
            :show="suggestionsShown"
            :query="suggestionQuery"
            :items="suggestionItems"
            :active-index="suggestionIndex"
            :loading="suggestionsLoading"
            :error="suggestionsError"
            error-label="دریافت نمونه‌کارها ناموفق بود."
            image-fallback="/images/project_placeholder.webp"
            layout="page"
            @hover="suggestionIndex = $event"
            @select="searchOpen = false"
          />
        </SearchPill>
        <div class="flex flex-wrap items-center gap-2 lg:ms-auto">
          <div>
            <label for="portfolio-category" class="sr-only">دسته‌بندی پروژه</label>
            <AnimatedDropdown
              id="portfolio-category"
              :model-value="flatQuery.category ?? ''"
              :options="categoryDropdownOptions"
              label="دسته‌بندی پروژه"
              class="w-40"
              @update:model-value="updateQuery({ category: ($event as string) || undefined })"
            />
          </div>
          <div>
            <label for="portfolio-location" class="sr-only">محل اجرا</label>
            <AnimatedDropdown
              id="portfolio-location"
              :model-value="flatQuery.location ?? ''"
              :options="locationDropdownOptions"
              label="محل اجرا"
              class="w-40"
              @update:model-value="updateQuery({ location: ($event as string) || undefined })"
            />
          </div>
          <div>
            <label for="portfolio-year" class="sr-only">سال اجرا</label>
            <AnimatedDropdown
              id="portfolio-year"
              :model-value="flatQuery.year ?? ''"
              :options="yearDropdownOptions"
              label="سال اجرا"
              class="w-32"
              @update:model-value="updateQuery({ year: ($event as string) || undefined })"
            />
          </div>
        </div>
      </div>
      <div class="mt-3 flex flex-wrap items-center justify-between gap-2 text-[13px] text-ink-2">
        <p><span class="tabular font-bold text-ink">{{ toFaDigits(projects?.length ?? 0) }}</span> نمونه‌کار</p>
        <button v-if="hasFilters" type="button" class="inline-flex items-center gap-1 font-medium text-brand transition-colors hover:text-brand-hover" @click="clearFilters">
          <X :size="14" :stroke-width="2" aria-hidden="true" />
          حذف فیلترها
        </button>
      </div>
    </div>

    <div v-if="isPending && !(projects?.length)" class="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-hidden="true">
      <div v-for="n in 6" :key="n" class="card overflow-hidden">
        <div class="aspect-[16/10] skeleton-shimmer" />
        <div class="space-y-2.5 p-4">
          <div class="h-4 w-2/3 rounded skeleton-shimmer" />
          <div class="h-3 w-1/3 rounded skeleton-shimmer" />
          <div class="h-3 w-full rounded skeleton-shimmer" />
        </div>
      </div>
    </div>

    <div v-else-if="!(projects?.length)" class="card mt-5 flex flex-col items-center px-6 py-14 text-center">
      <span class="grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
        <Images :size="26" :stroke-width="1.5" aria-hidden="true" />
      </span>
      <h2 class="mt-4 text-base font-bold text-ink">نمونه‌کاری با این مشخصات پیدا نشد</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">فیلترها را تغییر دهید یا پروژه خود را ثبت کنید تا کارشناسان هنربتن راهکار مناسب را پیشنهاد دهند.</p>
      <div class="mt-5 flex flex-wrap justify-center gap-3">
        <button v-if="hasFilters" type="button" class="btn btn-outline" @click="clearFilters">حذف فیلترها</button>
        <NuxtLink to="/project-request" class="btn btn-primary">ثبت درخواست پروژه</NuxtLink>
      </div>
    </div>

    <div
      v-else
      v-batch
      class="mt-5 grid gap-4 transition-opacity duration-200 sm:grid-cols-2 lg:grid-cols-3"
      :class="isPlaceholderData ? 'opacity-60' : ''"
      :aria-busy="isPlaceholderData || undefined"
    >
      <PortfolioCard v-for="p in projects" :key="p.id" :project="p" />
    </div>

    <section v-reveal="{ variant: 'panel' }" class="mt-12 flex flex-col items-start justify-between gap-4 rounded-2xl bg-brand-dark p-6 text-white sm:flex-row sm:items-center sm:p-8">
      <div>
        <h2 class="text-xl font-bold">پروژه مشابهی در پیش دارید؟</h2>
        <p class="mt-1.5 text-sm leading-7 text-white/75">متراژ و نوع عملیات را ثبت کنید تا کارشناسان هنربتن پس از بررسی، پیشنهاد اجرا را اعلام کنند.</p>
      </div>
      <NuxtLink :to="{ path: '/project-request', query: { service_type: 'اجرای نما' } }" class="btn btn-mint shrink-0">ثبت درخواست اجرا</NuxtLink>
    </section>
  </div>
</template>
