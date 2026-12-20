<script setup lang="ts">
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    total: number
    pageSizeOptions?: number[]
  }>(),
  {
    pageSizeOptions: () => [10, 25, 50, 100],
  },
)

const page = defineModel<number>('page', { default: 1 })
const pageSize = defineModel<number>('pageSize', { default: 25 })

const totalPages = computed(() => Math.max(1, Math.ceil(props.total / Math.max(1, pageSize.value))))
const safePage = computed(() => Math.min(Math.max(1, page.value), totalPages.value))
const startItem = computed(() => (props.total === 0 ? 0 : (safePage.value - 1) * pageSize.value + 1))
const endItem = computed(() => Math.min(props.total, safePage.value * pageSize.value))

const sizeOptions = computed(() =>
  props.pageSizeOptions.map((n) => ({ value: n, label: `${toFaDigits(n)} ردیف` })),
)

const pageItems = computed<(number | 'ellipsis')[]>(() => {
  const max = totalPages.value
  const current = safePage.value
  if (max <= 7) return Array.from({ length: max }, (_, i) => i + 1)
  const out: (number | 'ellipsis')[] = [1]
  if (current > 3) out.push('ellipsis')
  const from = Math.max(2, current - 1)
  const to = Math.min(max - 1, current + 1)
  for (let p = from; p <= to; p += 1) out.push(p)
  if (current < max - 2) out.push('ellipsis')
  out.push(max)
  return out
})

function goTo(next: number) {
  const clamped = Math.min(Math.max(1, next), totalPages.value)
  if (clamped !== page.value) page.value = clamped
}

function onSizeChange(next: string | number | null | undefined) {
  const n = Number(next)
  if (!Number.isFinite(n) || n <= 0) return
  pageSize.value = n
  page.value = 1
}

watch(totalPages, (max) => {
  if (page.value > max) page.value = max
  if (page.value < 1) page.value = 1
})
</script>

<template>
  <div
    v-if="total > 0"
    class="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-canvas/40 px-4 py-2.5 text-xs text-ink-2"
  >
    <div class="flex flex-wrap items-center gap-3">
      <p class="tabular whitespace-nowrap">
        نمایش <span class="font-bold text-ink">{{ toFaDigits(startItem) }}</span> تا
        <span class="font-bold text-ink">{{ toFaDigits(endItem) }}</span> از
        <span class="font-bold text-ink">{{ toFaDigits(total) }}</span> مورد
      </p>
      <div class="w-28">
        <AnimatedDropdown
          :model-value="pageSize"
          :options="sizeOptions"
          label="تعداد ردیف در هر صفحه"
          size="sm"
          block
          @update:model-value="onSizeChange"
        />
      </div>
    </div>

    <nav v-if="totalPages > 1" aria-label="صفحه‌بندی جدول" class="flex items-center gap-1">
      <Hint content="صفحه قبل" :delay="150">
        <button
          type="button"
          class="btn btn-ghost grid h-8 w-8 place-items-center p-0"
          :disabled="safePage <= 1"
          aria-label="صفحه قبل"
          @click="goTo(safePage - 1)"
        >
          <ChevronRight :size="16" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </Hint>

      <template v-for="(item, idx) in pageItems" :key="`${item}-${idx}`">
        <span v-if="item === 'ellipsis'" class="px-1 text-ink-3" aria-hidden="true">…</span>
        <button
          v-else
          type="button"
          class="tabular grid h-8 min-w-8 place-items-center rounded-lg px-2 text-xs font-medium transition-colors"
          :class="
            item === safePage
              ? 'bg-brand font-bold text-white'
              : 'text-ink-2 hover:bg-muted hover:text-ink'
          "
          :aria-label="`صفحه ${toFaDigits(item)}`"
          :aria-current="item === safePage ? 'page' : undefined"
          @click="goTo(item)"
        >
          {{ toFaDigits(item) }}
        </button>
      </template>

      <Hint content="صفحه بعد" :delay="150">
        <button
          type="button"
          class="btn btn-ghost grid h-8 w-8 place-items-center p-0"
          :disabled="safePage >= totalPages"
          aria-label="صفحه بعد"
          @click="goTo(safePage + 1)"
        >
          <ChevronLeft :size="16" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </Hint>
    </nav>
  </div>
</template>
