<script setup lang="ts">
import { ChevronRight, Paperclip } from 'lucide-vue-next'
import type { AdminProjectRequest } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'جزئیات درخواست پروژه', description: 'بررسی درخواست پروژه و ثبت پیشنهاد اجرا', path: '/admin/specialists/requests', noindex: true })

const { can } = useAdmin()
const route = useRoute()
const ui = useUiStore()
const id = computed(() => String(route.params.id ?? ''))

const item = ref<AdminProjectRequest | null>(null)
const loading = ref(true)
const error = ref('')
const busy = ref(false)
const confirmCancel = ref(false)

const proposalForm = reactive({ proposed_price: '', estimated_duration: '', execution_terms: '', admin_notes: '' })
const proposalError = ref('')
const savingProposal = ref(false)

async function load() {
  if (!can('specialists.manage')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    const data = await adminApi.adminGetProjectRequest(id.value)
    item.value = data
    if (data.proposal) {
      proposalForm.proposed_price = String(data.proposal.proposed_price)
      proposalForm.estimated_duration = data.proposal.estimated_duration
      proposalForm.execution_terms = data.proposal.execution_terms
      proposalForm.admin_notes = data.proposal.admin_notes ?? ''
    }
  } catch (e) {
    error.value = errorMessage(e, 'دریافت درخواست ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(load)

const canEditProposal = computed(() => item.value?.status === 'SUBMITTED' || item.value?.status === 'UNDER_REVIEW' || item.value?.status === 'PROPOSAL_RECEIVED')

async function saveProposal() {
  proposalError.value = ''
  const price = Number(proposalForm.proposed_price)
  if (!Number.isFinite(price) || price <= 0) {
    proposalError.value = 'قیمت پیشنهادی باید عددی مثبت (تومان) باشد.'
    return
  }
  if (!proposalForm.estimated_duration.trim()) {
    proposalError.value = 'مدت زمان اجرا را وارد کنید.'
    return
  }
  if (!proposalForm.execution_terms.trim()) {
    proposalError.value = 'شرایط اجرا را وارد کنید.'
    return
  }
  savingProposal.value = true
  try {
    await adminApi.adminSubmitProposal(id.value, {
      proposed_price: Math.round(price),
      estimated_duration: proposalForm.estimated_duration.trim(),
      execution_terms: proposalForm.execution_terms.trim(),
      admin_notes: proposalForm.admin_notes.trim(),
    })
    ui.toast(item.value?.proposal ? 'پیشنهاد به‌روزرسانی شد.' : 'پیشنهاد اجرا ثبت شد.')
    await load()
  } catch (e) {
    proposalError.value = errorMessage(e, 'ثبت پیشنهاد ناموفق بود.')
  } finally {
    savingProposal.value = false
  }
}

async function changeStatus(status: 'UNDER_REVIEW' | 'CANCELLED') {
  busy.value = true
  try {
    item.value = await adminApi.adminSetProjectRequestStatus(id.value, status)
    confirmCancel.value = false
    ui.toast(status === 'UNDER_REVIEW' ? 'درخواست در حال بررسی قرار گرفت.' : 'درخواست لغو شد.')
  } catch (e) {
    ui.toast(errorMessage(e, 'تغییر وضعیت ناموفق بود.'), 'error')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div v-if="!can('specialists.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت متخصصان را ندارید.</div>
  <div v-else>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <NuxtLink to="/admin/specialists/requests" class="inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brand-hover">
        <ChevronRight :size="16" :stroke-width="1.75" aria-hidden="true" />
        بازگشت به فهرست درخواست‌ها
      </NuxtLink>
      <RefreshButton :refresh="load" />
    </div>

    <div v-if="loading" class="mt-4 space-y-3" aria-hidden="true">
      <div class="h-24 rounded-xl skeleton-shimmer" />
      <div class="h-48 rounded-xl skeleton-shimmer" />
    </div>
    <div v-else-if="error" class="card mt-4 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <template v-else-if="item">
      <div class="mt-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 class="flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            درخواست <span class="tabular">{{ item.tracking_code }}</span>
            <CopyButton :value="item.tracking_code" label="کپی کد پیگیری درخواست" />
          </h1>
          <p class="mt-1.5 text-sm text-ink-2">ثبت‌شده در {{ formatDateTime(item.created_at) }} — آخرین به‌روزرسانی {{ formatDateTime(item.updated_at) }}</p>
        </div>
        <span class="badge" :class="TONE_CLASS[PROJECT_STATUS[item.status].tone]">{{ PROJECT_STATUS[item.status].label }}</span>
      </div>

      <div v-if="item.status === 'SUBMITTED'" class="card mt-4 flex flex-wrap items-center gap-2 p-4">
        <button type="button" class="btn btn-primary btn-sm" :disabled="busy" @click="changeStatus('UNDER_REVIEW')">شروع بررسی</button>
        <template v-if="confirmCancel">
          <span class="text-sm text-ink-2">درخواست لغو شود؟</span>
          <button type="button" class="btn btn-danger-ghost btn-sm" :disabled="busy" @click="changeStatus('CANCELLED')">بله، لغو شود</button>
          <button type="button" class="btn btn-outline btn-sm" @click="confirmCancel = false">انصراف</button>
        </template>
        <button v-else type="button" class="btn btn-outline btn-sm" :disabled="busy" @click="confirmCancel = true">لغو درخواست</button>
      </div>

      <div class="mt-5 grid gap-4 lg:grid-cols-2">
        <section class="card p-5">
          <h2 class="text-base font-bold text-ink">مشخصات پروژه</h2>
          <dl class="mt-3 space-y-2 text-sm">
            <div class="flex justify-between gap-4"><dt class="text-ink-2">شهر پروژه</dt><dd class="font-medium text-ink">{{ item.project_city }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">نوع ملک</dt><dd class="font-medium text-ink">{{ item.property_type }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">نوع عملیات</dt><dd class="font-medium text-ink">{{ item.operation_type }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">متراژ</dt><dd class="tabular font-medium text-ink">{{ formatQty(item.area_sqm) }} مترمربع</dd></div>
          </dl>
          <p v-if="item.description" class="mt-3 border-t border-line pt-3 text-sm leading-7 text-ink-2">{{ item.description }}</p>
          <div v-if="item.attachment_urls.length" class="mt-3 border-t border-line pt-3">
            <p class="flex items-center gap-1.5 text-xs font-medium text-ink-2"><Paperclip :size="14" :stroke-width="1.75" aria-hidden="true" />پیوست‌ها</p>
            <ul class="mt-2 space-y-1.5">
              <li v-for="a in item.attachment_urls" :key="a.file_key">
                <a :href="a.url" target="_blank" rel="noopener noreferrer" class="text-sm font-medium text-brand hover:text-brand-hover">مشاهده پیوست</a>
              </li>
            </ul>
            <p class="mt-1.5 text-xs text-ink-3">نشانی پیوست‌ها موقت است؛ در صورت منقضی شدن، صفحه را دوباره بارگذاری کنید.</p>
          </div>
        </section>

        <section class="card p-5">
          <h2 class="text-base font-bold text-ink">متقاضی و متخصص</h2>
          <dl class="mt-3 space-y-2 text-sm">
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">متقاضی</dt>
              <dd class="text-end font-medium text-ink">{{ item.employer.full_name || '—' }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">شماره تماس متقاضی</dt>
              <dd class="tabular font-medium text-ink" dir="ltr">{{ displayPhone(item.employer.phone_number) }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">متخصص</dt>
              <dd class="text-end font-medium text-ink">{{ item.specialist.full_name }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">نوع متخصص</dt>
              <dd class="font-medium text-ink">{{ SPECIALIST_TYPE_LABEL[item.specialist.specialist_type] }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">تخصص‌ها</dt>
              <dd class="text-end font-medium text-ink">{{ item.specialist.categories.map((c) => c.name).join('، ') || '—' }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">شهرهای فعالیت متخصص</dt>
              <dd class="text-end font-medium text-ink">{{ item.specialist.operating_cities.join('، ') || '—' }}</dd>
            </div>
            <div class="flex justify-between gap-4">
              <dt class="text-ink-2">تلفن داخلی متخصص</dt>
              <dd class="tabular font-medium text-ink" dir="ltr">{{ item.specialist.internal_phone ? displayPhone(item.specialist.internal_phone) : '—' }}</dd>
            </div>
          </dl>
        </section>
      </div>

      <section class="card mt-4 p-5">
        <h2 class="text-base font-bold text-ink">{{ item.proposal ? 'پیشنهاد اجرا' : 'ثبت پیشنهاد اجرا' }}</h2>
        <p v-if="item.proposal" class="mt-1 text-xs text-ink-3">
          ثبت‌شده در {{ formatDateTime(item.proposal.created_at) }} — آخرین ویرایش {{ formatDateTime(item.proposal.updated_at) }}
        </p>

        <div v-if="item.proposal && !canEditProposal" class="mt-4 rounded-xl bg-canvas p-4 text-sm leading-7">
          <dl class="space-y-2">
            <div class="flex justify-between gap-4"><dt class="text-ink-2">قیمت پیشنهادی</dt><dd class="tabular font-bold text-ink">{{ formatToman(item.proposal.proposed_price) }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">مدت اجرا</dt><dd class="font-medium text-ink">{{ item.proposal.estimated_duration }}</dd></div>
            <div><dt class="text-ink-2">شرایط اجرا</dt><dd class="mt-1 whitespace-pre-line text-ink">{{ item.proposal.execution_terms }}</dd></div>
            <div v-if="item.proposal.admin_notes"><dt class="text-ink-2">یادداشت مدیر</dt><dd class="mt-1 whitespace-pre-line text-ink">{{ item.proposal.admin_notes }}</dd></div>
          </dl>
        </div>

        <form v-else-if="canEditProposal" class="mt-4 grid gap-4 sm:grid-cols-2" novalidate @submit.prevent="saveProposal">
          <div>
            <label for="proposal-price" class="label">قیمت پیشنهادی (تومان) <span aria-hidden="true">*</span></label>
            <input id="proposal-price" v-model="proposalForm.proposed_price" class="input input-ltr" type="number" min="1" dir="ltr" />
          </div>
          <div>
            <label for="proposal-duration" class="label">مدت زمان اجرا <span aria-hidden="true">*</span></label>
            <input id="proposal-duration" v-model="proposalForm.estimated_duration" class="input" type="text" placeholder="مثلاً ۴۵ روز کاری" />
          </div>
          <div class="sm:col-span-2">
            <label for="proposal-terms" class="label">شرایط اجرا <span aria-hidden="true">*</span></label>
            <textarea id="proposal-terms" v-model="proposalForm.execution_terms" class="input" rows="4" />
          </div>
          <div class="sm:col-span-2">
            <label for="proposal-notes" class="label">یادداشت مدیر</label>
            <textarea id="proposal-notes" v-model="proposalForm.admin_notes" class="input" rows="2" />
          </div>
          <p v-if="proposalError" class="text-sm text-danger sm:col-span-2" role="alert">{{ proposalError }}</p>
          <div class="sm:col-span-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="savingProposal">
              {{ savingProposal ? 'در حال ذخیره…' : item.proposal ? 'ذخیره تغییرات پیشنهاد' : 'ثبت پیشنهاد اجرا' }}
            </button>
          </div>
        </form>

        <p v-else class="mt-3 text-sm text-ink-2">برای این درخواست امکان ثبت یا ویرایش پیشنهاد وجود ندارد.</p>
      </section>
    </template>
  </div>
</template>
