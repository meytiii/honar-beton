<script setup lang="ts">
import { Minus, Plus, ShoppingCart, Loader2, Info, CheckCircle2, ShieldCheck } from 'lucide-vue-next'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { useForm } from 'vee-validate'
import { toTypedSchema } from '@vee-validate/zod'
import { z } from 'zod'
import type { CategoryFilter, PublicProduct, QuoteRequest } from '~/types/api'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'
import { errorMessage, isApiError } from '~/services/errors'
import { apiFieldErrors, focusFirstInvalid, quantityStringSchema } from '~/utils/validation'

const route = useRoute()
const { scrollTo } = useSmoothScroll()
const ui = useUiStore()
const auth = useAuthStore()
const cart = useCartStore()
const queryClient = useQueryClient()

const slug = computed(() => String(route.params.slug))
const notFoundError = () => createError({ statusCode: 404, statusMessage: 'محصول مورد نظر پیدا نشد.', fatal: true })

const productKey = computed(() => queryKeys.products.detail(slug.value))
const fetchProduct = (s: string) => api.getProduct(s)
if (import.meta.server) {
  try {
    await queryClient.fetchQuery({ queryKey: productKey.value, queryFn: () => fetchProduct(slug.value) })
  } catch {
    throw notFoundError()
  }
}
const { data: productData, error } = useQuery({
  queryKey: productKey,
  queryFn: () => fetchProduct(slug.value),
  retry: (count, e) => count < 2 && !(isApiError(e) && e.status === 404),
})
watch(
  error,
  (e) => {
    if (e) showError(notFoundError())
  },
  { immediate: true },
)

const product = computed(() => productData.value as PublicProduct | undefined)
const productPath = computed(() => `/products/${product.value?.slug ?? slug.value}`)
const categorySlug = computed(() => product.value?.category.slug ?? '')

const filtersKey = computed(() => queryKeys.categories.filters(categorySlug.value))
const { data: filtersData } = useQuery({
  queryKey: filtersKey,
  queryFn: () => api.getCategoryFilters(categorySlug.value).catch(() => [] as CategoryFilter[]),
  enabled: computed(() => !!categorySlug.value),
})
const filters = computed(() => filtersData.value ?? [])

async function fetchRelated(s: string): Promise<PublicProduct[]> {
  const current = product.value
  if (!current) return []
  const list = await api.getProducts({ category: current.category.slug })
  const others = list.filter((p) => p.slug !== current.slug)
  if (others.length >= 3) return others.slice(0, 3)
  const all = await api.getProducts()
  return [...others, ...all.filter((p) => p.slug !== current.slug && !others.some((o) => o.slug === p.slug))].slice(0, 3)
}

const relatedKey = computed(() => queryKeys.products.related(slug.value))
const { data: relatedData } = useQuery({
  queryKey: relatedKey,
  queryFn: () => fetchRelated(slug.value),
  enabled: computed(() => !!product.value),
})
const related = computed(() => relatedData.value ?? [])

if (import.meta.server && product.value) {
  await Promise.all([
    categorySlug.value
      ? queryClient.prefetchQuery({ queryKey: filtersKey.value, queryFn: () => api.getCategoryFilters(categorySlug.value).catch(() => [] as CategoryFilter[]) })
      : undefined,
    queryClient.prefetchQuery({ queryKey: relatedKey.value, queryFn: () => fetchRelated(slug.value) }),
  ])
}

usePageSeo({
  title: () => product.value?.name ?? '',
  description: () => product.value?.description.slice(0, 155) ?? '',
  path: () => `/products/${product.value?.slug ?? slug.value}`,
  image: '/images/Product_OG_Cover_Template.webp',
})

const heroImage = computed(() =>
  mediaUrl(
    product.value?.media.find((m) => m.is_primary)?.file_key ?? product.value?.media[0]?.file_key,
    '/images/product_placeholder.webp',
  ),
)

