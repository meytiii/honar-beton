<script setup lang="ts">
import { MapPin, Phone, Mail, Clock, Instagram, ArrowLeft } from 'lucide-vue-next'
import { site } from '~/config/site'

const callHref = `tel:${toEnDigits(site.phones[0] ?? '').replace(/[^\d+]/g, '')}`

usePageSeo({
  title: 'تماس با هنربتن',
  description: 'راه‌های ارتباط با هنربتن: نشانی زنجان، قیدار، شماره تماس، اینستاگرام و فرم‌های ثبت درخواست پروژه و استعلام محصول.',
  path: '/contact',
})
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'تماس با ما' }]" />

    <header class="mt-4">
      <h1 class="text-2xl font-bold text-ink sm:text-3xl">تماس با ما</h1>
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        برای ثبت درخواست پروژه، استعلام قیمت مصالح یا هر پرسش دیگر از راه‌های زیر با هنربتن در ارتباط باشید.
      </p>
    </header>

    <div class="mt-6 grid gap-6 lg:grid-cols-12">
      <div class="space-y-6 lg:col-span-5">
        <section v-reveal="{ variant: 'panel' }" class="card p-5 sm:p-6">
          <h2 class="text-base font-bold text-ink">اطلاعات تماس</h2>
          <ul class="mt-4 space-y-4 text-sm">
            <li class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <MapPin :size="19" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-xs text-ink-3">نشانی</p>
                <p class="mt-0.5 font-medium leading-7 text-ink">{{ site.address }}</p>
              </div>
            </li>
            <li class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <Phone :size="19" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-xs text-ink-3">تلفن</p>
                <p class="mt-0.5 flex flex-col gap-1 font-medium text-ink">
                  <a v-for="phone in site.phones" :key="phone" href="#" class="tabular transition-colors hover:text-brand" dir="ltr">{{ phone }}</a>
                </p>
              </div>
            </li>
            <li class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <Mail :size="19" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-xs text-ink-3">ایمیل</p>
                <p class="mt-0.5 font-medium text-ink" dir="ltr">{{ site.email }}</p>
              </div>
            </li>
            <li class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <Clock :size="19" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-xs text-ink-3">ساعات پاسخ‌گویی</p>
                <p class="mt-0.5 font-medium leading-7 text-ink">{{ site.workingHours }}</p>
              </div>
            </li>
            <li class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <Instagram :size="19" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-xs text-ink-3">اینستاگرام</p>
                <a :href="site.instagram" target="_blank" rel="noopener noreferrer" class="mt-0.5 inline-block font-medium text-brand transition-colors hover:text-brand-hover">
                  صفحه اینستاگرام هنربتن
                </a>
              </div>
            </li>
          </ul>
          <div class="mt-5">
            <SliderCtaButton :href="callHref" label="تماس با هنربتن" />
          </div>
        </section>

        <div v-reveal="{ variant: 'panel' }" class="overflow-hidden rounded-2xl border border-line bg-surface">
          <div class="aspect-[4/3] w-full bg-canvas">
            <SmartImage
              src="/images/Contact_Page_—_Zanjan–Qeydar_Location_Map.webp"
              alt="نقشه خطی مسیر زنجان تا قیدار با نشانگر موقعیت"
              :width="1600"
              :height="1200"
              loading="lazy"
              fallback-src="/images/Contact_Page_—_Zanjan–Qeydar_Location_Map.webp"
              img-class="h-full w-full object-cover"
            />
          </div>
          <div class="blueprint-dark bg-brand-dark p-5 text-white">
            <p class="text-xs text-white/60">موقعیت</p>
            <p class="mt-1 text-lg font-bold">زنجان، قیدار</p>
            <p class="mt-2 text-[13px] leading-6 text-white/70">نشانی دقیق و نقشه پس از تأیید کارفرما در این بخش قرار می‌گیرد.</p>
          </div>
        </div>
      </div>

      <div class="space-y-4 lg:col-span-7">
        <h2 class="text-base font-bold text-ink">از کدام مسیر شروع می‌کنید؟</h2>

        <NuxtLink v-reveal="{ variant: 'card' }" to="/project-request" class="card card-link group flex items-start justify-between gap-4 p-5">
          <div>
            <h3 class="text-[15px] font-bold text-ink">ثبت درخواست پروژه و اجرای نما</h3>
            <p class="mt-1.5 text-[13px] leading-7 text-ink-2">برای اجرای صفر تا صد، اجرای نما یا مشاوره و نظارت؛ بدون نیاز به ساخت حساب کاربری.</p>
            <span class="btn btn-primary btn-sm mt-4">ثبت درخواست</span>
          </div>
          <ArrowLeft :size="20" :stroke-width="1.75" class="mt-1 shrink-0 text-ink-3 transition-colors group-hover:text-brand" aria-hidden="true" />
        </NuxtLink>

        <NuxtLink v-reveal="{ variant: 'card' }" to="/products" class="card card-link group flex items-start justify-between gap-4 p-5">
          <div>
            <h3 class="text-[15px] font-bold text-ink">استعلام قیمت مصالح ساختمانی</h3>
            <p class="mt-1.5 text-[13px] leading-7 text-ink-2">کاتالوگ محصولات را ببینید؛ اقلام قیمت‌ثابت را به سبد اضافه کنید و برای بقیه استعلام بگیرید.</p>
            <SliderCtaButton decorative to="/products" label="مشاهده محصولات" size="sm" class="mt-4" />
          </div>
          <ArrowLeft :size="20" :stroke-width="1.75" class="mt-1 shrink-0 text-ink-3 transition-colors group-hover:text-brand" aria-hidden="true" />
        </NuxtLink>

        <NuxtLink v-reveal="{ variant: 'card' }" to="/specialists" class="card card-link group flex items-start justify-between gap-4 p-5">
          <div>
            <h3 class="text-[15px] font-bold text-ink">درخواست همکاری با مهندس یا پیمانکار</h3>
            <p class="mt-1.5 text-[13px] leading-7 text-ink-2">از فهرست متخصصان تأییدشده، متخصص مناسب را انتخاب کنید و درخواست بفرستید.</p>
            <span class="btn btn-outline btn-sm mt-4">مشاهده پیمانکاران</span>
          </div>
          <ArrowLeft :size="20" :stroke-width="1.75" class="mt-1 shrink-0 text-ink-3 transition-colors group-hover:text-brand" aria-hidden="true" />
        </NuxtLink>
      </div>
    </div>
  </div>
</template>
