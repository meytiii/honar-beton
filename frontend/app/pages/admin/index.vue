<script setup lang="ts">
import { ArrowLeft } from 'lucide-vue-next'
import type { FinancialOverview } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'داشبورد مدیریت', description: 'نمای کلی سفارش‌ها، پرداخت‌ها و کارهای در انتظار پنل مدیریت هنربتن', path: '/admin', noindex: true })

const { can, auth } = useAdmin()

const overview = ref<FinancialOverview | null>(null)
const loadingOverview = ref(false)
const overviewError = ref('')

interface Queue {
  key: string
  label: string
  hint: string
  to: string
  count: number | null
  error: boolean
}

const queues = ref<Queue[]>([])

async function loadOverview() {
  if (!can('orders.view')) return
  loadingOverview.value = true
  overviewError.value = ''
  try {
    overview.value = await adminApi.adminGetBillingOverview()
  } catch (e) {
    overviewError.value = errorMessage(e, 'دریافت گزارش مالی ناموفق بود.')
  } finally {
    loadingOverview.value = false
  }
}

async function loadQueues() {
  const tasks: { key: string; label: string; hint: string; to: string; run: () => Promise<number> }[] = []
  if (can('quotes.respond')) {
    tasks.push({
      key: 'quotes',
      label: 'استعلام در انتظار پاسخ',
      hint: 'استعلام‌های باز یا نیمه‌پاسخ‌داده‌شده',
      to: '/admin/quotes',
      run: async () => (await adminApi.adminGetQuotes()).filter((q) => q.status === 'PENDING' || q.status === 'PARTIALLY_ANSWERED').length,
    })
  }
  if (can('orders.view')) {
    tasks.push({
      key: 'shipping',
      label: 'سفارش در انتظار اعلام هزینه حمل',
      hint: 'سفارش‌های ارسال با شرکت که منتظر کرایه هستند',
      to: '/admin/orders?status=AWAITING_SHIPPING_QUOTE',
      run: async () => (await adminApi.adminGetOrders({ status: 'AWAITING_SHIPPING_QUOTE' })).length,
    })
  }
  if (can('specialists.manage')) {
    tasks.push({
      key: 'requests',
      label: 'درخواست پروژه در انتظار بررسی',
      hint: 'درخواست‌های ثبت‌شده یا در حال بررسی بدون پیشنهاد',
      to: '/admin/specialists/requests',
      run: async () => (await adminApi.adminGetProjectRequests()).filter((r) => r.status === 'SUBMITTED' || r.status === 'UNDER_REVIEW').length,
    })
  }
  if (can('cms.manage')) {
    tasks.push({
      key: 'leads',
      label: 'درخواست خدمات جدید',
      hint: 'سرنخ‌های ثبت‌شده با وضعیت جدید',
      to: '/admin/cms/leads?status=NEW',
      run: async () => (await adminApi.adminGetLeads({ status: 'NEW' })).length,
    })
  }
  const results = await Promise.all(
    tasks.map(async (t): Promise<Queue> => {
      try {
        return { key: t.key, label: t.label, hint: t.hint, to: t.to, count: await t.run(), error: false }
      } catch {
        return { key: t.key, label: t.label, hint: t.hint, to: t.to, count: null, error: true }
      }
    }),
  )
  queues.value = results
}

async function refreshAll() {
  await Promise.all([loadOverview(), loadQueues()])
}

onMounted(() => {
  void loadOverview()
  void loadQueues()
})
</script>

