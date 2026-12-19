<script setup lang="ts">
import { MapPin, CalendarDays, Layers, ArrowLeft } from 'lucide-vue-next'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'

const route = useRoute()
const queryClient = useQueryClient()
const slug = computed(() => String(route.params.slug))
const notFoundError = () => createError({ statusCode: 404, statusMessage: 'نمونه‌کار مورد نظر پیدا نشد.', fatal: true })

const projectKey = computed(() => queryKeys.portfolio.detail(slug.value))
const fetchProject = (s: string) => api.getPortfolioItem(s)
if (import.meta.server) {
  try {
    await queryClient.fetchQuery({ queryKey: projectKey.value, queryFn: () => fetchProject(slug.value) })
  } catch {
    throw notFoundError()
  }
}
const { data: projectData, error } = useQuery({
  queryKey: projectKey,
  queryFn: () => fetchProject(slug.value),
})
watch(
  error,
  (e) => {
    if (e) showError(notFoundError())
  },
  { immediate: true },
)

const project = computed(() => projectData.value as PublicTeamPortfolio | undefined)

const allKey = queryKeys.portfolio.list({})
const { data: allData } = useQuery({ queryKey: allKey, queryFn: () => api.getPortfolio() })
if (import.meta.server) await queryClient.prefetchQuery({ queryKey: allKey, queryFn: () => api.getPortfolio() })
const related = computed(() => {
  const current = project.value
  if (!current) return []
  return (allData.value ?? []).filter((p) => p.slug !== current.slug).slice(0, 3)
})

usePageSeo({
  title: () => project.value?.title ?? '',
  description: () => project.value?.description.slice(0, 155) ?? '',
  path: () => `/portfolio/${project.value?.slug ?? slug.value}`,
  image: '/images/Portfolio_Project_OG_Cover_Template.webp',
})

const jsonLd = computed(() => {
  const p = project.value
  if (!p) return ''
  return JSON.stringify({
    '@context': 'https://schema.org',
    '@type': 'CreativeWork',
    name: p.title,
    description: p.description,
    creator: { '@type': 'Organization', name: 'هنربتن' },
    locationCreated: { '@type': 'Place', name: p.location },
    dateCreated: p.completion_year ? String(p.completion_year) : undefined,
    image: portfolioImage(p.media_keys[0]),
  })
})

useHead({
  script: [{ type: 'application/ld+json', innerHTML: jsonLd }],
})

const breadcrumbItems = computed(() => {
  const items: { label: string; to?: string }[] = [
    { label: 'خانه', to: '/' },
    { label: 'نمونه‌کارها', to: '/portfolio' },
  ]
  if (project.value) items.push({ label: project.value.title })
  return items
})

