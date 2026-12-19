<script setup lang="ts">
import { Search } from 'lucide-vue-next'
import type { AuditLog } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'گزارش رخدادها', description: 'تاریخچه عملیات مدیریتی ثبت‌شده در پنل مدیریت هنربتن', path: '/admin/audit-logs', noindex: true })

const { can } = useAdmin()

const items = ref<AuditLog[]>([])
const loading = ref(true)
const error = ref('')
const search = ref('')
const selected = ref<AuditLog | null>(null)

async function load() {
  if (!can('audit_logs.view')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    items.value = await adminApi.adminGetAuditLogs()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت گزارش رخدادها ناموفق بود.')
  } finally {
    loading.value = false
  }
}
onMounted(load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return items.value
  return items.value.filter((log) =>
    [log.action, log.entity_type, log.actor_phone, log.entity_id]
      .join(' ')
      .toLowerCase()
      .includes(q),
  )
})
</script>

<template>
  <div v-if="!can('audit_logs.view')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده گزارش رخدادها را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">گزارش رخدادها</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">تاریخچه تغییرات ثبت‌شده توسط کارکنان در بخش‌های مختلف پنل مدیریت.</p>

    <div class="relative mt-4 max-w-sm">
      <label for="audit-search" class="sr-only">جست‌وجو در رخدادها</label>
      <Search :size="16" :stroke-width="1.75" class="pointer-events-none absolute end-3 top-1/2 -translate-y-1/2 text-ink-3" aria-hidden="true" />
      <input id="audit-search" v-model="search" type="search" class="input pe-9" placeholder="عملیات، نوع موجودیت یا شماره کاربر…" />
    </div>

    <div class="card mt-4 overflow-hidden">
      <div v-if="loading" class="space-y-3 p-5" aria-hidden="true">
        <div v-for="n in 5" :key="n" class="h-9 rounded skeleton-shimmer" />
      </div>
      <div v-else-if="error" class="p-5">
        <p class="text-sm text-danger" role="alert">{{ error }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
      </div>
      <p v-else-if="!filtered.length" class="p-8 text-center text-sm text-ink-2">رخدادی با این مشخصات ثبت نشده است.</p>
      <div v-else class="overflow-x-auto">
        <table class="w-full min-w-[760px] text-sm">
          <thead class="bg-canvas text-xs text-ink-2">
            <tr>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">زمان</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">کاربر</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">عملیات</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">موجودیت</th>
              <th scope="col" class="px-4 py-3 text-center font-medium">جزئیات</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in filtered" :key="log.id" class="border-t border-line align-middle">
              <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink-2">{{ formatDateTime(log.created_at) }}</td>
              <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink" dir="ltr">{{ displayPhone(log.actor_phone) }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-center font-medium text-ink" dir="ltr">{{ log.action }}</td>
              <td class="px-4 py-3 text-center text-ink-2">
                <span dir="ltr">{{ log.entity_type }}</span>
                <span class="tabular block text-xs text-ink-3" dir="ltr">{{ log.entity_id }}</span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-center">
                <button type="button" class="btn btn-ghost btn-sm" @click="selected = log">مشاهده تغییرات</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <BaseModal :open="!!selected" title="جزئیات رخداد" size="xl" @close="selected = null">
      <div v-if="selected" class="space-y-3 text-sm">
        <dl class="grid gap-3 sm:grid-cols-3">
          <div><dt class="text-xs text-ink-2">عملیات</dt><dd class="mt-0.5 font-medium text-ink" dir="ltr">{{ selected.action }}</dd></div>
          <div><dt class="text-xs text-ink-2">زمان</dt><dd class="tabular mt-0.5 text-ink">{{ formatDateTime(selected.created_at) }}</dd></div>
          <div><dt class="text-xs text-ink-2">کاربر</dt><dd class="tabular mt-0.5 text-ink" dir="ltr">{{ displayPhone(selected.actor_phone) }}</dd></div>
          <div><dt class="text-xs text-ink-2">نشانی IP</dt><dd class="tabular mt-0.5 text-ink" dir="ltr">{{ selected.ip_address ?? '—' }}</dd></div>
          <div><dt class="text-xs text-ink-2">نوع موجودیت</dt><dd class="mt-0.5 text-ink" dir="ltr">{{ selected.entity_type }}</dd></div>
          <div><dt class="text-xs text-ink-2">شناسه موجودیت</dt><dd class="tabular mt-0.5 break-all text-ink" dir="ltr">{{ selected.entity_id }}</dd></div>
        </dl>
        <div>
          <p class="text-xs text-ink-2">تغییرات ثبت‌شده</p>
          <pre class="mt-1.5 max-h-[55svh] overflow-auto rounded-xl bg-canvas p-3 text-xs leading-6" dir="ltr">{{ prettyJson(selected.changes) }}</pre>
        </div>
      </div>
      <template #footer>
        <div class="flex justify-end">
          <button type="button" class="btn btn-outline btn-sm" @click="selected = null">بستن</button>
        </div>
      </template>
    </BaseModal>
  </div>
</template>
