<script setup lang="ts">
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'نقش‌ها و مجوزها', description: 'مدیریت نقش‌های مدیریتی و مجوزهای دسترسی در پنل مدیریت هنربتن', path: '/admin/access/roles', noindex: true })

const { can } = useAdmin()

const columns: AdminColumn[] = [
  { key: 'name', label: 'نام نقش' },
  { key: 'permissions', label: 'مجوزها' },
]

const fields: AdminField[] = [
  { key: 'name', label: 'نام نقش', required: true, ltr: true, placeholder: 'مثلاً SalesManager' },
  {
    key: 'permissions',
    label: 'مجوزها',
    type: 'multiselect',
    full: true,
    options: [
      { value: '*', label: 'دسترسی کامل به همه بخش‌ها (*)' },
      ...ADMIN_PERMISSIONS.map((p) => ({ value: p.code, label: `${p.label} — ${p.code}` })),
    ],
  },
]

function permissionLabel(code: string): string {
  if (code === '*') return 'دسترسی کامل'
  return ADMIN_PERMISSIONS.find((p) => p.code === code)?.label ?? code
}
</script>

<template>
  <div v-if="!can('roles.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت نقش‌ها را ندارید.</div>
  <AdminCrud
    v-else
    title="نقش‌ها و مجوزها"
    description="هر نقش مجموعه‌ای از کدهای مجوز را دارد؛ کارکنان از طریق نقش به بخش‌های پنل مدیریت دسترسی پیدا می‌کنند."
    :list="adminApi.adminGetRoles"
    :create="(p) => adminApi.adminCreateRole({ name: String(p.name), permissions: (p.permissions as string[]) ?? [] })"
    :update="(id, p) => adminApi.adminUpdateRole(id, { name: String(p.name), permissions: (p.permissions as string[]) ?? [] })"
    :remove="adminApi.adminDeleteRole"
    :columns="columns"
    :fields="fields"
    searchable
    create-label="افزودن نقش"
    edit-label="ویرایش نقش"
    remove-label="حذف نقش"
    delete-prompt="آیا از حذف این نقش مطمئن هستید؟ نقش‌های اختصاص‌یافته به کارکنان قابل حذف نیستند."
  >
    <template #cell-name="{ item }">
      <span class="font-bold text-ink">{{ item.name }}</span>
    </template>
    <template #cell-permissions="{ item }">
      <div class="flex flex-wrap gap-1.5">
        <span
          v-for="code in item.permissions as string[]"
          :key="code"
          class="badge"
          :class="code === '*' ? TONE_CLASS.brand : TONE_CLASS.neutral"
        >
          {{ permissionLabel(code) }}
        </span>
        <span v-if="!(item.permissions as string[]).length" class="text-ink-3">بدون مجوز</span>
      </div>
    </template>
  </AdminCrud>
</template>
