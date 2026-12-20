<script setup lang="ts">
import { MessageSquareText } from 'lucide-vue-next'
import type { AdminQuoteRequest, QuoteRequestStatus } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'استعلام‌های قیمت', description: 'پاسخ به استعلام‌های قیمت محصولات استعلامی در پنل مدیریت هنربتن', path: '/admin/quotes', noindex: true })

const { can } = useAdmin()
const route = useRoute()

const statusFilter = ref(typeof route.query.status === 'string' ? route.query.status : '')
const search = ref('')
const items = ref<AdminQuoteRequest[]>([])
const loading = ref(true)
const error = ref('')
const page = ref(1)
const pageSize = ref(25)
const paged = computed(() => items.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))

const statusOptions = [
  { value: '', label: 'همه وضعیت‌ها' },
  ...(Object.keys(QUOTE_STATUS) as QuoteRequestStatus[]).map((s) => ({ value: s, label: QUOTE_STATUS[s].label })),
]

async function load() {
  if (!can('quotes.respond')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const query: { status?: string; search?: string } = {}
    if (statusFilter.value) query.status = statusFilter.value
    if (search.value.trim()) query.search = search.value.trim()
    items.value = await adminApi.adminGetQuotes(query)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت استعلام‌ها ناموفق بود.')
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
  <div v-if="!can('quotes.respond')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و پاسخ به استعلام‌ها را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">استعلام‌های قیمت</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">
      درخواست‌های قیمت محصولات استعلامی. برای هر قلم در انتظار قیمت، مبلغ واحد (تومان) و مدت اعتبار را اعلام کنید تا مشتری بتواند آن را بپذیرد.
    </p>

    <div class="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
      <SearchBox v-model="search" id-prefix="quote-search" label="جست‌وجو در استعلام‌ها" placeholder="کد پیگیری، نام یا شماره مشتری…" />
      <div class="w-full sm:w-52">
        <label for="quote-status" class="sr-only">وضعیت استعلام</label>
        <AnimatedDropdown id="quote-status" v-model="statusFilter" :options="statusOptions" block />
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
      <p v-else-if="!items.length" class="p-8 text-center text-sm text-ink-2">استعلامی با این مشخصات ثبت نشده است.</p>
      <div v-else>
        <div class="overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">کد پیگیری</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">مشتری</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">اقلام</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">وضعیت</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">تاریخ ثبت</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in paged" :key="item.id" class="border-t border-line align-middle">
                <td class="tabular whitespace-nowrap px-3 py-2.5 text-center font-bold text-ink">{{ item.tracking_code }}</td>
                <td class="px-3 py-2.5 text-center">
                  <p class="font-medium text-ink">{{ item.user.full_name || '—' }}</p>
                  <p class="tabular mt-0.5 text-xs text-ink-3" dir="ltr">{{ displayPhone(item.user.phone_number) }}</p>
                </td>
                <td class="px-3 py-2.5 text-center text-ink">
                  {{ toFaDigits(item.items.length) }} قلم
                  <span class="tabular block text-xs text-ink-3">
                    در انتظار قیمت: {{ toFaDigits(item.items.filter((i) => i.status === 'PENDING').length) }}
                  </span>
                </td>
                <td class="px-3 py-2.5 text-center">
                  <span class="badge" :class="TONE_CLASS[QUOTE_STATUS[item.status].tone]">{{ QUOTE_STATUS[item.status].label }}</span>
                </td>
                <td class="tabular whitespace-nowrap px-3 py-2.5 text-center text-ink-2">{{ formatDate(item.created_at) }}</td>
                <td class="whitespace-nowrap px-3 py-2.5 text-center">
                  <Hint content="پاسخ / مشاهده" :delay="150">
                    <NuxtLink
                      :to="`/admin/quotes/${item.id}`"
                      class="btn btn-ghost mx-auto grid h-9 w-9 place-items-center p-0"
                      aria-label="پاسخ / مشاهده"
                    >
                      <MessageSquareText :size="17" :stroke-width="1.75" aria-hidden="true" />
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
