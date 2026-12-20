<script setup lang="ts">
import {
  ShieldCheck,
  Droplets,
  Users,
  Check,
  HardHat,
  PackageSearch,
  ChevronLeft,
  Layers,
  MapPin,
} from 'lucide-vue-next'
import { site } from '~/config/site'
import type { CategoryTree } from '~/types/api'
import * as api from '~/services/api'

usePageSeo({
  title: 'تأمین مصالح ساختمانی، پیمانکاران و اجرای نما',
  description:
    'هنربتن؛ ثبت نیاز پروژه، استعلام قیمت مصالح ساختمانی، شبکه مهندسان و پیمانکاران و اجرای تخصصی نمای بتنی. مسیر روشن از ثبت نیاز تا پیشنهاد و همکاری.',
  path: '/',
})

const { data, pending } = await useAsyncData(
  'home-data',
  async () => {
    const [categories, portfolio, products] = await Promise.all([
      api.getCategories(),
      api.getPortfolio(),
      api.getProducts({ page_size: 100 }),
    ])
    return { categories, portfolio, products }
  },
  { lazy: import.meta.client },
)

const pathwayIcons: Record<string, unknown> = {
  'hard-hat': HardHat,
  users: Users,
  'package-search': PackageSearch,
}

const founderFeatures = [
  {
    icon: Users,
    title: 'شبکه‌ای از متخصصان و تأمین‌کنندگان',
    description: 'دسترسی به مهندسان، پیمانکاران و تأمین‌کنندگان مصالح در یک مسیر واحد',
  },
  {
    icon: ShieldCheck,
    title: 'کیفیت و اعتماد در تمام مراحل',
    description: 'بررسی نیاز، پیشنهاد شفاف و پیگیری تا تحویل',
  },
  {
    icon: Layers,
    title: 'نوآوری در مصالح و روش‌های ساخت',
    description: 'از افزودنی‌های بتن تا پوشش‌های نانو برای دوام بیشتر نما',
  },
]

function collectSlugs(node: CategoryTree): string[] {
  return [node.slug, ...node.children.flatMap(collectSlugs)]
}

const categoryCounts = computed<Record<string, number>>(() => {
  const products = data.value?.products ?? []
  const out: Record<string, number> = {}
  for (const cat of data.value?.categories ?? []) {
    const slugs = collectSlugs(cat)
    out[cat.slug] = products.filter((p) => slugs.includes(p.category.slug)).length
  }
  return out
})

const featuredPortfolio = computed(() => (data.value?.portfolio ?? []).slice(0, 3))

const ktmFeatures = ['مقاومت بیشتر', 'دوام بالاتر', 'راهکارهای نوین برای سازه‌های ماندگار']
</script>