const requestLink = computed(() => ({
  path: '/project-request',
  query: {
    service_type: 'اجرای نما',
    description: `پروژه مشابه «${project.value?.title ?? ''}» — ${project.value?.category_label ?? ''} در ${project.value?.location ?? ''}`,
  },
}))
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="breadcrumbItems" />

    <template v-if="project">
    <header class="mt-4 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-2xl font-extrabold text-ink sm:text-[30px]">{{ project.title }}</h1>
        <div class="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-[13px] text-ink-2">
          <span class="inline-flex items-center gap-1.5">
            <MapPin :size="15" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
            {{ project.location }}
          </span>
          <span v-if="project.completion_year" class="inline-flex items-center gap-1.5">
            <CalendarDays :size="15" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
            سال <span class="tabular">{{ toFaDigits(project.completion_year) }}</span>
          </span>
          <span class="inline-flex items-center gap-1.5">
            <Layers :size="15" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
            {{ project.category_label }}
          </span>
        </div>
      </div>
    </header>

    <div class="mt-5 grid gap-6 lg:grid-cols-12">
      <div class="lg:col-span-8">
        <div class="card aspect-[16/10] overflow-hidden bg-canvas">
          <SmartImage
            :src="portfolioImage(project.media_keys[0])"
            :alt="project.title"
            :width="1152"
            :height="864"
            loading="eager"
            fetchpriority="high"
            fallback-src="/images/project_placeholder.webp"
            img-class="h-full w-full object-cover"
          />
        </div>
        <p class="mt-2.5 text-xs leading-5 text-ink-3">تصویر نمایشی؛ تصاویر واقعی پروژه پس از تأمین محتوا جایگزین می‌شود.</p>

        <section v-reveal="{ variant: 'panel' }" class="card mt-5 p-5 sm:p-6">
          <h2 class="text-lg font-bold text-ink">درباره این پروژه</h2>
          <p class="mt-3 text-[15px] leading-8 text-ink-2">{{ project.description }}</p>
        </section>
      </div>

      <aside class="lg:col-span-4">
        <div class="card p-5 lg:sticky lg:top-24">
          <h2 class="text-base font-bold text-ink">مشخصات پروژه</h2>
          <dl class="mt-4 space-y-3 text-sm">
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-2">دسته‌بندی</dt>
              <dd class="font-medium text-ink">{{ project.category_label }}</dd>
            </div>
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-2">محل اجرا</dt>
              <dd class="font-medium text-ink">{{ project.location }}</dd>
            </div>
            <div v-if="project.completion_year" class="flex items-center justify-between gap-3">
              <dt class="text-ink-2">سال اجرا</dt>
              <dd class="tabular font-medium text-ink">{{ toFaDigits(project.completion_year) }}</dd>
            </div>
          </dl>
          <div class="mt-5 border-t border-line pt-4">
            <p class="text-sm font-bold text-ink">پروژه‌ای مشابه در پیش دارید؟</p>
            <p class="mt-1.5 text-[13px] leading-6 text-ink-2">درخواست اجرای خود را ثبت کنید تا کارشناسان هنربتن راهکار و برآورد اولیه را اعلام کنند.</p>
            <NuxtLink :to="requestLink" class="btn btn-primary btn-block mt-4">درخواست اجرای مشابه</NuxtLink>
          </div>
        </div>
      </aside>
    </div>

    <section v-if="related.length" class="mt-12" aria-labelledby="related-projects">
      <div class="flex items-center justify-between gap-3">
        <h2 id="related-projects" class="text-xl font-bold text-ink sm:text-2xl">نمونه‌کارهای دیگر</h2>
        <NuxtLink to="/portfolio" class="inline-flex items-center gap-1 text-sm font-medium text-brand transition-colors hover:text-brand-hover">
          مشاهده همه
          <ArrowLeft :size="16" :stroke-width="1.75" aria-hidden="true" />
        </NuxtLink>
      </div>
      <div v-batch class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <PortfolioCard v-for="p in related" :key="p.id" :project="p" />
      </div>
    </section>
    </template>

    <div v-else aria-hidden="true">
      <div class="mt-4">
        <Skeleton class="h-8 w-72 max-w-full" />
        <div class="mt-3 flex flex-wrap gap-4">
          <Skeleton class="h-4 w-24" />
          <Skeleton class="h-4 w-20" />
          <Skeleton class="h-4 w-28" />
        </div>
      </div>
      <div class="mt-5 grid gap-6 lg:grid-cols-12">
        <div class="lg:col-span-8">
          <Skeleton class="aspect-[16/10] w-full rounded-xl" />
          <div class="card mt-5 p-5 sm:p-6">
            <Skeleton class="h-5 w-36" />
            <div class="mt-4 space-y-3">
              <Skeleton class="h-3.5 w-full" />
              <Skeleton class="h-3.5 w-11/12" />
              <Skeleton class="h-3.5 w-3/4" />
            </div>
          </div>
        </div>
        <aside class="lg:col-span-4">
          <div class="card p-5">
            <Skeleton class="h-5 w-32" />
            <div class="mt-4 space-y-3">
              <div class="flex items-center justify-between gap-3"><Skeleton class="h-3.5 w-16" /><Skeleton class="h-3.5 w-24" /></div>
              <div class="flex items-center justify-between gap-3"><Skeleton class="h-3.5 w-16" /><Skeleton class="h-3.5 w-24" /></div>
              <div class="flex items-center justify-between gap-3"><Skeleton class="h-3.5 w-16" /><Skeleton class="h-3.5 w-16" /></div>
            </div>
            <div class="mt-5 space-y-2.5 border-t border-line pt-4">
              <Skeleton class="h-4 w-40" />
              <Skeleton class="h-3.5 w-full" />
              <Skeleton class="h-3.5 w-5/6" />
            </div>
            <Skeleton class="mt-4 h-10 w-full rounded-lg" />
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>
