<script setup lang="ts">
import { Loader2, ShoppingCart, Check, X, AlertCircle, Clock3, MessageSquareText } from 'lucide-vue-next'
import type { QuoteItemRead, QuoteRequest } from '~/types/api'
import * as api from '~/services/api'
import { errorMessage } from '~/services/errors'
import { isMockMode } from '~/services/http'

usePageSeo({ title: 'جزئیات استعلام قیمت', description: 'مشاهده قیمت اعلام‌شده و پذیرش یا رد آن در هنربتن', path: '/account/quotes', noindex: true })

const route = useRoute()
const ui = useUiStore()
const cart = useCartStore()

const quoteId = computed(() => String(route.params.id))
const quote = ref<QuoteRequest | null>(null)
const loading = ref(true)
const error = ref('')

async function load(silent = false) {
  if (!silent) loading.value = true
  error.value = ''
  try {
    quote.value = await api.getQuote(quoteId.value)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت اطلاعات استعلام ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(() => void load())
watch(quoteId, () => void load())

const busyItem = ref('')

async function decide(item: QuoteItemRead, decision: 'ACCEPT' | 'REJECT') {
  busyItem.value = item.id
  try {
    await api.decideQuoteItem(quoteId.value, item.id, decision)
    if (decision === 'ACCEPT') {
      ui.toast(`«${item.product_name}» با قیمت اعلام‌شده به سبد خرید اضافه شد.`, 'success')
      await cart.fetchCart()
    } else {
      ui.toast(`«${item.product_name}» رد شد.`, 'info')
    }
    await load(true)
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
    await load(true)
  } finally {
    busyItem.value = ''
  }
}

function totalFor(item: QuoteItemRead) {
  return item.quoted_unit_price != null ? Math.round(Number(item.quantity) * item.quoted_unit_price) : null
}

const acceptedCount = computed(() => quote.value?.items.filter((i) => i.status === 'ACCEPTED').length ?? 0)
const pendingItems = computed(() => quote.value?.items.filter((i) => i.status === 'PENDING') ?? [])
const isMock = computed(() => isMockMode())

// Mock-only: simulate the admin pricing response
interface MockRow {
  item_id: string
  product_name: string
  sales_unit: string
  quantity: string
  price: string
  hours: string
}
const mockRows = ref<MockRow[]>([])
const mockNote = ref('')
const mockSubmitting = ref(false)
const mockError = ref('')

watch(
  quote,
  (q) => {
    if (!q) return
    const pending = q.items.filter((i) => i.status === 'PENDING')
    mockRows.value = pending.map((item) => {
      const existing = mockRows.value.find((r) => r.item_id === item.id)
      return (
        existing ?? {
          item_id: item.id,
          product_name: item.product_name,
          sales_unit: item.sales_unit,
          quantity: item.quantity,
          price: '',
          hours: '48',
        }
      )
    })
  },
  { immediate: true },
)

async function submitMockResponse() {
  if (!quote.value) return
  mockError.value = ''
  const items: { item_id: string; quoted_unit_price: number; validity_hours: number }[] = []
  for (const row of mockRows.value) {
    const price = parseNumberInput(row.price)
    if (!Number.isFinite(price) || price <= 0) {
      mockError.value = `قیمت پیشنهادی برای «${row.product_name}» را به تومان وارد کنید.`
      return
    }
    const hours = parseNumberInput(row.hours)
    items.push({
      item_id: row.item_id,
      quoted_unit_price: Math.round(price),
      validity_hours: Number.isFinite(hours) && hours > 0 ? hours : 48,
    })
  }
  if (!items.length) {
    mockError.value = 'قلم در انتظار پاسخی وجود ندارد.'
    return
  }
  mockSubmitting.value = true
  try {
    quote.value = await api.mockRespondQuote(quoteId.value, { items, admin_note: mockNote.value.trim() || undefined })
    mockNote.value = ''
    mockRows.value = []
    ui.toast('پاسخ استعلام (حالت نمایشی) ثبت شد.', 'success')
  } catch (e) {
    mockError.value = errorMessage(e)
  } finally {
    mockSubmitting.value = false
  }
}
</script>

<template>
  <div>
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'استعلام‌های قیمت', to: '/account/quotes' }, { label: quote?.tracking_code ?? quoteId }]" />

    <SkeletonDetail v-if="loading" />

    <div v-else-if="error && !quote" class="card mt-5 p-5">
      <p class="text-sm text-danger" role="alert">{{ error }}</p>
      <div class="mt-3 flex gap-2">
        <button type="button" class="btn btn-outline btn-sm" @click="load()">تلاش دوباره</button>
        <NuxtLink to="/account/quotes" class="btn btn-ghost btn-sm">بازگشت به استعلام‌ها</NuxtLink>
      </div>
    </div>

    <template v-else-if="quote">
      <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-3">
          <h1 class="tabular flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            استعلام {{ quote.tracking_code }}
            <CopyButton :value="quote.tracking_code" label="کپی کد پیگیری استعلام" />
          </h1>
          <span class="badge" :class="TONE_CLASS[QUOTE_STATUS[quote.status].tone]">{{ QUOTE_STATUS[quote.status].label }}</span>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <button v-if="acceptedCount" type="button" class="btn btn-outline btn-sm" @click="ui.openCart()">
            <ShoppingCart :size="16" :stroke-width="1.75" aria-hidden="true" />
            مشاهده سبد خرید
          </button>
          <NuxtLink to="/products" class="btn btn-ghost btn-sm">استعلام جدید</NuxtLink>
        </div>
      </div>
      <p class="mt-1.5 text-[13px] text-ink-2">ثبت‌شده در {{ formatDateTime(quote.created_at) }}</p>
      <p v-if="quote.customer_note" class="mt-3 flex items-start gap-2 rounded-xl border border-line bg-surface px-3.5 py-3 text-[13px] leading-6 text-ink-2">
        <MessageSquareText :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0 text-ink-3" aria-hidden="true" />
        <span><span class="font-medium text-ink">توضیحات شما:</span> {{ quote.customer_note }}</span>
      </p>

      <ul class="mt-5 space-y-4">
        <li v-for="item in quote.items" :key="item.id" class="card p-5">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="min-w-0">
              <h2 class="text-[15px] font-bold leading-6 text-ink">{{ item.product_name }}</h2>
              <p class="mt-0.5 text-xs leading-5 text-ink-3">
                <template v-if="item.variant_name && item.variant_name !== 'پیش‌فرض'">{{ item.variant_name }} — </template>
                کد کالا: <bdi class="tabular">{{ item.sku }}</bdi>
              </p>
              <p class="tabular mt-1.5 text-[13px] text-ink-2">مقدار درخواستی: {{ formatQty(item.quantity) }} {{ item.sales_unit }}</p>
            </div>
            <span class="badge" :class="TONE_CLASS[QUOTE_ITEM_STATUS[item.status].tone]">{{ QUOTE_ITEM_STATUS[item.status].label }}</span>
          </div>

          <!-- Quoted price -->
          <div v-if="item.quoted_unit_price != null" class="mt-4 rounded-xl bg-canvas px-4 py-3.5">
            <div class="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p class="text-xs text-ink-3">قیمت واحد اعلام‌شده</p>
                <p class="tabular mt-0.5 text-lg font-extrabold text-ink">{{ formatToman(item.quoted_unit_price) }} <span class="text-xs font-normal text-ink-3">/ {{ item.sales_unit }}</span></p>
              </div>
              <div v-if="totalFor(item) != null" class="text-end">
                <p class="text-xs text-ink-3">جمع این قلم</p>
                <p class="tabular mt-0.5 text-lg font-extrabold text-ink">{{ formatToman(totalFor(item)!) }}</p>
              </div>
            </div>
            <p v-if="item.admin_note" class="mt-3 border-t border-line pt-3 text-[13px] leading-6 text-ink-2">
              <span class="font-medium text-ink">یادداشت کارشناس:</span> {{ item.admin_note }}
            </p>
            <div v-if="item.expires_at && (item.status === 'QUOTED' || item.status === 'ACCEPTED')" class="mt-3">
              <CountdownTimer :expires-at="item.expires_at" @expired="load(true)" />
            </div>
          </div>

          <!-- Actions by status -->
          <div class="mt-4 border-t border-line pt-4">
            <div v-if="item.status === 'PENDING'" class="flex items-center gap-2 text-[13px] leading-6 text-ink-2">
              <Clock3 :size="16" :stroke-width="1.75" class="shrink-0 text-warning" aria-hidden="true" />
              در انتظار اعلام قیمت توسط کارشناسان هنربتن
            </div>

            <div v-else-if="item.status === 'QUOTED'" class="flex flex-wrap items-center gap-2.5">
              <button type="button" class="btn btn-primary" :disabled="busyItem === item.id" @click="decide(item, 'ACCEPT')">
                <Loader2 v-if="busyItem === item.id" :size="17" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                <Check v-else :size="17" :stroke-width="1.75" aria-hidden="true" />
                پذیرش قیمت و افزودن به سبد
              </button>
              <HoldConfirmButton
                label="رد قیمت (نگه دارید)"
                busy-label="در حال رد..."
                :loading="busyItem === item.id"
                size="md"
                :aria-label="`رد قیمت ${item.product_name} (نگه دارید)`"
                @confirm="decide(item, 'REJECT')"
              >
                <template #icon>
                  <X :size="16" :stroke-width="1.75" class="shrink-0" />
                </template>
              </HoldConfirmButton>
            </div>

            <div v-else-if="item.status === 'ACCEPTED'" class="flex flex-wrap items-center justify-between gap-3">
              <p class="flex items-center gap-1.5 text-[13px] text-success">
                <Check :size="16" :stroke-width="1.75" aria-hidden="true" />
                قیمت پذیرفته و به سبد خرید اضافه شد.
              </p>
              <button type="button" class="btn btn-outline btn-sm" @click="ui.openCart()">مشاهده سبد خرید</button>
            </div>

            <div v-else-if="item.status === 'EXPIRED'" class="flex flex-wrap items-center justify-between gap-3">
              <p class="flex items-center gap-1.5 text-[13px] text-danger">
                <AlertCircle :size="16" :stroke-width="1.75" aria-hidden="true" />
                اعتبار این قیمت به پایان رسیده است.
              </p>
              <NuxtLink to="/products" class="btn btn-outline btn-sm">ثبت استعلام جدید</NuxtLink>
            </div>

            <div v-else class="flex flex-wrap items-center justify-between gap-3">
              <p class="flex items-center gap-1.5 text-[13px] text-ink-2">
                <X :size="16" :stroke-width="1.75" aria-hidden="true" />
                این قیمت را نپذیرفتید.
              </p>
              <NuxtLink to="/products" class="btn btn-outline btn-sm">ثبت استعلام جدید</NuxtLink>
            </div>
          </div>
        </li>
      </ul>

      <!-- Mock-only: simulate admin pricing response -->
      <details v-if="isMock && pendingItems.length" class="card mt-5 p-5">
        <summary class="cursor-pointer list-none text-sm font-bold text-ink">شبیه‌سازی پاسخ کارشناس (فقط حالت نمایشی)</summary>
        <p class="mt-2 text-[13px] leading-6 text-ink-2">در نسخه واقعی، کارشناس هنربتن قیمت هر قلم و مدت اعتبار آن را از پنل مدیریت ثبت می‌کند. این فرم فقط برای آزمودن مسیر «اعلام قیمت → پذیرش → سبد خرید» است.</p>
        <div class="mt-4 space-y-4">
          <div v-for="row in mockRows" :key="row.item_id" class="grid gap-3 rounded-xl border border-line bg-canvas/60 p-4 sm:grid-cols-[1fr_180px_140px]">
            <div class="sm:self-end">
              <p class="text-sm font-medium text-ink">{{ row.product_name }}</p>
              <p class="text-xs text-ink-3">مقدار: {{ formatQty(row.quantity) }} {{ row.sales_unit }}</p>
            </div>
            <div>
              <label :for="`mock-price-${row.item_id}`" class="label">قیمت واحد (تومان)</label>
              <input :id="`mock-price-${row.item_id}`" v-model="row.price" type="text" inputmode="numeric" dir="ltr" class="input input-ltr tabular" placeholder="مثلاً 2500000" />
            </div>
            <div>
              <label :for="`mock-hours-${row.item_id}`" class="label">اعتبار (ساعت)</label>
              <input :id="`mock-hours-${row.item_id}`" v-model="row.hours" type="text" inputmode="numeric" dir="ltr" class="input input-ltr tabular" />
            </div>
          </div>
          <div>
            <label for="mock-admin-note" class="label">یادداشت کارشناس <span class="font-normal text-ink-3">(اختیاری)</span></label>
            <input id="mock-admin-note" v-model="mockNote" type="text" class="input" placeholder="مثلاً قیمت شامل حمل تا درب کارگاه نیست" />
          </div>
          <p v-if="mockError" class="field-error" role="alert">{{ mockError }}</p>
          <button type="button" class="btn btn-dark" :disabled="mockSubmitting" @click="submitMockResponse">
            <Loader2 v-if="mockSubmitting" :size="17" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
            ثبت پاسخ کارشناس
          </button>
        </div>
      </details>
    </template>
  </div>
</template>
