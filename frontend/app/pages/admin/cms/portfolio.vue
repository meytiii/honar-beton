<script setup lang="ts">
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'مدیریت نمونه‌کارها', description: 'افزودن، ویرایش و حذف نمونه‌کارهای تیم هنربتن', path: '/admin/cms/portfolio', noindex: true })

const { can } = useAdmin()

const columns: AdminColumn[] = [
  { key: 'title', label: 'عنوان' },
  { key: 'category_label', label: 'دسته‌بندی' },
  { key: 'location', label: 'محل اجرا' },
  { key: 'completion_year', label: 'سال اجرا' },
  { key: 'is_active', label: 'وضعیت' },
  { key: 'sort_order', label: 'ترتیب' },
]

const fields: AdminField[] = [
  { key: 'title', label: 'عنوان پروژه', required: true },
  { key: 'slug', label: 'نامک (slug)', required: true, ltr: true, placeholder: 'villa-beton-kuhistan', help: 'در نشانی صفحه نمونه‌کار استفاده می‌شود.' },
  { key: 'category_label', label: 'دسته‌بندی', required: true, placeholder: 'نمای بتنی' },
  { key: 'location', label: 'محل اجرا', placeholder: 'زنجان' },
  { key: 'completion_year', label: 'سال اجرا', type: 'number', ltr: true },
  { key: 'sort_order', label: 'ترتیب نمایش', type: 'number', default: 0 },
  { key: 'description', label: 'توضیحات', type: 'textarea', full: true },
  { key: 'media_keys', label: 'کلید یا نشانی تصاویر', type: 'lines', full: true, placeholder: '/images/portfolio_residential_villa.webp', help: 'هر خط یک کلید رسانه یا نشانی تصویر.' },
  { key: 'is_active', label: 'نمایش در سایت', type: 'checkbox', default: true },
]

function toForm(item: Record<string, any>) {
  return {
    title: item.title,
    slug: item.slug,
    category_label: item.category_label,
    location: item.location ?? '',
    completion_year: item.completion_year ?? '',
    sort_order: item.sort_order ?? 0,
    description: item.description ?? '',
    media_keys: (item.media_keys ?? []).join('\n'),
    is_active: item.is_active,
  }
}

function toPayload(form: Record<string, any>) {
  return {
    title: String(form.title ?? '').trim(),
    slug: String(form.slug ?? '').trim(),
    category_label: String(form.category_label ?? '').trim(),
    location: String(form.location ?? '').trim(),
    completion_year: form.completion_year === '' || form.completion_year === null ? null : Number(form.completion_year),
    sort_order: Number(form.sort_order) || 0,
    description: String(form.description ?? '').trim(),
    media_keys: String(form.media_keys ?? '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
    is_active: Boolean(form.is_active),
  }
}
</script>

<template>
  <div v-if="!can('cms.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت محتوا را ندارید.</div>
  <AdminCrud
    v-else
    title="نمونه‌کارها"
    description="پروژه‌های اجراشده تیم هنربتن که در صفحه «نمونه‌کارها» نمایش داده می‌شوند."
    :list="adminApi.adminGetPortfolio"
    :create="adminApi.adminCreatePortfolioItem"
    :update="adminApi.adminUpdatePortfolioItem"
    :remove="adminApi.adminDeletePortfolioItem"
    :columns="columns"
    :fields="fields"
    :to-form="toForm"
    :to-payload="toPayload"
    searchable
    create-label="افزودن نمونه‌کار"
    edit-label="ویرایش نمونه‌کار"
    remove-label="حذف نمونه‌کار"
  >
    <template #cell-title="{ item }">
      <span class="font-medium text-ink">{{ item.title }}</span>
      <p class="mt-0.5 text-xs text-ink-3" dir="ltr">{{ item.slug }}</p>
    </template>
    <template #cell-completion_year="{ item }">
      <span class="tabular">{{ item.completion_year != null ? toFaDigits(item.completion_year) : '—' }}</span>
    </template>
    <template #cell-is_active="{ item }">
      <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
    </template>
    <template #cell-sort_order="{ item }">
      <span class="tabular">{{ toFaDigits(item.sort_order) }}</span>
    </template>
  </AdminCrud>
</template>
