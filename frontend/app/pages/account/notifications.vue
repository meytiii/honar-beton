<script setup lang="ts">
import { Loader2, CheckCheck } from 'lucide-vue-next'
import type { Notification } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'اعلان‌ها', description: 'اعلان‌های حساب کاربری شما در هنربتن', path: '/account/notifications', noindex: true })

const ui = useUiStore()
const notifications = ref<Notification[]>([])
const unread = ref(0)
const loading = ref(true)
const error = ref('')
const marking = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const res = await api.getNotifications()
    notifications.value = res.results
    unread.value = res.unread_count
  } catch (e) {
    error.value = errorMessage(e, 'دریافت اعلان‌ها ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function markAll() {
  marking.value = true
  try {
    await api.markNotificationsRead({ mark_all: true })
    await load()
    ui.toast('همه اعلان‌ها خوانده‌شده علامت خوردند.', 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    marking.value = false
  }
}

async function markOne(n: Notification) {
  if (n.is_read) return
  try {
    await api.markNotificationsRead({ notification_ids: [n.id] })
    n.is_read = true
    unread.value = Math.max(0, unread.value - 1)
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  }
}
</script>

<template>
  <div>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-ink sm:text-2xl">اعلان‌ها</h1>
        <p class="mt-1.5 text-sm text-ink-2">رویدادهای مهم سفارش، استعلام و درخواست‌های شما</p>
      </div>
      <button v-if="unread > 0" type="button" class="btn btn-outline btn-sm" :disabled="marking" @click="markAll">
        <Loader2 v-if="marking" :size="16" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        <CheckCheck v-else :size="16" :stroke-width="1.75" aria-hidden="true" />
        علامت‌گذاری همه به‌عنوان خوانده‌شده
      </button>
    </div>

    <div v-if="loading" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
      <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
      در حال بارگذاری اعلان‌ها
    </div>

    <div v-else-if="error" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <div v-else-if="!notifications.length" class="card mt-5 flex flex-col items-center px-6 py-12 text-center">
      <div class="h-32 w-32">
        <SmartImage
          src="/images/Empty_Notifications.webp"
          alt="اعلانی وجود ندارد"
          :width="800"
          :height="800"
          loading="lazy"
          fallback-src="/images/Empty_Notifications.webp"
          img-class="h-full w-full object-contain mix-blend-multiply"
        />
      </div>
      <h2 class="mt-4 text-base font-bold text-ink">اعلانی ندارید</h2>
      <p class="mt-1.5 max-w-sm text-sm leading-7 text-ink-2">پس از ثبت سفارش، استعلام یا درخواست پروژه، رویدادهای مهم اینجا نمایش داده می‌شوند.</p>
    </div>

    <ul v-else class="mt-5 space-y-3">
      <li v-for="n in notifications" :key="n.id" v-reveal="{ variant: 'item' }">
        <button
          type="button"
          class="card block w-full p-4 text-start transition-colors sm:p-5"
          :class="n.is_read ? '' : 'border-brand/40 bg-brand-tint/30 hover:bg-brand-tint/50'"
          @click="markOne(n)"
        >
          <div class="flex items-start gap-3">
            <span class="mt-1.5 h-2 w-2 shrink-0 rounded-full" :class="n.is_read ? 'bg-transparent' : 'bg-mint'" aria-hidden="true" />
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <p class="text-sm font-bold text-ink">{{ n.title }}</p>
                <span class="text-xs text-ink-3">{{ formatDateTime(n.created_at) }}</span>
              </div>
              <p class="mt-1 text-[13px] leading-6 text-ink-2">{{ n.message }}</p>
            </div>
          </div>
        </button>
      </li>
    </ul>
  </div>
</template>
