<script setup lang="ts">
import { Users, X, ChevronRight, ChevronLeft } from 'lucide-vue-next'
import { useQuery, useQueryClient, keepPreviousData } from '@tanstack/vue-query'
import type { PublicSpecialistList, SpecialistCategoryTree } from '~/types/api'
import { site } from '~/config/site'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'

usePageSeo({
  title: 'پیمانکاران و مهندسان',
  description: 'فهرست مهندسان و پیمانکاران تأییدشده هنربتن به تفکیک تخصص و شهر. متخصص مناسب پروژه خود را انتخاب کنید و درخواست همکاری بفرستید.',
  path: '/specialists',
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

const specialistQuery = computed<api.SpecialistQuery>(() => ({
  type: flatQuery.value.type === 'ENGINEER' || flatQuery.value.type === 'CONTRACTOR' ? flatQuery.value.type : undefined,
  category: flatQuery.value.category,
  city: flatQuery.value.city,
  search: flatQuery.value.search,
  page: currentPage.value,
  page_size: PAGE_SIZE,
}))

const queryClient = useQueryClient()

const categoriesKey = queryKeys.specialists.categories()
const { data: categoriesData } = useQuery({ queryKey: categoriesKey, queryFn: () => api.getSpecialistCategories() })
const categories = computed<SpecialistCategoryTree[]>(() => categoriesData.value ?? [])
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: categoriesKey, queryFn: () => api.getSpecialistCategories() })

const specialistsKey = computed(() => queryKeys.specialists.list({ ...specialistQuery.value }))
const { data: specialistPage, isPending, isPlaceholderData } = useQuery({
  queryKey: specialistsKey,
  queryFn: () => api.getSpecialistsPage(specialistQuery.value),
  placeholderData: keepPreviousData,
})
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: specialistsKey.value, queryFn: () => api.getSpecialistsPage(specialistQuery.value) })

const specialists = computed(() => specialistPage.value?.results ?? [])
const totalCount = computed(() => specialistPage.value?.count ?? specialists.value.length)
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
  idPrefix: 'specialist-search',
  loader: () => api.getSpecialists({ page_size: 100 }),
  fields: specialistSearchFields,
  toItem: (s) => ({
    id: s.id,
    to: `/specialists/${s.slug}`,
    title: s.full_name,
    subtitle: [SPECIALIST_TYPE_LABEL[s.specialist_type], s.categories[0]?.name].filter(Boolean).join('، '),
    image: mediaUrl(s.avatar_key, '') || undefined,
    initials: specialistInitials(s.full_name),
  }),
})

