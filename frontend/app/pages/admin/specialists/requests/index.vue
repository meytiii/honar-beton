<script setup lang="ts">
import { ClipboardCheck } from 'lucide-vue-next'
import type { AdminProjectRequest, ProjectRequestStatus } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'درخواست‌های پروژه', description: 'بررسی درخواست‌های پروژه مشتریان و ثبت پیشنهاد اجرا', path: '/admin/specialists/requests', noindex: true })

const { can } = useAdmin()
const route = useRoute()

const statusFilter = ref(typeof route.query.status === 'string' ? route.query.status : '')
const search = ref('')
const items = ref<AdminProjectRequest[]>([])
const loading = ref(true)
const error = ref('')
const page = ref(1)
const pageSize = ref(25)
const paged = computed(() => items.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))

const statusOptions = [
  { value: '', label: 'همه وضعیت‌ها' },
  ...(Object.keys(PROJECT_STATUS) as ProjectRequestStatus[]).map((s) => ({ value: s, label: PROJECT_STATUS[s].label })),
]

async function load() {
  if (!can('specialists.manage')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const query: { status?: string; search?: string } = {}
    if (statusFilter.value) query.status = statusFilter.value
    if (search.value.trim()) query.search = search.value.trim()
    items.value = await adminApi.adminGetProjectRequests(query)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت درخواست‌های پروژه ناموفق بود.')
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
  <div v-if="!can('specialists.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت متخصصان را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">درخواست‌های پروژه</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">
      درخواست‌هایی که مشتریان برای متخصصان ثبت کرده‌اند. پس از بررسی، پیشنهاد اجرا (قیمت، مدت و شرایط) را برای متقاضی ثبت کنید.
    </p>

    <div class="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
      <SearchBox v-model="search" id-prefix="request-search" label="جست‌وجو در درخواست‌ها" placeholder="کد پیگیری، شهر، متقاضی یا متخصص…" />
      <div class="w-full sm:w-52">
        <label for="request-status" class="sr-only">وضعیت درخواست</label>
        <AnimatedDropdown id="request-status" v-model="statusFilter" :options="statusOptions" block />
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
      <p v-else-if="!items.length" class="p-8 text-center text-sm text-ink-2">درخواستی با این مشخصات ثبت نشده است.</p>
      <div v-else>
        <div class="overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">کد پیگیری</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">متقاضی</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">متخصص</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">پروژه</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">وضعیت</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">تاریخ ثبت</th>
                <th scope="col" class="px-3 py-2.5 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in paged" :key="item.id" class="border-t border-line align-middle">
                <td class="tabular whitespace-nowrap px-3 py-2.5 text-center font-bold text-ink">{{ item.tracking_code }}</td>
                <td class="px-3 py-2.5 text-center">
                  <p class="font-medium text-ink">{{ item.employer.full_name || '—' }}</p>
                  <p class="tabular mt-0.5 text-xs text-ink-3" dir="ltr">{{ displayPhone(item.employer.phone_number) }}</p>
                </td>
                <td class="px-3 py-2.5 text-center text-ink">{{ item.specialist.full_name }}</td>
                <td class="px-3 py-2.5 text-center text-ink">
                  {{ item.operation_type }}
                  <span class="block text-xs text-ink-3">{{ item.project_city }} — {{ formatQty(item.area_sqm) }} مترمربع</span>
                </td>
                <td class="px-3 py-2.5 text-center">
                  <span class="badge" :class="TONE_CLASS[PROJECT_STATUS[item.status].tone]">{{ PROJECT_STATUS[item.status].label }}</span>
                </td>
                <td class="tabular whitespace-nowrap px-3 py-2.5 text-center text-ink-2">{{ formatDate(item.created_at) }}</td>
                <td class="whitespace-nowrap px-3 py-2.5 text-center">
                  <Hint content="بررسی" :delay="150">
                    <NuxtLink
                      :to="`/admin/specialists/requests/${item.id}`"
                      class="btn btn-ghost mx-auto grid h-9 w-9 place-items-center p-0"
                      aria-label="بررسی"
                    >
                      <ClipboardCheck :size="17" :stroke-width="1.75" aria-hidden="true" />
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
