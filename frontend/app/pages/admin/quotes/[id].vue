<script setup lang="ts">
import { Banknote, ChevronRight } from 'lucide-vue-next'
import type { AdminQuoteRequest, QuoteItemRead } from '~/types/api'
import * as adminApi from '~/services/admin'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'جزئیات استعلام قیمت', description: 'پاسخ به اقلام استعلام قیمت در پنل مدیریت هنربتن', path: '/admin/quotes', noindex: true })

const { can } = useAdmin()
const route = useRoute()
const ui = useUiStore()
const id = computed(() => String(route.params.id ?? ''))

const quote = ref<AdminQuoteRequest | null>(null)
const loading = ref(true)
const error = ref('')

async function load() {
  if (!can('quotes.respond')) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  try {
    quote.value = await adminApi.adminGetQuote(id.value)
  } catch (e) {
    error.value = errorMessage(e, 'دریافت استعلام ناموفق بود.')
  } finally {
    loading.value = false
  }
}
onMounted(load)

// ----- answer modal -----
const answerItem = ref<QuoteItemRead | null>(null)
const answerForm = reactive({ quoted_unit_price: '', validity_hours: '', admin_note: '' })
const answerError = ref('')
const savingAnswer = ref(false)

function openAnswer(item: QuoteItemRead) {
  answerItem.value = item
  answerForm.quoted_unit_price = ''
  answerForm.validity_hours = ''
  answerForm.admin_note = ''
  answerError.value = ''
}

async function submitAnswer() {
  if (!answerItem.value) return
  answerError.value = ''
  const price = Number(answerForm.quoted_unit_price)
  if (!Number.isFinite(price) || price < 1) {
    answerError.value = 'قیمت اعلام‌شده باید عددی مثبت (تومان) باشد.'
    return
  }
  const payload: { quoted_unit_price: number; validity_hours?: number; admin_note?: string } = { quoted_unit_price: Math.round(price) }
  if (String(answerForm.validity_hours).trim() !== '') {
    const hours = Number(answerForm.validity_hours)
    if (!Number.isFinite(hours) || hours < 1 || hours > 8760) {
      answerError.value = 'مدت اعتبار باید عددی بین ۱ تا ۸۷۶۰ ساعت باشد.'
      return
    }
    payload.validity_hours = Math.round(hours)
  }
  if (answerForm.admin_note.trim()) payload.admin_note = answerForm.admin_note.trim()
  savingAnswer.value = true
  try {
    await adminApi.adminRespondQuoteItem(id.value, answerItem.value.id, payload)
    answerItem.value = null
    ui.toast('قیمت اعلام شد و به مشتری اطلاع داده شد.')
    await load()
  } catch (e) {
    answerError.value = errorMessage(e, 'ثبت پاسخ ناموفق بود.')
  } finally {
    savingAnswer.value = false
  }
}
</script>

