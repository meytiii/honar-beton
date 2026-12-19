<script setup lang="ts">
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'مدیریت خدمات', description: 'افزودن، ویرایش و حذف خدمات تیم هنربتن', path: '/admin/cms/services', noindex: true })

const { can } = useAdmin()

const columns: AdminColumn[] = [
  { key: 'title', label: 'عنوان' },
  { key: 'summary', label: 'خلاصه' },
  { key: 'is_active', label: 'وضعیت' },
  { key: 'sort_order', label: 'ترتیب' },
]

const fields: AdminField[] = [
  { key: 'title', label: 'عنوان خدمت', required: true },
  { key: 'slug', label: 'نامک (slug)', required: true, ltr: true, placeholder: 'full-execution' },
  { key: 'summary', label: 'خلاصه', full: true },
  { key: 'description', label: 'توضیحات', type: 'textarea', full: true },
  { key: 'features', label: 'ویژگی‌ها', type: 'lines', full: true, help: 'هر خط یک ویژگی.' },
  { key: 'media_keys', label: 'کلید یا نشانی تصاویر', type: 'lines', full: true, help: 'هر خط یک کلید رسانه یا نشانی تصویر.' },
  { key: 'sort_order', label: 'ترتیب نمایش', type: 'number', default: 0 },
  { key: 'is_active', label: 'نمایش در سایت', type: 'checkbox', default: true },
]

function toForm(item: Record<string, any>) {
  return {
    title: item.title,
    slug: item.slug,
    summary: item.summary ?? '',
    description: item.description ?? '',
    features: (item.features ?? []).join('\n'),
    media_keys: (item.media_keys ?? []).join('\n'),
    sort_order: item.sort_order ?? 0,
    is_active: item.is_active,
  }
}

function toPayload(form: Record<string, any>) {
  return {
    title: String(form.title ?? '').trim(),
    slug: String(form.slug ?? '').trim(),
    summary: String(form.summary ?? '').trim(),
    description: String(form.description ?? '').trim(),
    features: String(form.features ?? '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
    media_keys: String(form.media_keys ?? '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean),
    sort_order: Number(form.sort_order) || 0,
    is_active: Boolean(form.is_active),
  }
}
</script>

<template>
  <div v-if="!can('cms.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت محتوا را ندارید.</div>
  <AdminCrud
    v-else
    title="خدمات"
    description="خدماتی که در صفحه «درباره ما» و فرم درخواست خدمات نمایش داده می‌شوند."
    :list="adminApi.adminGetServices"
    :create="adminApi.adminCreateService"
    :update="adminApi.adminUpdateService"
    :remove="adminApi.adminDeleteService"
    :columns="columns"
    :fields="fields"
    :to-form="toForm"
    :to-payload="toPayload"
    searchable
    create-label="افزودن خدمت"
    edit-label="ویرایش خدمت"
    remove-label="حذف خدمت"
  >
    <template #cell-title="{ item }">
      <span class="font-medium text-ink">{{ item.title }}</span>
      <p class="mt-0.5 text-xs text-ink-3" dir="ltr">{{ item.slug }}</p>
    </template>
    <template #cell-is_active="{ item }">
      <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
    </template>
    <template #cell-sort_order="{ item }">
      <span class="tabular">{{ toFaDigits(item.sort_order) }}</span>
    </template>
  </AdminCrud>
</template>
