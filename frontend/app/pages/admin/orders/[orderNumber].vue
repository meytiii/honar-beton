<script setup lang="ts">
import { ChevronRight, Plus, X } from 'lucide-vue-next'
import type { OrderDetail, PaymentRecord } from '~/types/api'
import * as api from '~/services/api'
import * as adminApi from '~/services/admin'
import { isMockMode } from '~/services/http'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'جزئیات سفارش', description: 'مدیریت وضعیت، هزینه حمل، پرداخت‌ها و اقلام سفارش در پنل مدیریت هنربتن', path: '/admin/orders', noindex: true })

const { can } = useAdmin()
const route = useRoute()
const ui = useUiStore()
const orderNumber = computed(() => String(route.params.orderNumber ?? ''))

const order = ref<OrderDetail | null>(null)
const loading = ref(true)
const error = ref('')

async function load() {
  if (!can('orders.view')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    order.value = await adminApi.adminGetOrder(orderNumber.value)
    syncReviseFromOrder()
    if (can('orders.edit_post_deposit') && order.value.status === 'DEPOSIT_PAID_IN_PROGRESS') void loadFixedVariants()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت سفارش ناموفق بود.')
  } finally {
    loading.value = false
  }
}
onMounted(load)

const isFinal = computed(() => order.value?.status === 'COMPLETED' || order.value?.status === 'CANCELLED')
const canComplete = computed(() => order.value?.status === 'DEPOSIT_PAID_IN_PROGRESS')

// ----- set shipping -----
const shippingForm = reactive({ shipping_cost: '', shipping_note: '' })
const shippingError = ref('')
const savingShipping = ref(false)

async function saveShipping() {
  shippingError.value = ''
  const cost = Number(shippingForm.shipping_cost)
  if (!Number.isFinite(cost) || cost < 0 || String(shippingForm.shipping_cost).trim() === '') {
    shippingError.value = 'هزینه حمل باید عددی مثبت یا صفر باشد.'
    return
  }
  savingShipping.value = true
  try {
    order.value = await adminApi.adminSetShipping(orderNumber.value, {
      shipping_cost: Math.round(cost),
      shipping_note: shippingForm.shipping_note.trim() || null,
    })
    ui.toast('هزینه حمل اعلام شد.')
  } catch (e) {
    shippingError.value = errorMessage(e, 'اعلام هزینه حمل ناموفق بود.')
  } finally {
    savingShipping.value = false
  }
}

// ----- change status -----
const pendingStatus = ref<'COMPLETED' | 'CANCELLED' | null>(null)
const changingStatus = ref(false)

async function applyStatus(status: 'COMPLETED' | 'CANCELLED') {
  changingStatus.value = true
  try {
    order.value = await adminApi.adminSetOrderStatus(orderNumber.value, status)
    pendingStatus.value = null
    ui.toast('وضعیت سفارش به‌روزرسانی شد.')
  } catch (e) {
    pendingStatus.value = null
    ui.toast(errorMessage(e, 'تغییر وضعیت ناموفق بود.'), 'error')
  } finally {
    changingStatus.value = false
  }
}

// ----- manual payment -----
const paymentForm = reactive({
  payment_type: 'MANUAL_CASH',
  amount: '',
  status: '',
  paid_at: '',
  reference_number: '',
  check_due_date: '',
  notes: '',
})
const paymentFile = ref<File | null>(null)
const paymentFileInput = ref<HTMLInputElement | null>(null)
const paymentError = ref('')
const savingPayment = ref(false)

const paymentTypeOptions = MANUAL_PAYMENT_TYPE_OPTIONS
const initialStatusOptions = [
  { value: '', label: 'خودکار بر اساس نوع پرداخت' },
  { value: 'VERIFIED', label: 'تأییدشده' },
  { value: 'PENDING', label: 'در انتظار تأیید' },
]

function onPaymentFile(e: Event) {
  paymentFile.value = (e.target as HTMLInputElement).files?.[0] ?? null
}

