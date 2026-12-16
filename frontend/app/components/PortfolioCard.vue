<script setup lang="ts">
import { MapPin } from 'lucide-vue-next'
import type { PublicTeamPortfolio } from '~/types/api'

defineProps<{ project: PublicTeamPortfolio }>()
</script>

<template>
  <article class="card card-link flex h-full flex-col overflow-hidden">
    <NuxtLink
      :to="`/portfolio/${project.slug}`"
      class="relative block aspect-[16/10] overflow-hidden border-b border-line bg-canvas"
      :aria-label="project.title"
    >
      <SmartImage
        :src="portfolioImage(project.media_keys[0])"
        :alt="project.title"
        :width="900"
        :height="1200"
        loading="lazy"
        fallback-src="/images/project_placeholder.webp"
        img-class="h-full w-full object-cover transition-transform duration-300 ease-brand hover:scale-[1.02]"
      />
      <span class="badge absolute start-3 top-3 border border-line bg-surface/95 text-ink-2">{{ project.category_label }}</span>
    </NuxtLink>
    <div class="flex flex-1 flex-col p-4">
      <h3 class="text-[15px] font-bold leading-7 text-ink">
        <NuxtLink :to="`/portfolio/${project.slug}`" class="transition-colors hover:text-brand">{{ project.title }}</NuxtLink>
      </h3>
      <p class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-2">
        <span class="inline-flex items-center gap-1">
          <MapPin :size="13" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
          {{ project.location }}
        </span>
        <span v-if="project.completion_year" class="tabular">سال {{ toFaDigits(project.completion_year) }}</span>
      </p>
      <p class="mt-2 line-clamp-2 text-[13px] leading-6 text-ink-2">{{ project.description }}</p>
    </div>
  </article>
</template>
