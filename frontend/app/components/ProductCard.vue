<script setup lang="ts">
import { useQueryClient } from '@tanstack/vue-query'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'
import type { PublicProduct } from '~/types/api'

const props = defineProps<{ product: PublicProduct }>()
const queryClient = useQueryClient()
const prefetch = () => {
  void queryClient.prefetchQuery({
    queryKey: queryKeys.products.detail(props.product.slug),
    queryFn: () => api.getProduct(props.product.slug),
  })
}

const variant = computed(() => props.product.variants.find((v) => v.is_default) ?? props.product.variants[0])
const primaryMedia = computed(() => props.product.media.find((m) => m.is_primary) ?? props.product.media[0])
const image = computed(() => mediaUrl(primaryMedia.value?.file_key, '/images/product_placeholder.webp'))
const isQuoteOnly = computed(() => props.product.variants.length > 0 && props.product.variants.every((v) => v.pricing_type === 'QUOTE'))
const isQuote = computed(() => variant.value?.pricing_type === 'QUOTE')
const moq = computed(() => (variant.value?.min_order_quantity ? Number(variant.value.min_order_quantity) : null))
const inStock = computed(() => {
  const stock = variant.value?.stock_quantity
  return stock === null || stock === undefined || Number(stock) > 0
})
const hasPriceRange = computed(() => {
  const prices = props.product.variants.map((v) => v.fixed_price).filter((p): p is number => p != null)
  return prices.length > 1 && new Set(prices).size > 1
})
</script>

<template>
  <article class="card card-link flex h-full flex-col overflow-hidden" @mouseenter="prefetch" @focusin="prefetch">
    <NuxtLink
      :to="`/products/${product.slug}`"
      class="relative block aspect-[4/3] overflow-hidden border-b border-line bg-canvas"
      :aria-label="product.name"
    >
      <SmartImage
        :src="image"
        :alt="product.name"
        :width="1600"
        :height="1200"
        loading="lazy"
        fallback-src="/images/product_placeholder.webp"
        img-class="h-full w-full object-cover transition-transform duration-300 ease-brand hover:scale-[1.02]"
      />
      <span v-if="isQuoteOnly" class="badge absolute start-3 top-3 border border-warning-line bg-warning-bg text-warning">استعلام قیمت</span>
      <span v-else-if="!inStock" class="badge absolute start-3 top-3 border border-danger-line bg-danger-bg text-danger">ناموجود</span>
    </NuxtLink>

    <div class="flex flex-1 flex-col p-4">
      <p class="text-xs text-ink-3">{{ product.category.name }}</p>
      <h3 class="mt-1 text-[15px] font-bold leading-7 text-ink">
        <NuxtLink :to="`/products/${product.slug}`" class="transition-colors hover:text-brand">{{ product.name }}</NuxtLink>
      </h3>
      <p class="mt-1.5 text-xs leading-5 text-ink-2">
        <template v-if="moq">حداقل سفارش: <span class="tabular font-medium">{{ formatQty(moq) }} {{ variant?.sales_unit }}</span></template>
        <template v-else>واحد فروش: {{ variant?.sales_unit }}</template>
      </p>

      <div class="mt-auto flex flex-wrap items-end justify-between gap-3 pt-4">
        <div v-if="!isQuote && variant?.fixed_price != null">
          <p class="tabular text-lg font-extrabold leading-7 text-ink">{{ hasPriceRange ? 'از ' : '' }}{{ formatToman(variant.fixed_price) }}</p>
          <p class="text-xs text-ink-3">هر {{ variant.sales_unit }}</p>
        </div>
        <div v-else class="pb-0.5">
          <p class="text-sm font-bold text-warning">قیمت پس از استعلام</p>
          <p class="text-xs text-ink-3">بر اساس مقدار و محل پروژه</p>
        </div>
        <SliderCtaButton v-if="isQuote" :to="`/products/${product.slug}`" label="استعلام قیمت" size="sm" />
        <NuxtLink v-else :to="`/products/${product.slug}`" class="btn btn-primary btn-sm">مشاهده و خرید</NuxtLink>
      </div>
    </div>
  </article>
</template>