async function saveManualPayment() {
  paymentError.value = ''
  const amount = Number(paymentForm.amount)
  if (!Number.isFinite(amount) || amount <= 0 || String(paymentForm.amount).trim() === '') {
    paymentError.value = 'مبلغ پرداخت باید عددی مثبت (تومان) باشد.'
    return
  }
  if (paymentForm.payment_type === 'MANUAL_CHECK' && !paymentForm.check_due_date) {
    paymentError.value = 'برای پرداخت چکی، تاریخ سررسید الزامی است.'
    return
  }
  savingPayment.value = true
  try {
    await adminApi.adminRecordManualPayment(orderNumber.value, {
      payment_type: paymentForm.payment_type as 'MANUAL_CASH' | 'MANUAL_BANK_TRANSFER' | 'MANUAL_CHECK' | 'MANUAL_INSTALLMENT',
      amount: Math.round(amount),
      status: paymentForm.status ? (paymentForm.status as 'PENDING' | 'VERIFIED') : undefined,
      paid_at: paymentForm.paid_at ? new Date(paymentForm.paid_at).toISOString() : undefined,
      reference_number: paymentForm.reference_number.trim() || undefined,
      check_due_date: paymentForm.payment_type === 'MANUAL_CHECK' ? paymentForm.check_due_date : undefined,
      notes: paymentForm.notes.trim() || undefined,
      attachment: paymentFile.value,
    })
    paymentForm.amount = ''
    paymentForm.status = ''
    paymentForm.paid_at = ''
    paymentForm.reference_number = ''
    paymentForm.check_due_date = ''
    paymentForm.notes = ''
    paymentFile.value = null
    if (paymentFileInput.value) paymentFileInput.value.value = ''
    ui.toast('پرداخت دستی ثبت شد.')
    await load()
  } catch (e) {
    paymentError.value = errorMessage(e, 'ثبت پرداخت دستی ناموفق بود.')
  } finally {
    savingPayment.value = false
  }
}

// ----- payment status -----
const paymentStatusOptions = [
  { value: 'PENDING', label: PAYMENT_STATUS.PENDING.label },
  { value: 'VERIFIED', label: PAYMENT_STATUS.VERIFIED.label },
  { value: 'BOUNCED', label: PAYMENT_STATUS.BOUNCED.label },
]
const updatingPaymentId = ref<string | null>(null)

async function changePaymentStatus(payment: PaymentRecord, value: string | number | null | undefined) {
  if (!value || value === payment.status) return
  updatingPaymentId.value = payment.id
  try {
    await adminApi.adminUpdatePaymentStatus(payment.id, value as 'PENDING' | 'VERIFIED' | 'BOUNCED')
    ui.toast('وضعیت پرداخت به‌روزرسانی شد.')
    await load()
  } catch (e) {
    ui.toast(errorMessage(e, 'تغییر وضعیت پرداخت ناموفق بود.'), 'error')
  } finally {
    updatingPaymentId.value = null
  }
}

async function openReceipt(payment: PaymentRecord) {
  try {
    const res = await api.getPaymentReceiptUrl(payment.id)
    window.open(res.url, '_blank', 'noopener,noreferrer')
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت رسید پرداخت ناموفق بود.'), 'error')
  }
}

// ----- revise items (post-deposit) -----
const reviseQty = reactive<Record<string, string>>({})
const reviseRemove = reactive<Record<string, boolean>>({})
const reviseAdds = ref<{ variant_id: string; quantity: string }[]>([])
const reviseReason = ref('')
const reviseError = ref('')
const savingRevise = ref(false)
const fixedVariantOptions = ref<{ value: string; label: string }[]>([])
const loadingVariants = ref(false)

function syncReviseFromOrder() {
  for (const key of Object.keys(reviseQty)) delete reviseQty[key]
  for (const key of Object.keys(reviseRemove)) delete reviseRemove[key]
  for (const item of order.value?.items ?? []) {
    reviseQty[item.id] = item.quantity
    reviseRemove[item.id] = false
  }
}

async function loadFixedVariants() {
  if (fixedVariantOptions.value.length || loadingVariants.value) return
  loadingVariants.value = true
  try {
    const products = await adminApi.adminGetProducts()
    const opts: { value: string; label: string }[] = []
    for (const p of products) {
      if (!p.is_active) continue
      for (const v of p.variants) {
        if (!v.is_active || v.pricing_type !== 'FIXED' || v.fixed_price == null) continue
        opts.push({ value: v.id, label: `${p.name} — ${v.variant_name} (${formatToman(v.fixed_price)})` })
      }
    }
    fixedVariantOptions.value = opts
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت فهرست واریانت‌ها ناموفق بود.'), 'error')
  } finally {
    loadingVariants.value = false
  }
}

