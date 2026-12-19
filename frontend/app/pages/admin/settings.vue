<script setup lang="ts">
import type { SystemSetting } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'تنظیمات سیستم', description: 'تنظیمات عمومی استعلام، بیعانه و سقف درخواست‌های متخصصان', path: '/admin/settings', noindex: true })

const { can } = useAdmin()
const ui = useUiStore()

const settings = ref<SystemSetting | null>(null)
const loading = ref(true)
const loadError = ref('')
const form = reactive({ default_quote_validity_hours: '', deposit_percentage: '', max_active_specialist_requests_per_user: '', contract_template_html: '' })
const saving = ref(false)
const formError = ref('')

function fill(data: SystemSetting) {
  settings.value = data
  form.default_quote_validity_hours = String(data.default_quote_validity_hours)
  form.deposit_percentage = String(data.deposit_percentage)
  form.max_active_specialist_requests_per_user = String(data.max_active_specialist_requests_per_user)
  form.contract_template_html = data.contract_template_html ?? ''
}

async function load() {
  if (!can('specialists.manage')) {
    loading.value = false
    return
  }
  loading.value = true
  loadError.value = ''
  try {
    fill(await adminApi.adminGetSystemSettings())
  } catch (e) {
    loadError.value = errorMessage(e, 'دریافت تنظیمات ناموفق بود.')
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function save() {
  formError.value = ''
  const hours = Number(form.default_quote_validity_hours)
  if (!Number.isFinite(hours) || hours < 1 || !Number.isInteger(hours)) {
    formError.value = 'مدت اعتبار پیش‌فرض استعلام باید عدد صحیح حداقل ۱ باشد.'
    return
  }
  const pct = String(form.deposit_percentage).trim()
  if (!pct || !Number.isFinite(Number(pct)) || Number(pct) < 0) {
    formError.value = 'درصد بیعانه معتبر نیست.'
    return
  }
  const cap = Number(form.max_active_specialist_requests_per_user)
  if (!Number.isFinite(cap) || cap < 1 || !Number.isInteger(cap)) {
    formError.value = 'سقف درخواست‌های فعال باید عدد صحیح حداقل ۱ باشد.'
    return
  }
  saving.value = true
  try {
    const updated = await adminApi.adminUpdateSystemSettings({
      default_quote_validity_hours: hours,
      deposit_percentage: pct,
      max_active_specialist_requests_per_user: cap,
      contract_template_html: form.contract_template_html,
    })
    fill(updated)
    ui.toast('تنظیمات ذخیره شد.')
  } catch (e) {
    formError.value = errorMessage(e, 'ذخیره تنظیمات ناموفق بود.')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div v-if="!can('specialists.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و تغییر تنظیمات سیستم را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">تنظیمات سیستم</h1>
    <p class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">تنظیمات عمومی که در فرایند استعلام قیمت، قرارداد و درخواست‌های متخصصان اعمال می‌شوند.</p>

    <div v-if="loading" class="mt-5 space-y-3" aria-hidden="true">
      <div class="h-14 rounded-xl skeleton-shimmer" />
      <div class="h-14 rounded-xl skeleton-shimmer" />
      <div class="h-40 rounded-xl skeleton-shimmer" />
    </div>
    <div v-else-if="loadError" class="card mt-4 p-5">
      <p class="text-sm text-danger" role="alert">{{ loadError }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <form v-else class="card mt-5 grid gap-4 p-5 sm:grid-cols-2" novalidate @submit.prevent="save">
      <div>
        <label for="setting-quote-hours" class="label">مدت اعتبار پیش‌فرض قیمت استعلام (ساعت) <span aria-hidden="true">*</span></label>
        <input id="setting-quote-hours" v-model="form.default_quote_validity_hours" type="number" min="1" class="input input-ltr" dir="ltr" />
        <p class="mt-1 text-xs leading-6 text-ink-3">اگر کارشناس هنگام اعلام قیمت مدت اعتباری وارد نکند، این مقدار استفاده می‌شود.</p>
      </div>
      <div>
        <label for="setting-deposit" class="label">درصد بیعانه آنلاین <span aria-hidden="true">*</span></label>
        <input id="setting-deposit" v-model="form.deposit_percentage" type="text" inputmode="decimal" class="input input-ltr" dir="ltr" />
        <p class="mt-1 text-xs leading-6 text-ink-3">مقدار پیش‌فرض ۵ درصد مبلغ قرارداد است.</p>
      </div>
      <div class="sm:col-span-2">
        <label for="setting-cap" class="label">سقف درخواست‌های فعال هر کاربر برای متخصصان <span aria-hidden="true">*</span></label>
        <input id="setting-cap" v-model="form.max_active_specialist_requests_per_user" type="number" min="1" class="input input-ltr max-w-xs" dir="ltr" />
        <p class="mt-1 text-xs leading-6 text-ink-3">درخواست‌های فعال هر مشتری در مجموع نمی‌تواند از این تعداد بیشتر شود.</p>
      </div>
      <div class="sm:col-span-2">
        <label for="setting-contract" class="label">قالب HTML قرارداد</label>
        <textarea id="setting-contract" v-model="form.contract_template_html" class="input min-h-48 font-mono text-xs" rows="10" dir="ltr" />
        <p class="mt-1 text-xs leading-6 text-ink-3">در صورت خالی بودن، قالب پیش‌فرض موتور قرارداد استفاده می‌شود.</p>
      </div>
      <p v-if="formError" class="text-sm text-danger sm:col-span-2" role="alert">{{ formError }}</p>
      <div class="flex flex-wrap items-center gap-3 sm:col-span-2">
        <button type="submit" class="btn btn-primary btn-sm" :disabled="saving">{{ saving ? 'در حال ذخیره…' : 'ذخیره تنظیمات' }}</button>
        <span v-if="settings" class="tabular text-xs text-ink-3">آخرین به‌روزرسانی: {{ formatDateTime(settings.updated_at) }}</span>
      </div>
    </form>
  </div>
</template>
