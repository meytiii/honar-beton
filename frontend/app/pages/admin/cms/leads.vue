<script setup lang="ts">
import { Search } from 'lucide-vue-next'
import type { AdminTeamServiceLead, TeamLeadStatus } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'درخواست‌های خدمات', description: 'سرنخ‌های ثبت‌شده از فرم درخواست خدمات هنربتن', path: '/admin/cms/leads', noindex: true })

const { can } = useAdmin()
const route = useRoute()
const ui = useUiStore()

const statusFilter = ref(typeof route.query.status === 'string' ? route.query.status : '')
const search = ref('')
const items = ref<AdminTeamServiceLead[]>([])
const loading = ref(true)
const error = ref('')
const updatingId = ref<string | null>(null)

const statusOptions = [
  { value: '', label: 'همه وضعیت‌ها' },
  { value: 'NEW', label: LEAD_STATUS.NEW.label },
  { value: 'CONTACTED', label: LEAD_STATUS.CONTACTED.label },
  { value: 'ARCHIVED', label: LEAD_STATUS.ARCHIVED.label },
]
const rowStatusOptions = [
  { value: 'NEW', label: LEAD_STATUS.NEW.label },
  { value: 'CONTACTED', label: LEAD_STATUS.CONTACTED.label },
  { value: 'ARCHIVED', label: LEAD_STATUS.ARCHIVED.label },
]

async function load() {
  if (!can('cms.manage')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const query: { status?: string; search?: string } = {}
    if (statusFilter.value) query.status = statusFilter.value
    if (search.value.trim()) query.search = search.value.trim()
    items.value = await adminApi.adminGetLeads(query)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت درخواست‌های خدمات ناموفق بود.')
  } finally {
    loading.value = false
  }
}

async function changeStatus(item: AdminTeamServiceLead, value: string | number | null | undefined) {
  if (!value || value === item.status) return
  updatingId.value = item.id
  try {
    const updated = await adminApi.adminUpdateLeadStatus(item.id, value as TeamLeadStatus)
    items.value = items.value.map((l) => (l.id === updated.id ? updated : l))
    ui.toast('وضعیت درخواست به‌روزرسانی شد.')
  } catch (e) {
    ui.toast(errorMessage(e, 'تغییر وضعیت ناموفق بود.'), 'error')
  } finally {
    updatingId.value = null
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => void load(), 350)
})
watch(statusFilter, () => void load())
onMounted(load)
onBeforeUnmount(() => clearTimeout(searchTimer))
</script>

<template>
  <div v-if="!can('cms.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت محتوا را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">درخواست‌های خدمات</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">سرنخ‌هایی که از فرم «ثبت درخواست پروژه» در صفحه‌های خدمات، درباره ما و صفحه اصلی ثبت شده‌اند.</p>

    <div class="mt-4 flex flex-col gap-2 sm:flex-row sm:items-center">
      <div class="relative w-full max-w-sm">
        <label for="lead-search" class="sr-only">جست‌وجو در درخواست‌ها</label>
        <Search :size="16" :stroke-width="1.75" class="pointer-events-none absolute end-3 top-1/2 -translate-y-1/2 text-ink-3" aria-hidden="true" />
        <input id="lead-search" v-model="search" type="search" class="input pe-9" placeholder="جست‌وجوی نام، شهر، شماره یا توضیحات…" />
      </div>
      <div class="w-full sm:w-48">
        <label for="lead-status" class="sr-only">وضعیت درخواست</label>
        <AnimatedDropdown id="lead-status" v-model="statusFilter" :options="statusOptions" block />
      </div>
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
      <div v-else class="overflow-x-auto">
        <table class="w-full min-w-[860px] text-sm">
          <thead class="bg-canvas text-xs text-ink-2">
            <tr>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">کد پیگیری</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">متقاضی</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">نوع خدمت</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">شهر / متراژ</th>
              <th scope="col" class="px-4 py-3 text-center font-medium">توضیحات</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">تاریخ ثبت</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">وضعیت</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id" class="border-t border-line align-middle">
              <td class="tabular whitespace-nowrap px-4 py-3 text-center font-bold text-ink">{{ item.tracking_code }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-center">
                <p class="font-medium text-ink">{{ item.user.full_name || '—' }}</p>
                <p class="tabular mt-0.5 text-xs text-ink-3" dir="ltr">{{ displayPhone(item.user.phone_number) }}</p>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-center text-ink">{{ item.service_type }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-center text-ink">
                {{ item.project_city }}
                <span class="tabular block text-xs text-ink-3">{{ formatQty(item.area_sqm) }} مترمربع</span>
              </td>
              <td class="max-w-xs px-4 py-3 text-center text-ink-2">
                <p class="mx-auto line-clamp-3 leading-6">{{ item.description || '—' }}</p>
              </td>
              <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink-2">{{ formatDate(item.created_at) }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-center">
                <div class="mx-auto w-36">
                  <AnimatedDropdown
                    :model-value="item.status"
                    :options="rowStatusOptions"
                    size="sm"
                    :disabled="updatingId === item.id"
                    :label="`تغییر وضعیت درخواست ${item.tracking_code}`"
                    block
                    @update:model-value="changeStatus(item, $event)"
                  />
                </div>
                <span class="badge mt-1.5" :class="TONE_CLASS[LEAD_STATUS[item.status].tone]">{{ LEAD_STATUS[item.status].label }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
