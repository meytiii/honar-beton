<script setup lang="ts">
import type { AdminSpecialistCategory } from '~/types/api'
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'دسته‌های تخصص متخصصان', description: 'مدیریت دسته‌بندی تخصص مهندسان و پیمانکاران در پنل مدیریت هنربتن', path: '/admin/specialists/categories', noindex: true })

const { can } = useAdmin()
const categories = ref<AdminSpecialistCategory[]>([])

async function loadCategories() {
  if (!can('specialists.manage')) return
  try {
    categories.value = await adminApi.adminGetSpecialistCategories()
  } catch {
    categories.value = []
  }
}
onMounted(loadCategories)

const columns: AdminColumn[] = [
  { key: 'name', label: 'نام دسته' },
  { key: 'slug', label: 'نامک' },
  { key: 'path', label: 'مسیر' },
  { key: 'sort_order', label: 'ترتیب' },
]

const fields = computed<AdminField[]>(() => [
  { key: 'name', label: 'نام دسته', required: true },
  { key: 'slug', label: 'نامک (slug)', ltr: true, help: 'در صورت خالی بودن، از نام ساخته می‌شود.' },
  {
    key: 'parent',
    label: 'دسته والد',
    type: 'select',
    options: categories.value.map((c) => ({ value: c.id, label: c.name })),
  },
  { key: 'sort_order', label: 'ترتیب نمایش', type: 'number', default: 0 },
])

function toForm(item: Record<string, any>) {
  return { name: item.name, slug: item.slug, parent: item.parent ?? '', sort_order: item.sort_order ?? 0 }
}
</script>

<template>
  <div v-if="!can('specialists.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت متخصصان را ندارید.</div>
  <AdminCrud
    v-else
    title="دسته‌های تخصص متخصصان"
    description="دسته‌بندی درختی تخصص مهندسان و پیمانکاران؛ در فیلترهای صفحه متخصصان و فرم درخواست پروژه استفاده می‌شود."
    :list="adminApi.adminGetSpecialistCategories"
    :create="adminApi.adminCreateSpecialistCategory"
    :update="adminApi.adminUpdateSpecialistCategory"
    :remove="adminApi.adminDeleteSpecialistCategory"
    :columns="columns"
    :fields="fields"
    :to-form="toForm"
    searchable
    create-label="افزودن دسته"
    edit-label="ویرایش دسته"
    remove-label="حذف دسته"
    delete-prompt="آیا از حذف این دسته مطمئن هستید؟ دسته‌های دارای زیرمجموعه یا متخصص قابل حذف نیستند."
    @changed="loadCategories"
  >
    <template #cell-name="{ item }">
      <span class="font-medium text-ink">{{ item.name }}</span>
    </template>
    <template #cell-slug="{ item }">
      <span dir="ltr">{{ item.slug }}</span>
    </template>
    <template #cell-path="{ item }">
      <span class="text-xs text-ink-3" dir="ltr">{{ item.path }}</span>
    </template>
    <template #cell-sort_order="{ item }">
      <span class="tabular">{{ toFaDigits(item.sort_order) }}</span>
    </template>
  </AdminCrud>
</template>