<template>
  <div v-if="!can('quotes.respond')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و پاسخ به استعلام‌ها را ندارید.</div>
  <div v-else>
    <div class="flex flex-wrap items-center justify-between gap-3">
      <NuxtLink to="/admin/quotes" class="inline-flex items-center gap-1 text-sm font-medium text-brand hover:text-brand-hover">
        <ChevronRight :size="16" :stroke-width="1.75" aria-hidden="true" />
        بازگشت به فهرست استعلام‌ها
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

    <template v-else-if="quote">
      <div class="mt-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 class="flex items-center gap-1 text-xl font-bold text-ink sm:text-2xl">
            استعلام <span class="tabular">{{ quote.tracking_code }}</span>
            <CopyButton :value="quote.tracking_code" label="کپی کد پیگیری استعلام" />
          </h1>
          <p class="mt-1.5 text-sm text-ink-2">
            مشتری: <span class="font-medium text-ink">{{ quote.user.full_name || '—' }}</span>
            <span class="tabular mx-1" dir="ltr">{{ displayPhone(quote.user.phone_number) }}</span>
            — ثبت‌شده در {{ formatDateTime(quote.created_at) }}
          </p>
        </div>
        <span class="badge" :class="TONE_CLASS[QUOTE_STATUS[quote.status].tone]">{{ QUOTE_STATUS[quote.status].label }}</span>
      </div>

      <p v-if="quote.customer_note" class="card mt-4 p-4 text-sm leading-7 text-ink-2">
        <span class="font-medium text-ink">یادداشت مشتری: </span>{{ quote.customer_note }}
      </p>

      <div class="card mt-4 overflow-x-auto lg:overflow-visible">
        <table class="w-full text-sm">
          <thead class="bg-canvas text-xs text-ink-2">
            <tr>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">محصول / واریانت</th>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">درخواست مشتری</th>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">وضعیت</th>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">قیمت واحد اعلام‌شده</th>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">اعتبار قیمت</th>
              <th scope="col" class="px-3 py-2.5 text-center font-medium">عملیات</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in quote.items" :key="item.id" class="border-t border-line align-middle">
              <td class="px-3 py-2.5 text-center">
                <p class="font-medium text-ink">{{ item.product_name }}</p>
                <p class="text-xs text-ink-2">{{ item.variant_name }} — <span class="tabular" dir="ltr">{{ item.sku }}</span></p>
              </td>
              <td class="tabular whitespace-nowrap px-3 py-2.5 text-center text-ink">{{ formatQty(item.quantity) }} {{ item.sales_unit }}</td>
              <td class="whitespace-nowrap px-3 py-2.5 text-center">
                <span class="badge" :class="TONE_CLASS[QUOTE_ITEM_STATUS[item.status].tone]">{{ QUOTE_ITEM_STATUS[item.status].label }}</span>
              </td>
              <td class="px-3 py-2.5 text-center">
                <template v-if="item.quoted_unit_price != null">
                  <span class="tabular font-bold text-ink">{{ formatToman(item.quoted_unit_price) }}</span>
                  <span class="block text-xs text-ink-3">برای هر {{ item.sales_unit }}</span>
                </template>
                <span v-else class="text-ink-3">—</span>
              </td>
              <td class="px-3 py-2.5 text-center text-ink-2">
                <template v-if="item.expires_at">
                  <span class="tabular">{{ formatDateTime(item.expires_at) }}</span>
                  <CountdownTimer v-if="item.status === 'QUOTED' || item.status === 'ACCEPTED'" :expires-at="item.expires_at" class="mt-1 block text-xs" />
                </template>
                <span v-else>—</span>
              </td>
              <td class="px-3 py-2.5 text-center">
                <Hint v-if="item.status === 'PENDING'" content="اعلام قیمت" :delay="150">
                  <button
                    type="button"
                    class="btn btn-primary mx-auto grid h-9 w-9 place-items-center p-0"
                    aria-label="اعلام قیمت"
                    @click="openAnswer(item)"
                  >
                    <Banknote :size="17" :stroke-width="1.75" aria-hidden="true" />
                  </button>
                </Hint>
                <div v-else-if="item.admin_note" class="mx-auto max-w-[14rem] text-center text-xs leading-6 text-ink-2">
                  <span class="font-medium text-ink">یادداشت: </span>{{ item.admin_note }}
                </div>
                <span v-else class="text-ink-3">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <BaseModal :open="!!answerItem" title="اعلام قیمت قلم استعلام" size="lg" @close="answerItem = null">
        <p v-if="answerItem" class="text-sm text-ink-2">
          {{ answerItem.product_name }} — {{ answerItem.variant_name }}
          <span class="tabular block text-xs text-ink-3">درخواست مشتری: {{ formatQty(answerItem.quantity) }} {{ answerItem.sales_unit }}</span>
        </p>
        <form id="quote-answer-form" class="mt-4 grid gap-3.5 sm:grid-cols-2" novalidate @submit.prevent="submitAnswer">
          <div>
            <label for="answer-price" class="label">قیمت واحد (تومان) <span aria-hidden="true">*</span></label>
            <input id="answer-price" v-model="answerForm.quoted_unit_price" type="number" min="1" class="input input-ltr" dir="ltr" />
          </div>
          <div>
            <label for="answer-hours" class="label">مدت اعتبار قیمت (ساعت)</label>
            <input id="answer-hours" v-model="answerForm.validity_hours" type="number" min="1" max="8760" class="input input-ltr" dir="ltr" placeholder="پیش‌فرض تنظیمات سیستم" />
          </div>
          <div class="sm:col-span-2">
            <label for="answer-note" class="label">یادداشت برای مشتری</label>
            <textarea id="answer-note" v-model="answerForm.admin_note" class="input" rows="2" />
          </div>
          <p v-if="answerError" class="text-sm text-danger sm:col-span-2" role="alert">{{ answerError }}</p>
        </form>
        <template #footer>
          <div class="flex justify-end gap-2">
            <button type="button" class="btn btn-outline btn-sm" @click="answerItem = null">انصراف</button>
            <button type="submit" form="quote-answer-form" class="btn btn-primary btn-sm" :disabled="savingAnswer">
              {{ savingAnswer ? 'در حال ثبت…' : 'ثبت قیمت' }}
            </button>
          </div>
        </template>
      </BaseModal>
    </template>
  </div>
</template>
