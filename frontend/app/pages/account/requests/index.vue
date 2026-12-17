<script setup lang="ts">
import { Loader2, ChevronLeft } from 'lucide-vue-next'
import type { ProjectRequest } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'درخواست‌های پروژه من', description: 'پیگیری درخواست‌های همکاری با مهندسان و پیمانکاران در هنربتن', path: '/account/requests', noindex: true })

const requests = ref<ProjectRequest[]>([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    requests.value = await api.getProjectRequests()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت فهرست درخواست‌ها ناموفق بود.')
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
        <h1 class="text-xl font-bold text-ink sm:text-2xl">درخواست‌های پروژه</h1>
        <p class="mt-1.5 text-sm text-ink-2">وضعیت درخواست‌های همکاری با مهندسان و پیمانکاران و پیشنهادهای دریافتی را پیگیری کنید.</p>
      </div>
      <NuxtLink to="/specialists" class="btn btn-outline btn-sm">مشاهده پیمانکاران</NuxtLink>
    </div>

    <div v-if="loading" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
      <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
      در حال بارگذاری درخواست‌ها
    </div>

    <div v-else-if="error" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <div v-else-if="!requests.length" class="card mt-5 flex flex-col items-center px-6 py-12 text-center">
      <div class="h-32 w-32">
        <SmartImage
          src="/images/Empty_Project_Requests.webp"
          alt="هنوز درخواست پروژه‌ای ثبت نشده است"
          :width="800"
          :height="800"
          loading="lazy"
          fallback-src="/images/Empty_Project_Requests.webp"
          img-class="h-full w-full object-contain mix-blend-multiply"
        />
      </div>
      <h2 class="mt-4 text-base font-bold text-ink">هنوز درخواست پروژه‌ای ثبت نکرده‌اید</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">از فهرست مهندسان و پیمانکاران، متخصص مورد نظر را انتخاب کنید و درخواست همکاری بفرستید.</p>
      <div class="mt-5 flex flex-wrap justify-center gap-3">
        <NuxtLink to="/specialists" class="btn btn-primary">مشاهده پیمانکاران</NuxtLink>
        <NuxtLink to="/project-request" class="btn btn-outline">ثبت درخواست اجرای نما</NuxtLink>
      </div>
    </div>

    <ul v-else class="mt-5 space-y-3">
      <li v-for="r in requests" :key="r.id" v-reveal="{ variant: 'item' }">
        <NuxtLink :to="`/account/requests/${r.id}`" class="card card-link block p-4 sm:p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <p class="tabular text-base font-bold text-ink">{{ r.tracking_code }}</p>
            <span class="badge" :class="TONE_CLASS[PROJECT_STATUS[r.status].tone]">{{ PROJECT_STATUS[r.status].label }}</span>
          </div>
          <p class="mt-2 text-sm font-medium text-ink">{{ r.specialist.full_name }}</p>
          <div class="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-ink-2">
            <span>{{ r.operation_type }}</span>
            <span>{{ r.project_city }}</span>
            <span class="tabular">{{ formatQty(r.area_sqm) }} مترمربع</span>
          </div>
          <div class="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3 text-[13px]">
            <span class="text-ink-2">تاریخ ثبت: {{ formatDate(r.created_at) }}</span>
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
