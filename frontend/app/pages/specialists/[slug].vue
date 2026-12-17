<script setup lang="ts">
import { BadgeCheck, MapPin, Loader2, Upload, X, FileText, CheckCircle2, UserRound, Info } from 'lucide-vue-next'
import type { ProjectRequest, PublicSpecialistDetail } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage, isApiError } from '~/services/errors'
import { site } from '~/config/site'

const route = useRoute()
const ui = useUiStore()
const auth = useAuthStore()

const slug = computed(() => String(route.params.slug))
const { data: specialistData, error, pending } = await useAsyncData(`specialist-${slug.value}`, () => api.getSpecialist(slug.value), {
  lazy: import.meta.client,
})

const notFoundError = () => createError({ statusCode: 404, statusMessage: 'متخصص مورد نظر پیدا نشد.', fatal: true })
// On client lazy data settles after mount; the watcher below handles 404 there.
if (import.meta.server && (error.value || !specialistData.value)) throw notFoundError()
watch([pending, error, specialistData], ([p, e, d]) => {
  if (!p && (e || !d)) showError(notFoundError())
})

const specialist = computed(() => specialistData.value as PublicSpecialistDetail | undefined)

usePageSeo({
  title: () =>
    specialist.value ? `${specialist.value.full_name} — ${SPECIALIST_TYPE_LABEL[specialist.value.specialist_type]}` : '',
  description: () => specialist.value?.bio.slice(0, 155) ?? '',
  path: () => `/specialists/${specialist.value?.slug ?? slug.value}`,
})

// Existing active request for the logged-in user
const existingActive = ref<ProjectRequest | null>(null)
async function checkExisting() {
  const current = specialist.value
  if (!auth.isAuthenticated || !current) {
    existingActive.value = null
    return
  }
  try {
    const list = await api.getProjectRequests()
    existingActive.value =
      list.find(
        (r) => r.specialist.id === current.id && ['SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED'].includes(r.status),
      ) ?? null
  } catch {
    existingActive.value = null
  }
}

