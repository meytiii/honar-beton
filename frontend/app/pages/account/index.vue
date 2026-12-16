<script setup lang="ts">
import { Loader2, Save, Info } from 'lucide-vue-next'
import { errorMessage } from '~/services/errors'

usePageSeo({
  title: 'پروفایل کاربری',
  description: 'مشاهده و تکمیل اطلاعات حساب کاربری هنربتن',
  path: '/account',
  noindex: true,
})

const auth = useAuthStore()
const ui = useUiStore()

const form = reactive({ full_name: '', national_id: '', company_name: '' })
const errors = reactive<Record<string, string>>({})
const saving = ref(false)

function sync() {
  form.full_name = auth.user?.full_name ?? ''
  form.national_id = auth.user?.national_id ?? ''
  form.company_name = auth.user?.company_name ?? ''
}
watch(() => auth.user, sync, { immediate: true })

async function save() {
  for (const k of Object.keys(errors)) delete errors[k]
  if (!form.full_name.trim()) errors.full_name = 'نام و نام خانوادگی را وارد کنید.'
  const nid = toEnDigits(form.national_id).trim()
  if (nid && !/^\d{10}$/.test(nid)) errors.national_id = 'کد ملی باید ۱۰ رقم باشد.'
  if (Object.keys(errors).length) return

  saving.value = true
  try {
    const patch: { full_name: string; company_name: string; national_id?: string } = {
      full_name: form.full_name.trim(),
      company_name: form.company_name.trim(),
    }
    if (nid) patch.national_id = nid
    await auth.updateProfile(patch)
    sync()
    ui.toast('اطلاعات پروفایل ذخیره شد.', 'success')
  } catch (e) {
    ui.toast(errorMessage(e, 'ذخیره اطلاعات ناموفق بود.'), 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">پروفایل کاربری</h1>
    <p class="mt-1.5 text-sm leading-7 text-ink-2">اطلاعات زیر در تنظیم قرارداد و پیگیری سفارش‌ها استفاده می‌شود.</p>

    <form class="card mt-5 max-w-2xl p-5 sm:p-6" novalidate @submit.prevent="save">
      <div>
        <label for="profile-phone" class="label">شماره موبایل</label>
        <input
          id="profile-phone"
          :value="displayPhone(auth.user?.phone_number)"
          type="text"
          dir="ltr"
          readonly
          disabled
          class="input input-ltr tabular bg-muted/60 text-ink-2"
        />
        <p class="field-hint">شماره موبایل تأییدشده است و از این صفحه قابل تغییر نیست.</p>
      </div>

      <div class="mt-4">
        <label for="profile-name" class="label">نام و نام خانوادگی</label>
        <input
          id="profile-name"
          v-model="form.full_name"
          type="text"
          autocomplete="name"
          maxlength="150"
          class="input"
          :aria-invalid="errors.full_name ? 'true' : undefined"
          aria-describedby="profile-name-error"
        />
        <p v-if="errors.full_name" id="profile-name-error" class="field-error" role="alert">{{ errors.full_name }}</p>
      </div>

      <div class="mt-4 grid gap-4 sm:grid-cols-2">
        <div>
          <label for="profile-nid" class="label">کد ملی</label>
          <input
            id="profile-nid"
            v-model="form.national_id"
            type="text"
            inputmode="numeric"
            dir="ltr"
            maxlength="10"
            class="input input-ltr tabular"
            :aria-invalid="errors.national_id ? 'true' : undefined"
            aria-describedby="profile-nid-hint profile-nid-error"
          />
          <p v-if="errors.national_id" id="profile-nid-error" class="field-error" role="alert">{{ errors.national_id }}</p>
          <p v-else id="profile-nid-hint" class="field-hint">برای تنظیم قرارداد خرید الزامی است.</p>
        </div>
        <div>
          <label for="profile-company" class="label">نام شرکت یا کارگاه <span class="font-normal text-ink-3">(اختیاری)</span></label>
          <input id="profile-company" v-model="form.company_name" type="text" autocomplete="organization" maxlength="150" class="input" />
        </div>
      </div>

      <div class="mt-5 flex items-start gap-2 rounded-lg border border-info-line bg-info-bg px-3.5 py-3 text-[13px] leading-6 text-info">
        <Info :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
        <p>اطلاعات حساب فقط برای ثبت سفارش، قرارداد و پیگیری درخواست‌ها استفاده می‌شود.</p>
      </div>

      <div class="mt-5">
        <button type="submit" class="btn btn-primary" :disabled="saving">
          <Loader2 v-if="saving" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
          <Save v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
          ذخیره تغییرات
        </button>
      </div>
    </form>
  </div>
</template>
