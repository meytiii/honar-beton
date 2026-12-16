<script setup lang="ts">
import { PaintRoller, FlaskConical, Mountain, Gem, Boxes, Package } from 'lucide-vue-next'
import type { CategoryTree } from '~/types/api'

const props = defineProps<{ category: CategoryTree; count?: number }>()

const icons: Record<string, unknown> = {
  'nano-coatings': PaintRoller,
  'concrete-additives': FlaskConical,
  'stone-powder': Mountain,
  'colored-stone': Gem,
  'base-materials': Boxes,
  other: Package,
}

const icon = computed(() => icons[props.category.slug] ?? Package)
</script>

<template>
  <NuxtLink
    :to="{ path: '/products', query: { category: category.slug } }"
    class="card card-link group flex flex-col items-center rounded-xl p-4 text-center"
  >
    <span class="grid h-14 w-14 place-items-center rounded-xl bg-brand-tint text-brand transition-colors group-hover:bg-brand group-hover:text-white">
      <component :is="icon" :size="26" :stroke-width="1.5" aria-hidden="true" />
    </span>
    <h3 class="mt-3 text-sm font-bold leading-6 text-ink">{{ category.name }}</h3>
    <p v-if="count" class="tabular mt-0.5 text-xs text-ink-3">{{ toFaDigits(count) }} محصول</p>
    <span class="mt-3 inline-flex items-center rounded-full bg-brand-tint px-4 py-1.5 text-xs font-medium text-brand transition-colors group-hover:bg-brand group-hover:text-white">
      مشاهده محصولات
    </span>
  </NuxtLink>
</template>
