<script setup lang="ts">
import { Loader2, AlertCircle, FileSignature, CreditCard, Check, Download, Truck, UserRound, History, ExternalLink } from 'lucide-vue-next'
import type { OrderDetail, OrderItem, PaymentRecord } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage, isApiError } from '~/services/errors'
import { site } from '~/config/site'
import { isMockMode } from '~/services/http'

usePageSeo({
  title: 'جزئیات سفارش',
  description: 'مشاهده وضعیت سفارش، قرارداد، پرداخت‌ها و هزینه حمل در هنربتن',
  path: '/account/orders',
  noindex: true,
})

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()
const cart = useCartStore()

const orderNumber = computed(() => String(route.params.orderNumber))
const order = ref<OrderDetail | null>(null)
const loading = ref(true)
const error = ref('')

async function load(silent = false) {
  if (!silent) loading.value = true
  error.value = ''
  try {
    order.value = await api.getOrder(orderNumber.value)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت اطلاعات سفارش ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  void load()
  const p = route.query.payment
  if (p === 'success') ui.toast('پرداخت بیعانه با موفقیت انجام شد.', 'success')
  else if (p === 'failed') ui.toast('پرداخت ناموفق بود یا لغو شد. می‌توانید دوباره تلاش کنید.', 'error')
  // Drop ?payment after showing the result so refresh does not repeat the toast.
  if (p) void router.replace({ query: { ...route.query, payment: undefined } })
})

watch(orderNumber, () => {
  void load()
})

// --- Steps ---
const steps = computed(() => {
  const list: { key: string; label: string }[] = [{ key: 'placed', label: 'ثبت سفارش' }]
  if (order.value?.shipping_method === 'COMPANY_DELIVERY') list.push({ key: 'shipping', label: 'اعلام هزینه حمل' })
  list.push(
    { key: 'contract', label: 'تأیید قرارداد' },
    { key: 'deposit', label: 'پرداخت بیعانه' },
    { key: 'progress', label: 'در حال انجام' },
    { key: 'completed', label: 'تکمیل' },
  )
  return list
})

const currentStepIndex = computed(() => {
  const st = order.value?.status
  const map: Record<string, string> = {
    AWAITING_SHIPPING_QUOTE: 'shipping',
    AWAITING_CONTRACT_ACCEPTANCE: 'contract',
    AWAITING_DEPOSIT_PAYMENT: 'deposit',
    DEPOSIT_PAID_IN_PROGRESS: 'progress',
    COMPLETED: 'completed',
  }
  const key = st ? (map[st] ?? 'placed') : 'placed'
  const idx = steps.value.findIndex((s) => s.key === key)
  return idx === -1 ? 0 : idx
})

// --- Expired quote items ---
function isQuoteExpired(item: OrderItem) {
  return item.pricing_source === 'QUOTE' && !!item.quote_expires_at && new Date(item.quote_expires_at).getTime() <= Date.now()
}
const hasExpiredItems = computed(() => (order.value?.items ?? []).some(isQuoteExpired))
const quoteWarnings = computed(() => order.value?.quote_expiration_warnings ?? [])
const depositLocked = computed(() => Boolean(order.value?.quote_locked_for_deposit) || hasExpiredItems.value)
const canRemoveExpired = computed(
  () => !!order.value && ['AWAITING_SHIPPING_QUOTE', 'AWAITING_CONTRACT_ACCEPTANCE'].includes(order.value.status),
)
const profileIncomplete = computed(() => !auth.user?.full_name)

const actionLoading = ref('')
async function removeExpired(item: OrderItem) {
  if (!order.value) return
  actionLoading.value = `remove-${item.id}`
  try {
    order.value = await api.removeExpiredOrderItem(order.value.order_number, item.id)
    ui.toast('قلم منقضی‌شده از سفارش حذف شد و مبالغ به‌روز شدند.', 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
    await load(true)
  } finally {
    actionLoading.value = ''
  }
}

// --- Contract preview / accept ---
const contractOpen = ref(false)
const contractHtml = ref('')
const contractReadOnly = ref(false)
const contractLoading = ref(false)
const contractError = ref('')
const accepted = ref(false)
const accepting = ref(false)

function extractContractBody(html: string): string {
  const match = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i)
  return match ? match[1] ?? html : html
}

