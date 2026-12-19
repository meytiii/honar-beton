<script setup lang="ts">
import { Loader2, Warehouse, Truck, AlertCircle, ShieldCheck, UserRound } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import type { PriceUpdate, ShippingMethod } from '~/types/api'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'
import { errorMessage, isApiError } from '~/services/errors'
import { apiFieldErrors, checkoutAddressSchema, focusFirstInvalid } from '~/utils/validation'

usePageSeo({
  title: 'تکمیل و ثبت سفارش',
  description: 'تأیید سبد خرید، انتخاب روش تحویل و ثبت سفارش مصالح ساختمانی در هنربتن.',
  path: '/checkout',
  noindex: true,
})

const auth = useAuthStore()
const cart = useCartStore()
const ui = useUiStore()
const queryClient = useQueryClient()

const { scrollTo } = useSmoothScroll()
const shippingMethod = ref<ShippingMethod>('CUSTOMER_PICKUP')
const submitting = ref(false)
const serverError = ref('')
const priceChanges = ref<PriceUpdate[] | null>(null)

const emptyAddress = { province: '', city: '', street: '', postal_code: '', receiver_name: '', receiver_phone: '' }
const pickupAddressSchema = z.object({
  province: z.string(),
  city: z.string(),
  street: z.string(),
  postal_code: z.string(),
  receiver_name: z.string(),
  receiver_phone: z.string(),
})

// Address fields are only validated when delivery is selected.
const { errors, defineField, handleSubmit, setErrors } = useForm({
  validationSchema: computed(() =>
    toTypedSchema(shippingMethod.value === 'COMPANY_DELIVERY' ? checkoutAddressSchema : pickupAddressSchema),
  ),
  initialValues: emptyAddress,
})
const [province] = defineField('province')
const [city] = defineField('city')
const [street] = defineField('street')
const [postalCode] = defineField('postal_code')
const [receiverName] = defineField('receiver_name')
const [receiverPhone] = defineField('receiver_phone')

watch(
  () => auth.isAuthenticated,
  (authed) => {
    if (authed) void cart.fetchCart()
  },
)

onMounted(() => {
  if (auth.isAuthenticated) void cart.fetchCart()
})

const submitOrder = handleSubmit(
  async (values) => {
    serverError.value = ''
    submitting.value = true
    try {
      const shipping_address =
        shippingMethod.value === 'COMPANY_DELIVERY'
          ? {
              Province: String(values.province ?? '').trim(),
              City: String(values.city ?? '').trim(),
              Street: String(values.street ?? '').trim(),
              PostalCode: toEnDigits(String(values.postal_code ?? '')).trim(),
              ReceiverName: String(values.receiver_name ?? '').trim(),
              ReceiverPhone: normalizePhoneInput(String(values.receiver_phone ?? '')),
            }
          : null
      const order = await ui.toastPromise(
        api.createOrder({ shipping_method: shippingMethod.value, shipping_address }),
        { loading: 'در حال ثبت سفارش…', success: 'سفارش با موفقیت ثبت شد.', error: false },
      )
      priceChanges.value = null
      cart.clear()
      void queryClient.invalidateQueries({ queryKey: queryKeys.account.orders() })
      await navigateTo(`/account/orders/${order.order_number}`)
    } catch (e) {
      if (isApiError(e) && e.code === 'PRICE_CHANGED') {
        priceChanges.value = (e.details.updated_items as PriceUpdate[]) ?? []
        await cart.fetchCart()
      } else if (isApiError(e) && e.code === 'CHECKOUT_LOCKED') {
        serverError.value = e.message
        await cart.fetchCart()
      } else {
        const fieldErrors = apiFieldErrors(e)
        if (Object.keys(fieldErrors).length) {
          setErrors(fieldErrors)
          void focusFirstInvalid(scrollTo, document.querySelector('#checkout-form'))
        } else {
          serverError.value = errorMessage(e, 'ثبت سفارش ناموفق بود. لطفاً دوباره تلاش کنید.')
        }
      }
    } finally {
      submitting.value = false
    }
  },
  () => void focusFirstInvalid(scrollTo, document.querySelector('#checkout-form')),
)

async function confirmPriceChanges() {
  priceChanges.value = null
  await cart.fetchCart()
  await submitOrder()
}

