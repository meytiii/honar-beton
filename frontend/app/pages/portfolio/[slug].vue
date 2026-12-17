<script setup lang="ts">
import { MapPin, CalendarDays, Layers, ArrowLeft } from 'lucide-vue-next'
import type { PublicTeamPortfolio } from '~/types/api'
import * as api from '~/services/api'

const route = useRoute()
const slug = computed(() => String(route.params.slug))
const { data: projectData, error } = await useAsyncData(`portfolio-${slug.value}`, () => api.getPortfolioItem(slug.value))

if (error.value || !projectData.value) {
  throw createError({ statusCode: 404, statusMessage: 'نمونه‌کار مورد نظر پیدا نشد.', fatal: true })
}

const project = computed(() => projectData.value as PublicTeamPortfolio)

const { data: all } = await useAsyncData('portfolio-all-detail', () => api.getPortfolio(), { default: () => [] })
const related = computed(() => (all.value ?? []).filter((p) => p.slug !== project.value.slug).slice(0, 3))

usePageSeo({
  title: project.value.title,
  description: project.value.description.slice(0, 155),
  path: `/portfolio/${project.value.slug}`,
  image: '/images/Portfolio_Project_OG_Cover_Template.webp',
})

useHead({
  script: [
    {
      type: 'application/ld+json',
      innerHTML: JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'CreativeWork',
        name: project.value.title,
        description: project.value.description,
        creator: { '@type': 'Organization', name: 'هنربتن' },
        locationCreated: { '@type': 'Place', name: project.value.location },
        dateCreated: project.value.completion_year ? String(project.value.completion_year) : undefined,
        image: portfolioImage(project.value.media_keys[0]),
      }),
    },
  ],
})

const breadcrumbItems = computed(() => [
  { label: 'خانه', to: '/' },
  { label: 'نمونه‌کارها', to: '/portfolio' },
  { label: project.value.title },
])

const requestLink = computed(() => ({
  path: '/project-request',
  query: { service_type: 'اجرای نما', description: `پروژه مشابه «${project.value.title}» — ${project.value.category_label} در ${project.value.location}` },
}))
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="breadcrumbItems" />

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
      <div class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <PortfolioCard v-for="p in related" :key="p.id" v-reveal="{ variant: 'card' }" :project="p" />
      </div>
    </section>
  </div>
</template>
