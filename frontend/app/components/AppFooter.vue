<script setup lang="ts">
import { Instagram, MapPin, Phone, Mail, Clock, Heart } from 'lucide-vue-next'
import { site } from '~/config/site'
import { isMockMode } from '~/services/http'

const year = new Date().getFullYear()
const isMock = computed(() => isMockMode())
</script>

<template>
  <footer class="mt-16 bg-brand-dark text-white">
    <div class="container-page py-12">
      <div class="grid gap-10 md:grid-cols-2 lg:grid-cols-12">
        <div v-reveal="{ variant: 'item' }" class="lg:col-span-4">
          <AppLogo variant="light" loading="lazy" />
          <p class="mt-4 max-w-sm text-[15px] leading-7 text-white/70">
            تأمین مصالح ساختمانی، معرفی مهندسان و پیمانکاران، و اجرای تخصصی نمای بتنی — همراه پروژه‌های ساختمانی از ثبت نیاز تا تحویل.
          </p>
          <a
            :href="site.instagram"
            target="_blank"
            rel="noopener noreferrer"
            class="mt-5 inline-flex h-10 w-10 items-center justify-center rounded-lg bg-white/10 text-white transition-colors hover:bg-white/20"
            aria-label="اینستاگرام هنربتن"
          >
            <Instagram :size="20" :stroke-width="1.75" />
          </a>
        </div>

        <nav v-reveal="{ variant: 'item' }" class="lg:col-span-2" aria-label="دسترسی سریع">
          <h2 class="text-sm font-bold text-white">دسترسی سریع</h2>
          <ul class="mt-4 space-y-2.5">
            <li v-for="link in site.quickLinks" :key="link.to">
              <NuxtLink :to="link.to" class="text-sm text-white/70 transition-colors hover:text-white">{{ link.label }}</NuxtLink>
            </li>
          </ul>
        </nav>

        <div v-reveal="{ variant: 'item' }" class="lg:col-span-3">
          <h2 class="text-sm font-bold text-white">اطلاعات تماس</h2>
          <ul class="mt-4 space-y-3 text-sm text-white/70">
            <li class="flex items-start gap-2.5">
              <MapPin :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0 text-mint" aria-hidden="true" />
              <span>{{ site.address }}</span>
            </li>
            <li class="flex items-start gap-2.5">
              <Phone :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0 text-mint" aria-hidden="true" />
              <span class="flex flex-col gap-1">
                <a v-for="phone in site.phones" :key="phone" href="#" class="transition-colors hover:text-white" dir="ltr">{{ phone }}</a>
              </span>
            </li>
            <li class="flex items-start gap-2.5">
              <Mail :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0 text-mint" aria-hidden="true" />
              <span dir="ltr">{{ site.email }}</span>
            </li>
            <li class="flex items-start gap-2.5">
              <Clock :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0 text-mint" aria-hidden="true" />
              <span>{{ site.workingHours }}</span>
            </li>
          </ul>
        </div>

        <div v-reveal="{ variant: 'item' }" class="lg:col-span-3">
          <h2 class="text-sm font-bold text-white">مسیرهای اصلی</h2>
          <ul class="mt-4 space-y-2.5">
            <li v-for="p in site.pathways" :key="p.key">
              <NuxtLink :to="p.to" class="text-sm text-white/70 transition-colors hover:text-white">{{ p.title }}</NuxtLink>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <div class="border-t border-white/10">
      <div class="container-page flex flex-col flex-wrap items-center justify-between gap-3 py-5 text-[13px] text-white/70 md:flex-row">
        <p>© {{ toFaDigits(year) }} هنربتن — تمامی حقوق محفوظ است.</p>
        <p class="inline-flex items-center gap-1.5 text-white/80">
          <span>تهیه شده با</span>
          <Heart :size="14" :stroke-width="2" class="shrink-0 fill-rose-400 text-rose-400" aria-hidden="true" />
          <span>توسط تیم بسپرمن.</span>
        </p>
        <div class="flex flex-wrap items-center justify-center gap-x-5 gap-y-2">
          <NuxtLink to="/terms" class="transition-colors hover:text-white">قوانین و مقررات</NuxtLink>
          <NuxtLink to="/privacy" class="transition-colors hover:text-white">حریم خصوصی</NuxtLink>
          <span v-if="isMock" class="text-white/40">حالت نمایشی با داده آزمایشی</span>
        </div>
      </div>
    </div>
  </footer>
</template>