onMounted(() => {
  void checkExisting()
  if (route.query.request === '1') {
    nextTick(() => document.getElementById('request-form')?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }
})
watch(specialist, (current) => {
  if (current) void checkExisting()
})
watch(
  () => auth.isAuthenticated,
  () => void checkExisting(),
)

interface AttachmentItem {
  name: string
  key: string | null
  uploading: boolean
  error?: string
}

const form = reactive({
  full_name: '',
  phone_number: '',
  project_city: '',
  property_type: '',
  operation_type: '',
  area_sqm: '',
  description: '',
})
const errors = reactive<Record<string, string>>({})
const attachments = ref<AttachmentItem[]>([])
const submitting = ref(false)
const submitError = ref('')
const submitted = ref<ProjectRequest | null>(null)

const uploading = computed(() => attachments.value.some((a) => a.uploading))

async function onFilesSelected(e: Event) {
  const input = e.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  for (const file of files) {
    if (attachments.value.length >= 10) {
      ui.toast('حداکثر ۱۰ فایل قابل پیوست است.', 'error')
      break
    }
    if (file.size > 5 * 1024 * 1024) {
      ui.toast(`حجم «${file.name}» بیشتر از ۵ مگابایت است.`, 'error')
      continue
    }
    const target: AttachmentItem = reactive({ name: file.name, key: null, uploading: true })
    attachments.value.push(target)
    try {
      const res = await api.uploadProjectAttachment(file)
      target.key = res.file_key
    } catch (err) {
      target.error = errorMessage(err, 'بارگذاری ناموفق بود')
      ui.toast(`بارگذاری «${file.name}» ناموفق بود.`, 'error')
    } finally {
      target.uploading = false
    }
  }
}

function removeAttachment(index: number) {
  attachments.value.splice(index, 1)
}

async function submit() {
  submitError.value = ''
  for (const k of Object.keys(errors)) delete errors[k]

  if (!auth.isAuthenticated) {
    if (form.full_name.trim().length < 3) errors.full_name = 'نام و نام خانوادگی را کامل وارد کنید.'
    if (!isValidIranMobile(form.phone_number)) errors.phone_number = 'شماره موبایل معتبر وارد کنید. نمونه: ۰۹۱۲۱۲۳۴۵۶۷'
  }
  if (!form.project_city) errors.project_city = 'شهر پروژه را انتخاب کنید.'
  if (!form.property_type) errors.property_type = 'نوع ملک را انتخاب کنید.'
  if (!form.operation_type) errors.operation_type = 'نوع عملیات را انتخاب کنید.'
  const area = parseNumberInput(form.area_sqm)
  if (!Number.isFinite(area) || area <= 0) errors.area_sqm = 'متراژ پروژه را به مترمربع وارد کنید.'

  if (attachments.value.some((a) => a.uploading)) {
    submitError.value = 'تا پایان بارگذاری فایل‌ها صبر کنید.'
    return
  }
  if (Object.keys(errors).length) {
    document.querySelector<HTMLElement>('#request-form [aria-invalid="true"]')?.focus()
    return
  }

  const current = specialist.value
  if (!current) return
  submitting.value = true
  try {
    const res = await api.submitProjectRequest({
      specialist_id: current.id,
      project_city: form.project_city,
      property_type: form.property_type,
      operation_type: form.operation_type,
      area_sqm: String(area),
      description: form.description.trim() || undefined,
      attachments: attachments.value.filter((a) => a.key).map((a) => a.key as string),
      full_name: auth.isAuthenticated ? undefined : form.full_name.trim(),
      phone_number: auth.isAuthenticated ? undefined : normalizePhoneInput(form.phone_number),
    })
    submitted.value = (Array.isArray(res) ? res[0] : res) ?? null
    ui.toast('درخواست همکاری ثبت شد.', 'success')
  } catch (e) {
    if (isApiError(e) && (e.code === 'CONFLICT' || e.code === 'RATE_LIMITED')) submitError.value = e.message
    else submitError.value = errorMessage(e, 'ثبت درخواست ناموفق بود.')
    if (isApiError(e) && e.code === 'CONFLICT') void checkExisting()
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  submitted.value = null
  form.description = ''
  form.area_sqm = ''
  attachments.value = []
  submitError.value = ''
}

function followUp() {
  const id = submitted.value?.id
  if (!id) return
  if (auth.isAuthenticated) void navigateTo(`/account/requests/${id}`)
  else
    ui.openAuth(() => {
      void navigateTo(`/account/requests/${id}`)
    })
}

const cityDropdownOptions = site.cities.map((c) => ({ value: c, label: c }))
const propertyDropdownOptions = site.propertyTypes.map((t) => ({ value: t, label: t }))
const operationDropdownOptions = site.operationTypes.map((t) => ({ value: t, label: t }))

const breadcrumbItems = computed(() => {
  const items: { label: string; to?: string }[] = [
    { label: 'خانه', to: '/' },
    { label: 'پیمانکاران و مهندسان', to: '/specialists' },
  ]
  if (specialist.value) items.push({ label: specialist.value.full_name })
  return items
})
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="breadcrumbItems" />

    <template v-if="specialist">
    <div class="mt-5 grid gap-8 lg:grid-cols-12">
      <!-- Profile -->
      <div class="space-y-6 lg:col-span-7">
        <section class="card p-5 sm:p-6">
          <div class="flex flex-wrap items-start gap-4">
            <span v-if="specialist.avatar_key" class="block h-16 w-16 shrink-0 overflow-hidden rounded-full border border-line bg-canvas">
              <SmartImage
                :src="mediaUrl(specialist.avatar_key, '')"
                :alt="specialist.full_name"
                :width="800"
                :height="800"
                loading="eager"
                :fallback-src="mediaUrl(specialist.avatar_key, '')"
                img-class="h-full w-full object-cover"
              />
            </span>
            <span v-else class="grid h-16 w-16 shrink-0 place-items-center rounded-full bg-brand-tint text-xl font-bold text-brand" aria-hidden="true">
              {{ specialistInitials(specialist.full_name) }}
            </span>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2">
                <h1 class="text-xl font-bold text-ink sm:text-2xl">{{ specialist.full_name }}</h1>
                <span class="badge border border-[#C9DDE8] bg-brand-tint text-brand">
                  <BadgeCheck :size="13" :stroke-width="1.75" aria-hidden="true" />
                  تأییدشده
                </span>
              </div>
              <p class="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-ink-2">
                <span>{{ SPECIALIST_TYPE_LABEL[specialist.specialist_type] }}</span>
                <span class="tabular">{{ toFaDigits(specialist.experience_years) }} سال سابقه</span>
              </p>
              <div class="mt-3 flex flex-wrap gap-1.5">
                <span v-for="cat in specialist.categories" :key="cat.id" class="badge bg-muted text-ink-2">{{ cat.name }}</span>
                <span v-for="tag in specialist.specialty_tags" :key="tag" class="badge border border-line bg-surface text-ink-2">{{ tag }}</span>
              </div>
            </div>
          </div>

          <p class="mt-5 text-[15px] leading-8 text-ink-2">{{ specialist.bio }}</p>

          <dl class="mt-5 grid gap-4 border-t border-line pt-4 text-sm sm:grid-cols-2">
            <div>
              <dt class="flex items-center gap-1.5 text-xs text-ink-3">
                <MapPin :size="14" :stroke-width="1.75" aria-hidden="true" />
                محدوده فعالیت
              </dt>
              <dd class="mt-1 leading-7 text-ink">{{ specialist.operating_cities.join('، ') }}</dd>
            </div>
            <div v-if="specialist.categories.length">
              <dt class="text-xs text-ink-3">حوزه تخصص</dt>
              <dd class="mt-1 leading-7 text-ink">{{ specialist.categories.map((c) => c.name).join('، ') }}</dd>
            </div>
          </dl>

          <div v-if="specialist.resume_summary" class="mt-4 border-t border-line pt-4">
            <h2 class="text-sm font-bold text-ink">خلاصه سوابق</h2>
            <p class="mt-1.5 text-sm leading-8 text-ink-2">{{ specialist.resume_summary }}</p>
          </div>
          <p class="mt-4 flex items-start gap-1.5 border-t border-line pt-4 text-xs leading-5 text-ink-3">
            <Info :size="14" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
            شماره تماس متخصص به‌صورت عمومی نمایش داده نمی‌شود؛ هماهنگی از طریق کارشناسان هنربتن انجام می‌گیرد.
          </p>
        </section>

        <section v-if="specialist.portfolio_items.length" aria-labelledby="sp-portfolio-title">
          <h2 id="sp-portfolio-title" class="text-xl font-bold text-ink">نمونه‌کارهای متخصص</h2>
          <div class="mt-4 grid gap-4 sm:grid-cols-2">
            <article v-for="item in specialist.portfolio_items" :key="item.id" v-reveal="{ variant: 'card' }" class="card overflow-hidden">
              <div class="aspect-[16/10] w-full border-b border-line bg-canvas">
                <SmartImage
                  :src="portfolioImage(item.media_keys[0])"
                  :alt="item.title"
                  :width="1600"
                  :height="1000"
                  loading="lazy"
                  fallback-src="/images/project_placeholder.webp"
                  img-class="h-full w-full object-cover"
                />
              </div>
              <div class="p-4">
                <h3 class="text-sm font-bold leading-6 text-ink">{{ item.title }}</h3>
                <p v-if="item.city" class="mt-0.5 text-xs text-ink-3">{{ item.city }}</p>
                <p v-if="item.description" class="mt-2 text-[13px] leading-6 text-ink-2">{{ item.description }}</p>
              </div>
            </article>
          </div>
        </section>
      </div>

      <!-- Request form -->
      <aside class="lg:col-span-5">
        <div id="request-form" class="card scroll-mt-24 p-5 sm:p-6 lg:sticky lg:top-24">
          <template v-if="submitted">
            <div class="text-center">
              <span class="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-success-bg text-success">
                <CheckCircle2 :size="28" :stroke-width="1.5" aria-hidden="true" />
              </span>
              <h2 class="mt-4 text-lg font-bold text-ink">درخواست همکاری ثبت شد</h2>
              <p class="mt-2 text-sm leading-7 text-ink-2">
                کد پیگیری: <bdi class="tabular font-bold text-ink">{{ submitted.tracking_code }}</bdi>
                <br />
                کارشناسان هنربتن درخواست را بررسی می‌کنند و پیشنهاد <span class="font-medium text-ink">{{ specialist.full_name }}</span> را برای شما ثبت می‌کنند.
              </p>
              <div class="mt-5 flex flex-wrap justify-center gap-3">
                <button type="button" class="btn btn-primary" @click="followUp">پیگیری درخواست</button>
                <button type="button" class="btn btn-outline" @click="resetForm">ثبت درخواست جدید</button>
              </div>
            </div>
          </template>

          <template v-else-if="existingActive">
            <h2 class="text-base font-bold text-ink">درخواست باز دارید</h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">
              شما در حال حاضر یک درخواست باز برای {{ specialist.full_name }} دارید. تا تعیین تکلیف آن، امکان ثبت درخواست جدید برای همین متخصص وجود ندارد.
            </p>
            <NuxtLink :to="`/account/requests/${existingActive.id}`" class="btn btn-primary btn-block mt-4">مشاهده درخواست</NuxtLink>
          </template>

          <template v-else>
            <h2 class="text-base font-bold text-ink">درخواست همکاری با {{ specialist.full_name }}</h2>
            <p class="mt-1.5 text-[13px] leading-6 text-ink-2">
              مشخصات پروژه را وارد کنید. کارشناسان هنربتن درخواست را با متخصص بررسی و پیشنهاد او را در حساب کاربری (یا با پیامک) اعلام می‌کنند.
            </p>

            <form class="mt-4 space-y-4" novalidate @submit.prevent="submit">
              <template v-if="!auth.isAuthenticated">
                <div class="rounded-xl border border-line bg-canvas/60 p-4">
                  <p class="flex items-center gap-2 text-[13px] font-bold text-ink">
                    <UserRound :size="16" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
                    اطلاعات تماس شما
                  </p>
                  <div class="mt-3 space-y-3">
                    <div>
                      <label for="req-name" class="label">نام و نام خانوادگی</label>
                      <input id="req-name" v-model="form.full_name" type="text" autocomplete="name" class="input" :aria-invalid="errors.full_name ? 'true' : undefined" aria-describedby="req-name-error" />
                      <p v-if="errors.full_name" id="req-name-error" class="field-error" role="alert">{{ errors.full_name }}</p>
                    </div>
                    <div>
                      <label for="req-phone" class="label">شماره موبایل</label>
                      <input
                        id="req-phone"
                        v-model="form.phone_number"
                        type="tel"
                        inputmode="tel"
                        autocomplete="tel"
                        dir="ltr"
                        placeholder="09xxxxxxxxx"
                        class="input input-ltr tabular"
                        :aria-invalid="errors.phone_number ? 'true' : undefined"
                        aria-describedby="req-phone-error"
                      />
                      <p v-if="errors.phone_number" id="req-phone-error" class="field-error" role="alert">{{ errors.phone_number }}</p>
                    </div>
                  </div>
                </div>
              </template>

              <div class="grid gap-4 sm:grid-cols-2">
                <div>
                  <label for="req-city" class="label">شهر پروژه</label>
                  <AnimatedDropdown
                    id="req-city"
                    v-model="form.project_city"
                    :options="cityDropdownOptions"
                    label="شهر پروژه"
                    placeholder="انتخاب کنید"
                    block
                    :aria-invalid="errors.project_city ? 'true' : undefined"
                    aria-describedby="req-city-error"
                  />
                  <p v-if="errors.project_city" id="req-city-error" class="field-error" role="alert">{{ errors.project_city }}</p>
                </div>
                <div>
                  <label for="req-property" class="label">نوع ملک</label>
                  <AnimatedDropdown
                    id="req-property"
                    v-model="form.property_type"
                    :options="propertyDropdownOptions"
                    label="نوع ملک"
                    placeholder="انتخاب کنید"
                    block
                    :aria-invalid="errors.property_type ? 'true' : undefined"
                    aria-describedby="req-property-error"
                  />
                  <p v-if="errors.property_type" id="req-property-error" class="field-error" role="alert">{{ errors.property_type }}</p>
                </div>
                <div>
                  <label for="req-operation" class="label">نوع عملیات</label>
                  <AnimatedDropdown
                    id="req-operation"
                    v-model="form.operation_type"
                    :options="operationDropdownOptions"
                    label="نوع عملیات"
                    placeholder="انتخاب کنید"
                    block
                    :aria-invalid="errors.operation_type ? 'true' : undefined"
                    aria-describedby="req-operation-error"
                  />
                  <p v-if="errors.operation_type" id="req-operation-error" class="field-error" role="alert">{{ errors.operation_type }}</p>
                </div>
                <div>
                  <label for="req-area" class="label">متراژ (مترمربع)</label>
                  <input id="req-area" v-model="form.area_sqm" type="text" inputmode="decimal" dir="ltr" class="input input-ltr tabular" :aria-invalid="errors.area_sqm ? 'true' : undefined" aria-describedby="req-area-error" />
                  <p v-if="errors.area_sqm" id="req-area-error" class="field-error" role="alert">{{ errors.area_sqm }}</p>
                </div>
              </div>

              <div>
                <label for="req-desc" class="label">توضیحات پروژه <span class="font-normal text-ink-3">(اختیاری)</span></label>
                <textarea id="req-desc" v-model="form.description" rows="3" placeholder="شرح کوتاه وضعیت فعلی پروژه و انتظار شما از مجری" class="input" />
              </div>

              <div>
                <span class="label">تصاویر یا نقشه‌ها <span class="font-normal text-ink-3">(اختیاری، حداکثر ۱۰ فایل ۵ مگابایتی)</span></span>
                <input id="req-files" type="file" multiple accept="image/*,.pdf" class="sr-only" @change="onFilesSelected" />
                <label for="req-files" class="btn btn-outline btn-sm cursor-pointer">
                  <Upload :size="16" :stroke-width="1.75" aria-hidden="true" />
                  افزودن فایل
                </label>
                <ul v-if="attachments.length" class="mt-3 space-y-2">
                  <li v-for="(a, i) in attachments" :key="`${a.name}-${i}`" class="flex items-center justify-between gap-2 rounded-lg border border-line bg-surface px-3 py-2 text-[13px]">
                    <span class="flex min-w-0 items-center gap-2 text-ink-2">
                      <Loader2 v-if="a.uploading" :size="15" :stroke-width="1.75" class="shrink-0 animate-spin text-brand" aria-hidden="true" />
                      <FileText v-else :size="15" :stroke-width="1.75" class="shrink-0" :class="a.error ? 'text-danger' : 'text-success'" aria-hidden="true" />
                      <span class="truncate">{{ a.name }}</span>
                    </span>
                    <button type="button" class="grid h-6 w-6 shrink-0 place-items-center rounded-md text-ink-3 hover:bg-muted hover:text-ink" :aria-label="`حذف ${a.name}`" @click="removeAttachment(i)">
                      <X :size="14" :stroke-width="2" />
                    </button>
                  </li>
                </ul>
              </div>

              <div v-if="submitError" class="rounded-lg border border-danger-line bg-danger-bg px-3.5 py-3 text-[13px] leading-6 text-danger" role="alert">
                {{ submitError }}
              </div>

              <button type="submit" class="btn btn-primary btn-lg btn-block" :disabled="submitting || uploading">
                <Loader2 v-if="submitting" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                ارسال درخواست همکاری
              </button>
              <p class="text-center text-xs leading-5 text-ink-3">
                <template v-if="!auth.isAuthenticated">نیازی به ساخت حساب کاربری نیست؛ پیگیری با شماره موبایل شما انجام می‌شود.</template>
                <template v-else>درخواست به نام {{ auth.displayName() }} ثبت می‌شود.</template>
              </p>
            </form>
          </template>
        </div>
      </aside>
    </div>
    </template>

    <div v-else class="mt-5 grid gap-8 lg:grid-cols-12" aria-hidden="true">
      <div class="space-y-6 lg:col-span-7">
        <div class="card p-5 sm:p-6">
          <div class="flex items-start gap-4">
            <Skeleton class="h-16 w-16 shrink-0 rounded-full" />
            <div class="flex-1 space-y-2.5">
              <Skeleton class="h-6 w-48 max-w-full" />
              <Skeleton class="h-4 w-32" />
              <div class="flex flex-wrap gap-2 pt-1">
                <Skeleton class="h-5 w-16 rounded-full" />
                <Skeleton class="h-5 w-20 rounded-full" />
              </div>
            </div>
          </div>
          <div class="mt-5 space-y-3">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-11/12" />
            <Skeleton class="h-3.5 w-3/4" />
          </div>
          <div class="mt-5 grid gap-4 border-t border-line pt-4 sm:grid-cols-2">
            <Skeleton class="h-10 w-full" />
            <Skeleton class="h-10 w-full" />
          </div>
        </div>
        <div class="grid gap-4 sm:grid-cols-2">
          <Skeleton class="aspect-[16/10] w-full rounded-xl" />
          <Skeleton class="aspect-[16/10] w-full rounded-xl" />
        </div>
      </div>
      <div class="lg:col-span-5">
        <div class="card p-5 sm:p-6">
          <Skeleton class="h-5 w-44 max-w-full" />
          <div class="mt-4 space-y-2.5">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-5/6" />
          </div>
          <div class="mt-5 space-y-4">
            <Skeleton class="h-10 w-full rounded-lg" />
            <Skeleton class="h-10 w-full rounded-lg" />
            <div class="grid grid-cols-2 gap-3">
              <Skeleton class="h-10 rounded-lg" />
              <Skeleton class="h-10 rounded-lg" />
            </div>
            <Skeleton class="h-20 w-full rounded-lg" />
            <Skeleton class="h-12 w-full rounded-lg" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
