<script setup lang="ts">
import { AlertCircle, ArrowRight, Loader2 } from 'lucide-vue-next'
import { errorMessage } from '~/services/errors'
import { isMockMode } from '~/services/http'

const ui = useUiStore()
const auth = useAuthStore()

const step = ref<'phone' | 'code'>('phone')
const phone = ref('')
const code = ref('')
const error = ref('')
const loading = ref(false)
const resendIn = ref(0)
const mockCodeHint = computed(() => isMockMode())

let resendTimer: ReturnType<typeof setInterval> | null = null
const phoneInput = ref<HTMLInputElement | null>(null)
const codeInput = ref<HTMLInputElement | null>(null)

function startResendTimer(seconds: number) {
  if (resendTimer) clearInterval(resendTimer)
  resendIn.value = seconds
  resendTimer = setInterval(() => {
    resendIn.value -= 1
    if (resendIn.value <= 0 && resendTimer) {
      clearInterval(resendTimer)
      resendTimer = null
    }
  }, 1000)
}

function reset() {
  step.value = 'phone'
  phone.value = ''
  code.value = ''
  error.value = ''
  loading.value = false
  resendIn.value = 0
  if (resendTimer) {
    clearInterval(resendTimer)
    resendTimer = null
  }
}

watch(
  () => ui.authOpen,
  (open) => {
    if (open) {
      reset()
      nextTick(() => phoneInput.value?.focus())
    } else {
      reset()
    }
  },
)

async function sendCode() {
  error.value = ''
  const normalized = normalizePhoneInput(phone.value)
  if (!isValidIranMobile(normalized)) {
    error.value = 'شماره موبایل معتبر وارد کنید. نمونه درست: ۰۹۱۲۱۲۳۴۵۶۷'
    phoneInput.value?.focus()
    return
  }
  phone.value = normalized
  loading.value = true
  try {
    const res = await auth.requestOtp(normalized)
    step.value = 'code'
    startResendTimer(res.resend_after || 120)
    nextTick(() => codeInput.value?.focus())
  } catch (e) {
    error.value = errorMessage(e, 'ارسال کد تأیید ناموفق بود. لطفاً دوباره تلاش کنید.')
  } finally {
    loading.value = false
  }
}

async function verify() {
  error.value = ''
  const cleanCode = toEnDigits(code.value).replace(/\D/g, '')
  if (cleanCode.length !== 5) {
    error.value = 'کد تأیید ۵ رقمی را وارد کنید.'
    codeInput.value?.focus()
    return
  }
  loading.value = true
  try {
    await auth.verifyOtp(phone.value, cleanCode)
    await ui.runPendingAuthAction()
    ui.toast('ورود با موفقیت انجام شد.', 'success')
  } catch (e) {
    error.value = errorMessage(e, 'کد تأیید نامعتبر است.')
    codeInput.value?.focus()
  } finally {
    loading.value = false
  }
}

function backToPhone() {
  step.value = 'phone'
  code.value = ''
  error.value = ''
  if (resendTimer) {
    clearInterval(resendTimer)
    resendTimer = null
  }
  resendIn.value = 0
  nextTick(() => phoneInput.value?.focus())
}

function onCodeInput(e: Event) {
  const target = e.target as HTMLInputElement
  code.value = toEnDigits(target.value).replace(/\D/g, '').slice(0, 5)
  target.value = code.value
  if (code.value.length === 5 && !loading.value) void verify()
}

onBeforeUnmount(() => {
  if (resendTimer) clearInterval(resendTimer)
})
</script>

<template>
  <BaseModal :open="ui.authOpen" :title="step === 'phone' ? 'ورود به حساب کاربری' : 'کد تأیید را وارد کنید'" size="sm" @close="ui.closeAuth()">
    <form v-if="step === 'phone'" class="space-y-4" novalidate @submit.prevent="sendCode">
      <p class="text-sm leading-7 text-ink-2">
        برای ورود یا ساخت حساب، شماره موبایل خود را وارد کنید. کد ۵ رقمی برای شما پیامک می‌شود.
      </p>
      <div>
        <label for="otp-phone" class="label">شماره موبایل</label>
        <input
          id="otp-phone"
          ref="phoneInput"
          v-model="phone"
          type="tel"
          inputmode="tel"
          autocomplete="tel"
          dir="ltr"
          placeholder="09xxxxxxxxx"
          class="input input-ltr tabular"
          :aria-invalid="error ? 'true' : undefined"
          aria-describedby="otp-phone-error"
        />
        <p v-if="error" id="otp-phone-error" class="field-error" role="alert">{{ error }}</p>
      </div>
      <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
        <Loader2 v-if="loading" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        دریافت کد تأیید
      </button>
      <p class="text-[13px] leading-6 text-ink-3">با ورود، قوانین و حریم خصوصی هنربتن را می‌پذیرید.</p>
    </form>

    <form v-else class="space-y-4" novalidate @submit.prevent="verify">
      <p class="text-sm leading-7 text-ink-2">
        کد ۵ رقمی ارسال‌شده به شماره <bdi class="tabular font-medium text-ink" dir="ltr">{{ displayPhone(phone) }}</bdi> را وارد کنید.
      </p>
      <div v-if="mockCodeHint" class="rounded-lg border border-info-line bg-info-bg px-3 py-2 text-[13px] leading-6 text-info">
        حالت نمایشی: کد تأیید <bdi class="tabular font-bold">۱۲۳۴۵</bdi> است.
      </div>
      <div>
        <label for="otp-code" class="label">کد تأیید</label>
        <input
          id="otp-code"
          ref="codeInput"
          :value="code"
          type="text"
          inputmode="numeric"
          autocomplete="one-time-code"
          dir="ltr"
          maxlength="5"
          placeholder="-----"
          class="input input-ltr tabular text-center text-xl tracking-[0.4em]"
          :aria-invalid="error ? 'true' : undefined"
          aria-describedby="otp-code-error"
          @input="onCodeInput"
        />
        <p v-if="error" id="otp-code-error" class="field-error" role="alert">{{ error }}</p>
      </div>
      <div class="flex items-center justify-between gap-3 text-[13px]">
        <button type="button" class="inline-flex items-center gap-1.5 font-medium text-brand hover:text-brand-hover" @click="backToPhone">
          <ArrowRight :size="15" :stroke-width="1.75" aria-hidden="true" />
          تغییر شماره
        </button>
        <button
          type="button"
          class="font-medium disabled:cursor-default disabled:text-ink-3"
          :class="resendIn > 0 ? '' : 'text-brand hover:text-brand-hover'"
          :disabled="resendIn > 0 || loading"
          @click="sendCode"
        >
          {{ resendIn > 0 ? `ارسال مجدد کد تا ${toFaDigits(resendIn)} ثانیه دیگر` : 'ارسال مجدد کد' }}
        </button>
      </div>
      <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
        <Loader2 v-if="loading" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        تأیید و ورود
      </button>
      <p class="flex items-start gap-1.5 text-[13px] text-ink-3">
        <AlertCircle :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
        کد تأیید ۲ دقیقه اعتبار دارد و حداکثر ۵ بار قابل امتحان است.
      </p>
    </form>
  </BaseModal>
</template>