const galleryMedia = computed(() => {
  const p = product.value
  if (!p) return []
  const list = [...p.media]
    .sort((a, b) => Number(a.is_primary === b.is_primary ? a.sort_order - b.sort_order : a.is_primary ? -1 : 1))
    .map((m) => ({ src: mediaUrl(m.file_key, '/images/product_placeholder.webp'), alt: p.name, width: 1600, height: 1200 }))
  return list.length ? list : [{ src: publicAsset('/images/product_placeholder.webp'), alt: p.name, width: 1600, height: 1200 }]
})

const jsonLd = computed(() => {
  const p = product.value
  if (!p) return ''
  return JSON.stringify({
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: p.name,
    description: p.description,
    sku: p.variants[0]?.sku,
    category: p.category.name,
    brand: { '@type': 'Brand', name: 'هنربتن' },
    image: heroImage.value,
  })
})

useHead({
  script: [{ type: 'application/ld+json', innerHTML: jsonLd }],
})

// --- Variant & quantity state ---
const selectedVariantId = ref(product.value?.variants.find((v) => v.is_default)?.id ?? product.value?.variants[0]?.id ?? '')
const variant = computed(() => product.value?.variants.find((v) => v.id === selectedVariantId.value) ?? product.value?.variants[0])

watch(product, (p) => {
  if (!p) return
  if (!p.variants.some((v) => v.id === selectedVariantId.value)) {
    selectedVariantId.value = p.variants.find((v) => v.is_default)?.id ?? p.variants[0]?.id ?? ''
  }
  initQty()
})

const isQuote = computed(() => variant.value?.pricing_type === 'QUOTE')
const step = computed(() => Number(variant.value?.package_step) || 1)
const moq = computed(() => (variant.value?.min_order_quantity ? Number(variant.value.min_order_quantity) : null))

function initialQty(): string {
  const v = variant.value
  if (!v) return ''
  const base = v.min_order_quantity ? Number(v.min_order_quantity) : Number(v.package_step) || 1
  return String(base)
}

const quoteFormSchema = computed(() =>
  z.object({
    quantity: quantityStringSchema({
      allowDecimal: !!variant.value?.allow_decimal_quantity,
      unit: variant.value?.sales_unit ?? '',
    }),
    customer_note: z.string(),
  }),
)
const { errors, defineField, handleSubmit, validateField, setErrors, setFieldValue } = useForm({
  validationSchema: computed(() => toTypedSchema(quoteFormSchema.value)),
  initialValues: { quantity: initialQty(), customer_note: '' },
})
const [qty] = defineField('quantity')
const [quoteNote] = defineField('customer_note')

function initQty() {
  setFieldValue('quantity', initialQty())
}

watch(selectedVariantId, () => {
  initQty()
  quoteError.value = ''
  quoteResult.value = null
})

const requested = computed(() => parseNumberInput(qty.value))
const effectiveInfo = computed(() => {
  if (!Number.isFinite(requested.value) || requested.value <= 0) return null
  const res = calcEffectiveQuantity(requested.value, moq.value, step.value)
  return res
})
const effectiveQty = computed(() => effectiveInfo.value?.effective ?? 0)
const fixedPrice = computed(() => (variant.value?.pricing_type === 'FIXED' ? variant.value.fixed_price : null))
const estimatedTotal = computed(() => (fixedPrice.value != null ? Math.round(fixedPrice.value * effectiveQty.value) : null))
const stockNumber = computed(() => {
  const s = variant.value?.stock_quantity
  return s === null || s === undefined ? null : Number(s)
})
const inStock = computed(() => stockNumber.value === null || stockNumber.value > 0)

async function ensureValidQty(): Promise<number | null> {
  const { valid } = await validateField('quantity')
  if (!valid) {
    void focusFirstInvalid(scrollTo, document.querySelector('#product-purchase'))
    return null
  }
  return requested.value
}

function bumpQty(delta: number) {
  const cur = Number.isFinite(requested.value) ? requested.value : 0
  const next = Math.max(0, Number((cur + delta).toFixed(3)))
  qty.value = String(next)
}

// --- Add to cart ---
const adding = ref(false)
async function doAddToCart() {
  const v = variant.value
  if (!v) return
  const q = await ensureValidQty()
  if (q === null) return
  adding.value = true
  try {
    const res = await cart.addItem(v.id, q)
    ui.toast(
      res.was_rounded
        ? `«${product.value?.name ?? ''}» به سبد اضافه شد. مقدار بر اساس بسته‌بندی به ${formatQty(res.effective_quantity)} ${v.sales_unit} گرد شد.`
        : 'به سبد خرید اضافه شد.',
      'success',
    )
    ui.openCart()
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    adding.value = false
  }
}

