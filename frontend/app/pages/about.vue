<script setup lang="ts">
import { CheckCircle2, Users, ShieldCheck, Layers, HardHat } from 'lucide-vue-next'
import { site } from '~/config/site'
import * as api from '~/services/api'

usePageSeo({
  title: 'درباره هنربتن',
  description: 'هنربتن؛ تأمین مصالح ساختمانی، شبکه‌ای از مهندسان و پیمانکاران تأییدشده و اجرای تخصصی نمای بتنی. با بنیان‌گذاری مهندس مهدی صبوری.',
  path: '/about',
})

const { data: services, pending } = await useAsyncData('about-services', () => api.getTeamServices(), {
  default: () => [],
  lazy: import.meta.client,
})

const values = [
  { icon: Users, title: 'شبکه‌ای از متخصصان و تأمین‌کنندگان', description: 'دسترسی به مهندسان، پیمانکاران و تأمین‌کنندگان مصالح در یک مسیر واحد' },
  { icon: ShieldCheck, title: 'کیفیت و اعتماد در تمام مراحل', description: 'بررسی نیاز، پیشنهاد شفاف و پیگیری تا تحویل' },
  { icon: Layers, title: 'نوآوری در مصالح و روش‌های ساخت', description: 'از افزودنی‌های بتن تا پوشش‌های نانو برای دوام بیشتر نما' },
]
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'درباره ما' }]" />

    <header class="mt-4 max-w-3xl">
      <RevealText as="h1" immediate text="درباره هنربتن" class="text-2xl font-extrabold text-ink sm:text-[32px]" />
      <p class="mt-4 text-[15px] leading-8 text-ink-2">
        هنربتن یک مجموعه ساختمانی است که سه نیاز اصلی پروژه‌های ساختمانی را در یک مسیر واحد کنار هم قرار می‌دهد: تأمین مصالح ساختمانی، معرفی مهندسان و پیمانکاران، و اجرای تخصصی نمای بتنی. هدف ما این است که کارفرما از ثبت نیاز تا تحویل پروژه، یک مسیر روشن و یک تیم پاسخگو داشته باشد.
      </p>
    </header>

    <!-- Founder -->
    <section v-reveal="{ variant: 'panel' }" class="blueprint-dark mt-8 overflow-hidden rounded-2xl bg-brand-dark text-white">
      <div class="grid gap-8 p-6 sm:p-8 lg:grid-cols-12 lg:gap-10 lg:p-10">
        <div class="lg:col-span-7">
          <h2 class="text-2xl font-bold">درباره مهندس مهدی صبوری</h2>
          <p class="mt-4 text-[15px] leading-8 text-white/80">
            مهندس مهدی صبوری، بنیان‌گذار هنربتن، با سال‌ها تجربه در حوزه تأمین مصالح نوین ساختمانی، فناوری نانو و اجرای پروژه‌های عمرانی، هنربتن را با یک هدف ساده شکل داد: کارفرما از انتخاب مصالح تا اجرای نما یک مسیر روشن و یک تیم پاسخگو داشته باشد.
          </p>
          <p class="mt-3 text-[15px] leading-8 text-white/80">
            امروز هنربتن در زنجان و قیدار فعالیت می‌کند و پروژه‌هایی در استان‌های هم‌جوار نیز اجرا کرده است. تمرکز ما بر شفافیت پیشنهاد، کیفیت مصالح و همراهی واقعی تا پایان کار است.
          </p>
        </div>
        <ul class="space-y-5 lg:col-span-5">
          <li v-for="v in values" :key="v.title" class="flex items-start gap-3.5">
            <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-white/10 text-mint">
              <component :is="v.icon" :size="20" :stroke-width="1.75" aria-hidden="true" />
            </span>
            <div>
              <p class="text-[15px] font-bold leading-6">{{ v.title }}</p>
              <p class="mt-1 text-[13px] leading-6 text-white/70">{{ v.description }}</p>
            </div>
          </li>
        </ul>
      </div>
    </section>

    <!-- Services -->
    <section class="mt-12" aria-labelledby="about-services-title">
      <h2 id="about-services-title" class="text-2xl font-bold text-ink">خدمات هنربتن</h2>
      <p class="mt-1.5 text-sm text-ink-2">خدماتی که تیم اجرایی هنربتن برای پروژه‌های ساختمانی ارائه می‌دهد</p>
      <div class="mt-5 grid gap-4 md:grid-cols-3">
        <template v-if="pending && !services.length">
          <div v-for="n in 3" :key="n" class="card p-5" aria-hidden="true">
            <Skeleton class="mb-4 aspect-[4/3] w-full rounded-xl" />
            <Skeleton class="h-5 w-1/2" />
            <Skeleton class="mt-3 h-3.5 w-full" />
            <Skeleton class="mt-2 h-3.5 w-4/5" />
            <Skeleton class="mt-4 h-3.5 w-2/3" />
          </div>
        </template>
        <template v-else>
        <div v-batch class="contents">
        <article v-for="s in services" :key="s.id" class="card flex flex-col p-5">
          <div v-if="s.media_keys?.length" class="mb-4 aspect-[4/3] w-full overflow-hidden rounded-xl bg-canvas">
            <SmartImage
              :src="mediaUrl(s.media_keys[0], '/images/project_placeholder.webp')"
              :alt="s.title"
              :width="800"
              :height="800"
              loading="lazy"
              fallback-src="/images/project_placeholder.webp"
              img-class="h-full w-full object-contain"
            />
          </div>
          <span v-else class="grid h-11 w-11 place-items-center rounded-xl bg-brand-tint text-brand">
            <HardHat :size="22" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h3 class="mt-3 text-base font-bold text-ink">{{ s.title }}</h3>
          <p class="mt-1.5 text-[13px] leading-6 text-ink-2">{{ s.summary }}</p>
          <p class="mt-3 text-[13px] leading-7 text-ink-2">{{ s.description }}</p>
          <ul class="mt-4 space-y-2 border-t border-line pt-4">
            <li v-for="f in s.features" :key="f" class="flex items-start gap-2 text-[13px] leading-6 text-ink-2">
              <CheckCircle2 :size="15" :stroke-width="1.75" class="mt-1 shrink-0 text-mint-ink" aria-hidden="true" />
              {{ f }}
            </li>
          </ul>
          <NuxtLink :to="{ path: '/project-request', query: { service_type: s.title } }" class="btn btn-outline btn-sm mt-5 self-start">ثبت درخواست {{ s.title }}</NuxtLink>
        </article>
        </div>
        </template>
      </div>
    </section>

    <!-- Process -->
    <section v-reveal="{ variant: 'panel' }" class="mt-12" aria-labelledby="about-process-title">
      <div class="card p-5 sm:p-7">
        <h2 id="about-process-title" class="text-2xl font-bold text-ink">فرآیند همکاری در هنربتن</h2>
        <p class="mt-1.5 text-sm text-ink-2">از ثبت نیاز تا تحویل، مسیر شفاف و مرحله‌به‌مرحله</p>
        <div class="mt-6">
          <ProcessSteps />
        </div>
      </div>
    </section>

    <!-- CTA -->
    <section v-reveal="{ variant: 'panel' }" class="mt-12 flex flex-col items-start justify-between gap-4 rounded-2xl bg-brand-dark p-6 text-white sm:flex-row sm:items-center sm:p-8">
      <div>
        <h2 class="text-xl font-bold">پروژه‌ای برای شروع دارید؟</h2>
        <p class="mt-1.5 text-sm leading-7 text-white/75">درخواست خود را ثبت کنید تا کارشناسان هنربتن راهکار و پیشنهاد مناسب را اعلام کنند.</p>
      </div>
      <div class="flex flex-wrap gap-3">
        <NuxtLink to="/project-request" class="btn btn-mint">ثبت درخواست پروژه</NuxtLink>
        <NuxtLink to="/portfolio" class="btn btn-outline-light">مشاهده نمونه‌کارها</NuxtLink>
      </div>
    </section>

    <p class="mt-6 text-[13px] text-ink-2">نشانی: {{ site.address }}</p>
  </div>
</template>