async function openContractPreview() {
  contractError.value = ''
  accepted.value = false
  contractReadOnly.value = false
  contractHtml.value = ''
  contractOpen.value = true
  contractLoading.value = true
  try {
    const res = await api.getContractPreview(orderNumber.value)
    contractHtml.value = extractContractBody(res.html)
  } catch (e) {
    contractError.value = errorMessage(e, 'دریافت پیش‌نمایش قرارداد ناموفق بود.')
  } finally {
    contractLoading.value = false
  }
}

async function openAcceptedContract() {
  contractError.value = ''
  contractReadOnly.value = true
  contractHtml.value = ''
  contractOpen.value = true
  contractLoading.value = true
  try {
    const res = await api.getContract(orderNumber.value)
    contractHtml.value = extractContractBody(res.contract.rendered_content_html)
  } catch (e) {
    contractError.value = errorMessage(e)
  } finally {
    contractLoading.value = false
  }
}

async function acceptContract() {
  if (!accepted.value) return
  accepting.value = true
  contractError.value = ''
  try {
    await api.acceptContract(orderNumber.value)
    contractOpen.value = false
    ui.toast('قرارداد با موفقیت تأیید شد. اکنون می‌توانید بیعانه ۵٪ را پرداخت کنید.', 'success')
    await load(true)
  } catch (e) {
    contractError.value = errorMessage(e)
    await load(true)
  } finally {
    accepting.value = false
  }
}

async function downloadContract() {
  try {
    const res = await api.getContract(orderNumber.value, true)
    if (!res.export_url) return
    if (res.export_url.startsWith('data:') || res.export_url.startsWith('blob:')) {
      const a = document.createElement('a')
      a.href = res.export_url
      a.download = `contract-${orderNumber.value}.html`
      document.body.appendChild(a)
      a.click()
      a.remove()
    } else {
      window.open(res.export_url, '_blank', 'noopener')
    }
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت نسخه قرارداد ناموفق بود.'), 'error')
  }
}

// --- Payment receipt (ephemeral signed URL) ---
const loadingReceiptId = ref('')
async function openReceipt(payment: PaymentRecord) {
  loadingReceiptId.value = payment.id
  try {
    const res = await api.getPaymentReceiptUrl(payment.id)
    if (res.url) window.open(res.url, '_blank', 'noopener,noreferrer')
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت لینک رسید پرداخت ناموفق بود.'), 'error')
  } finally {
    loadingReceiptId.value = ''
  }
}

// --- Deposit ---
const paying = ref(false)
async function payDeposit() {
  paying.value = true
  try {
    const res = await api.payDeposit(orderNumber.value)
    if (res.redirect_url.startsWith('http')) window.location.href = res.redirect_url
    else await navigateTo(res.redirect_url)
  } catch (e) {
    if (isApiError(e) && e.code === 'CHECKOUT_LOCKED') {
      ui.toast(e.message, 'error')
      await load(true)
    } else {
      ui.toast(errorMessage(e, 'شروع پرداخت ناموفق بود.'), 'error')
    }
  } finally {
    paying.value = false
  }
}

// --- Mock-only admin simulation: set shipping cost ---
const shippingCost = ref('')
const shippingNote = ref('')
const mockingShipping = ref(false)
const mockShippingError = ref('')
async function applyMockShipping() {
  mockShippingError.value = ''
  const cost = parseNumberInput(shippingCost.value)
  if (!Number.isFinite(cost) || cost < 0) {
    mockShippingError.value = 'هزینه حمل را به تومان وارد کنید.'
    return
  }
  mockingShipping.value = true
  try {
    order.value = await api.mockSetShipping(orderNumber.value, Math.round(cost), shippingNote.value.trim())
    shippingCost.value = ''
    shippingNote.value = ''
    ui.toast('هزینه حمل اعلام شد. اکنون قرارداد آماده تأیید است.', 'success')
  } catch (e) {
    mockShippingError.value = errorMessage(e)
  } finally {
    mockingShipping.value = false
  }
}

