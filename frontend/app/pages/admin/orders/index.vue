<script setup lang="ts">
import { Eye } from 'lucide-vue-next'
import type { OrderList, OrderStatus } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'سفارش‌ها و پرداخت‌ها', description: 'مدیریت سفارش‌ها، هزینه حمل، وضعیت و پرداخت‌های مشتریان در پنل مدیریت هنربتن', path: '/admin/orders', noindex: true })

const { can } = useAdmin()
const route = useRoute()

const statusFilter = ref(typeof route.query.status === 'string' ? route.query.status : '')
const search = ref('')
const items = ref<OrderList[]>([])
const loading = ref(true)
const error = ref('')
const page = ref(1)
const pageSize = ref(25)
const paged = computed(() => items.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))

const statusOptions = [
  { value: '', label: 'همه وضعیت‌ها' },
  ...(Object.keys(ORDER_STATUS) as OrderStatus[]).map((s) => ({ value: s, label: ORDER_STATUS[s].label })),
]

async function load() {
  if (!can('orders.view')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const query: { status?: string; search?: string } = {}
    if (statusFilter.value) query.status = statusFilter.value
    if (search.value.trim()) query.search = search.value.trim()
    items.value = await adminApi.adminGetOrders(query)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت سفارش‌ها ناموفق بود.')
  } finally {
    loading.value = false
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(search, () => {
  page.value = 1
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => void load(), 350)
})
watch(statusFilter, () => {
  page.value = 1
  void load()
})
onMounted(load)
onBeforeUnmount(() => clearTimeout(searchTimer))
</script>

<template>
  <div v-if="!can('orders.view')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده سفارش‌ها را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">سفارش‌ها و پرداخت‌ها</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">
      سفارش‌های ثبت‌شده مشتریان. از صفحه جزئیات هر سفارش می‌توانید هزینه حمل را اعلام کنید، وضعیت را تغییر دهید، پرداخت دستی ثبت کنید و در صورت نیاز اقلام را پس از بیعانه ویرایش کنید.
    </p>

    <div class="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
      <SearchBox v-model="search" id-prefix="order-search" label="جست‌وجو در سفارش‌ها" placeholder="شماره سفارش، کد SKU، نام یا شماره مشتری…" />
      <div class="w-full sm:w-56">
        <label for="order-status" class="sr-only">وضعیت سفارش</label>
        <AnimatedDropdown id="order-status" v-model="statusFilter" :options="statusOptions" block />
      </div>
      <RefreshButton :refresh="load" />
    </div>

    <div class="card mt-4 overflow-hidden">
      <div v-if="loading" class="space-y-3 p-5" aria-hidden="true">
        <div v-for="n in 4" :key="n" class="h-9 rounded skeleton-shimmer" />
      </div>
      <div v-else-if="error" class="p-5">
        <p class="text-sm text-danger" role="alert">{{ error }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
      </div>
      <p v-else-if="!items.length" class="p-8 text-center text-sm text-ink-2">سفارشی با این مشخصات پیدا نشد.</p>
      <div v-else>
        <div class="overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">شماره سفارش</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">وضعیت</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">روش تحویل</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">مبلغ کل</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">پرداخت‌شده</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">مانده</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">تاریخ ثبت</th>
                <th scope="col" class="px-2.5 py-2.5 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in paged" :key="item.id" class="border-t border-line align-middle">
                <td class="tabular whitespace-nowrap px-2.5 py-2.5 text-center font-bold text-ink" dir="ltr">{{ item.order_number }}</td>
                <td class="px-2.5 py-2.5 text-center">
                  <span class="badge" :class="TONE_CLASS[ORDER_STATUS[item.status].tone]">{{ ORDER_STATUS[item.status].label }}</span>
                </td>
                <td class="px-2.5 py-2.5 text-center text-ink">{{ SHIPPING_METHOD_LABEL[item.shipping_method] }}</td>
                <td class="tabular whitespace-nowrap px-2.5 py-2.5 text-center text-ink">{{ formatToman(item.total_amount) }}</td>
                <td class="tabular whitespace-nowrap px-2.5 py-2.5 text-center text-ink-2">{{ formatToman(item.paid_amount) }}</td>
                <td class="tabular whitespace-nowrap px-2.5 py-2.5 text-center font-medium text-ink">{{ formatToman(item.remaining_balance) }}</td>
                <td class="tabular whitespace-nowrap px-2.5 py-2.5 text-center text-ink-2">{{ formatDate(item.created_at) }}</td>
                <td class="whitespace-nowrap px-2.5 py-2.5 text-center">
                  <Hint content="مشاهده" :delay="150">
                    <NuxtLink
                      :to="`/admin/orders/${item.order_number}`"
                      class="btn btn-ghost mx-auto grid h-9 w-9 place-items-center p-0"
                      aria-label="مشاهده"
                    >
                      <Eye :size="17" :stroke-width="1.75" aria-hidden="true" />
                    </NuxtLink>
                  </Hint>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <AdminPagination v-model:page="page" v-model:page-size="pageSize" :total="items.length" />
      </div>
    </div>
  </div>
</template>
