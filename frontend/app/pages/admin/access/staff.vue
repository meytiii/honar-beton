<script setup lang="ts">
import type { AdminRole } from '~/types/api'
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'کارکنان', description: 'مدیریت حساب‌های کارکنان و نقش‌های دسترسی در پنل مدیریت هنربتن', path: '/admin/access/staff', noindex: true })

const { can } = useAdmin()
const roles = ref<AdminRole[]>([])

async function loadRoles() {
  if (!can('staff.manage')) return
  try {
    roles.value = await adminApi.adminGetRoles()
  } catch {
    roles.value = []
  }
}
onMounted(loadRoles)

const columns: AdminColumn[] = [
  { key: 'full_name', label: 'نام' },
  { key: 'phone_number', label: 'شماره موبایل' },
  { key: 'role_name', label: 'نقش' },
  { key: 'is_active', label: 'وضعیت' },
  { key: 'date_joined', label: 'تاریخ عضویت' },
]

const fields = computed<AdminField[]>(() => [
  { key: 'phone_number', label: 'شماره موبایل', required: true, ltr: true, placeholder: '09120000000', disabledWhenEditing: true, help: 'ورود کارمند با همین شماره و کد پیامکی انجام می‌شود.' },
  { key: 'full_name', label: 'نام و نام خانوادگی' },
  {
    key: 'role',
    label: 'نقش',
    type: 'select',
    options: roles.value.map((r) => ({ value: r.id, label: r.name })),
  },
  { key: 'is_active', label: 'حساب فعال است', type: 'checkbox', default: true },
])

function toForm(item: Record<string, any>) {
  return {
    phone_number: item.phone_number,
    full_name: item.full_name ?? '',
    role: item.role?.id ?? '',
    is_active: item.is_active,
  }
}

function toPayload(form: Record<string, any>, editing: Record<string, any> | null) {
  if (editing) return { full_name: String(form.full_name ?? '').trim() || null, role: form.role || null, is_active: Boolean(form.is_active) }
  return { phone_number: String(form.phone_number ?? '').trim(), full_name: String(form.full_name ?? '').trim() || null, role: form.role || null }
}
</script>

<template>
  <div v-if="!can('staff.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت کارکنان را ندارید.</div>
  <AdminCrud
    v-else
    title="کارکنان"
    description="حساب‌های دارای دسترسی به پنل مدیریت. نقش هر کارمند تعیین می‌کند کدام بخش‌ها را ببیند و چه عملیاتی انجام دهد."
    :list="adminApi.adminGetStaff"
    :create="(p) => adminApi.adminCreateStaff({ phone_number: String(p.phone_number), full_name: (p.full_name as string | null) ?? null, role: (p.role as string | null) ?? null })"
    :update="(id, p) => adminApi.adminUpdateStaff(id, { full_name: (p.full_name as string | null) ?? null, role: (p.role as string | null) ?? null, is_active: Boolean(p.is_active) })"
    :remove="adminApi.adminDeactivateStaff"
    :columns="columns"
    :fields="fields"
    :to-form="toForm"
    :to-payload="toPayload"
    searchable
    create-label="افزودن کارمند"
    edit-label="ویرایش کارمند"
    remove-label="غیرفعال‌سازی"
    delete-prompt="آیا از غیرفعال‌سازی این حساب مطمئن هستید؟ این کاربر دیگر امکان ورود به پنل مدیریت را نخواهد داشت."
  >
    <template #cell-full_name="{ item }">
      <span class="font-medium text-ink">{{ item.full_name || '—' }}</span>
    </template>
    <template #cell-phone_number="{ item }">
      <span class="tabular" dir="ltr">{{ displayPhone(item.phone_number) }}</span>
    </template>
    <template #cell-role_name="{ item }">
      <span v-if="item.role_name" class="badge bg-brand-tint text-brand">{{ item.role_name }}</span>
      <span v-else class="text-ink-3">بدون نقش</span>
    </template>
    <template #cell-is_active="{ item }">
      <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
    </template>
    <template #cell-date_joined="{ item }">
      <span class="tabular text-ink-2">{{ formatDate(item.date_joined) }}</span>
    </template>
  </AdminCrud>
</template>
