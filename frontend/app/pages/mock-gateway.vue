<script setup lang="ts">
import { Loader2, ShieldCheck, XCircle, CheckCircle2 } from 'lucide-vue-next'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'
import { isMockMode } from '~/services/http'

usePageSeo({
  title: 'درگاه پرداخت آزمایشی',
  description: 'شبیه‌ساز درگاه پرداخت برای حالت نمایشی.',
  path: '/mock-gateway',
  noindex: true,
})

const route = useRoute()
const auth = useAuthStore()

const orderNumber = computed(() => String(route.query.order ?? ''))
const paymentId = computed(() => String(route.query.payment ?? ''))

const loading = ref(true)
const processing = ref<'success' | 'failure' | null>(null)
const amount = ref<number | null>(null)
const error = ref('')

onMounted(async () => {
  if (!isMockMode()) {
    await navigateTo('/', { replace: true })
    return
  }
  try {
    if (!auth.isAuthenticated) await auth.fetchMe()
    if (!auth.isAuthenticated) {
      error.value = 'برای مشاهده این صفحه باید وارد حساب کاربری شوید.'
      return
    }
    const order = await api.getOrder(orderNumber.value)
    const payment = order.payments.find((p) => p.id === paymentId.value)
    if (!payment) {
      error.value = 'تراکنش مورد نظر پیدا نشد.'
      return
    }
    if (payment.status !== 'PENDING') {
      await navigateTo(`/account/orders/${orderNumber.value}?payment=${payment.status === 'VERIFIED' ? 'success' : 'failed'}`, { replace: true })
      return
    }
    amount.value = payment.amount
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
})

async function finish(success: boolean) {
  processing.value = success ? 'success' : 'failure'
  error.value = ''
  try {
    await api.mockPaymentCallback(paymentId.value, success)
    await navigateTo(`/account/orders/${orderNumber.value}?payment=${success ? 'success' : 'failed'}`)
  } catch (e) {
    error.value = errorMessage(e)
    processing.value = null
  }
}
</script>

<template>
  <div class="container-page py-10 lg:py-16">
    <div class="card mx-auto max-w-md p-6 text-center">
      <p class="badge mx-auto border border-info-line bg-info-bg text-info">درگاه پرداخت آزمایشی — حالت نمایشی</p>
      <div v-if="loading" class="flex items-center justify-center gap-2 py-12 text-sm text-ink-2">
        <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        در حال آماده‌سازی تراکنش
      </div>

      <div v-else-if="error" class="py-8">
        <XCircle :size="36" :stroke-width="1.5" class="mx-auto text-danger" aria-hidden="true" />
        <p class="mt-3 text-sm leading-7 text-ink-2">{{ error }}</p>
        <NuxtLink :to="orderNumber ? `/account/orders/${orderNumber}` : '/account/orders'" class="btn btn-outline mt-4">بازگشت به سفارش</NuxtLink>
      </div>

      <template v-else>
        <h1 class="mt-4 text-xl font-bold text-ink">پرداخت بیعانه سفارش</h1>
        <p class="mt-1.5 text-sm text-ink-2">
          سفارش <bdi class="tabular font-medium text-ink">{{ orderNumber }}</bdi>
        </p>
        <p v-if="amount != null" class="tabular mt-5 text-3xl font-extrabold text-ink">{{ formatToman(amount) }}</p>
        <p class="mt-1 text-xs text-ink-3">مبلغ قابل پرداخت: ۵٪ مبلغ قرارداد</p>

        <div class="mt-6 grid gap-3">
          <button type="button" class="btn btn-primary btn-lg" :disabled="!!processing" @click="finish(true)">
            <Loader2 v-if="processing === 'success'" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
            <CheckCircle2 v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
            پرداخت موفق
          </button>
          <button type="button" class="btn btn-outline" :disabled="!!processing" @click="finish(false)">
            <Loader2 v-if="processing === 'failure'" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
            <XCircle v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
            انصراف از پرداخت
          </button>
        </div>
        <p class="mt-5 flex items-start justify-center gap-1.5 text-xs leading-5 text-ink-3">
          <ShieldCheck :size="14" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
          در نسخه نهایی، این صفحه با درگاه پرداخت واقعی (زرین‌پال) جایگزین می‌شود.
        </p>
      </template>
    </div>
  </div>
</template>