<template>
  <div>
    <!-- Hero -->
    <section>
      <div class="container-page pb-6 pt-5 lg:pb-8 lg:pt-6">
        <div class="relative overflow-hidden rounded-2xl border border-line bg-[#F5F8FA]">
          <div
            class="relative z-10 px-5 pb-6 pt-7 sm:px-8 lg:absolute lg:inset-y-0 lg:start-0 lg:flex lg:w-[47%] lg:flex-col lg:justify-center lg:px-0 lg:py-8 lg:pe-[4%] lg:ps-6"
          >
            <div class="flex items-center gap-2.5">
              <div class="h-[34px] w-[34px] shrink-0 rounded-full ring-1 ring-line">
                <SmartImage
                  src="/images/logo-128.webp"
                  alt=""
                  :width="34"
                  :height="34"
                  loading="eager"
                  rounded="full"
                  fallback-src="/images/logo-128.webp"
                  img-class="h-full w-full object-cover"
                />
              </div>
              <span class="text-lg font-extrabold leading-none text-ink">هنربتن</span>
              <span class="h-4 w-px bg-line-strong" aria-hidden="true" />
              <span class="text-[13px] text-ink-2">همراه پروژه‌های ساختمانی</span>
            </div>

            <RevealText
              as="h1"
              immediate
              text="نیاز پروژه‌ات را ثبت کن؛ تأمین و اجرا را پیگیری کن"
              class="mt-4 text-[25px] font-extrabold leading-[1.55] text-ink sm:text-[34px] sm:leading-[1.5] lg:text-[36px] xl:text-[40px] xl:leading-[1.5]"
            />
            <RevealText as="p" immediate split="words" text="مسیر روشن از ثبت نیاز تا پیشنهاد و همکاری" class="mt-3 text-base text-ink-2 sm:text-lg" />

            <div class="mt-6 flex flex-wrap gap-3">
              <NuxtLink to="/project-request" class="btn btn-primary btn-lg">ثبت درخواست پروژه</NuxtLink>
              <SliderCtaButton to="/products" label="استعلام محصول" />
            </div>

            <ul class="mt-7 flex flex-wrap gap-x-5 gap-y-2.5 text-[13px] text-ink-2 sm:text-sm">
              <li class="inline-flex items-center gap-1.5">
                <ShieldCheck :size="18" :stroke-width="1.75" class="shrink-0 text-brand" aria-hidden="true" />
                کیفیت در ساخت‌وساز
              </li>
              <li class="inline-flex items-center gap-1.5">
                <Droplets :size="18" :stroke-width="1.75" class="shrink-0 text-brand" aria-hidden="true" />
                راهکارهای نوآورانه با فناوری نانو
              </li>
              <li class="inline-flex items-center gap-1.5">
                <Users :size="18" :stroke-width="1.75" class="shrink-0 text-brand" aria-hidden="true" />
                همراهی پایدار برای آینده بهتر
              </li>
            </ul>
          </div>

          <div class="aspect-[16/9] w-full">
            <SmartImage
              v-parallax
              src="/images/header.webp"
              :srcset="`${publicAsset('/images/header-768.webp')} 768w, ${publicAsset('/images/header-1280.webp')} 1280w, ${publicAsset('/images/header.webp')} 1920w`"
              sizes="(max-width: 639px) calc(100vw - 2rem), (min-width: 1024px) 1256px, calc(100vw - 3rem)"
              :width="1920"
              :height="1080"
              alt="طرح خطی یک ساختمان بتنی با خطوط نقشه‌کشی و اندازه‌گذاری"
              loading="eager"
              fetchpriority="high"
              fallback-src="/images/header.webp"
              img-class="block h-full w-full object-cover object-left"
            />
          </div>

          <div class="absolute bottom-5 end-6 z-10 hidden max-w-[230px] lg:block">
            <p class="text-base font-bold leading-7 text-white">ساخت بهتر، آینده روشن‌تر</p>
            <p class="mt-1 text-xs leading-5 text-white/80">از مصالح نوآورانه تا اجرای حرفه‌ای</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Pathways + KTM Nano -->
    <section class="container-page mt-8 lg:mt-10">
      <div class="grid gap-6 lg:grid-cols-2">
        <!-- مسیرهای اصلی -->
        <div v-reveal="{ variant: 'panel' }" class="order-2 rounded-2xl border border-line bg-surface p-5 shadow-card sm:p-6 lg:order-1">
          <h2 class="text-xl font-bold text-ink sm:text-2xl">مسیرهای اصلی</h2>
          <ul class="mt-3 divide-y divide-line">
            <li v-for="(p, idx) in site.pathways" :key="p.key" v-reveal="{ variant: 'item', delay: idx * 80 }" class="flex items-start gap-4 py-4 first:pt-2 last:pb-0">
              <span class="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <component :is="pathwayIcons[p.icon]" :size="22" :stroke-width="1.5" aria-hidden="true" />
              </span>
              <div class="min-w-0 flex-1">
                <h3 class="text-[15px] font-bold leading-6 text-ink">{{ p.title }}</h3>
                <p class="mt-1 text-[13px] leading-6 text-ink-2">{{ p.description }}</p>
                <NuxtLink :to="p.to" class="btn btn-outline btn-sm mt-3">{{ p.cta }}</NuxtLink>
              </div>
            </li>
          </ul>
        </div>

        <!-- KTM Nano spotlight -->
        <article v-reveal="{ variant: 'panel', delay: 110 }" class="blueprint-dark relative order-1 overflow-hidden rounded-2xl bg-brand-dark text-white shadow-card lg:order-2">
          <div class="relative z-10 flex flex-col p-6 sm:p-8 lg:h-full lg:pe-[42%]">
            <p class="flex items-center gap-2 text-sm font-medium text-mint">
              <Droplets :size="18" :stroke-width="1.75" aria-hidden="true" />
              فناوری نانو
            </p>
            <h2 class="mt-2 text-2xl font-bold sm:text-[28px]">نانو KTM</h2>
            <p class="mt-1.5 text-[15px] text-white/75">مشخصات، کاربرد و استعلام</p>

            <ul class="mt-5 space-y-3">
              <li v-for="item in ktmFeatures" :key="item" class="flex items-start gap-2.5 text-[15px] leading-7 text-white/90">
                <span class="mt-1 grid h-5 w-5 shrink-0 place-items-center rounded-full bg-mint text-[#052E2B]" aria-hidden="true">
                  <Check :size="13" :stroke-width="2.25" />
                </span>
                {{ item }}
              </li>
            </ul>

            <div class="mt-auto flex flex-wrap items-center gap-x-5 gap-y-3 pt-7">
              <NuxtLink :to="{ path: '/products', query: { category: 'nano-coatings' } }" class="btn btn-mint">
                استعلام نانو
              </NuxtLink>
              <NuxtLink to="/contact" class="text-sm font-medium text-white/75 underline decoration-white/30 underline-offset-4 transition-colors hover:text-white">
                مشاوره انتخاب پوشش
              </NuxtLink>
            </div>
          </div>

          <!-- Below lg the illustration sits under the copy; its top edge fades into the card -->
          <div class="relative aspect-[16/9] w-full lg:hidden" aria-hidden="true">
            <SmartImage
              src="/images/ktm_nano_card.webp"
              alt=""
              :width="1200"
              :height="1200"
              loading="lazy"
              fallback-src="/images/ktm_nano_card.webp"
              img-class="h-full w-full object-cover object-left [mask-image:linear-gradient(to_bottom,transparent_0%,black_30%)]"
            />
          </div>

          <!-- Desktop: illustration fills the empty left (end) side; its right edge blends into the copy area -->
          <div class="pointer-events-none absolute inset-y-0 end-0 hidden w-[48%] lg:block" aria-hidden="true">
            <SmartImage
              src="/images/ktm_nano_card.webp"
              alt=""
              :width="1200"
              :height="1200"
              loading="lazy"
              fallback-src="/images/ktm_nano_card.webp"
              img-class="h-full w-full object-cover object-left [mask-image:linear-gradient(to_left,transparent_0%,black_40%)]"
            />
          </div>
        </article>
      </div>
    </section>

    <!-- Honar Beton execution showcase -->
    <section class="container-page mt-12 lg:mt-16">
      <div class="grid gap-8 lg:grid-cols-12 lg:items-center">
        <div class="lg:col-span-4">
          <RevealText as="h2" text="اجرای نما با هنربتن" class="text-2xl font-bold text-ink" />
          <p class="mt-3 text-base font-medium leading-8 text-ink">ترکیب خلاقیت و دوام در معماری</p>
          <p class="mt-2 text-[15px] leading-8 text-ink-2">
            اجرای نمای بتنی و ترکیبی متناسب با نیاز پروژه؛ از انتخاب متریال و جزئیات اجرایی تا تحویل نما، کنار شما هستیم.
          </p>
          <div class="mt-6 flex flex-wrap gap-3">
            <NuxtLink to="/portfolio" class="btn btn-primary">مشاهده نمونه‌کارها</NuxtLink>
            <NuxtLink :to="{ path: '/project-request', query: { service_type: 'اجرای نما' } }" class="btn btn-outline">
              درخواست اجرای نما
            </NuxtLink>
          </div>
          <NuxtLink to="/portfolio" class="mt-5 inline-flex items-center gap-1 text-sm font-medium text-brand transition-colors hover:text-brand-hover">
            مشاهده همه نمونه‌کارها
            <ChevronLeft :size="16" :stroke-width="1.75" aria-hidden="true" />
          </NuxtLink>
        </div>

        <div class="lg:col-span-8">
          <div v-if="pending && !featuredPortfolio.length" class="grid grid-cols-3 gap-2.5 sm:gap-4" aria-hidden="true">
            <div v-for="n in 3" :key="n" class="aspect-[4/3] overflow-hidden rounded-xl border border-line">
              <Skeleton class="h-full w-full rounded-none" />
            </div>
          </div>
          <div v-else v-batch class="grid grid-cols-3 gap-2.5 sm:gap-4">
            <NuxtLink
              v-for="project in featuredPortfolio"
              :key="project.id"
              :to="`/portfolio/${project.slug}`"
              class="group relative block overflow-hidden rounded-xl border border-line bg-canvas"
            >
              <div class="aspect-[4/3] w-full">
                <SmartImage
                  :src="portfolioImage(project.media_keys[0])"
                  :srcset="portfolioCardSrcset(project.media_keys[0])"
                  sizes="(min-width: 1024px) 300px, 33vw"
                  :alt="project.title"
                  :width="1152"
                  :height="864"
                  loading="lazy"
                  fallback-src="/images/project_placeholder.webp"
                  img-class="h-full w-full object-cover transition-transform duration-300 ease-brand group-hover:scale-[1.02]"
                />
              </div>
              <div class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-brand-dark/90 via-brand-dark/55 to-transparent p-3 pt-10 text-white sm:p-4 sm:pt-12">
                <p class="text-[13px] font-bold leading-5 sm:text-sm">{{ project.title }}</p>
                <p class="mt-1 flex items-center gap-1 text-[11px] text-white/80 sm:text-xs">
                  <MapPin :size="12" :stroke-width="1.75" aria-hidden="true" />
                  {{ project.location }}
                </p>
              </div>
            </NuxtLink>
          </div>
        </div>
      </div>
    </section>

    <!-- Product categories -->
    <section class="container-page mt-12 lg:mt-16">
      <div class="flex items-end justify-between gap-4">
        <div>
          <RevealText as="h2" text="کاتالوگ محصولات" class="text-2xl font-bold text-ink" />
          <p class="mt-1.5 text-sm text-ink-2">مصالح پایه، افزودنی‌های بتن، پودر سنگ و پوشش‌های نانو</p>
        </div>
        <NuxtLink to="/products" class="hidden shrink-0 text-sm font-medium text-brand transition-colors hover:text-brand-hover sm:inline-flex">
          مشاهده همه محصولات
        </NuxtLink>
      </div>
      <div class="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-6">
        <template v-if="pending && !(data?.categories?.length)">
          <div v-for="n in 6" :key="n" class="card flex flex-col items-center rounded-xl p-4" aria-hidden="true">
            <Skeleton class="h-24 w-24 rounded-xl sm:h-28 sm:w-28" />
            <Skeleton class="mt-2 h-4 w-20" />
            <Skeleton class="mt-3 h-6 w-24 rounded-full" />
          </div>
        </template>
        <template v-else>
          <div v-batch class="contents">
            <CategoryTile v-for="cat in data?.categories ?? []" :key="cat.id" :category="cat" :count="categoryCounts[cat.slug]" />
          </div>
        </template>
      </div>
    </section>

    <!-- Process -->
    <section class="container-page mt-12 lg:mt-16">
      <div class="card p-5 sm:p-7 lg:px-8 lg:py-7">
        <div class="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
          <RevealText as="h2" text="فرآیند همکاری در هنربتن" class="text-2xl font-bold text-ink" />
          <p class="text-sm text-ink-2">از ثبت نیاز تا تحویل، مسیر شفاف و مرحله‌به‌مرحله</p>
        </div>
        <div class="mt-6">
          <ProcessSteps />
        </div>
      </div>
    </section>

    <!-- Founder -->
    <section class="container-page mt-12 lg:mt-16">
      <div class="blueprint-dark overflow-hidden rounded-2xl bg-brand-dark text-white">
        <div class="grid gap-8 p-6 sm:p-8 lg:grid-cols-12 lg:gap-10 lg:p-10">
          <div class="lg:col-span-7">
            <RevealText as="h2" text="درباره مهندس مهدی صبوری" class="text-2xl font-bold" />
            <p class="mt-4 max-w-2xl text-[15px] leading-8 text-white/80">
              مهندس مهدی صبوری، بنیان‌گذار هنربتن، با سال‌ها تجربه در حوزه تأمین مصالح نوین ساختمانی، فناوری نانو و اجرای پروژه‌های عمرانی، هنربتن را با یک هدف ساده شکل داد:
              کارفرما از انتخاب مصالح تا اجرای نما یک مسیر روشن و یک تیم پاسخگو داشته باشد.
            </p>
            <NuxtLink to="/about" class="btn btn-outline-light mt-6">آشنایی بیشتر با هنربتن</NuxtLink>
          </div>

          <ul class="space-y-5 lg:col-span-5">
            <li v-for="(f, idx) in founderFeatures" :key="f.title" v-reveal="{ variant: 'item', delay: idx * 80 }" class="flex items-start gap-3.5">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-white/10 text-mint">
                <component :is="f.icon" :size="20" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-[15px] font-bold leading-6">{{ f.title }}</p>
                <p class="mt-1 text-[13px] leading-6 text-white/70">{{ f.description }}</p>
              </div>
            </li>
          </ul>
        </div>

        <div class="flex flex-col gap-3 border-t border-white/10 px-6 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:px-10">
          <RevealText as="p" split="words" text="با ما، ساختن ساده‌تر است" class="text-base font-bold text-white" />
          <NuxtLink to="/project-request" class="btn btn-mint btn-sm self-start sm:self-auto">ثبت درخواست پروژه</NuxtLink>
        </div>
      </div>
    </section>
  </div>
</template>
