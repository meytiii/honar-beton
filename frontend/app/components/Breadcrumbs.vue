<script setup lang="ts">
import { ChevronLeft } from 'lucide-vue-next'

defineProps<{ items: { label: string; to?: string }[] }>()
</script>

<template>
  <nav aria-label="مسیر صفحه">
    <ol class="flex flex-wrap items-center gap-1 text-[13px] text-ink-3">
      <li v-for="(item, i) in items" :key="`${item.label}-${i}`" class="flex items-center gap-1">
        <ChevronLeft v-if="i > 0" :size="14" :stroke-width="1.75" class="shrink-0 text-ink-faint" aria-hidden="true" />
        <NuxtLink v-if="item.to && i < items.length - 1" :to="item.to" class="rounded px-1 py-0.5 transition-colors hover:text-brand">
          {{ item.label }}
        </NuxtLink>
        <span v-else-if="i === items.length - 1" aria-current="page" class="px-1 py-0.5 font-medium text-ink-2">{{ item.label }}</span>
        <span v-else class="px-1 py-0.5">{{ item.label }}</span>
      </li>
    </ol>
  </nav>
</template>
