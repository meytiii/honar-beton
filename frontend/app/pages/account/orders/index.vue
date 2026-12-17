<script setup lang="ts">
import { Loader2, ChevronLeft } from 'lucide-vue-next'
import type { OrderList } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'سفارش‌های من', description: 'پیگیری سفارش‌ها و قراردادهای خرید مصالح در هنربتن', path: '/account/orders', noindex: true })

const orders = ref<OrderList[]>([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    orders.value = await api.getOrders()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت فهرست سفارش‌ها ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-ink sm:text-2xl">سفارش‌های من</h1>
        <p class="mt-1.5 text-sm text-ink-2">وضعیت سفارش، قرارداد و پرداخت‌ها را از این بخش پیگیری کنید.</p>
      </div>
      <NuxtLink to="/products" class="btn btn-outline btn-sm">خرید از کاتالوگ</NuxtLink>
    </div>

    <div v-if="loading" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
      <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
      در حال بارگذاری سفارش‌ها
    </div>

    <div v-else-if="error" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <div v-else-if="!orders.length" class="card mt-5 flex flex-col items-center px-6 py-12 text-center">
      <div class="h-32 w-32">
        <SmartImage
          src="/images/Empty_Orders.webp"
          alt="هنوز سفارشی ثبت نشده است"
          :width="800"
          :height="800"
          loading="lazy"
          fallback-src="/images/Empty_Orders.webp"
          img-class="h-full w-full object-contain mix-blend-multiply"
        />
      </div>
      <h2 class="mt-4 text-base font-bold text-ink">هنوز سفارشی ثبت نکرده‌اید</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">از کاتالوگ محصولات، اقلام قیمت‌ثابت را به سبد اضافه کنید یا برای اقلام استعلامی درخواست قیمت ثبت کنید.</p>
      <NuxtLink to="/products" class="btn btn-primary mt-5">مشاهده محصولات</NuxtLink>
    </div>

    <ul v-else class="mt-5 space-y-3">
      <li v-for="o in orders" :key="o.id" v-reveal="{ variant: 'item' }">
        <NuxtLink :to="`/account/orders/${o.order_number}`" class="card card-link block p-4 sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <p class="tabular text-base font-bold text-ink">{{ o.order_number }}</p>
            <span class="badge" :class="TONE_CLASS[ORDER_STATUS[o.status].tone]">{{ ORDER_STATUS[o.status].label }}</span>
          </div>
          <div class="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-[13px] text-ink-2">
            <span>تاریخ ثبت: {{ formatDate(o.created_at) }}</span>
            <span>روش تحویل: {{ SHIPPING_METHOD_LABEL[o.shipping_method] }}</span>
          </div>
          <div class="mt-3 flex flex-wrap items-end justify-between gap-3 border-t border-line pt-3">
            <div class="flex flex-wrap gap-x-6 gap-y-1 text-[13px]">
              <span>مبلغ کل: <b class="tabular font-bold text-ink">{{ formatToman(o.total_amount) }}</b></span>
              <span class="text-ink-2">پرداخت‌شده: <b class="tabular font-medium text-ink">{{ formatToman(o.paid_amount) }}</b></span>
            </div>
            <span class="inline-flex items-center gap-1 text-[13px] font-medium text-brand">
              مشاهده جزئیات
              <ChevronLeft :size="15" :stroke-width="1.75" aria-hidden="true" />
            </span>
          </div>
        </NuxtLink>
      </li>
    </ul>
  </div>
</template>