async function onAddToCart() {
  const v = variant.value
  if (!v) return
  if (!inStock.value) {
    ui.toast('این محصول در حال حاضر موجود نیست.', 'error')
    return
  }
  if ((await ensureValidQty()) === null) return
  if (!auth.isAuthenticated) {
    ui.openAuth(() => doAddToCart())
    return
  }
  void doAddToCart()
}

// --- Quote request (sign-in required) ---
const quoteLoading = ref(false)
const quoteError = ref('')
const quoteResult = ref<QuoteRequest | null>(null)

const submitQuoteRequest = handleSubmit(
  async (values) => {
    quoteError.value = ''
    const v = variant.value
    if (!v) return
    if (!auth.isAuthenticated) {
      ui.openAuth(() => {
        void submitQuoteRequest()
      })
      return
    }
    quoteLoading.value = true
    try {
      const res = await ui.toastPromise(
        api.submitQuote({
          items: [{ variant_id: v.id, quantity: String(effectiveQty.value) }],
          customer_note: values.customer_note.trim() || undefined,
        }),
        { loading: 'در حال ثبت استعلام…', success: 'درخواست استعلام ثبت شد.', error: false },
      )
      quoteResult.value = res
      setFieldValue('customer_note', '')
      void queryClient.invalidateQueries({ queryKey: queryKeys.account.quotes() })
    } catch (e) {
      const fieldErrors = apiFieldErrors(e)
      if (Object.keys(fieldErrors).length) {
        setErrors(fieldErrors)
        void focusFirstInvalid(scrollTo, document.querySelector('#quote-form'))
      } else {
        quoteError.value = errorMessage(e, 'ثبت درخواست استعلام ناموفق بود.')
      }
    } finally {
      quoteLoading.value = false
    }
  },
  () => void focusFirstInvalid(scrollTo, document.querySelector('#product-purchase')),
)

function followUpQuote() {
  const id = quoteResult.value?.id
  if (!id) return
  navigateTo(`/account/quotes/${id}`)
}

// --- Specs ---
const specRows = computed(() => {
  const defs = filters.value ?? []
  return Object.entries(product.value?.specifications ?? {}).map(([code, value]) => {
    const def = defs.find((d) => d.code === code)
    const label = def ? (def.unit_label ? `${def.name} (${def.unit_label})` : def.name) : code
    let display: string
    if (typeof value === 'boolean') display = value ? 'دارد' : 'ندارد'
    else if (typeof value === 'number') display = toFaDigits(value)
    else display = String(value)
    return { code, label, display }
  })
})