function addReviseRow() {
  reviseAdds.value.push({ variant_id: '', quantity: '' })
}

function removeReviseRow(index: number) {
  reviseAdds.value.splice(index, 1)
}

async function saveRevision() {
  if (!order.value) return
  reviseError.value = ''
  if (!reviseReason.value.trim()) {
    reviseError.value = 'ثبت دلیل ویرایش الزامی است.'
    return
  }
  const items: { item_id: string; quantity: string }[] = []
  const remove_item_ids: string[] = []
  for (const item of order.value.items) {
    if (reviseRemove[item.id]) remove_item_ids.push(item.id)
    else {
      const qty = String(reviseQty[item.id] ?? '').trim()
      if (qty && Number(qty) !== Number(item.quantity)) items.push({ item_id: item.id, quantity: qty })
    }
  }
  const add_items: { variant_id: string; quantity: string }[] = []
  for (const row of reviseAdds.value) {
    if (!row.variant_id && !row.quantity) continue
    if (!row.variant_id || !(Number(row.quantity) > 0)) {
      reviseError.value = 'برای اقلام جدید، واریانت و مقدار معتبر وارد کنید.'
      return
    }
    add_items.push({ variant_id: row.variant_id, quantity: row.quantity })
  }
  if (!items.length && !remove_item_ids.length && !add_items.length) {
    reviseError.value = 'حداقل یک تغییر برای ویرایش سفارش لازم است.'
    return
  }
  savingRevise.value = true
  try {
    order.value = await adminApi.adminReviseOrderItems(orderNumber.value, {
      reason: reviseReason.value.trim(),
      items,
      add_items,
      remove_item_ids,
    })
    reviseReason.value = ''
    reviseAdds.value = []
    syncReviseFromOrder()
    ui.toast('اقلام سفارش ویرایش شد و در تاریخچه ثبت گردید.')
  } catch (e) {
    reviseError.value = errorMessage(e, 'ویرایش اقلام ناموفق بود.')
  } finally {
    savingRevise.value = false
  }
}

function revisionTotal(snapshot: unknown): number | null {
  if (!snapshot || typeof snapshot !== 'object') return null
  const total = (snapshot as Record<string, unknown>).total_amount
  return typeof total === 'number' ? total : null
}
</script>

