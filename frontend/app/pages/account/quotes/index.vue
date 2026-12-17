<script setup lang="ts">
import { Loader2, ChevronLeft } from 'lucide-vue-next'
import type { QuoteRequest } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'استعلام‌های قیمت من', description: 'پیگیری درخواست‌های استعلام قیمت مصالح در هنربتن', path: '/account/quotes', noindex: true })

const quotes = ref<QuoteRequest[]>([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    quotes.value = await api.getQuotes()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت فهرست استعلام‌ها ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(load)

function summary(q: QuoteRequest) {
  const names = q.items.slice(0, 2).map((i) => i.product_name)
  const rest = q.items.length - names.length
  return `${names.join('، ')}${rest > 0 ? ` و ${toFaDigits(rest)} قلم دیگر` : ''}`
}
</script>

<template>
  <div>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-ink sm:text-2xl">استعلام‌های قیمت</h1>
        <p class="mt-1.5 text-sm text-ink-2">قیمت‌های اعلام‌شده را ببینید، بپذیرید و به سبد خرید اضافه کنید.</p>
      </div>
      <NuxtLink to="/products" class="btn btn-outline btn-sm">مشاهده محصولات</NuxtLink>
    </div>

    <div v-if="loading" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
      <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
      در حال بارگذاری استعلام‌ها
    </div>

    <div v-else-if="error" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <div v-else-if="!quotes.length" class="card mt-5 flex flex-col items-center px-6 py-12 text-center">
      <div class="h-32 w-32">
        <SmartImage
          src="/images/Empty_Inquiries.webp"
          alt="هنوز درخواست استعلامی ثبت نشده است"
          :width="800"
          :height="800"
          loading="lazy"
          fallback-src="/images/Empty_Inquiries.webp"
          img-class="h-full w-full object-contain mix-blend-multiply"
        />
      </div>
      <h2 class="mt-4 text-base font-bold text-ink">هنوز درخواست استعلامی ثبت نکرده‌اید</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">برای محصولات «نیازمند استعلام قیمت»، از صفحه محصول مقدار مورد نیاز را ثبت کنید تا قیمت روز برای شما اعلام شود.</p>
      <NuxtLink to="/products?pricing_type=QUOTE" class="btn btn-primary mt-5">مشاهده محصولات استعلامی</NuxtLink>
    </div>

    <ul v-else class="mt-5 space-y-3">
      <li v-for="q in quotes" :key="q.id" v-reveal="{ variant: 'item' }">
        <NuxtLink :to="`/account/quotes/${q.id}`" class="card card-link block p-4 sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <p class="tabular text-base font-bold text-ink">{{ q.tracking_code }}</p>
            <span class="badge" :class="TONE_CLASS[QUOTE_STATUS[q.status].tone]">{{ QUOTE_STATUS[q.status].label }}</span>
          </div>
          <p class="mt-2 text-sm leading-6 text-ink">{{ summary(q) }}</p>
          <div class="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3 text-[13px]">
            <span class="text-ink-2">تاریخ ثبت: {{ formatDate(q.created_at) }} — {{ toFaDigits(q.items.length) }} قلم</span>
            <span class="inline-flex items-center gap-1 font-medium text-brand">
              مشاهده جزئیات
              <ChevronLeft :size="15" :stroke-width="1.75" aria-hidden="true" />
            </span>
          </div>
        </NuxtLink>
      </li>
    </ul>
  </div>
</template>
