<script setup lang="ts">
import { Loader2, CheckCircle2, ClipboardList, SearchCheck, FileText, Handshake, Phone, MapPin } from 'lucide-vue-next'
import type { TeamServiceLead } from '~/types/api'
import { site } from '~/config/site'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'

usePageSeo({
  title: 'ثبت درخواست پروژه و اجرای نما',
  description:
    'درخواست اجرای پروژه، اجرای نما یا مشاوره و نظارت را ثبت کنید. کارشناسان هنربتن پس از بررسی، راهکار و پیشنهاد اعلام می‌کنند. بدون نیاز به ساخت حساب کاربری.',
  path: '/project-request',
})

const route = useRoute()
const ui = useUiStore()
const auth = useAuthStore()

const { data: services } = await useAsyncData('lead-services', () => api.getTeamServices(), { default: () => [] })

const form = reactive({
  full_name: '',
  phone_number: '',
  service_type: '',
  project_city: '',
  area_sqm: '',
  description: '',
})
const errors = reactive<Record<string, string>>({})
const submitting = ref(false)
const submitError = ref('')
const submitted = ref<TeamServiceLead | null>(null)

onMounted(() => {
  const q = route.query
  if (typeof q.service_type === 'string' && q.service_type) form.service_type = q.service_type
  if (typeof q.area === 'string' && q.area) form.area_sqm = q.area
  if (typeof q.description === 'string' && q.description) form.description = q.description.slice(0, 1500)
})

const serviceOptions = computed(() => {
  const list = (services.value ?? []).map((s) => s.title)
  if (form.service_type && !list.includes(form.service_type)) list.push(form.service_type)
  return list
})

const serviceDropdownOptions = computed(() => serviceOptions.value.map((s) => ({ value: s, label: s })))
const cityDropdownOptions = site.cities.map((c) => ({ value: c, label: c }))

const nextSteps = [
  { icon: ClipboardList, title: 'ثبت درخواست', description: 'مشخصات پروژه را ثبت می‌کنید.' },
  { icon: SearchCheck, title: 'بررسی کارشناس', description: 'تیم هنربتن نیاز پروژه را بررسی می‌کند.' },
  { icon: FileText, title: 'ارائه پیشنهاد', description: 'راهکار و برآورد اولیه اعلام می‌شود.' },
  { icon: Handshake, title: 'هماهنگی اجرا', description: 'پس از توافق، مراحل اجرا آغاز می‌شود.' },
]