<template>
  <div v-if="!can('orders.view')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده سفارش‌ها را ندارید.</div>
  <div v-else>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <NuxtLink to="/admin/orders" class="inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brand-hover">
        <ChevronRight :size="16" :stroke-width="1.75" aria-hidden="true" />
        بازگشت به فهرست سفارش‌ها
      </NuxtLink>
      <RefreshButton :refresh="load" />
    </div>

    <div v-if="loading" class="mt-4 space-y-3" aria-hidden="true">
      <div class="h-24 rounded-xl skeleton-shimmer" />
      <div class="h-56 rounded-xl skeleton-shimmer" />
    </div>
    <div v-else-if="error" class="card mt-4 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
    </div>

    <template v-else-if="order">
      <div class="mt-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 class="flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            سفارش <span class="tabular" dir="ltr">{{ order.order_number }}</span>
            <CopyButton :value="order.order_number" label="کپی شماره سفارش" />
          </h1>
          <p class="mt-1.5 text-sm text-ink-2">ثبت‌شده در {{ formatDateTime(order.created_at) }} — روش تحویل: {{ SHIPPING_METHOD_LABEL[order.shipping_method] }}</p>
        </div>
        <span class="badge" :class="TONE_CLASS[ORDER_STATUS[order.status].tone]">{{ ORDER_STATUS[order.status].label }}</span>
      </div>

      <div v-if="order.quote_expiration_warnings.length" class="mt-4 rounded-xl bg-warning-bg p-4 text-sm leading-7 text-warning" role="status">
        <p v-for="(w, i) in order.quote_expiration_warnings" :key="i">{{ w }}</p>
      </div>

      <!-- status actions -->
      <section v-if="can('orders.change_status') && !isFinal" class="card mt-4 p-4" aria-labelledby="status-actions-title">
        <h2 id="status-actions-title" class="text-sm font-bold text-ink">تغییر وضعیت سفارش</h2>
        <div class="mt-3 flex flex-wrap items-center gap-2">
          <template v-if="pendingStatus">
            <span class="text-sm text-ink-2">
              {{ pendingStatus === 'COMPLETED' ? 'سفارش تکمیل‌شده اعلام شود؟' : 'سفارش لغو شود؟ این کار قابل بازگشت نیست.' }}
            </span>
            <button type="button" class="btn btn-primary btn-sm" :disabled="changingStatus" @click="applyStatus(pendingStatus)">
              {{ changingStatus ? 'در حال ثبت…' : 'تأیید' }}
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="pendingStatus = null">انصراف</button>
          </template>
          <template v-else>
            <button
              v-if="canComplete"
              type="button"
              class="btn btn-primary btn-sm"
              :disabled="order.remaining_balance > 0"
              :title="order.remaining_balance > 0 ? 'تا تسویه کامل مانده قرارداد امکان‌پذیر نیست' : undefined"
              @click="pendingStatus = 'COMPLETED'"
            >
              تکمیل سفارش
            </button>
            <button type="button" class="btn btn-outline btn-sm" @click="pendingStatus = 'CANCELLED'">لغو سفارش</button>
            <p v-if="canComplete && order.remaining_balance > 0" class="text-xs text-ink-3">تکمیل سفارش پس از تسویه کامل مانده ({{ formatToman(order.remaining_balance) }}) امکان‌پذیر است.</p>
          </template>
        </div>
      </section>

      <!-- shipping -->
      <section v-if="order.status === 'AWAITING_SHIPPING_QUOTE' && can('orders.set_shipping')" class="card mt-4 p-5" aria-labelledby="shipping-title">
        <h2 id="shipping-title" class="text-base font-bold text-ink">اعلام هزینه حمل</h2>
        <p class="mt-1 text-sm text-ink-2">سفارش در انتظار اعلام کرایه ارسال است. پس از ثبت، مبلغ نهایی و بیعانه محاسبه و قرارداد برای مشتری قابل تأیید می‌شود.</p>
        <form class="mt-4 grid gap-4 sm:grid-cols-2" novalidate @submit.prevent="saveShipping">
          <div>
            <label for="shipping-cost" class="label">هزینه حمل (تومان) <span aria-hidden="true">*</span></label>
            <input id="shipping-cost" v-model="shippingForm.shipping_cost" type="number" min="0" class="input input-ltr" dir="ltr" />
          </div>
          <div>
            <label for="shipping-note" class="label">توضیح هزینه حمل</label>
            <input id="shipping-note" v-model="shippingForm.shipping_note" type="text" class="input" placeholder="مثلاً کرایه باربری تا درب کارگاه" />
          </div>
          <p v-if="shippingError" class="text-sm text-danger sm:col-span-2" role="alert">{{ shippingError }}</p>
          <div class="sm:col-span-2">
            <button type="submit" class="btn btn-primary btn-sm" :disabled="savingShipping">{{ savingShipping ? 'در حال ثبت…' : 'ثبت هزینه حمل' }}</button>
          </div>
        </form>
      </section>
      <p v-else-if="order.status === 'AWAITING_SHIPPING_QUOTE'" class="card mt-4 p-4 text-sm text-ink-2">این سفارش در انتظار اعلام هزینه حمل است؛ نقش شما مجوز ثبت هزینه حمل را ندارد.</p>

      <!-- items -->
      <section class="mt-4" aria-labelledby="items-title">
        <h2 id="items-title" class="text-base font-bold text-ink">اقلام سفارش</h2>
        <div class="card mt-3 overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-4 py-3 text-center font-medium">محصول / واریانت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">منبع قیمت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">مقدار</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">قیمت واحد</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">جمع ردیف</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in order.items" :key="item.id" class="border-t border-line align-middle">
                <td class="px-4 py-3 text-center">
                  <p class="font-medium text-ink">{{ item.product_name_snapshot }}</p>
                  <p class="text-xs text-ink-2">{{ item.variant_name_snapshot }} — <span class="tabular" dir="ltr">{{ item.sku_snapshot }}</span></p>
                  <p v-if="item.pricing_source === 'QUOTE' && item.quote_expires_at" class="tabular mt-1 text-xs text-ink-3">اعتبار قیمت استعلام: {{ formatDateTime(item.quote_expires_at) }}</p>
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-center">
                  <span class="badge" :class="item.pricing_source === 'FIXED' ? TONE_CLASS.brand : TONE_CLASS.info">{{ item.pricing_source === 'FIXED' ? 'قیمت ثابت' : 'استعلامی' }}</span>
                </td>
                <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink">{{ formatQty(item.quantity) }} {{ item.sales_unit_snapshot }}</td>
                <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink">{{ formatToman(item.unit_price) }}</td>
                <td class="tabular whitespace-nowrap px-4 py-3 text-center font-medium text-ink">{{ formatToman(item.line_total) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- totals -->
      <div class="mt-4 grid gap-4 lg:grid-cols-2">
        <section class="card p-5" aria-labelledby="totals-title">
          <h2 id="totals-title" class="text-base font-bold text-ink">مبالغ قرارداد</h2>
          <dl class="mt-3 space-y-2 text-sm">
            <div class="flex justify-between gap-4"><dt class="text-ink-2">جمع اقلام</dt><dd class="tabular font-medium text-ink">{{ formatToman(order.items_subtotal) }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">هزینه حمل</dt><dd class="tabular font-medium text-ink">{{ formatToman(order.shipping_cost) }}</dd></div>
            <div class="flex justify-between gap-4 border-t border-line pt-2"><dt class="font-medium text-ink">مبلغ کل</dt><dd class="tabular font-bold text-ink">{{ formatToman(order.total_amount) }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">بیعانه</dt><dd class="tabular font-medium text-ink">{{ formatToman(order.deposit_amount) }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="text-ink-2">پرداخت‌شده</dt><dd class="tabular font-medium text-ink">{{ formatToman(order.paid_amount) }}</dd></div>
            <div class="flex justify-between gap-4"><dt class="font-medium text-ink">مانده</dt><dd class="tabular font-bold text-ink">{{ formatToman(order.remaining_balance) }}</dd></div>
          </dl>
          <p v-if="order.shipping_note" class="mt-3 border-t border-line pt-3 text-sm leading-7 text-ink-2"><span class="font-medium text-ink">توضیح حمل: </span>{{ order.shipping_note }}</p>
        </section>

        <section class="card p-5" aria-labelledby="address-title">
          <h2 id="address-title" class="text-base font-bold text-ink">نشانی تحویل</h2>
          <template v-if="order.shipping_address">
            <dl class="mt-3 space-y-2 text-sm">
              <div v-if="order.shipping_address.ReceiverName" class="flex justify-between gap-4"><dt class="text-ink-2">تحویل‌گیرنده</dt><dd class="font-medium text-ink">{{ order.shipping_address.ReceiverName }}</dd></div>
              <div v-if="order.shipping_address.ReceiverPhone" class="flex justify-between gap-4"><dt class="text-ink-2">تلفن</dt><dd class="tabular font-medium text-ink" dir="ltr">{{ displayPhone(order.shipping_address.ReceiverPhone) }}</dd></div>
              <div v-if="order.shipping_address.Province || order.shipping_address.City" class="flex justify-between gap-4"><dt class="text-ink-2">استان / شهر</dt><dd class="font-medium text-ink">{{ [order.shipping_address.Province, order.shipping_address.City].filter(Boolean).join('، ') }}</dd></div>
              <div v-if="order.shipping_address.Street"><dt class="text-ink-2">نشانی</dt><dd class="mt-1 leading-7 text-ink">{{ order.shipping_address.Street }}</dd></div>
              <div v-if="order.shipping_address.PostalCode" class="flex justify-between gap-4"><dt class="text-ink-2">کد پستی</dt><dd class="tabular font-medium text-ink" dir="ltr">{{ order.shipping_address.PostalCode }}</dd></div>
            </dl>
          </template>
          <p v-else class="mt-3 text-sm text-ink-2">تحویل حضوری است و نشانی ثبت نشده.</p>
        </section>
      </div>

      <!-- payments -->
      <section class="mt-6" aria-labelledby="payments-title">
        <h2 id="payments-title" class="text-base font-bold text-ink">پرداخت‌ها</h2>
        <div class="card mt-3 overflow-x-auto lg:overflow-visible">
          <div v-if="!order.payments.length" class="p-6 text-center text-sm text-ink-2">هنوز پرداختی برای این سفارش ثبت نشده است.</div>
          <table v-else class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th scope="col" class="px-4 py-3 text-center font-medium">نوع پرداخت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">مبلغ</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">تاریخ پرداخت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">شماره پیگیری / توضیحات</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">وضعیت</th>
                <th scope="col" class="px-4 py-3 text-center font-medium">رسید</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="payment in order.payments" :key="payment.id" class="border-t border-line align-middle">
                <td class="whitespace-nowrap px-4 py-3 text-center font-medium text-ink">{{ PAYMENT_TYPE_LABEL[payment.payment_type] }}</td>
                <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink">{{ formatToman(payment.amount) }}</td>
                <td class="tabular whitespace-nowrap px-4 py-3 text-center text-ink-2">{{ payment.paid_at ? formatDateTime(payment.paid_at) : '—' }}</td>
                <td class="px-4 py-3 text-center text-ink-2">
                  <span v-if="payment.reference_number" class="tabular block" dir="ltr">{{ payment.reference_number }}</span>
                  <span v-if="payment.check_due_date" class="tabular block text-xs">سررسید چک: {{ formatDate(payment.check_due_date) }}</span>
                  <span v-if="payment.notes" class="block text-xs leading-6">{{ payment.notes }}</span>
                  <span v-if="!payment.reference_number && !payment.check_due_date && !payment.notes" class="text-ink-3">—</span>
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-center">
                  <template v-if="can('payments.update_status') && payment.payment_type.startsWith('MANUAL_')">
                    <div class="mx-auto w-36">
                      <AnimatedDropdown
                        :model-value="payment.status"
                        :options="paymentStatusOptions"
                        size="sm"
                        :disabled="updatingPaymentId === payment.id"
                        :label="`تغییر وضعیت پرداخت ${formatToman(payment.amount)}`"
                        block
                        @update:model-value="changePaymentStatus(payment, $event)"
                      />
                    </div>
                  </template>
                  <span v-else class="badge" :class="TONE_CLASS[PAYMENT_STATUS[payment.status].tone]">{{ PAYMENT_STATUS[payment.status].label }}</span>
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-center">
                  <button v-if="payment.has_attachment && !isMockMode()" type="button" class="btn btn-ghost btn-sm" @click="openReceipt(payment)">دریافت رسید</button>
                  <span v-else class="text-ink-3">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="can('payments.record_manual') && order.status === 'DEPOSIT_PAID_IN_PROGRESS'" class="card mt-3 p-5">
          <h3 class="text-sm font-bold text-ink">ثبت پرداخت دستی (نقدی، کارت به کارت، چک، اقساط)</h3>
          <form class="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3" novalidate @submit.prevent="saveManualPayment">
            <div>
              <label for="payment-type" class="label">نوع پرداخت <span aria-hidden="true">*</span></label>
              <AnimatedDropdown id="payment-type" v-model="paymentForm.payment_type" :options="paymentTypeOptions" block />
            </div>
            <div>
              <label for="payment-amount" class="label">مبلغ (تومان) <span aria-hidden="true">*</span></label>
              <input id="payment-amount" v-model="paymentForm.amount" type="number" min="1" class="input input-ltr" dir="ltr" />
            </div>
            <div>
              <label for="payment-status" class="label">وضعیت اولیه</label>
              <AnimatedDropdown id="payment-status" v-model="paymentForm.status" :options="initialStatusOptions" block />
            </div>
            <div>
              <label for="payment-paid-at" class="label">تاریخ و زمان پرداخت</label>
              <input id="payment-paid-at" v-model="paymentForm.paid_at" type="datetime-local" class="input input-ltr" dir="ltr" />
            </div>
            <div>
              <label for="payment-reference" class="label">شماره پیگیری / مرجع</label>
              <input id="payment-reference" v-model="paymentForm.reference_number" type="text" class="input" dir="ltr" />
            </div>
            <div v-if="paymentForm.payment_type === 'MANUAL_CHECK'">
              <label for="payment-due" class="label">تاریخ سررسید چک <span aria-hidden="true">*</span></label>
              <input id="payment-due" v-model="paymentForm.check_due_date" type="date" class="input input-ltr" dir="ltr" />
            </div>
            <div class="sm:col-span-2 xl:col-span-2">
              <label for="payment-notes" class="label">توضیحات</label>
              <input id="payment-notes" v-model="paymentForm.notes" type="text" class="input" />
            </div>
            <div>
              <label for="payment-attachment" class="label">تصویر رسید / چک (حداکثر ۵ مگابایت)</label>
              <input
                id="payment-attachment"
                ref="paymentFileInput"
                type="file"
                accept="image/*,application/pdf"
                class="block w-full rounded-[10px] border border-line bg-surface px-3 py-2 text-sm text-ink file:me-3 file:rounded-lg file:border-0 file:bg-brand-tint file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-brand"
                @change="onPaymentFile"
              />
            </div>
            <p v-if="paymentError" class="text-sm text-danger sm:col-span-2 xl:col-span-3" role="alert">{{ paymentError }}</p>
            <div class="sm:col-span-2 xl:col-span-3">
              <button type="submit" class="btn btn-primary btn-sm" :disabled="savingPayment">{{ savingPayment ? 'در حال ثبت…' : 'ثبت پرداخت' }}</button>
            </div>
          </form>
        </div>
      </section>

      <!-- revisions -->
      <section v-if="can('orders.edit_post_deposit') && order.status === 'DEPOSIT_PAID_IN_PROGRESS'" class="card mt-6 p-5" aria-labelledby="revise-title">
        <h2 id="revise-title" class="text-base font-bold text-ink">ویرایش اقلام سفارش</h2>
        <p class="mt-1 text-sm leading-7 text-ink-2">
          پس از پذیرش قرارداد، اقلام از دید مشتری قابل حذف نیستند. ویرایش شما در تاریخچه سفارش ثبت می‌شود، مبالغ و مانده را به‌روز می‌کند و نسخه پذیرفته‌شده قرارداد را تغییر نمی‌دهد.
        </p>
        <form class="mt-4 space-y-4" novalidate @submit.prevent="saveRevision">
          <div class="overflow-x-auto rounded-xl border border-line lg:overflow-visible">
            <table class="w-full text-sm">
              <thead class="bg-canvas text-xs text-ink-2">
                <tr>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">قلم</th>
                  <th scope="col" class="w-40 px-3 py-2.5 text-center font-medium">مقدار</th>
                  <th scope="col" class="w-28 px-3 py-2.5 text-center font-medium">حذف</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in order.items" :key="item.id" class="border-t border-line align-middle">
                  <td class="px-3 py-2.5 text-center">
                    <p class="font-medium" :class="reviseRemove[item.id] ? 'text-ink-3 line-through' : 'text-ink'">{{ item.product_name_snapshot }} — {{ item.variant_name_snapshot }}</p>
                    <p class="text-xs text-ink-3">{{ item.sales_unit_snapshot }} — مقدار فعلی: <span class="tabular">{{ formatQty(item.quantity) }}</span></p>
                  </td>
                  <td class="px-3 py-2.5 text-center">
                    <label :for="`revise-qty-${item.id}`" class="sr-only">مقدار جدید {{ item.product_name_snapshot }}</label>
                    <input
                      :id="`revise-qty-${item.id}`"
                      v-model="reviseQty[item.id]"
                      type="text"
                      inputmode="decimal"
                      class="input input-ltr mx-auto h-9 text-center"
                      :disabled="reviseRemove[item.id]"
                    />
                  </td>
                  <td class="px-3 py-2.5 text-center">
                    <label class="inline-flex items-center justify-center gap-2 text-xs text-ink-2">
                      <input v-model="reviseRemove[item.id]" type="checkbox" class="h-4 w-4 accent-[var(--color-danger)]" />
                      حذف شود
                    </label>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div>
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h3 class="text-sm font-bold text-ink">افزودن قلم جدید (فقط واریانت‌های قیمت‌ثابت فعال)</h3>
              <button type="button" class="btn btn-outline btn-sm" :disabled="loadingVariants" @click="addReviseRow">
                <Plus :size="15" :stroke-width="1.75" aria-hidden="true" />
                افزودن قلم
              </button>
            </div>
            <div v-if="!reviseAdds.length" class="mt-2 text-xs text-ink-3">قلم جدیدی برای افزودن انتخاب نشده است.</div>
            <div v-for="(row, index) in reviseAdds" :key="index" class="mt-3 grid gap-3 sm:grid-cols-[1fr_10rem_auto] sm:items-end">
              <div>
                <label :for="`revise-add-variant-${index}`" class="label">واریانت</label>
                <AnimatedDropdown
                  :id="`revise-add-variant-${index}`"
                  v-model="row.variant_id"
                  :options="fixedVariantOptions"
                  :placeholder="loadingVariants ? 'در حال دریافت…' : 'انتخاب واریانت'"
                  block
                />
              </div>
              <div>
                <label :for="`revise-add-qty-${index}`" class="label">مقدار</label>
                <input :id="`revise-add-qty-${index}`" v-model="row.quantity" type="text" inputmode="decimal" class="input input-ltr" dir="ltr" />
              </div>
              <button type="button" class="btn btn-danger-ghost btn-sm" :aria-label="`حذف قلم جدید ${toFaDigits(index + 1)}`" @click="removeReviseRow(index)">
                <X :size="16" :stroke-width="1.75" aria-hidden="true" />
                حذف
              </button>
            </div>
          </div>

          <div>
            <label for="revise-reason" class="label">دلیل ویرایش <span aria-hidden="true">*</span></label>
            <textarea id="revise-reason" v-model="reviseReason" class="input" rows="2" placeholder="مثلاً اصلاح مقدار سفارش طبق توافق تلفنی با مشتری" />
          </div>
          <p v-if="reviseError" class="text-sm text-danger" role="alert">{{ reviseError }}</p>
          <button type="submit" class="btn btn-primary btn-sm" :disabled="savingRevise">{{ savingRevise ? 'در حال ثبت…' : 'ثبت ویرایش اقلام' }}</button>
        </form>

        <div v-if="order.revisions.length" class="mt-5 border-t border-line pt-4">
          <h3 class="text-sm font-bold text-ink">تاریخچه ویرایش‌ها</h3>
          <ul class="mt-2 space-y-2">
            <li v-for="rev in order.revisions" :key="rev.id" class="rounded-xl bg-canvas p-3 text-sm">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <p class="font-medium text-ink">{{ rev.reason }}</p>
                <p class="tabular text-xs text-ink-3">{{ formatDateTime(rev.created_at) }}</p>
              </div>
              <p v-if="revisionTotal(rev.previous_snapshot) !== null || revisionTotal(rev.new_snapshot) !== null" class="tabular mt-1.5 text-xs text-ink-2">
                مبلغ کل: {{ revisionTotal(rev.previous_snapshot) !== null ? formatToman(revisionTotal(rev.previous_snapshot)!) : '—' }}
                ← {{ revisionTotal(rev.new_snapshot) !== null ? formatToman(revisionTotal(rev.new_snapshot)!) : '—' }}
              </p>
              <details class="mt-2 text-xs text-ink-2">
                <summary class="cursor-pointer font-medium text-brand">مشاهده جزئیات تغییر</summary>
                <div class="mt-2 grid gap-2 lg:grid-cols-2">
                  <div>
                    <p class="mb-1 font-medium text-ink">قبل از ویرایش</p>
                    <pre class="max-h-48 overflow-auto rounded-lg bg-surface p-2 text-[11px] leading-5" dir="ltr">{{ prettyJson(rev.previous_snapshot) }}</pre>
                  </div>
                  <div>
                    <p class="mb-1 font-medium text-ink">بعد از ویرایش</p>
                    <pre class="max-h-48 overflow-auto rounded-lg bg-surface p-2 text-[11px] leading-5" dir="ltr">{{ prettyJson(rev.new_snapshot) }}</pre>
                  </div>
                </div>
              </details>
            </li>
          </ul>
        </div>
      </section>

      <section v-else-if="order.revisions.length" class="card mt-6 p-5">
        <h2 class="text-base font-bold text-ink">تاریخچه ویرایش‌ها</h2>
        <ul class="mt-3 space-y-2">
          <li v-for="rev in order.revisions" :key="rev.id" class="rounded-xl bg-canvas p-3 text-sm">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="font-medium text-ink">{{ rev.reason }}</p>
              <p class="tabular text-xs text-ink-3">{{ formatDateTime(rev.created_at) }}</p>
            </div>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>
