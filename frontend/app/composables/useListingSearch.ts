import type { Ref } from 'vue'
import type { FuzzyFields, SearchSuggestion } from '~/utils/search'

interface ListingSearchOptions<T> {
  open: Ref<boolean>
  query: Ref<string>
  idPrefix: string
  loader: () => Promise<T[]>
  fields: (item: T) => FuzzyFields
  toItem: (item: T) => SearchSuggestion
  limit?: number
}

// Live suggestions for a listing-page search: loads the full pool lazily on first open, ranks it
// fuzzily as the user types, and owns the combobox keyboard/active-option state.
export function useListingSearch<T>({ open, query, idPrefix, loader, fields, toItem, limit = 5 }: ListingSearchOptions<T>) {
  const pool = shallowRef<T[]>([])
  const loading = ref(false)
  const loaded = ref(false)
  const error = ref(false)

  async function ensure() {
    if (loaded.value || loading.value) return
    loading.value = true
    error.value = false
    try {
      pool.value = await loader()
      loaded.value = true
    } catch {
      error.value = true
    } finally {
      loading.value = false
    }
  }

  watch(open, (isOpen) => {
    if (isOpen) void ensure()
  })
  onMounted(() => {
    if (open.value) void ensure()
  })

  const items = computed<SearchSuggestion[]>(() => fuzzySearch(pool.value, query.value, fields, limit).map(toItem))

  const activeIndex = ref(-1)
  const activeDescendant = computed(() => (activeIndex.value >= 0 ? `${idPrefix}-opt-${activeIndex.value}` : undefined))
  watch(items, () => {
    activeIndex.value = -1
  })

  // A prefilled ?search= on page load stays quiet; the dropdown opens once the user focuses the input.
  const interacted = ref(false)
  function activate() {
    interacted.value = true
  }
  function dismiss() {
    interacted.value = false
    activeIndex.value = -1
  }
  const show = computed(() => open.value && interacted.value && !!query.value.trim())

  function onKeydown(e: KeyboardEvent) {
    if (!show.value) return // hidden panel: let arrow keys and Enter fall through to the input / form
    const count = items.value.length
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      if (count) activeIndex.value = (activeIndex.value + 1) % count
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      if (count) activeIndex.value = activeIndex.value <= 0 ? count - 1 : activeIndex.value - 1
    } else if (e.key === 'Enter' && activeIndex.value >= 0) {
      const item = items.value[activeIndex.value]
      if (item) {
        e.preventDefault()
        void navigateTo(item.to)
      }
    }
  }

  return {
    items,
    show,
    trimmedQuery: computed(() => query.value.trim()),
    loading: computed(() => loading.value && !loaded.value),
    error,
    activeIndex,
    activeDescendant,
    onKeydown,
    activate,
    dismiss,
  }
}
