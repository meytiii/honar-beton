<script setup lang="ts">
import { BadgeCheck, MapPin } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'
import type { PublicSpecialistList } from '~/types/api'

const props = defineProps<{ specialist: PublicSpecialistList }>()
const queryClient = useQueryClient()
const prefetch = () => {
  void queryClient.prefetchQuery({
    queryKey: queryKeys.specialists.detail(props.specialist.slug),
    queryFn: () => api.getSpecialist(props.specialist.slug),
  })
}
const avatar = computed(() => (props.specialist.avatar_key ? mediaUrl(props.specialist.avatar_key, '') : ''))
</script>

<template>
  <article class="card card-link flex h-full flex-col p-5" @mouseenter="prefetch" @focusin="prefetch">
    <div class="flex items-start gap-3.5">
      <span v-if="avatar" class="block h-12 w-12 shrink-0 overflow-hidden rounded-full border border-line bg-canvas" aria-hidden="true">
        <SmartImage :src="avatar" alt="" :width="800" :height="800" loading="lazy" :fallback-src="avatar" img-class="h-full w-full object-cover" />
      </span>
      <span v-else class="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-brand-tint text-base font-bold text-brand" aria-hidden="true">
        {{ specialistInitials(specialist.full_name) }}
      </span>
      <div class="min-w-0 flex-1">
        <h3 class="text-[15px] font-bold leading-6 text-ink">
          <NuxtLink :to="`/specialists/${specialist.slug}`" class="transition-colors hover:text-brand">{{ specialist.full_name }}</NuxtLink>
        </h3>
        <p class="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-2">
          <span>{{ SPECIALIST_TYPE_LABEL[specialist.specialist_type] }}</span>
          <span class="tabular">{{ toFaDigits(specialist.experience_years) }} سال سابقه</span>
        </p>
      </div>
      <span class="badge shrink-0 border border-[#C9DDE8] bg-brand-tint text-brand">
        <BadgeCheck :size="13" :stroke-width="1.75" aria-hidden="true" />
        تأییدشده
      </span>
    </div>

    <p class="mt-3 line-clamp-2 text-[13px] leading-6 text-ink-2">{{ specialist.bio }}</p>

    <div class="mt-3 flex flex-wrap gap-1.5">
      <span v-for="tag in specialist.specialty_tags.slice(0, 3)" :key="tag" class="badge bg-muted text-ink-2">{{ tag }}</span>
    </div>

    <p class="mt-3 flex items-start gap-1.5 text-xs leading-5 text-ink-2">
      <MapPin :size="14" :stroke-width="1.75" class="mt-0.5 shrink-0 text-ink-3" aria-hidden="true" />
      <span>{{ specialist.operating_cities.slice(0, 4).join('، ') }}</span>
    </p>

    <div class="mt-auto pt-4">
      <NuxtLink :to="{ path: `/specialists/${specialist.slug}`, query: { request: '1' } }" class="btn btn-outline btn-sm w-full">درخواست همکاری</NuxtLink>
    </div>
  </article>
</template>
