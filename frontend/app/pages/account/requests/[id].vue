<script setup lang="ts">
import { Loader2, Check, X, AlertCircle, BadgeCheck, MapPin, Clock3, FileText, MessageSquareText, ExternalLink, RefreshCw } from 'lucide-vue-next'
import type { ProjectRequest } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'
import { isMockMode } from '~/services/http'

usePageSeo({ title: 'جزئیات درخواست پروژه', description: 'مشاهده وضعیت درخواست و پیشنهاد پیمانکار در هنربتن', path: '/account/requests', noindex: true })

const route = useRoute()
const ui = useUiStore()

const requestId = computed(() => String(route.params.id))
const request = ref<ProjectRequest | null>(null)
const loading = ref(true)
const error = ref('')

async function load(silent = false) {
  if (!silent) loading.value = true
  error.value = ''
  try {
    request.value = await api.getProjectRequest(requestId.value)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت اطلاعات درخواست ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(() => void load())
watch(requestId, () => void load())

const deciding = ref(false)
const confirmDecision = ref<'SELECT' | 'REJECT' | null>(null)

async function decide(decision: 'SELECT' | 'REJECT') {
  if (!request.value) return
  deciding.value = true
  try {
    request.value = await api.decideProjectRequest(request.value.id, decision)
    confirmDecision.value = null
    ui.toast(decision === 'SELECT' ? 'پیشنهاد انتخاب شد؛ کارشناسان هنربتن برای هماهنگی با شما تماس می‌گیرند.' : 'پیشنهاد رد شد.', decision === 'SELECT' ? 'success' : 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
    await load(true)
  } finally {
    deciding.value = false
  }
}

const specialistAvatar = computed(() =>
  request.value?.specialist.avatar_key ? mediaUrl(request.value.specialist.avatar_key, '') : '',
)
const isMock = computed(() => isMockMode())

function fileLabel(fileKey: string, index: number): string {
  const part = fileKey.split('/').pop()
  return part && part.trim() ? part : `فایل پیوست ${toFaDigits(index + 1)}`
}
const canMockProposal = computed(
  () => isMock.value && !!request.value && ['SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED'].includes(request.value.status),
)

const mockForm = reactive({ price: '', duration: '', terms: '', notes: '' })
const mockError = ref('')
const mockSubmitting = ref(false)

async function submitMockProposal() {
  if (!request.value) return
  mockError.value = ''
  const price = parseNumberInput(mockForm.price)
  if (!Number.isFinite(price) || price <= 0) {
    mockError.value = 'قیمت پیشنهادی را به تومان وارد کنید.'
    return
  }
  if (!mockForm.duration.trim()) {
    mockError.value = 'مدت زمان اجرا را وارد کنید.'
    return
  }
  if (!mockForm.terms.trim()) {
    mockError.value = 'شرایط اجرا را وارد کنید.'
    return
  }
  mockSubmitting.value = true
  try {
    request.value = await api.mockSubmitProposal(request.value.id, {
      proposed_price: Math.round(price),
      estimated_duration: mockForm.duration.trim(),
      execution_terms: mockForm.terms.trim(),
      admin_notes: mockForm.notes.trim(),
    })
    mockForm.price = ''
    mockForm.duration = ''
    mockForm.terms = ''
    mockForm.notes = ''
    ui.toast('پیشنهاد پیمانکار (حالت نمایشی) ثبت شد.', 'success')
  } catch (e) {
    mockError.value = errorMessage(e)
  } finally {
    mockSubmitting.value = false
  }
}
</script>

<template>
  <div>
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'درخواست‌های پروژه', to: '/account/requests' }, { label: request?.tracking_code ?? requestId }]" />

    <SkeletonDetail v-if="loading" />

    <div v-else-if="error && !request" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <div class="mt-3 flex gap-2">
        <button type="button" class="btn btn-outline btn-sm" @click="load()">تلاش دوباره</button>
        <NuxtLink to="/account/requests" class="btn btn-ghost btn-sm">بازگشت به درخواست‌ها</NuxtLink>
      </div>
    </div>

    <template v-else-if="request">
      <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-3">
          <h1 class="tabular flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            درخواست {{ request.tracking_code }}
            <CopyButton :value="request.tracking_code" label="کپی کد پیگیری درخواست" />
          </h1>
          <span class="badge" :class="TONE_CLASS[PROJECT_STATUS[request.status].tone]">{{ PROJECT_STATUS[request.status].label }}</span>
        </div>
        <p class="text-[13px] text-ink-2">ثبت‌شده در {{ formatDateTime(request.created_at) }}</p>
      </div>

      <div class="mt-6 grid gap-6 lg:grid-cols-12">
        <div class="space-y-6 lg:col-span-7">
          <!-- Request info -->
          <section class="card p-5">
            <h2 class="text-base font-bold text-ink">اطلاعات درخواست</h2>
            <dl class="mt-3 grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
              <div>
                <dt class="text-xs text-ink-3">نوع عملیات</dt>
                <dd class="mt-0.5 font-medium text-ink">{{ request.operation_type }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">شهر پروژه</dt>
                <dd class="mt-0.5 font-medium text-ink">{{ request.project_city }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">نوع ملک</dt>
                <dd class="mt-0.5 font-medium text-ink">{{ request.property_type }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">متراژ</dt>
                <dd class="tabular mt-0.5 font-medium text-ink">{{ formatQty(request.area_sqm) }} مترمربع</dd>
              </div>
            </dl>
            <div v-if="request.description" class="mt-4 border-t border-line pt-4">
              <p class="text-xs text-ink-3">توضیحات</p>
              <p class="mt-1 text-sm leading-7 text-ink-2">{{ request.description }}</p>
            </div>
            <div v-if="request.attachment_urls?.length" class="mt-4 border-t border-line pt-4">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <p class="text-xs text-ink-3">فایل‌های پیوست (لینک موقت ۱۵ دقیقه‌ای)</p>
                <button type="button" class="inline-flex items-center gap-1 text-xs font-medium text-brand hover:text-brand-hover" @click="load(true)">
                  <RefreshCw :size="13" :stroke-width="1.75" aria-hidden="true" />
                  تازه‌سازی لینک‌ها
                </button>
              </div>
              <ul class="mt-2 space-y-1.5">
                <li v-for="(att, idx) in request.attachment_urls" :key="att.file_key">
                  <a
                    :href="att.url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="inline-flex items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1.5 text-[13px] font-medium text-brand transition-colors hover:border-brand hover:bg-brand-tint/50"
                  >
                    <FileText :size="15" :stroke-width="1.75" aria-hidden="true" />
                    <span class="truncate">{{ fileLabel(att.file_key, idx) }}</span>
                    <ExternalLink :size="13" :stroke-width="1.75" class="shrink-0" aria-hidden="true" />
                  </a>
                </li>
              </ul>
            </div>
            <p v-else-if="request.attachments.length" class="mt-3 flex items-center gap-1.5 text-[13px] text-ink-2">
              <FileText :size="16" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
              {{ toFaDigits(request.attachments.length) }} فایل پیوست شده است
            </p>
          </section>

          <!-- Proposal -->
          <section v-if="request.proposal" class="card p-5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h2 class="text-base font-bold text-ink">پیشنهاد پیمانکار</h2>
              <p class="text-xs text-ink-3">ثبت‌شده در {{ formatDateTime(request.proposal.updated_at || request.proposal.created_at) }}</p>
            </div>
            <dl class="mt-4 grid gap-4 rounded-xl bg-canvas px-4 py-4 sm:grid-cols-2">
              <div>
                <dt class="text-xs text-ink-3">قیمت پیشنهادی</dt>
                <dd class="tabular mt-1 text-xl font-extrabold text-ink">{{ formatToman(request.proposal.proposed_price) }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">مدت زمان تخمینی</dt>
                <dd class="mt-1 flex items-center gap-1.5 font-medium text-ink">
                  <Clock3 :size="16" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
                  {{ request.proposal.estimated_duration }}
                </dd>
              </div>
            </dl>
            <div class="mt-4">
              <p class="text-xs text-ink-3">شرایط اجرا</p>
              <p class="mt-1 whitespace-pre-line text-sm leading-7 text-ink-2">{{ request.proposal.execution_terms }}</p>
            </div>
            <div v-if="request.proposal.admin_notes" class="mt-3 flex items-start gap-2 rounded-lg border border-line bg-canvas/60 px-3.5 py-3 text-[13px] leading-6 text-ink-2">
              <MessageSquareText :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0 text-ink-3" aria-hidden="true" />
              <p><span class="font-medium text-ink">یادداشت کارشناس:</span> {{ request.proposal.admin_notes }}</p>
            </div>

            <!-- Decision -->
            <div v-if="request.status === 'PROPOSAL_RECEIVED'" class="mt-5 border-t border-line pt-4">
              <template v-if="!confirmDecision">
                <p class="text-sm leading-7 text-ink-2">این پیشنهاد را می‌پذیرید یا رد می‌کنید؟ تصمیم شما قطعی است و پس از آن قابل تغییر نیست.</p>
                <div class="mt-3 flex flex-wrap items-center gap-2.5">
                  <button type="button" class="btn btn-primary" :disabled="deciding" @click="confirmDecision = 'SELECT'">
                    <Check :size="17" :stroke-width="1.75" aria-hidden="true" />
                    انتخاب این پیشنهاد
                  </button>
                  <HoldConfirmButton
                    label="رد پیشنهاد (نگه دارید)"
                    busy-label="در حال رد..."
                    :loading="deciding"
                    size="md"
                    aria-label="رد پیشنهاد پیمانکار (نگه دارید)"
                    @confirm="decide('REJECT')"
                  >
                    <template #icon>
                      <X :size="16" :stroke-width="1.75" class="shrink-0" />
                    </template>
                  </HoldConfirmButton>
                </div>
              </template>
              <div v-else class="rounded-xl border border-brand bg-brand-tint/60 px-4 py-4">
                <p class="text-sm font-medium leading-7 text-ink">
                  از انتخاب این پیشنهاد مطمئن هستید؟
                </p>
                <div class="mt-3 flex flex-wrap gap-2.5">
                  <button type="button" class="btn btn-primary" :disabled="deciding" @click="decide('SELECT')">
                    <Loader2 v-if="deciding" :size="17" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                    بله، انتخاب کن
                  </button>
                  <button type="button" class="btn btn-ghost" :disabled="deciding" @click="confirmDecision = null">انصراف</button>
                </div>
              </div>
            </div>
            <div v-else-if="request.status === 'SELECTED'" class="mt-5 flex items-start gap-2 rounded-lg border border-success-line bg-success-bg px-3.5 py-3 text-[13px] leading-6 text-success">
              <Check :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
              <p>این پیشنهاد را پذیرفته‌اید. کارشناسان هنربتن برای هماهنگی مراحل بعدی با شما تماس می‌گیرند.</p>
            </div>
            <div v-else-if="request.status === 'REJECTED_BY_EMPLOYER'" class="mt-5 flex items-start gap-2 rounded-lg border border-line bg-canvas px-3.5 py-3 text-[13px] leading-6 text-ink-2">
              <X :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
              <p>این پیشنهاد را نپذیرفتید. می‌توانید درخواست جدیدی برای همان متخصص ثبت کنید.</p>
            </div>
          </section>

          <section v-else class="card p-5">
            <h2 class="text-base font-bold text-ink">در انتظار پیشنهاد</h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">درخواست شما به دست کارشناسان هنربتن رسیده است. پس از بررسی جزئیات پروژه، پیشنهاد پیمانکار در همین صفحه نمایش داده می‌شود.</p>
            <div v-if="request.status === 'CANCELLED' || request.status === 'REJECTED_BY_EMPLOYER' || request.status === 'SELECTED'" class="mt-3 flex items-start gap-2 rounded-lg border border-line bg-canvas px-3.5 py-3 text-[13px] leading-6 text-ink-2">
              <AlertCircle :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
              <p>برای این درخواست پیشنهادی ثبت نشده است.</p>
            </div>
          </section>

          <!-- Mock-only: admin proposal simulation -->
          <details v-if="canMockProposal" class="card p-5">
            <summary class="cursor-pointer list-none text-sm font-bold text-ink">شبیه‌سازی ارسال پیشنهاد پیمانکار (فقط حالت نمایشی)</summary>
            <p class="mt-2 text-[13px] leading-6 text-ink-2">در نسخه واقعی، کارشناس هنربتن پیشنهاد مجری را از پنل مدیریت ثبت می‌کند. این فرم فقط برای آزمودن مسیر «پیشنهاد → انتخاب یا رد» است.</p>
            <form class="mt-4 space-y-4" novalidate @submit.prevent="submitMockProposal">
              <div class="grid gap-4 sm:grid-cols-2">
                <div>
                  <label for="mock-proposal-price" class="label">قیمت پیشنهادی (تومان)</label>
                  <input id="mock-proposal-price" v-model="mockForm.price" type="text" inputmode="numeric" dir="ltr" class="input input-ltr tabular" placeholder="مثلاً 240000000" />
                </div>
                <div>
                  <label for="mock-proposal-duration" class="label">مدت زمان تخمینی</label>
                  <input id="mock-proposal-duration" v-model="mockForm.duration" type="text" class="input" placeholder="مثلاً ۳ ماه" />
                </div>
              </div>
              <div>
                <label for="mock-proposal-terms" class="label">شرایط اجرا</label>
                <textarea id="mock-proposal-terms" v-model="mockForm.terms" rows="3" class="input" placeholder="شرح مراحل اجرا، مصالح و شرایط پرداخت" />
              </div>
              <div>
                <label for="mock-proposal-notes" class="label">یادداشت کارشناس <span class="font-normal text-ink-3">(اختیاری)</span></label>
                <input id="mock-proposal-notes" v-model="mockForm.notes" type="text" class="input" />
              </div>
              <p v-if="mockError" class="field-error" role="alert">{{ mockError }}</p>
              <button type="submit" class="btn btn-dark" :disabled="mockSubmitting">
                <Loader2 v-if="mockSubmitting" :size="17" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                ثبت پیشنهاد
              </button>
            </form>
          </details>
        </div>

        <!-- Specialist -->
        <aside class="lg:col-span-5">
          <div class="card p-5 lg:sticky lg:top-24">
            <h2 class="text-base font-bold text-ink">متخصص انتخاب‌شده</h2>
            <div class="mt-4 flex items-start gap-3">
              <span v-if="specialistAvatar" class="block h-12 w-12 shrink-0 overflow-hidden rounded-full border border-line bg-canvas">
                <SmartImage
                  :src="specialistAvatar"
                  :alt="request.specialist.full_name"
                  :width="800"
                  :height="800"
                  loading="lazy"
                  :fallback-src="specialistAvatar"
                  img-class="h-full w-full object-cover"
                />
              </span>
              <span v-else class="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-brand-tint text-base font-bold text-brand" aria-hidden="true">
                {{ specialistInitials(request.specialist.full_name) }}
              </span>
              <div class="min-w-0">
                <p class="flex flex-wrap items-center gap-2 text-[15px] font-bold text-ink">
                  {{ request.specialist.full_name }}
                  <span class="badge border border-[#C9DDE8] bg-brand-tint text-brand">
                    <BadgeCheck :size="13" :stroke-width="1.75" aria-hidden="true" />
                    تأییدشده
                  </span>
                </p>
                <p class="mt-1 text-[13px] text-ink-2">{{ SPECIALIST_TYPE_LABEL[request.specialist.specialist_type] }} — {{ toFaDigits(request.specialist.experience_years) }} سال سابقه</p>
              </div>
            </div>
            <p class="mt-3 text-[13px] leading-7 text-ink-2">{{ request.specialist.bio }}</p>
            <div class="mt-3 flex flex-wrap gap-1.5">
              <span v-for="tag in request.specialist.specialty_tags" :key="tag" class="badge bg-muted text-ink-2">{{ tag }}</span>
            </div>
            <p class="mt-3 flex flex-wrap items-center gap-1.5 text-[13px] text-ink-2">
              <MapPin :size="15" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
              {{ request.specialist.operating_cities.join('، ') }}
            </p>
            <NuxtLink :to="`/specialists/${request.specialist.slug}`" class="btn btn-outline btn-sm mt-4">مشاهده پروفایل متخصص</NuxtLink>
            <p class="mt-4 border-t border-line pt-3 text-xs leading-5 text-ink-3">اطلاعات تماس متخصص از طریق کارشناسان هنربتن و پس از تأیید درخواست در اختیار شما قرار می‌گیرد.</p>
          </div>
        </aside>
      </div>
    </template>
  </div>
</template>