const addressText = computed(() => {
  const a = order.value?.shipping_address
  if (!a) return ''
  return [a.Province, a.City, a.Street, a.PostalCode].filter(Boolean).join('، ')
})
const receiverText = computed(() => {
  const a = order.value?.shipping_address
  if (!a) return ''
  return [a.ReceiverName, a.ReceiverPhone ? displayPhone(a.ReceiverPhone) : ''].filter(Boolean).join(' — ')
})

const isMock = computed(() => isMockMode())
</script>

<template>
  <div>
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'سفارش‌های من', to: '/account/orders' }, { label: orderNumber }]" />

    <SkeletonDetail v-if="loading" />

    <div v-else-if="error && !order" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <div class="mt-3 flex gap-2">
        <button type="button" class="btn btn-outline btn-sm" @click="load()">تلاش دوباره</button>
        <NuxtLink to="/account/orders" class="btn btn-ghost btn-sm">بازگشت به سفارش‌ها</NuxtLink>
      </div>
    </div>

    <template v-else-if="order">
      <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-3">
          <h1 class="tabular flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            سفارش {{ order.order_number }}
            <CopyButton :value="order.order_number" label="کپی شماره سفارش" />
          </h1>
          <span class="badge" :class="TONE_CLASS[ORDER_STATUS[order.status].tone]">{{ ORDER_STATUS[order.status].label }}</span>
        </div>
        <p class="text-[13px] text-ink-2">ثبت‌شده در {{ formatDateTime(order.created_at) }}</p>
      </div>

      <!-- Cancelled / completed banners -->
      <div v-if="order.status === 'CANCELLED'" class="mt-4 rounded-xl border border-danger-line bg-danger-bg p-4 text-sm leading-7 text-danger" role="status">
        این سفارش لغو شده است. برای ثبت سفارش جدید، از کاتالوگ محصولات اقدام کنید یا با هنربتن تماس بگیرید.
      </div>
      <div v-else-if="order.status === 'COMPLETED'" class="mt-4 rounded-xl border border-success-line bg-success-bg p-4 text-sm leading-7 text-success" role="status">
        این سفارش تکمیل شده است. از اعتماد شما سپاسگزاریم.
      </div>

      <!-- Progress steps -->
      <div v-if="order.status !== 'CANCELLED'" class="card mt-4 overflow-hidden p-4 sm:p-5">
        <ol class="flex flex-wrap items-center gap-x-3 gap-y-3" aria-label="مراحل سفارش">
          <li v-for="(step, i) in steps" :key="step.key" class="flex items-center gap-2">
            <span
              class="grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold"
              :class="
                i < currentStepIndex || order.status === 'COMPLETED'
                  ? 'bg-brand text-white'
                  : i === currentStepIndex
                    ? 'border border-brand bg-brand-tint text-brand'
                    : 'bg-muted text-ink-3'
              "
              :aria-current="i === currentStepIndex && order.status !== 'COMPLETED' ? 'step' : undefined"
            >
              <Check v-if="i < currentStepIndex || order.status === 'COMPLETED'" :size="15" :stroke-width="2" aria-hidden="true" />
              <template v-else>{{ toFaDigits(i + 1) }}</template>
            </span>
            <span
              class="text-[12px] sm:text-[13px]"
              :class="i <= currentStepIndex ? 'font-medium text-ink' : 'text-ink-3'"
            >
              {{ step.label }}
            </span>
          </li>
        </ol>
      </div>

      <div class="mt-6 grid gap-6 lg:grid-cols-12">
        <div class="space-y-6 lg:col-span-8">
          <!-- Status action panels -->
          <section v-if="order.status === 'AWAITING_SHIPPING_QUOTE'" class="card p-5">
            <h2 class="flex items-center gap-2 text-base font-bold text-ink">
              <Truck :size="20" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
              در انتظار اعلام هزینه حمل
            </h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">
              سفارش شما ثبت شد. تیم هنربتن هزینه حمل را بر اساس مقصد و حجم بار محاسبه و اعلام می‌کند؛ پس از آن، مبلغ نهایی قرارداد آماده تأیید می‌شود.
            </p>

            <div v-if="isMock" class="mt-4 rounded-xl border border-dashed border-line-strong bg-canvas/70 p-4">
              <p class="text-[13px] font-bold text-ink">شبیه‌سازی اعلام کرایه توسط ادمین (فقط حالت نمایشی)</p>
              <div class="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <label for="mock-ship-cost" class="label">هزینه حمل (تومان)</label>
                  <input id="mock-ship-cost" v-model="shippingCost" type="text" inputmode="numeric" dir="ltr" placeholder="مثلاً 4500000" class="input input-ltr tabular" />
                </div>
                <div>
                  <label for="mock-ship-note" class="label">توضیح حمل <span class="font-normal text-ink-3">(اختیاری)</span></label>
                  <input id="mock-ship-note" v-model="shippingNote" type="text" placeholder="مثلاً خاور مسقف" class="input" />
                </div>
              </div>
              <p v-if="mockShippingError" class="field-error" role="alert">{{ mockShippingError }}</p>
              <button type="button" class="btn btn-dark btn-sm mt-3" :disabled="mockingShipping" @click="applyMockShipping">
                <Loader2 v-if="mockingShipping" :size="16" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                اعلام هزینه حمل
              </button>
            </div>
          </section>

          <section v-else-if="order.status === 'AWAITING_CONTRACT_ACCEPTANCE'" class="card p-5">
            <h2 class="flex items-center gap-2 text-base font-bold text-ink">
              <FileSignature :size="20" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
              قرارداد آماده بررسی و تأیید است
            </h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">
              مبلغ نهایی شامل اقلام و هزینه حمل مشخص شد. متن قرارداد را بررسی کنید؛ با تأیید آن، نسخه ثابت قرارداد ثبت و مرحله پرداخت بیعانه ۵٪ فعال می‌شود.
            </p>

            <div v-if="quoteWarnings.length" class="mt-3 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning" role="alert">
              <p class="flex items-center gap-2 font-bold">
                <AlertCircle :size="17" :stroke-width="1.75" class="shrink-0" aria-hidden="true" />
                موارد نیازمند بررسی پیش از تأیید قرارداد
              </p>
              <ul class="mt-1.5 list-disc space-y-1 ps-5">
                <li v-for="(w, i) in quoteWarnings" :key="i">{{ w }}</li>
              </ul>
            </div>
            <div v-else-if="hasExpiredItems" class="mt-3 flex items-start gap-2 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning" role="alert">
              <AlertCircle :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
              <p>اعتبار قیمت برخی اقلام استعلامی به پایان رسیده است. ابتدا آن‌ها را از فهرست اقلام حذف کنید تا امکان تأیید قرارداد فراهم شود.</p>
            </div>

            <div v-if="profileIncomplete" class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning">
              <span class="flex items-start gap-2">
                <UserRound :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
                برای تنظیم قرارداد، نام و نام خانوادگی خود را در پروفایل تکمیل کنید.
              </span>
              <NuxtLink to="/account" class="btn btn-outline btn-sm shrink-0">تکمیل پروفایل</NuxtLink>
            </div>

            <button type="button" class="btn btn-primary mt-4" :disabled="depositLocked || profileIncomplete" @click="openContractPreview">
              مشاهده و تأیید قرارداد
            </button>
          </section>

          <section v-else-if="order.status === 'AWAITING_DEPOSIT_PAYMENT'" class="card p-5">
            <h2 class="flex items-center gap-2 text-base font-bold text-ink">
              <CreditCard :size="20" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
              پرداخت بیعانه ۵٪
            </h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">
              قرارداد تأیید شده است. برای شروع تأمین و اجرا، ۵٪ مبلغ قرارداد را به‌صورت آنلاین پرداخت کنید. مانده مبلغ به‌صورت آفلاین تسویه می‌شود.
            </p>
            <div class="mt-4 flex flex-wrap items-end justify-between gap-4 rounded-xl bg-canvas px-4 py-3.5">
              <div>
                <p class="text-xs text-ink-3">مبلغ قابل پرداخت (۵٪ مبلغ قرارداد)</p>
                <p class="tabular mt-1 text-2xl font-extrabold text-ink">{{ formatToman(order.deposit_amount) }}</p>
              </div>
              <button type="button" class="btn btn-primary btn-lg" :disabled="paying || depositLocked" @click="payDeposit">
                <Loader2 v-if="paying" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                پرداخت آنلاین بیعانه
              </button>
            </div>
            <div v-if="quoteWarnings.length" class="mt-3 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning" role="alert">
              <ul class="list-disc space-y-1 ps-5">
                <li v-for="(w, i) in quoteWarnings" :key="i">{{ w }}</li>
              </ul>
            </div>
            <div v-else-if="hasExpiredItems" class="mt-3 flex items-start gap-2 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning" role="alert">
              <AlertCircle :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
              <p>اعتبار قیمت برخی اقلام استعلامی پیش از پرداخت به پایان رسیده است. برای ادامه با پشتیبانی هنربتن تماس بگیرید.</p>
            </div>
          </section>

          <section v-else-if="order.status === 'DEPOSIT_PAID_IN_PROGRESS'" class="card p-5">
            <h2 class="text-base font-bold text-ink">بیعانه پرداخت شد — سفارش در حال انجام است</h2>
            <p class="mt-2 text-sm leading-7 text-ink-2">
              پرداخت بیعانه تأیید شده و سفارش در جریان تأمین قرار دارد. مانده قرارداد از طریق واحد مالی هنربتن (نقدی، چک یا حواله) هماهنگ و در این صفحه ثبت می‌شود.
            </p>
          </section>

          <!-- Items -->
          <section class="card p-5">
            <h2 class="text-base font-bold text-ink">اقلام سفارش</h2>
            <ul class="mt-2 divide-y divide-line">
              <li v-for="item in order.items" :key="item.id" class="flex flex-col gap-2 py-3.5 sm:flex-row sm:items-start sm:justify-between">
                <div class="min-w-0">
                  <p class="text-sm font-bold leading-6 text-ink">{{ item.product_name_snapshot }}</p>
                  <p class="mt-0.5 text-xs leading-5 text-ink-3">
                    <template v-if="item.variant_name_snapshot && item.variant_name_snapshot !== 'پیش‌فرض'">{{ item.variant_name_snapshot }} — </template>
                    کد کالا: <bdi class="tabular">{{ item.sku_snapshot }}</bdi>
                  </p>
                  <p class="tabular mt-1 text-[13px] text-ink-2">
                    {{ formatQty(item.quantity) }} {{ item.sales_unit_snapshot }} × {{ formatToman(item.unit_price) }}
                  </p>
                  <div v-if="item.pricing_source === 'QUOTE' && item.quote_expires_at" class="mt-1.5">
                    <span v-if="isQuoteExpired(item)" class="badge border border-danger-line bg-danger-bg text-danger">اعتبار قیمت تمام شده</span>
                    <CountdownTimer v-else :expires-at="item.quote_expires_at" prefix="اعتبار قیمت" @expired="load(true)" />
                  </div>
                  <div v-if="isQuoteExpired(item) && canRemoveExpired" class="mt-2">
                    <HoldConfirmButton
                      label="حذف قلم منقضی‌شده (نگه دارید)"
                      busy-label="در حال حذف..."
                      :loading="actionLoading === `remove-${item.id}`"
                      size="sm"
                      :aria-label="`حذف ${item.product_name_snapshot} از سفارش (نگه دارید)`"
                      @confirm="removeExpired(item)"
                    />
                  </div>
                </div>
                <p class="tabular shrink-0 text-sm font-bold text-ink">{{ formatToman(item.line_total) }}</p>
              </li>
            </ul>
          </section>

          <!-- Payments ledger -->
          <section class="card p-5">
            <h2 class="text-base font-bold text-ink">پرداخت‌ها</h2>
            <p v-if="!order.payments.length" class="mt-2 text-sm leading-7 text-ink-2">هنوز پرداختی برای این سفارش ثبت نشده است.</p>
            <ul v-else class="mt-2 divide-y divide-line">
              <li v-for="p in order.payments" :key="p.id" class="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                <div>
                  <p class="font-medium text-ink">{{ PAYMENT_TYPE_LABEL[p.payment_type] }}</p>
                  <p class="mt-0.5 text-xs text-ink-3">
                    {{ p.paid_at ? `تاریخ پرداخت: ${formatDateTime(p.paid_at)}` : `ایجاد: ${formatDateTime(p.created_at)}` }}
                    <template v-if="p.reference_number"> — کد پیگیری: <bdi class="tabular">{{ p.reference_number }}</bdi><CopyButton :value="p.reference_number" label="کپی کد پیگیری پرداخت" class="align-middle" /></template>
                  </p>
                </div>
                <div class="flex flex-wrap items-center gap-3">
                  <button
                    v-if="p.has_attachment"
                    type="button"
                    class="btn btn-outline btn-sm"
                    :disabled="loadingReceiptId === p.id"
                    @click="openReceipt(p)"
                  >
                    <Loader2 v-if="loadingReceiptId === p.id" :size="14" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                    <ExternalLink v-else :size="14" :stroke-width="1.75" aria-hidden="true" />
                    مشاهده رسید
                  </button>
                  <span class="tabular font-bold text-ink">{{ formatToman(p.amount) }}</span>
                  <span class="badge" :class="TONE_CLASS[PAYMENT_STATUS[p.status].tone]">{{ PAYMENT_STATUS[p.status].label }}</span>
                </div>
              </li>
            </ul>
          </section>

          <!-- Contract snapshot -->
          <section v-if="order.contract" class="card p-5">
            <h2 class="flex items-center gap-2 text-base font-bold text-ink">
              <FileSignature :size="19" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
              قرارداد تأییدشده
            </h2>
            <dl class="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
              <div>
                <dt class="text-xs text-ink-3">تاریخ تأیید</dt>
                <dd class="mt-0.5 font-medium text-ink">{{ formatDateTime(order.contract.accepted_at) }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">مبلغ قرارداد در زمان تأیید</dt>
                <dd class="tabular mt-0.5 font-medium text-ink">{{ formatToman(order.contract.contract_total_snapshot) }}</dd>
              </div>
              <div>
                <dt class="text-xs text-ink-3">بیعانه در زمان تأیید</dt>
                <dd class="tabular mt-0.5 font-medium text-ink">{{ formatToman(order.contract.deposit_amount_snapshot) }}</dd>
              </div>
            </dl>
            <p class="mt-2 text-xs leading-5 text-ink-3">این نسخه به‌عنوان مرجع توافق اولیه نگهداری می‌شود و اصلاحات بعدی سفارش، آن را تغییر نمی‌دهد.</p>
            <button type="button" class="btn btn-outline btn-sm mt-3" @click="openAcceptedContract">مشاهده متن قرارداد</button>
          </section>

          <!-- Revisions -->
          <section v-if="order.revisions.length" class="card p-5">
            <h2 class="flex items-center gap-2 text-base font-bold text-ink">
              <History :size="19" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
              سوابق اصلاح سفارش
            </h2>
            <ul class="mt-2 divide-y divide-line">
              <li v-for="r in order.revisions" :key="r.id" class="py-3 text-sm">
                <p class="font-medium text-ink">{{ r.reason }}</p>
                <p class="mt-0.5 text-xs text-ink-3">{{ formatDateTime(r.created_at) }}</p>
              </li>
            </ul>
          </section>
        </div>

        <!-- Sidebar totals -->
        <aside class="space-y-6 lg:col-span-4">
          <div class="card p-5">
            <h2 class="text-base font-bold text-ink">صورت‌حساب</h2>
            <dl class="mt-3 space-y-2.5 text-sm">
              <div class="flex items-center justify-between gap-3">
                <dt class="text-ink-2">جمع اقلام</dt>
                <dd class="tabular font-medium text-ink">{{ formatToman(order.items_subtotal) }}</dd>
              </div>
              <div class="flex items-center justify-between gap-3">
                <dt class="text-ink-2">هزینه حمل</dt>
                <dd class="tabular font-medium text-ink">
                  <template v-if="order.status === 'AWAITING_SHIPPING_QUOTE'">در انتظار اعلام</template>
                  <template v-else>{{ order.shipping_cost > 0 ? formatToman(order.shipping_cost) : 'بدون هزینه' }}</template>
                </dd>
              </div>
              <div class="flex items-center justify-between gap-3 border-t border-line pt-2.5">
                <dt class="font-bold text-ink">مبلغ کل</dt>
                <dd class="tabular text-base font-extrabold text-ink">{{ formatToman(order.total_amount) }}</dd>
              </div>
              <div class="flex items-center justify-between gap-3">
                <dt class="text-ink-2">بیعانه ۵٪</dt>
                <dd class="tabular font-medium text-ink">{{ formatToman(order.deposit_amount) }}</dd>
              </div>
              <div class="flex items-center justify-between gap-3">
                <dt class="text-ink-2">پرداخت‌شده</dt>
                <dd class="tabular font-medium text-success">{{ formatToman(order.paid_amount) }}</dd>
              </div>
              <div class="flex items-center justify-between gap-3 border-t border-line pt-2.5">
                <dt class="font-bold text-ink">مانده</dt>
                <dd class="tabular text-base font-extrabold" :class="order.remaining_balance > 0 ? 'text-ink' : 'text-success'">{{ formatToman(order.remaining_balance) }}</dd>
              </div>
            </dl>
          </div>

          <div class="card p-5">
            <h2 class="text-base font-bold text-ink">تحویل</h2>
            <dl class="mt-3 space-y-2.5 text-sm">
              <div>
                <dt class="text-xs text-ink-3">روش تحویل</dt>
                <dd class="mt-0.5 font-medium text-ink">{{ SHIPPING_METHOD_LABEL[order.shipping_method] }}</dd>
              </div>
              <div v-if="order.shipping_address">
                <dt class="text-xs text-ink-3">نشانی</dt>
                <dd class="mt-0.5 leading-7 text-ink">{{ addressText }}</dd>
              </div>
              <div v-if="receiverText">
                <dt class="text-xs text-ink-3">گیرنده</dt>
                <dd class="mt-0.5 text-ink">{{ receiverText }}</dd>
              </div>
              <div v-if="order.shipping_note">
                <dt class="text-xs text-ink-3">توضیح حمل</dt>
                <dd class="mt-0.5 leading-7 text-ink-2">{{ order.shipping_note }}</dd>
              </div>
              <p v-if="order.shipping_method === 'COMPANY_DELIVERY'" class="text-[13px] leading-6 text-ink-3">
                هزینه حمل به‌صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌شود.
              </p>
              <p v-else class="text-[13px] leading-6 text-ink-3">نشانی تحویل حضوری: {{ site.address }}</p>
            </dl>
          </div>
        </aside>
      </div>

      <!-- Contract modal -->
      <BaseModal :open="contractOpen" :title="contractReadOnly ? 'متن قرارداد تأییدشده' : 'پیش‌نمایش قرارداد'" size="xl" @close="contractOpen = false">
        <div v-if="contractLoading" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
          <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
          در حال دریافت متن قرارداد
        </div>
        <div v-else-if="contractError && !contractHtml" class="py-6">
          <p class="rounded-lg border border-danger-line bg-danger-bg px-3.5 py-3 text-sm leading-7 text-danger" role="alert">{{ contractError }}</p>
        </div>
        <div v-else class="rounded-xl border border-line bg-white p-4 sm:p-6">
          <div class="contract-content" v-html="contractHtml" />
        </div>

        <template #footer>
          <template v-if="contractReadOnly">
            <div class="flex flex-wrap justify-end gap-2">
              <button type="button" class="btn btn-ghost" @click="contractOpen = false">بستن</button>
              <button type="button" class="btn btn-primary" @click="downloadContract">
                <Download :size="17" :stroke-width="1.75" aria-hidden="true" />
                دریافت نسخه قرارداد
              </button>
            </div>
          </template>
          <template v-else>
            <label class="flex cursor-pointer items-start gap-2.5 text-sm leading-7 text-ink">
              <input v-model="accepted" type="checkbox" class="mt-1.5 h-4 w-4 accent-[#1B4965]" />
              <span>متن قرارداد را مطالعه کردم و شرایط آن را می‌پذیرم.</span>
            </label>
            <p v-if="contractError" class="field-error" role="alert">{{ contractError }}</p>
            <div class="mt-3 flex flex-wrap justify-end gap-2">
              <button type="button" class="btn btn-ghost" @click="contractOpen = false">انصراف</button>
              <button type="button" class="btn btn-primary" :disabled="!accepted || accepting" @click="acceptContract">
                <Loader2 v-if="accepting" :size="17" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                تأیید قرارداد
              </button>
            </div>
          </template>
        </template>
      </BaseModal>
    </template>
  </div>
</template>