<template>
  <div>
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-ink sm:text-2xl">داشبورد مدیریت</h1>
        <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">
          {{ auth.user?.full_name ? `${auth.user.full_name} عزیز، ` : '' }}وضعیت سفارش‌ها، پرداخت‌ها و کارهای در انتظار پیگیری در این بخش خلاصه شده است.
        </p>
      </div>
      <RefreshButton :refresh="refreshAll" />
    </div>

    <section v-if="can('orders.view')" class="mt-6" aria-labelledby="overview-title">
      <h2 id="overview-title" class="text-base font-bold text-ink">نمای کلی مالی</h2>

      <p v-if="loadingOverview" class="mt-3 text-sm text-ink-2">در حال دریافت گزارش مالی…</p>
      <div v-else-if="overviewError" class="card mt-3 p-5">
        <p class="text-sm text-danger" role="alert">{{ overviewError }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="loadOverview">تلاش دوباره</button>
      </div>
      <template v-else-if="overview">
        <div class="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div class="card p-4">
            <p class="text-xs text-ink-2">سفارش‌های فعال</p>
            <p class="tabular mt-1.5 text-2xl font-bold text-ink">{{ toFaDigits(overview.orders.count) }}</p>
            <p class="mt-1 text-xs text-ink-3">لغوشده: {{ toFaDigits(overview.orders.cancelled_count) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">مجموع مبلغ قراردادها</p>
            <p class="tabular mt-1.5 text-xl font-bold text-ink">{{ formatToman(overview.orders.total_contract_amount) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">مجموع پرداخت‌شده</p>
            <p class="tabular mt-1.5 text-xl font-bold text-ink">{{ formatToman(overview.orders.total_paid_amount) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">مجموع مانده قراردادها</p>
            <p class="tabular mt-1.5 text-xl font-bold text-ink">{{ formatToman(overview.orders.total_remaining_balance) }}</p>
          </div>
        </div>

        <div class="mt-3 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div class="card p-4">
            <p class="text-xs text-ink-2">پرداخت‌های تأییدشده</p>
            <p class="tabular mt-1.5 text-base font-bold text-ink">{{ formatToman(overview.payments.verified_total) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">پرداخت‌های در انتظار</p>
            <p class="tabular mt-1.5 text-base font-bold text-ink">{{ formatToman(overview.payments.pending_total) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">پرداخت‌های برگشتی</p>
            <p class="tabular mt-1.5 text-base font-bold text-ink">{{ formatToman(overview.payments.bounced_total) }}</p>
          </div>
          <div class="card p-4">
            <p class="text-xs text-ink-2">پرداخت‌های ناموفق</p>
            <p class="tabular mt-1.5 text-base font-bold text-ink">{{ formatToman(overview.payments.failed_total) }}</p>
          </div>
        </div>

        <div v-if="overview.payments.by_type.length" class="card mt-3 overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-4 py-3 text-center font-medium">نوع پرداخت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">تعداد</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">مبلغ کل</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">مبلغ تأییدشده</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in overview.payments.by_type" :key="row.payment_type" class="border-t border-line align-middle">
                <td class="px-4 py-3 text-center text-ink">{{ PAYMENT_TYPE_LABEL[row.payment_type] ?? row.payment_type }}</td>
                <td class="tabular px-4 py-3 text-center text-ink">{{ toFaDigits(row.count) }}</td>
                <td class="tabular px-4 py-3 text-center text-ink">{{ formatToman(row.total_amount) }}</td>
                <td class="tabular px-4 py-3 text-center text-ink">{{ formatToman(row.verified_amount) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </section>

    <section v-if="queues.length" class="mt-8" aria-labelledby="queues-title">
      <h2 id="queues-title" class="text-base font-bold text-ink">کارهای در انتظار پیگیری</h2>
      <div class="mt-3 grid gap-3 sm:grid-cols-2">
        <NuxtLink v-for="q in queues" :key="q.key" :to="q.to" class="card card-link flex items-center justify-between gap-3 p-4">
          <div class="min-w-0">
            <p class="text-sm font-bold text-ink">{{ q.label }}</p>
            <p class="mt-1 text-xs leading-6 text-ink-2">{{ q.hint }}</p>
          </div>
          <div class="flex shrink-0 items-center gap-2">
            <span v-if="q.error" class="text-xs text-danger">خطا در دریافت</span>
            <span v-else class="tabular text-2xl font-bold text-brand">{{ toFaDigits(q.count ?? 0) }}</span>
            <ArrowLeft :size="16" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
          </div>
        </NuxtLink>
      </div>
    </section>

    <p v-if="!overview && !queues.length && !loadingOverview && !overviewError" class="card mt-6 p-5 text-sm text-ink-2">
      نقش فعلی شما مجوزی برای مشاهده بخش‌های مدیریتی ندارد. از مدیر سیستم بخواهید مجوزهای لازم را به نقش شما اضافه کند.
    </p>
  </div>
</template>