const profileIncomplete = computed(() => !auth.user?.full_name)
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'تکمیل سفارش' }]" />
    <h1 class="mt-4 text-2xl font-bold text-ink sm:text-3xl">تکمیل سفارش</h1>

    <div v-if="!auth.isAuthenticated" class="card mx-auto mt-6 max-w-md px-6 py-12 text-center">
      <span class="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
        <UserRound :size="26" :stroke-width="1.5" aria-hidden="true" />
      </span>
      <h2 class="mt-4 text-lg font-bold text-ink">برای ثبت سفارش وارد شوید</h2>
      <p class="mt-2 text-sm leading-7 text-ink-2">سبد خرید و سفارش‌های شما با شماره موبایل پیگیری می‌شود. ورود با کد یک‌بارمصرف پیامکی انجام می‌شود.</p>
      <button type="button" class="btn btn-primary mt-5" @click="ui.openAuth()">ورود / ثبت‌نام با پیامک</button>
    </div>

    <div v-else-if="cart.loading && !cart.cart" class="mt-6 grid gap-6 lg:grid-cols-12" aria-hidden="true">
      <div class="space-y-6 lg:col-span-7">
        <div class="card p-5">
          <Skeleton class="h-4 w-28" />
          <div class="mt-4 grid gap-3 sm:grid-cols-2">
            <Skeleton class="h-20 rounded-xl" />
            <Skeleton class="h-20 rounded-xl" />
          </div>
        </div>
        <div class="card p-5">
          <Skeleton class="h-4 w-28" />
          <div class="mt-4 space-y-3">
            <Skeleton class="h-10 w-full rounded-lg" />
            <Skeleton class="h-10 w-full rounded-lg" />
            <Skeleton class="h-10 w-2/3 rounded-lg" />
          </div>
        </div>
      </div>
      <div class="lg:col-span-5">
        <div class="card p-5">
          <Skeleton class="h-4 w-24" />
          <div class="mt-4 space-y-3">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-5/6" />
            <Skeleton class="h-3.5 w-2/3" />
          </div>
          <Skeleton class="mt-5 h-10 w-full rounded-lg" />
        </div>
      </div>
    </div>

    <div v-else-if="!cart.cart || !cart.items.length" class="card mx-auto mt-6 max-w-md px-6 py-12 text-center">
      <div class="mx-auto mb-3 h-28 w-28">
        <SmartImage
          src="/images/Empty_Shopping_Cart.webp"
          alt=""
          :width="800"
          :height="800"
          loading="lazy"
          fallback-src="/images/Empty_Shopping_Cart.webp"
          img-class="h-full w-full object-contain mix-blend-multiply"
        />
      </div>
      <h2 class="text-lg font-bold text-ink">سبد خرید شما خالی است</h2>
      <p class="mt-2 text-sm leading-7 text-ink-2">برای ثبت سفارش، ابتدا محصولات مورد نیاز را به سبد خرید اضافه کنید.</p>
      <NuxtLink to="/products" class="btn btn-primary mt-5">مشاهده محصولات</NuxtLink>
    </div>

    <div v-else-if="cart.cart && !cart.canCheckout" class="card mx-auto mt-6 max-w-xl p-6">
      <p class="flex items-center gap-2 text-base font-bold text-warning">
        <AlertCircle :size="20" :stroke-width="1.75" aria-hidden="true" />
        برای ثبت سفارش، موارد زیر را برطرف کنید
      </p>
      <ul class="mt-3 list-disc space-y-1.5 ps-5 text-sm leading-7 text-ink-2">
        <li v-for="(b, i) in cart.blockers" :key="i">{{ b }}</li>
      </ul>
      <div class="mt-5 flex flex-wrap gap-3">
        <button type="button" class="btn btn-primary" @click="ui.openCart()">بازگشت به سبد خرید</button>
        <NuxtLink to="/account/quotes" class="btn btn-outline">مشاهده استعلام‌ها</NuxtLink>
      </div>
    </div>

    <form v-else id="checkout-form" class="mt-6 grid gap-6 lg:grid-cols-12" novalidate @submit.prevent="submitOrder">
      <div class="space-y-6 lg:col-span-7">
        <!-- Shipping method -->
        <section class="card p-5">
          <h2 class="text-base font-bold text-ink">روش تحویل</h2>
          <div class="mt-4 grid gap-3 sm:grid-cols-2" role="radiogroup" aria-label="روش تحویل">
            <label
              class="flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-brand"
              :class="shippingMethod === 'CUSTOMER_PICKUP' ? 'border-brand bg-brand-tint/60' : 'border-line-strong hover:border-brand'"
            >
              <input v-model="shippingMethod" type="radio" value="CUSTOMER_PICKUP" class="sr-only" />
              <Warehouse :size="20" :stroke-width="1.75" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
              <span>
                <span class="block text-sm font-bold text-ink">تحویل حضوری</span>
                <span class="mt-1 block text-[13px] leading-6 text-ink-2">بدون هزینه حمل؛ از محل هنربتن در زنجان، قیدار</span>
              </span>
            </label>
            <label
              class="flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-brand"
              :class="shippingMethod === 'COMPANY_DELIVERY' ? 'border-brand bg-brand-tint/60' : 'border-line-strong hover:border-brand'"
            >
              <input v-model="shippingMethod" type="radio" value="COMPANY_DELIVERY" class="sr-only" />
              <Truck :size="20" :stroke-width="1.75" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
              <span>
                <span class="block text-sm font-bold text-ink">ارسال با باربری</span>
                <span class="mt-1 block text-[13px] leading-6 text-ink-2">کرایه پس‌کرایه؛ پس از ثبت سفارش، هزینه حمل اعلام و به مبلغ اضافه می‌شود</span>
              </span>
            </label>
          </div>
        </section>

        <!-- Delivery address -->
        <section v-if="shippingMethod === 'COMPANY_DELIVERY'" class="card p-5">
          <h2 class="text-base font-bold text-ink">نشانی تحویل</h2>
          <div class="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label for="ship-province" class="label">استان</label>
              <input id="ship-province" v-model="province" type="text" class="input" :aria-invalid="errors.province ? 'true' : undefined" aria-describedby="ship-province-error" />
              <p v-if="errors.province" id="ship-province-error" class="field-error" role="alert">{{ errors.province }}</p>
            </div>
            <div>
              <label for="ship-city" class="label">شهر</label>
              <input id="ship-city" v-model="city" type="text" class="input" :aria-invalid="errors.city ? 'true' : undefined" aria-describedby="ship-city-error" />
              <p v-if="errors.city" id="ship-city-error" class="field-error" role="alert">{{ errors.city }}</p>
            </div>
            <div class="sm:col-span-2">
              <label for="ship-street" class="label">نشانی کامل</label>
              <textarea id="ship-street" v-model="street" rows="2" placeholder="خیابان، کوچه، پلاک و واحد" class="input" :aria-invalid="errors.street ? 'true' : undefined" aria-describedby="ship-street-error" />
              <p v-if="errors.street" id="ship-street-error" class="field-error" role="alert">{{ errors.street }}</p>
            </div>
            <div>
              <label for="ship-postal" class="label">کد پستی</label>
              <input id="ship-postal" v-model="postalCode" type="text" inputmode="numeric" dir="ltr" maxlength="10" class="input input-ltr tabular" :aria-invalid="errors.postal_code ? 'true' : undefined" aria-describedby="ship-postal-error" />
              <p v-if="errors.postal_code" id="ship-postal-error" class="field-error" role="alert">{{ errors.postal_code }}</p>
            </div>
            <div>
              <label for="ship-receiver" class="label">نام گیرنده</label>
              <input id="ship-receiver" v-model="receiverName" type="text" autocomplete="name" class="input" :aria-invalid="errors.receiver_name ? 'true' : undefined" aria-describedby="ship-receiver-error" />
              <p v-if="errors.receiver_name" id="ship-receiver-error" class="field-error" role="alert">{{ errors.receiver_name }}</p>
            </div>
            <div class="sm:col-span-2">
              <label for="ship-phone" class="label">شماره موبایل گیرنده</label>
              <input
                id="ship-phone"
                v-model="receiverPhone"
                type="tel"
                inputmode="tel"
                autocomplete="tel"
                dir="ltr"
                placeholder="09xxxxxxxxx"
                class="input input-ltr tabular sm:max-w-xs"
                :aria-invalid="errors.receiver_phone ? 'true' : undefined"
                aria-describedby="ship-phone-error"
              />
              <p v-if="errors.receiver_phone" id="ship-phone-error" class="field-error" role="alert">{{ errors.receiver_phone }}</p>
            </div>
          </div>
        </section>

        <!-- Customer info -->
        <section class="card p-5">
          <h2 class="text-base font-bold text-ink">اطلاعات سفارش‌دهنده</h2>
          <dl class="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
            <div class="flex gap-2">
              <dt class="text-ink-2">نام:</dt>
              <dd class="font-medium text-ink">{{ auth.user?.full_name || '—' }}</dd>
            </div>
            <div class="flex gap-2">
              <dt class="text-ink-2">کد ملی:</dt>
              <dd class="tabular font-medium text-ink">{{ auth.user?.national_id ? toFaDigits(auth.user.national_id) : '—' }}</dd>
            </div>
          </dl>
          <div v-if="profileIncomplete" class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-warning-line bg-warning-bg px-3.5 py-3 text-[13px] leading-6 text-warning">
            <span>برای تنظیم قرارداد، نام و نام خانوادگی خود را در پروفایل تکمیل کنید.</span>
            <NuxtLink to="/account" class="btn btn-outline btn-sm shrink-0">تکمیل پروفایل</NuxtLink>
          </div>
        </section>
      </div>

      <!-- Summary -->
      <aside class="lg:col-span-5">
        <div class="card p-5 lg:sticky lg:top-24">
          <h2 class="text-base font-bold text-ink">خلاصه سفارش</h2>
          <ul class="mt-3 divide-y divide-line">
            <li v-for="item in cart.items" :key="item.id" class="flex items-start justify-between gap-3 py-3 text-sm">
              <div class="min-w-0">
                <p class="font-bold leading-6 text-ink">{{ item.product_name }}</p>
                <p class="mt-0.5 text-xs leading-5 text-ink-3">
                  <span class="tabular">{{ formatQty(item.effective_quantity) }} {{ item.sales_unit }}</span>
                  <template v-if="item.variant_name && item.variant_name !== 'پیش‌فرض'"> — {{ item.variant_name }}</template>
                </p>
              </div>
              <span class="tabular shrink-0 font-medium text-ink">
                <CountUp v-if="item.line_total != null" :value="item.line_total" :format="formatToman" />
                <template v-else>—</template>
              </span>
            </li>
          </ul>

          <dl class="mt-2 space-y-2 border-t border-line pt-4 text-sm">
            <div class="flex items-center justify-between">
              <dt class="text-ink-2">جمع اقلام</dt>
              <dd class="tabular font-medium text-ink"><CountUp :value="cart.subtotal" :format="formatToman" /></dd>
            </div>
            <div class="flex items-center justify-between">
              <dt class="text-ink-2">هزینه حمل</dt>
              <dd class="text-ink">{{ shippingMethod === 'CUSTOMER_PICKUP' ? 'تحویل حضوری — بدون هزینه' : 'پس از اعلام هنربتن' }}</dd>
            </div>
            <div class="flex items-center justify-between">
              <dt class="text-ink-2">پیش‌پرداخت آنلاین ۵٪</dt>
              <dd class="text-ink-2">پس از تأیید قرارداد</dd>
            </div>
          </dl>

          <div class="mt-4 flex items-start gap-2 rounded-lg border border-info-line bg-info-bg px-3 py-2.5 text-[13px] leading-6 text-info">
            <ShieldCheck :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
            <p>پس از ثبت سفارش، قرارداد را بررسی و تأیید می‌کنید و سپس ۵٪ مبلغ قرارداد را به‌صورت آنلاین پرداخت می‌کنید.</p>
          </div>

          <div v-if="serverError" class="mt-4 rounded-lg border border-danger-line bg-danger-bg px-3.5 py-3 text-[13px] leading-6 text-danger" role="alert">
            {{ serverError }}
          </div>

          <button type="submit" class="btn btn-primary btn-lg btn-block mt-4" :disabled="submitting">
            <Loader2 v-if="submitting" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
            ثبت سفارش
          </button>
          <p class="mt-3 text-xs leading-5 text-ink-3">
            با ثبت سفارش،
            <NuxtLink to="/terms" class="link-underline">قوانین و مقررات</NuxtLink>
            و
            <NuxtLink to="/privacy" class="link-underline">حریم خصوصی</NuxtLink>
            هنربتن را می‌پذیرید.
          </p>
        </div>
      </aside>
    </form>

    <!-- Price change re-confirmation -->
    <BaseModal :open="!!priceChanges" title="تغییر قیمت برخی اقلام" size="md" @close="priceChanges = null">
      <p class="text-sm leading-7 text-ink-2">قیمت اقلام زیر از زمان افزودن به سبد تغییر کرده است. برای ثبت سفارش، قیمت‌های جدید را تأیید کنید:</p>
      <ul class="mt-4 divide-y divide-line rounded-xl border border-line">
        <li v-for="u in priceChanges ?? []" :key="u.item_id" class="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-sm">
          <span class="font-medium text-ink">{{ u.variant_name }}</span>
          <span class="tabular text-[13px]">
            <span class="text-ink-3 line-through">{{ formatToman(u.old_price) }}</span>
            <span class="mx-1.5 text-ink-3">←</span>
            <span class="font-bold text-ink">{{ formatToman(u.new_price) }}</span>
          </span>
        </li>
      </ul>
      <template #footer>
        <div class="flex flex-wrap justify-end gap-2">
          <button type="button" class="btn btn-ghost" @click="priceChanges = null">انصراف</button>
          <button type="button" class="btn btn-primary" :disabled="submitting" @click="confirmPriceChanges">تأیید قیمت‌های جدید و ثبت سفارش</button>
        </div>
      </template>
    </BaseModal>
  </div>
</template>