function updateQuery(patch: Record<string, string | undefined>) {
  const next: Record<string, string> = { ...flatQuery.value }
  if (!('page' in patch)) delete next.page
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

const typeOptions = [
  { value: undefined, label: 'همه' },
  { value: 'ENGINEER', label: 'مهندس' },
  { value: 'CONTRACTOR', label: 'پیمانکار' },
]

const hasFilters = computed(() => Object.keys(flatQuery.value).length > 0)

function clearFilters() {
  searchInput.value = ''
  void router.replace({ query: {} })
}

function flattenSpecialistCategories(nodes: SpecialistCategoryTree[], depth = 0): { value: string; label: string }[] {
  const out: { value: string; label: string }[] = []
  for (const node of nodes) {
    out.push({ value: node.slug, label: depth > 0 ? `${'— '.repeat(depth)}${node.name}` : node.name })
    if (node.children?.length) out.push(...flattenSpecialistCategories(node.children, depth + 1))
  }
  return out
}

const categoryOptions = computed(() => flattenSpecialistCategories(categories.value ?? []))

const categoryDropdownOptions = computed(() => [
  { value: '', label: 'همه تخصص‌ها' },
  ...categoryOptions.value,
])
const cityDropdownOptions = [
  { value: '', label: 'همه شهرها' },
  ...site.cities.map((c) => ({ value: c, label: c })),
]
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'پیمانکاران و مهندسان' }]" />

    <header class="mt-4">
      <RevealText as="h1" immediate text="پیمانکاران و مهندسان" class="text-2xl font-bold text-ink sm:text-3xl" />
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        فهرست مهندسان و پیمانکاران تأییدشده هنربتن به تفکیک تخصص و شهر. متخصص مناسب پروژه‌ات را انتخاب کن و درخواست همکاری بفرست؛ کارشناسان هنربتن پیشنهاد او را برایت ثبت می‌کنند.
      </p>
    </header>

    <div class="card mt-5 p-4 sm:p-5">
      <div class="flex flex-col gap-3 xl:flex-row xl:items-center">
        <SearchPill
          v-model:open="searchOpen"
          v-model:query="searchInput"
          id-prefix="specialist-search"
          variant="light"
          placeholder="جست‌وجوی نام یا تخصص"
          label="جست‌وجوی متخصص"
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
            id-prefix="specialist-search"
            :show="suggestionsShown"
            :query="suggestionQuery"
            :items="suggestionItems"
            :active-index="suggestionIndex"
            :loading="suggestionsLoading"
            :error="suggestionsError"
            error-label="دریافت متخصصان ناموفق بود."
            layout="page"
            @hover="suggestionIndex = $event"
            @select="searchOpen = false"
          />
        </SearchPill>

        <div class="flex flex-wrap items-center gap-2 xl:ms-auto">
          <div>
            <label for="specialist-category" class="sr-only">دسته تخصص</label>
            <AnimatedDropdown
              id="specialist-category"
              :model-value="flatQuery.category ?? ''"
              :options="categoryDropdownOptions"
              label="دسته تخصص"
              class="w-44"
              @update:model-value="updateQuery({ category: ($event as string) || undefined })"
            />
          </div>
          <div>
            <label for="specialist-city" class="sr-only">شهر فعالیت</label>
            <AnimatedDropdown
              id="specialist-city"
              :model-value="flatQuery.city ?? ''"
              :options="cityDropdownOptions"
              label="شهر فعالیت"
              class="w-32"
              @update:model-value="updateQuery({ city: ($event as string) || undefined })"
            />
          </div>
          <div class="inline-flex rounded-[10px] border border-line-strong bg-surface p-1" role="group" aria-label="نوع متخصص">
            <button
              v-for="opt in typeOptions"
              :key="opt.label"
              type="button"
              class="rounded-lg px-3 py-1.5 text-sm transition-colors"
              :class="(specialistQuery.type ?? undefined) === opt.value ? 'bg-brand font-medium text-white' : 'text-ink-2 hover:text-ink'"
              :aria-pressed="(specialistQuery.type ?? undefined) === opt.value"
              @click="updateQuery({ type: opt.value })"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2 text-[13px] text-ink-2">
        <p>
          <span class="tabular font-bold text-ink">{{ toFaDigits(totalCount) }}</span> متخصص
        </p>
        <button v-if="hasFilters" type="button" class="inline-flex items-center gap-1 font-medium text-brand transition-colors hover:text-brand-hover" @click="clearFilters">
          <X :size="14" :stroke-width="2" aria-hidden="true" />
          حذف فیلترها
        </button>
      </div>
    </div>

    <div v-if="isPending && !(specialists?.length)" class="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3" aria-hidden="true">
      <div v-for="n in 6" :key="n" class="card p-5">
        <div class="flex items-center gap-3">
          <div class="h-12 w-12 rounded-full skeleton-shimmer" />
          <div class="flex-1 space-y-2">
            <div class="h-4 w-2/3 rounded skeleton-shimmer" />
            <div class="h-3 w-1/3 rounded skeleton-shimmer" />
          </div>
        </div>
        <div class="mt-4 h-3 w-full rounded skeleton-shimmer" />
        <div class="mt-2 h-3 w-4/5 rounded skeleton-shimmer" />
        <div class="mt-5 h-9 w-full rounded-lg skeleton-shimmer" />
      </div>
    </div>

    <div v-else-if="!(specialists?.length)" class="card mt-5 flex flex-col items-center px-6 py-14 text-center">
      <span class="grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
        <Users :size="26" :stroke-width="1.5" aria-hidden="true" />
      </span>
      <h2 class="mt-4 text-base font-bold text-ink">متخصصی با این مشخصات پیدا نشد</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">فیلترها را تغییر دهید یا درخواست اجرای پروژه ثبت کنید تا کارشناسان هنربتن مجری مناسب را معرفی کنند.</p>
      <div class="mt-5 flex flex-wrap justify-center gap-3">
        <button v-if="hasFilters" type="button" class="btn btn-outline" @click="clearFilters">حذف فیلترها</button>
        <NuxtLink to="/project-request" class="btn btn-primary">ثبت درخواست پروژه</NuxtLink>
      </div>
    </div>

    <div
      v-else
      v-batch
      class="mt-5 grid gap-4 transition-opacity duration-200 sm:grid-cols-2 xl:grid-cols-3"
      :class="isPlaceholderData ? 'opacity-60' : ''"
      :aria-busy="isPlaceholderData || undefined"
    >
      <SpecialistCard v-for="s in specialists" :key="s.id" :specialist="s" />
    </div>

    <nav
      v-if="totalPages > 1"
      class="mt-8 flex items-center justify-center gap-3"
      aria-label="صفحه‌بندی متخصصان"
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
</template>
