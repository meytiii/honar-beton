<script setup lang="ts">
import { Loader2 } from 'lucide-vue-next'
import type { SearchSuggestion } from '~/utils/search'

// Live-suggestion dropdown shown inside a SearchPill (navbar, mobile menu and the listing-page searches).
const props = withDefaults(
  defineProps<{
    idPrefix: string
    show: boolean
    query: string
    items: SearchSuggestion[]
    activeIndex?: number
    loading?: boolean
    error?: boolean
    errorLabel?: string
    imageFallback?: string
    // fixed: header desktop; full: mobile menu (matches pill width); page: listing-page searches.
    layout?: 'fixed' | 'full' | 'page'
  }>(),
  {
    activeIndex: -1,
    loading: false,
    error: false,
    errorLabel: 'دریافت اطلاعات ناموفق بود.',
    imageFallback: '/images/product_placeholder.webp',
    layout: 'fixed',
  },
)

const emit = defineEmits<{ hover: [index: number]; select: [item: SearchSuggestion] }>()

const panelClass = computed(() => {
  if (props.layout === 'page') return 'start-0 w-full sm:w-[22rem] sm:max-w-[calc(100vw-2rem)]'
  return `end-0 ${props.layout === 'full' ? 'w-full' : 'w-[22rem] max-w-[calc(100vw-2rem)]'}`
})
</script>

<template>
  <Transition name="t-pop">
    <div
      v-if="show"
      :id="`${idPrefix}-panel`"
      class="absolute top-[calc(100%+0.5rem)] z-50 overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-dropdown"
      :class="panelClass"
      role="listbox"
      aria-label="نتیجه‌های جست‌وجو"
    >
      <div v-if="error" class="px-3.5 py-3 text-sm text-ink-2">{{ errorLabel }}</div>
      <div v-else-if="loading" class="flex items-center gap-2 px-3.5 py-3 text-sm text-ink-2">
        <Loader2 :size="16" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        در حال جست‌وجو…
      </div>
      <p v-else-if="!items.length" class="px-3.5 py-3 text-sm text-ink-2">نتیجه‌ای برای «{{ query }}» پیدا نشد.</p>
      <div v-else class="dropdown-stagger" role="presentation">
        <NuxtLink
          v-for="(item, index) in items"
          :id="`${idPrefix}-opt-${index}`"
          :key="item.id"
          :to="item.to"
          role="option"
          :aria-selected="index === activeIndex"
          :data-active="index === activeIndex"
          :style="{ '--i': String(index) }"
          class="flex w-full items-center gap-3 border-b border-line px-3.5 py-2.5 text-start text-sm font-medium text-ink no-underline transition-colors duration-150 last:border-b-0"
          :class="index === activeIndex ? 'bg-brand-tint/70' : 'hover:bg-canvas'"
          @mouseenter="emit('hover', index)"
          @click="emit('select', item)"
        >
          <span
            class="grid h-10 w-10 shrink-0 place-items-center overflow-hidden rounded-lg border border-line bg-canvas text-xs font-bold text-brand"
            aria-hidden="true"
          >
            <SmartImage
              v-if="item.image"
              :src="item.image"
              alt=""
              :width="1600"
              :height="1200"
              loading="lazy"
              :fallback-src="imageFallback"
              img-class="h-full w-full object-cover"
            />
            <template v-else>{{ item.initials }}</template>
          </span>
          <span class="min-w-0 flex-1 truncate">{{ item.title }}</span>
          <span v-if="item.subtitle" class="max-w-[50%] shrink-0 truncate text-[11px] font-normal text-ink-3">{{ item.subtitle }}</span>
        </NuxtLink>
      </div>
    </div>
  </Transition>
</template>
