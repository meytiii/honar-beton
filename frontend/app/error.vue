<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{ error: NuxtError }>()

const is404 = computed(() => props.error?.statusCode === 404)
const code = computed(() => toFaDigits(props.error?.statusCode || 500))

useHead({
  title: is404.value ? 'صفحه پیدا نشد' : 'خطایی رخ داد',
  meta: [{ name: 'robots', content: 'noindex,nofollow' }],
})

function goHome() {
  clearError({ redirect: '/' })
}
</script>

<template>
  <div class="flex min-h-svh flex-col">
    <PageBackdrop />
    <header class="bg-brand-dark">
      <div class="container-page flex h-[72px] items-center">
        <NuxtLink to="/" class="inline-flex items-center gap-2.5 rounded-lg" aria-label="هنربتن — صفحه اصلی">
          <div class="h-10 w-10 shrink-0 rounded-full ring-1 ring-white/25">
            <SmartImage
              src="/images/logo-128.webp"
              alt=""
              :width="40"
              :height="40"
              loading="eager"
              rounded="full"
              fallback-src="/images/logo-128.webp"
              img-class="h-full w-full object-cover"
            />
          </div>
          <span class="text-xl font-extrabold leading-none text-white">هنربتن</span>
        </NuxtLink>
      </div>
    </header>

    <main class="flex flex-1 items-center justify-center px-4 py-16">
      <div class="w-full max-w-lg text-center">
        <div class="card p-8 sm:p-10">
          <div v-if="is404" class="mx-auto mb-1 h-40 w-40">
            <SmartImage
              src="/images/404.webp"
              alt="نقشه خطی تاشده با ذره‌بین و نشانگر موقعیت گم‌شده"
              :width="800"
              :height="800"
              loading="eager"
              fallback-src="/images/404.webp"
              img-class="h-full w-full object-contain mix-blend-multiply"
            />
          </div>
          <p class="tabular text-6xl font-extrabold leading-none text-brand">{{ is404 ? '۴۰۴' : code }}</p>
          <h1 class="mt-4 text-xl font-bold text-ink">{{ is404 ? 'این صفحه پیدا نشد' : 'خطایی رخ داد' }}</h1>
          <p class="mx-auto mt-2 max-w-sm text-sm leading-7 text-ink-2">
            <template v-if="is404">نشانی واردشده وجود ندارد یا جابه‌جا شده است. از مسیرهای زیر ادامه دهید.</template>
            <template v-else>مشکلی موقت در نمایش صفحه پیش آمد. لطفاً دوباره تلاش کنید.</template>
          </p>
          <div class="mt-6 flex flex-wrap justify-center gap-3">
            <button type="button" class="btn btn-primary" @click="goHome">بازگشت به صفحه اصلی</button>
            <NuxtLink to="/products" class="btn btn-outline">مشاهده محصولات</NuxtLink>
          </div>
        </div>
        <p class="mt-5 text-[13px] text-ink-2">اگر دنبال محصول یا صفحه خاصی هستید، از جست‌وجوی بالای سایت استفاده کنید.</p>
      </div>
    </main>
  </div>
</template>
