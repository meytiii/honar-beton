<script setup lang="ts">
import { Layers } from 'lucide-vue-next'
import type { AdminCategory, AdminProduct } from '~/types/api'
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'مدیریت محصولات', description: 'افزودن، ویرایش و حذف محصولات و واریانت‌های کاتالوگ هنربتن', path: '/admin/catalog/products', noindex: true })

const { can } = useAdmin()
const categories = ref<AdminCategory[]>([])
const variantTarget = ref<AdminProduct | null>(null)
const crud = ref<{ reload: () => Promise<void> } | null>(null)

async function loadCategories() {
  if (!can('catalog.manage')) return
  try {
    categories.value = await adminApi.adminGetCategories()
  } catch {
    categories.value = []
  }
}
onMounted(loadCategories)

const columns: AdminColumn[] = [
  { key: 'name', label: 'نام محصول' },
  { key: 'category', label: 'دسته‌بندی' },
  { key: 'variants', label: 'واریانت‌ها' },
  { key: 'is_active', label: 'وضعیت' },
  { key: 'updated_at', label: 'آخرین ویرایش' },
]

const fields = computed<AdminField[]>(() => [
  {
    key: 'category',
    label: 'دسته‌بندی',
    type: 'select',
    required: true,
    options: categories.value.map((c) => ({ value: c.id, label: c.name })),
  },
  { key: 'name', label: 'نام محصول', required: true },
  { key: 'slug', label: 'نامک (slug)', ltr: true, help: 'در صورت خالی بودن، از نام ساخته می‌شود.' },
  { key: 'is_active', label: 'نمایش در سایت', type: 'checkbox', default: true },
  { key: 'description', label: 'توضیحات', type: 'textarea', full: true },
  {
    key: 'specifications',
    label: 'مشخصات فنی (JSON)',
    type: 'json',
    full: true,
    help: 'کد ویژگی‌ها باید با ویژگی‌های همان دسته‌بندی یکی باشد؛ نمونه: {"strength": 30}',
  },
  {
    key: 'media',
    label: 'تصاویر محصول',
    type: 'media',
    multiple: true,
    full: true,
    help: 'تصویر اول به عنوان تصویر اصلی ثبت می‌شود.',
  },
])

function toForm(item: Record<string, any>) {
  return {
    category: item.category?.id ?? '',
    name: item.name,
    slug: item.slug,
    is_active: item.is_active,
    description: item.description ?? '',
    specifications: JSON.stringify(item.specifications ?? {}, null, 2),
    media: (item.media ?? []).map((m: { file_key: string }) => m.file_key),
  }
}

function toPayload(form: Record<string, any>) {
  let specifications: Record<string, unknown> = {}
  const raw = String(form.specifications ?? '').trim()
  if (raw) {
    try {
      specifications = JSON.parse(raw)
    } catch {
      throw new Error('مقدار «مشخصات فنی» باید JSON معتبر باشد.')
    }
    if (!specifications || typeof specifications !== 'object' || Array.isArray(specifications)) {
      throw new Error('«مشخصات فنی» باید یک شیء JSON باشد.')
    }
  }
  const media = (Array.isArray(form.media) ? form.media : [])
    .filter(Boolean)
    .map((file_key: string, i: number) => ({ file_key, is_primary: i === 0, sort_order: i }))
  return {
    category: form.category,
    name: String(form.name ?? '').trim(),
    slug: String(form.slug ?? '').trim(),
    is_active: Boolean(form.is_active),
    description: String(form.description ?? '').trim(),
    specifications,
    media,
  }
}

const variantColumns: AdminColumn[] = [
  { key: 'sku', label: 'کد SKU' },
  { key: 'variant_name', label: 'نام واریانت' },
  { key: 'pricing_type', label: 'نوع قیمت' },
  { key: 'fixed_price', label: 'قیمت ثابت' },
  { key: 'sales_unit', label: 'واحد فروش' },
  { key: 'package_step', label: 'گام بسته' },
  { key: 'is_active', label: 'وضعیت' },
]

const variantFields: AdminField[] = [
  { key: 'sku', label: 'کد SKU', required: true, ltr: true },
  { key: 'variant_name', label: 'نام واریانت', placeholder: 'پیش‌فرض' },
  {
    key: 'pricing_type',
    label: 'نوع قیمت‌گذاری',
    type: 'select',
    required: true,
    options: [
      { value: 'FIXED', label: 'قیمت ثابت' },
      { value: 'QUOTE', label: 'استعلامی' },
    ],
  },
  { key: 'fixed_price', label: 'قیمت ثابت (تومان)', type: 'number', ltr: true, help: 'فقط برای نوع «قیمت ثابت» الزامی است.' },
  { key: 'sales_unit', label: 'واحد فروش', required: true, default: 'عدد', placeholder: 'کیلوگرم، مترمکعب، کیسه…' },
  { key: 'package_step', label: 'گام بسته‌بندی', default: '1.000', ltr: true, help: 'مقدار سفارش به مضرب این عدد گرد می‌شود.' },
  { key: 'min_order_quantity', label: 'حداقل سفارش', ltr: true },
  { key: 'stock_quantity', label: 'موجودی', ltr: true },
  { key: 'allow_decimal_quantity', label: 'اجازه مقدار اعشاری', type: 'checkbox', default: true },
  { key: 'is_active', label: 'واریانت فعال است', type: 'checkbox', default: true },
  { key: 'is_default', label: 'واریانت پیش‌فرض', type: 'checkbox' },
]

