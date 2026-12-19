<script setup lang="ts">
import type { CategoryFilter, CategoryTree } from '~/types/api'

const props = defineProps<{
  categories: CategoryTree[]
  filters: CategoryFilter[]
  query: Record<string, string>
}>()

const emit = defineEmits<{ update: [patch: Record<string, string | undefined>]; clear: [] }>()

function selectCategory(slug: string | undefined) {
  const patch: Record<string, string | undefined> = { category: slug }
  for (const key of Object.keys(props.query)) {
    if (key.startsWith('attr_')) patch[key] = undefined
  }
  emit('update', patch)
}

function selectPricing(value: string | undefined) {
  emit('update', { pricing_type: value })
}

function toggleAttr(code: string, rawValue: string) {
  const key = `attr_${code}`
  emit('update', { [key]: props.query[key] === rawValue ? undefined : rawValue })
}

function attrSelected(code: string) {
  return props.query[`attr_${code}`]
}

function attrOptions(f: CategoryFilter): { value: string; label: string }[] {
  return f.values.map((v) => {
    if (typeof v === 'boolean') return { value: String(v), label: v ? 'بله' : 'خیر' }
    const value = String(v)
    return { value, label: typeof v === 'number' ? toFaDigits(value) : value }
  })
}

function flattenCategories(nodes: CategoryTree[], depth = 0): { id: string; slug: string; name: string; depth: number }[] {
  const out: { id: string; slug: string; name: string; depth: number }[] = []
  for (const node of nodes) {
    out.push({ id: node.id, slug: node.slug, name: node.name, depth })
    if (node.children?.length) out.push(...flattenCategories(node.children, depth + 1))
  }
  return out
}

const flatCategories = computed(() => flattenCategories(props.categories))

const hasActiveFilters = computed(() => {
  const q = props.query
  return Boolean(q.category || q.pricing_type || Object.keys(q).some((k) => k.startsWith('attr_')))
})
</script>

<template>
  <div v-auto-animate class="space-y-6">
    <div class="flex items-center justify-between gap-2">
      <p class="text-sm font-bold text-ink">فیلترها</p>
      <button v-if="hasActiveFilters" type="button" class="text-[13px] font-medium text-brand hover:text-brand-hover" @click="emit('clear')">
        پاک کردن همه
      </button>
    </div>

    <!-- Category -->
    <fieldset>
      <legend class="text-sm font-bold text-ink">دسته‌بندی</legend>
      <ul class="mt-2.5 space-y-0.5">
        <li>
          <button
            type="button"
            class="w-full rounded-md px-2.5 py-1.5 text-start text-sm transition-colors"
            :class="!query.category ? 'bg-brand-tint font-medium text-brand' : 'text-ink-2 hover:bg-muted hover:text-ink'"
            :aria-pressed="!query.category"
            @click="selectCategory(undefined)"
          >
            همه محصولات
          </button>
        </li>
        <li v-for="cat in flatCategories" :key="cat.id">
          <button
            type="button"
            class="w-full rounded-md py-1.5 pe-2.5 text-start transition-colors"
            :class="[
              cat.depth === 0 ? 'ps-2.5 text-sm' : 'text-[13px]',
              query.category === cat.slug ? 'bg-brand-tint font-medium text-brand' : 'text-ink-2 hover:bg-muted hover:text-ink',
            ]"
            :style="cat.depth > 0 ? { paddingInlineStart: `${0.625 + cat.depth * 0.75}rem` } : undefined"
            :aria-pressed="query.category === cat.slug"
            @click="selectCategory(cat.slug)"
          >
            {{ cat.name }}
          </button>
        </li>
      </ul>
    </fieldset>

    <!-- Pricing type -->
    <fieldset class="border-t border-line pt-5">
      <legend class="text-sm font-bold text-ink">نوع قیمت</legend>
      <ul class="mt-2.5 space-y-0.5">
        <li v-for="opt in [{ value: undefined, label: 'همه' }, { value: 'FIXED', label: 'قیمت ثابت' }, { value: 'QUOTE', label: 'استعلام قیمت' }]" :key="opt.label">
          <button
            type="button"
            class="w-full rounded-md px-2.5 py-1.5 text-start text-sm transition-colors"
            :class="(query.pricing_type ?? undefined) === opt.value ? 'bg-brand-tint font-medium text-brand' : 'text-ink-2 hover:bg-muted hover:text-ink'"
            :aria-pressed="(query.pricing_type ?? undefined) === opt.value"
            @click="selectPricing(opt.value)"
          >
            {{ opt.label }}
          </button>
        </li>
      </ul>
    </fieldset>

    <!-- Dynamic category attributes -->
    <fieldset v-for="f in filters" :key="f.code" class="border-t border-line pt-5">
      <legend class="text-sm font-bold text-ink">
        {{ f.name }}<span v-if="f.unit_label" class="ms-1 text-xs font-normal text-ink-3">({{ f.unit_label }})</span>
      </legend>
      <ul class="mt-2.5 space-y-0.5">
        <li v-for="opt in attrOptions(f)" :key="opt.value">
          <button
            type="button"
            class="flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-1.5 text-start text-sm transition-colors"
            :class="attrSelected(f.code) === opt.value ? 'bg-brand-tint font-medium text-brand' : 'text-ink-2 hover:bg-muted hover:text-ink'"
            :aria-pressed="attrSelected(f.code) === opt.value"
            @click="toggleAttr(f.code, opt.value)"
          >
            <span>{{ opt.label }}</span>
            <span
              v-if="attrSelected(f.code) === opt.value"
              class="h-1.5 w-1.5 shrink-0 rounded-full bg-mint"
              aria-hidden="true"
            />
          </button>
        </li>
      </ul>
    </fieldset>
  </div>
</template>