const breadcrumbItems = computed(() => {
  const items: { label: string; to?: string }[] = [
    { label: 'خانه', to: '/' },
    { label: 'محصولات', to: '/products' },
  ]
  const p = product.value
  if (p) {
    items.push({ label: p.category.name, to: `/products?category=${p.category.slug}` })
    items.push({ label: p.name })
  }
  return items
})
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="breadcrumbItems" />

    <template v-if="product">
    <div class="mt-5 grid gap-7 lg:grid-cols-12 lg:gap-10">
      <!-- Gallery -->
      <div class="lg:col-span-5">
        <div class="card overflow-hidden">
          <MediaGallery :media="galleryMedia" :label="`تصاویر ${product.name}`" ratio="product" eager />
        </div>
        <p class="mt-2.5 text-xs leading-5 text-ink-3">تصویر نمایشی؛ تصاویر واقعی محصول پس از تأمین محتوا جایگزین می‌شود.</p>
      </div>

      <!-- Info & purchase -->
      <div id="product-purchase" class="lg:col-span-7">
        <NuxtLink
          :to="{ path: '/products', query: { category: product.category.slug } }"
          class="text-[13px] font-medium text-brand transition-colors hover:text-brand-hover"
        >
          {{ product.category.name }}
        </NuxtLink>
        <h1 class="mt-1.5 text-2xl font-extrabold leading-[1.5] text-ink sm:text-[30px]">{{ product.name }}</h1>
        <p class="mt-3 text-[15px] leading-8 text-ink-2">{{ product.description }}</p>

        <!-- Price -->
        <div class="mt-5 rounded-xl border border-line bg-surface p-4 sm:p-5">
          <template v-if="!isQuote && variant?.fixed_price != null">
            <p class="text-xs text-ink-3">قیمت هر {{ variant.sales_unit }}</p>
            <p class="tabular mt-1 text-[26px] font-extrabold leading-tight text-ink sm:text-3xl">{{ formatToman(variant.fixed_price) }}</p>
            <p class="mt-1 text-[13px] text-ink-2">قیمت‌ها به تومان و شامل مالیات است.</p>
          </template>
          <template v-else>
            <p class="flex items-center gap-2 text-[15px] font-bold text-warning">
              <Info :size="18" :stroke-width="1.75" aria-hidden="true" />
              قیمت این محصول نیازمند استعلام است
            </p>
            <p class="mt-1.5 text-[13px] leading-6 text-ink-2">
              قیمت بر اساس مقدار، محل پروژه و شرایط تأمین اعلام می‌شود. مقدار مورد نیاز را ثبت کنید تا کارشناسان هنربتن قیمت روز را به شما اعلام کنند.
            </p>
          </template>
        </div>

        <!-- Variants -->
        <div v-if="product.variants.length > 1" class="mt-5">
          <p id="variant-label" class="label">انتخاب نوع / بسته‌بندی</p>
          <div class="flex flex-wrap gap-2" role="group" aria-labelledby="variant-label">
            <button
              v-for="v in product.variants"
              :key="v.id"
              type="button"
              class="rounded-lg border px-4 py-2 text-sm transition-colors"
              :class="
                selectedVariantId === v.id
                  ? 'border-brand bg-brand-tint font-medium text-brand'
                  : 'border-line-strong bg-surface text-ink-2 hover:border-brand hover:text-ink'
              "
              :aria-pressed="selectedVariantId === v.id"
              @click="selectedVariantId = v.id"
            >
              {{ v.variant_name }}
              <span v-if="v.pricing_type === 'FIXED' && v.fixed_price != null" class="tabular ms-1.5 text-xs text-ink-3">{{ formatToman(v.fixed_price) }}</span>
            </button>
          </div>
        </div>

        <!-- Quantity -->
        <div class="mt-5">
          <label for="product-qty" class="label">مقدار مورد نیاز ({{ variant?.sales_unit }})</label>
          <div class="flex flex-wrap items-center gap-3">
            <div class="inline-flex items-center rounded-lg border border-line-strong bg-surface">
              <button
                type="button"
                class="grid h-11 w-11 place-items-center text-ink-2 transition-colors hover:text-brand"
                :aria-label="`کاهش مقدار به میزان ${toFaDigits(step)}`"
                @click="bumpQty(-step)"
              >
                <Minus :size="17" :stroke-width="1.75" />
              </button>
              <input
                id="product-qty"
                v-model="qty"
                type="text"
                inputmode="decimal"
                dir="ltr"
                class="tabular h-11 w-24 border-x border-line bg-transparent text-center text-[15px] font-medium text-ink focus:outline-none"
                :aria-invalid="errors.quantity ? 'true' : undefined"
                aria-describedby="qty-hint qty-error"
              />
              <button
                type="button"
                class="grid h-11 w-11 place-items-center text-ink-2 transition-colors hover:text-brand"
                :aria-label="`افزایش مقدار به میزان ${toFaDigits(step)}`"
                @click="bumpQty(step)"
              >
                <Plus :size="17" :stroke-width="1.75" />
              </button>
            </div>
            <span class="text-sm text-ink-2">واحد: {{ variant?.sales_unit }}</span>
          </div>
          <p v-if="errors.quantity" id="qty-error" class="field-error" role="alert">{{ errors.quantity }}</p>
          <p id="qty-hint" class="field-hint">
            <template v-if="moq">حداقل سفارش: <span class="tabular font-medium">{{ formatQty(moq) }} {{ variant?.sales_unit }}</span> — </template>
            گام بسته‌بندی: <span class="tabular font-medium">{{ formatQty(step) }} {{ variant?.sales_unit }}</span>
          </p>
          <div
            v-if="effectiveInfo && effectiveInfo.wasRounded"
            class="mt-3 flex items-start gap-2 rounded-lg border border-info-line bg-info-bg px-3 py-2.5 text-[13px] leading-6 text-info"
            role="status"
          >
            <Info :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
            <p>
              مقدار شما بر اساس حداقل سفارش و ضریب بسته‌بندی به
              <span class="tabular font-bold">{{ formatQty(effectiveInfo.effective) }} {{ variant?.sales_unit }}</span>
              گرد می‌شود.
            </p>
          </div>
        </div>

        <!-- Fixed: add to cart -->
        <template v-if="!isQuote">
          <div class="mt-5 flex flex-wrap items-center gap-x-5 gap-y-3">
            <button type="button" class="btn btn-primary btn-lg min-w-48" :disabled="adding || !inStock" @click="onAddToCart">
              <Loader2 v-if="adding" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
              <ShoppingCart v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
              افزودن به سبد خرید
            </button>
            <div v-if="estimatedTotal != null && effectiveQty > 0" class="tabular">
              <p class="text-xs text-ink-3">جمع تقریبی</p>
              <p class="text-lg font-extrabold text-ink">{{ formatToman(estimatedTotal) }}</p>
            </div>
          </div>
          <p class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-ink-2">
            <span class="inline-flex items-center gap-1.5" :class="inStock ? 'text-success' : 'text-danger'">
              <CheckCircle2 v-if="inStock" :size="16" :stroke-width="1.75" aria-hidden="true" />
              {{ inStock ? 'موجود و قابل تأمین' : 'ناموجود' }}
            </span>
            <span v-if="stockNumber !== null && stockNumber > 0" class="tabular">موجودی: {{ formatQty(stockNumber) }} {{ variant?.sales_unit }}</span>
          </p>
        </template>

        <!-- Quote: request form -->
        <template v-else>
          <div v-if="quoteResult" class="mt-5 rounded-xl border border-success-line bg-success-bg p-4 text-success" role="status">
            <p class="flex items-center gap-2 font-bold">
              <CheckCircle2 :size="18" :stroke-width="1.75" aria-hidden="true" />
              درخواست استعلام ثبت شد
            </p>
            <p class="mt-1.5 flex items-center gap-1 text-sm leading-7">
              کد پیگیری: <bdi class="tabular font-bold">{{ quoteResult.tracking_code }}</bdi>
              <CopyButton :value="quoteResult.tracking_code" label="کپی کد پیگیری" />
            </p>
            <p class="text-[13px] leading-6">
              پس از اعلام قیمت توسط کارشناسان، می‌توانید آن را در بخش استعلام‌ها ببینید و بپذیرید.
            </p>
            <div class="mt-3 flex flex-wrap gap-2">
              <NuxtLink :to="`/account/quotes/${quoteResult.id}`" class="btn btn-dark btn-sm">مشاهده استعلام</NuxtLink>
              <button type="button" class="btn btn-ghost btn-sm" @click="quoteResult = null">ثبت استعلام دیگر</button>
            </div>
          </div>

          <form id="quote-form" v-else class="mt-5 rounded-xl border border-line bg-canvas/70 p-4 sm:p-5" novalidate @submit.prevent="submitQuoteRequest">
            <h2 class="text-base font-bold text-ink">ثبت درخواست استعلام قیمت</h2>
            <div class="mt-4 grid gap-4 sm:grid-cols-2">
              <div class="sm:col-span-2">
                <label for="quote-note" class="label">توضیحات تکمیلی <span class="font-normal text-ink-3">(اختیاری)</span></label>
                <textarea
                  id="quote-note"
                  v-model="quoteNote"
                  rows="3"
                  placeholder="مثلاً شهر و محل پروژه، زمان تحویل مورد نیاز یا شرایط خاص"
                  class="input"
                />
              </div>
            </div>
            <div v-if="quoteError" class="mt-3 rounded-lg border border-danger-line bg-danger-bg px-3 py-2 text-[13px] leading-6 text-danger" role="alert">
              {{ quoteError }}
            </div>
            <div class="mt-4 flex flex-wrap items-center gap-3">
              <button type="submit" class="btn btn-primary" :disabled="quoteLoading">
                <Loader2 v-if="quoteLoading" :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                ثبت درخواست استعلام
              </button>
              <p class="text-[13px] text-ink-2">
                <template v-if="effectiveQty > 0">مقدار استعلام: <span class="tabular font-medium text-ink">{{ formatQty(effectiveQty) }} {{ variant?.sales_unit }}</span></template>
              </p>
            </div>
            <p v-if="!auth.isAuthenticated" class="mt-3 text-[13px] leading-6 text-ink-3">
              برای ثبت استعلام، ورود با کد پیامکی انجام می‌شود.
            </p>
          </form>
        </template>

        <div class="mt-5 flex items-start gap-2.5 rounded-xl border border-info-line bg-info-bg p-3.5 text-[13px] leading-6 text-info">
          <ShieldCheck :size="17" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
          <p>هزینه حمل مصالح سنگین به صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌شود. پیش از تحویل، هزینه حمل توسط هنربتن اعلام و به مبلغ قرارداد اضافه می‌شود.</p>
        </div>
      </div>
    </div>

    <!-- Specs -->
    <section v-if="specRows.length" v-reveal="{ variant: 'panel' }" class="mt-10 lg:mt-14" aria-labelledby="specs-title">
      <h2 id="specs-title" class="text-xl font-bold text-ink sm:text-2xl">مشخصات فنی</h2>
      <dl class="card mt-4 divide-y divide-line overflow-hidden">
        <div v-for="row in specRows" :key="row.code" v-reveal="{ variant: 'item' }" class="grid grid-cols-[minmax(120px,34%)_1fr] gap-4 px-4 py-3.5 text-sm sm:px-5">
          <dt class="text-ink-2">{{ row.label }}</dt>
          <dd class="font-medium text-ink">{{ row.display }}</dd>
        </div>
      </dl>
    </section>

    <!-- Related -->
    <section v-if="related?.length" class="mt-10 lg:mt-14" aria-labelledby="related-title">
      <h2 id="related-title" class="text-xl font-bold text-ink sm:text-2xl">محصولات مرتبط</h2>
      <div v-batch class="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <ProductCard v-for="p in related" :key="p.id" :product="p" />
      </div>
    </section>
    </template>

    <div v-else class="mt-5 grid gap-7 lg:grid-cols-12 lg:gap-10" aria-hidden="true">
      <div class="lg:col-span-5">
        <Skeleton class="aspect-[4/3] w-full rounded-xl" />
        <Skeleton class="mt-3 h-3 w-48 max-w-full" />
      </div>
      <div class="lg:col-span-7">
        <Skeleton class="h-4 w-24" />
        <Skeleton class="mt-2 h-8 w-2/3 max-w-full" />
        <div class="mt-4 space-y-2.5">
          <Skeleton class="h-3.5 w-full" />
          <Skeleton class="h-3.5 w-11/12" />
          <Skeleton class="h-3.5 w-3/4" />
        </div>
        <div class="mt-5 rounded-xl border border-line bg-surface p-4 sm:p-5">
          <Skeleton class="h-3 w-20" />
          <Skeleton class="mt-2 h-8 w-40 max-w-full" />
          <Skeleton class="mt-2 h-3.5 w-56 max-w-full" />
        </div>
        <div class="mt-5 space-y-2.5">
          <Skeleton class="h-4 w-36" />
          <div class="flex flex-wrap gap-3">
            <Skeleton class="h-11 w-36 rounded-lg" />
            <Skeleton class="h-11 w-28 rounded-lg" />
          </div>
        </div>
        <div class="mt-5 flex flex-wrap items-center gap-4">
          <Skeleton class="h-12 w-48 rounded-lg" />
          <div class="space-y-1.5">
            <Skeleton class="h-3 w-16" />
            <Skeleton class="h-5 w-24" />
          </div>
        </div>
        <Skeleton class="mt-5 h-14 w-full rounded-xl" />
      </div>
    </div>
  </div>
</template>