async function submit() {
  submitError.value = ''
  for (const k of Object.keys(errors)) delete errors[k]
  if (!auth.isAuthenticated) {
    if (form.full_name.trim().length < 3) errors.full_name = 'نام و نام خانوادگی را کامل وارد کنید.'
    if (!isValidIranMobile(form.phone_number)) errors.phone_number = 'شماره موبایل معتبر وارد کنید. نمونه: ۰۹۱۲۱۲۳۴۵۶۷'
  }
  if (!form.service_type) errors.service_type = 'نوع خدمت را انتخاب کنید.'
  if (!form.project_city) errors.project_city = 'شهر پروژه را انتخاب کنید.'
  const area = parseNumberInput(form.area_sqm)
  if (!Number.isFinite(area) || area <= 0) errors.area_sqm = 'متراژ پروژه را به مترمربع وارد کنید.'

  if (Object.keys(errors).length) {
    document.querySelector<HTMLElement>('#project-request-form [aria-invalid="true"]')?.focus()
    return
  }

  submitting.value = true
  try {
    submitted.value = await api.submitLead({
      service_type: form.service_type,
      project_city: form.project_city,
      area_sqm: String(area),
      description: form.description.trim() || undefined,
      full_name: auth.isAuthenticated ? undefined : form.full_name.trim(),
      phone_number: auth.isAuthenticated ? undefined : normalizePhoneInput(form.phone_number),
    })
    ui.toast('درخواست پروژه ثبت شد.', 'success')
  } catch (e) {
    submitError.value = errorMessage(e, 'ثبت درخواست ناموفق بود. لطفاً دوباره تلاش کنید.')
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  submitted.value = null
  form.description = ''
  form.area_sqm = ''
  submitError.value = ''
}
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'ثبت درخواست پروژه' }]" />

    <header class="mt-4">
      <h1 class="text-2xl font-bold text-ink sm:text-3xl">ثبت درخواست پروژه و اجرای نما</h1>
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        پروژه‌ات را برای اجرای نما، اجرای صفر تا صد یا مشاوره و نظارت ثبت کن. کارشناسان هنربتن پس از بررسی، راهکار و پیشنهاد را به تو اعلام می‌کنند.
      </p>
    </header>

    <div class="mt-6 grid gap-6 lg:grid-cols-12">
      <div class="lg:col-span-7">
        <section v-if="submitted" class="card p-6 text-center sm:p-8" role="status">
          <span class="mx-auto grid h-16 w-16 place-items-center rounded-2xl bg-success-bg text-success">
            <CheckCircle2 :size="32" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h2 class="mt-4 text-xl font-bold text-ink">درخواست شما ثبت شد</h2>
          <p class="mt-2 text-sm leading-7 text-ink-2">
            کد پیگیری: <bdi class="tabular font-bold text-ink">{{ submitted.tracking_code }}</bdi>
          </p>
          <p class="mx-auto mt-1 max-w-md text-sm leading-7 text-ink-2">
            کارشناسان هنربتن در اولین فرصت کاری با شما تماس می‌گیرند. تا آن زمان می‌توانید نمونه‌کارها را ببینید یا کاتالوگ محصولات را مرور کنید.
          </p>
          <div class="mt-5 flex flex-wrap justify-center gap-3">
            <NuxtLink to="/portfolio" class="btn btn-primary">مشاهده نمونه‌کارها</NuxtLink>
            <button type="button" class="btn btn-outline" @click="resetForm">ثبت درخواست جدید</button>
          </div>
        </section>

        <form v-else id="project-request-form" class="card p-5 sm:p-6" novalidate @submit.prevent="submit">
          <h2 class="text-base font-bold text-ink">مشخصات درخواست</h2>

          <template v-if="!auth.isAuthenticated">
            <div class="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label for="pr-name" class="label">نام و نام خانوادگی</label>
                <input id="pr-name" v-model="form.full_name" type="text" autocomplete="name" class="input" :aria-invalid="errors.full_name ? 'true' : undefined" aria-describedby="pr-name-error" />
                <p v-if="errors.full_name" id="pr-name-error" class="field-error" role="alert">{{ errors.full_name }}</p>
              </div>
              <div>
                <label for="pr-phone" class="label">شماره موبایل</label>
                <input
                  id="pr-phone"
                  v-model="form.phone_number"
                  type="tel"
                  inputmode="tel"
                  autocomplete="tel"
                  dir="ltr"
                  placeholder="09xxxxxxxxx"
                  class="input input-ltr tabular"
                  :aria-invalid="errors.phone_number ? 'true' : undefined"
                  aria-describedby="pr-phone-error"
                />
                <p v-if="errors.phone_number" id="pr-phone-error" class="field-error" role="alert">{{ errors.phone_number }}</p>
              </div>
            </div>
          </template>
          <p v-else class="mt-3 rounded-lg border border-line bg-canvas px-3.5 py-2.5 text-[13px] leading-6 text-ink-2">
            درخواست به نام <span class="font-medium text-ink">{{ auth.displayName() }}</span> با شماره <bdi class="tabular">{{ displayPhone(auth.user?.phone_number) }}</bdi> ثبت می‌شود.
          </p>

          <div class="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label for="pr-service" class="label">نوع خدمت</label>
              <AnimatedDropdown
                id="pr-service"
                v-model="form.service_type"
                :options="serviceDropdownOptions"
                label="نوع خدمت"
                placeholder="انتخاب کنید"
                block
                :aria-invalid="errors.service_type ? 'true' : undefined"
                aria-describedby="pr-service-error"
              />
              <p v-if="errors.service_type" id="pr-service-error" class="field-error" role="alert">{{ errors.service_type }}</p>
            </div>
            <div>
              <label for="pr-city" class="label">شهر پروژه</label>
              <AnimatedDropdown
                id="pr-city"
                v-model="form.project_city"
                :options="cityDropdownOptions"
                label="شهر پروژه"
                placeholder="انتخاب کنید"
                block
                :aria-invalid="errors.project_city ? 'true' : undefined"
                aria-describedby="pr-city-error"
              />
              <p v-if="errors.project_city" id="pr-city-error" class="field-error" role="alert">{{ errors.project_city }}</p>
            </div>
            <div>
              <label for="pr-area" class="label">متراژ تقریبی (مترمربع)</label>
              <input id="pr-area" v-model="form.area_sqm" type="text" inputmode="decimal" dir="ltr" class="input input-ltr tabular" :aria-invalid="errors.area_sqm ? 'true' : undefined" aria-describedby="pr-area-error" />
              <p v-if="errors.area_sqm" id="pr-area-error" class="field-error" role="alert">{{ errors.area_sqm }}</p>
            </div>
          </div>

          <div class="mt-4">
            <label for="pr-desc" class="label">توضیحات پروژه <span class="font-normal text-ink-3">(اختیاری)</span></label>
            <textarea id="pr-desc" v-model="form.description" rows="4" placeholder="مثلاً نوع نما، وضعیت فعلی ساختمان، زمان‌بندی مورد نظر یا بودجه تقریبی" class="input" />
          </div>

          <div v-if="submitError" class="mt-4 rounded-lg border border-danger-line bg-danger-bg px-3.5 py-3 text-[13px] leading-6 text-danger" role="alert">
            {{ submitError }}
          </div>

          <div class="mt-5 flex flex-wrap items-center gap-4">
            <button type="submit" class="btn btn-primary btn-lg" :disabled="submitting">
              <Loader2 v-if="submitting" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
              ثبت درخواست
            </button>
            <p v-if="!auth.isAuthenticated" class="text-[13px] leading-6 text-ink-3">نیازی به ساخت حساب کاربری نیست.</p>
          </div>
        </form>
      </div>

      <aside class="space-y-6 lg:col-span-5">
        <section v-reveal="{ variant: 'panel' }" class="card p-5 sm:p-6">
          <h2 class="text-base font-bold text-ink">بعد از ثبت درخواست چه می‌شود؟</h2>
          <ol class="mt-4 space-y-4">
            <li v-for="(s, i) in nextSteps" :key="s.title" v-reveal="{ variant: 'step', delay: i * 75 }" class="flex items-start gap-3">
              <span class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
                <component :is="s.icon" :size="20" :stroke-width="1.75" aria-hidden="true" />
              </span>
              <div>
                <p class="text-sm font-bold text-ink"><span class="tabular text-ink-3">{{ toFaDigits(i + 1) }}.</span> {{ s.title }}</p>
                <p class="mt-0.5 text-[13px] leading-6 text-ink-2">{{ s.description }}</p>
              </div>
            </li>
          </ol>
        </section>

        <section v-reveal="{ variant: 'panel' }" class="card p-5 sm:p-6">
          <h2 class="text-base font-bold text-ink">به دنبال مجری هستید؟</h2>
          <p class="mt-1.5 text-[13px] leading-7 text-ink-2">
            اگر می‌خواهید چند مهندس یا پیمانکار پیشنهاد بدهند، از فهرست متخصصان درخواست همکاری بفرستید تا پیشنهادها را مقایسه کنید.
          </p>
          <NuxtLink to="/specialists" class="btn btn-outline btn-sm mt-3">مشاهده پیمانکاران</NuxtLink>
        </section>

        <section v-reveal="{ variant: 'panel' }" class="card p-5 sm:p-6">
          <h2 class="text-base font-bold text-ink">تماس مستقیم</h2>
          <ul class="mt-3 space-y-2.5 text-sm text-ink-2">
            <li class="flex items-start gap-2.5">
              <MapPin :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
              {{ site.address }}
            </li>
            <li v-for="phone in site.phones" :key="phone" class="flex items-center gap-2.5">
              <Phone :size="17" :stroke-width="1.75" class="shrink-0 text-brand" aria-hidden="true" />
              <span dir="ltr">{{ phone }}</span>
            </li>
          </ul>
        </section>
      </aside>
    </div>
  </div>
</template>