function variantToForm(item: Record<string, any>) {
  return {
    sku: item.sku,
    variant_name: item.variant_name ?? '',
    pricing_type: item.pricing_type,
    fixed_price: item.fixed_price ?? '',
    sales_unit: item.sales_unit ?? '',
    package_step: item.package_step ?? '1.000',
    min_order_quantity: item.min_order_quantity ?? '',
    stock_quantity: item.stock_quantity ?? '',
    allow_decimal_quantity: item.allow_decimal_quantity,
    is_active: item.is_active,
    is_default: item.is_default,
  }
}

function variantPayload(form: Record<string, any>) {
  return {
    ...form,
    fixed_price: form.pricing_type === 'FIXED' ? (form.fixed_price === '' || form.fixed_price === null ? null : Number(form.fixed_price)) : null,
    package_step: String(form.package_step || '1.000'),
    min_order_quantity: form.min_order_quantity === '' || form.min_order_quantity === null ? null : String(form.min_order_quantity),
    stock_quantity: form.stock_quantity === '' || form.stock_quantity === null ? null : String(form.stock_quantity),
  }
}

async function listVariants() {
  const list = await adminApi.adminGetProducts()
  return (list.find((p) => p.id === variantTarget.value?.id)?.variants ?? []) as unknown as Record<string, any>[]
}

function onVariantsChanged() {
  void crud.value?.reload()
}
</script>

<template>
  <div v-if="!can('catalog.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت کاتالوگ را ندارید.</div>
  <template v-else>
    <AdminCrud
      ref="crud"
      title="محصولات"
      description="محصولات و مصالح کاتالوگ. هر محصول حداقل یک واریانت دارد و قیمت‌گذاری هر واریانت می‌تواند ثابت یا استعلامی باشد."
      :list="adminApi.adminGetProducts"
      :create="adminApi.adminCreateProduct"
      :update="adminApi.adminUpdateProduct"
      :remove="adminApi.adminDeleteProduct"
      :columns="columns"
      :fields="fields"
      :to-form="toForm"
      :to-payload="toPayload"
      searchable
      create-label="افزودن محصول"
      edit-label="ویرایش محصول"
      remove-label="حذف محصول"
    >
      <template #cell-name="{ item }">
        <span class="font-medium text-ink">{{ item.name }}</span>
        <p class="mt-0.5 text-xs text-ink-3" dir="ltr">{{ item.slug }}</p>
      </template>
      <template #cell-category="{ item }">
        {{ item.category?.name ?? '—' }}
      </template>
      <template #cell-variants="{ item }">
        <span class="tabular font-medium text-ink">{{ toFaDigits(item.variants.length) }}</span>
        <span class="text-xs text-ink-3"> واریانت</span>
      </template>
      <template #cell-is_active="{ item }">
        <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
      </template>
      <template #cell-updated_at="{ item }">
        <span class="tabular text-ink-2">{{ formatDate(item.updated_at) }}</span>
      </template>
      <template #actions="{ item }">
        <Hint content="واریانت‌ها" :delay="150">
          <button
            type="button"
            class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
            aria-label="واریانت‌ها"
            @click="variantTarget = item as AdminProduct"
          >
            <Layers :size="17" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </Hint>
      </template>
    </AdminCrud>

    <AdminModalCrud
      :open="!!variantTarget"
      :title="`واریانت‌های ${variantTarget?.name ?? ''}`"
      :list="listVariants"
      :create="(p) => adminApi.adminCreateVariant(variantTarget!.id, p)"
      :update="(id, p) => adminApi.adminUpdateVariant(variantTarget!.id, id, p)"
      :remove="(id) => adminApi.adminDeleteVariant(variantTarget!.id, id)"
      :columns="variantColumns"
      :fields="variantFields"
      :to-form="variantToForm"
      :to-payload="variantPayload"
      add-label="افزودن واریانت"
      empty-text="این محصول هنوز واریانتی ندارد."
      @changed="onVariantsChanged"
      @close="variantTarget = null"
    >
      <template #cell-sku="{ item }">
        <span class="tabular font-medium" dir="ltr">{{ item.sku }}</span>
      </template>
      <template #cell-pricing_type="{ item }">
        <span class="badge" :class="item.pricing_type === 'FIXED' ? TONE_CLASS.brand : TONE_CLASS.info">{{ item.pricing_type === 'FIXED' ? 'قیمت ثابت' : 'استعلامی' }}</span>
      </template>
      <template #cell-fixed_price="{ item }">
        <span class="tabular">{{ item.fixed_price != null ? formatToman(item.fixed_price) : '—' }}</span>
      </template>
      <template #cell-is_active="{ item }">
        <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
      </template>
      <template #cell-variant_name="{ item }">
        {{ item.variant_name }}
        <span v-if="item.is_default" class="badge ms-1 bg-brand-tint text-brand">پیش‌فرض</span>
      </template>
    </AdminModalCrud>
  </template>
</template>
