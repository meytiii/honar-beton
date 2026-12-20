<script setup lang="ts">
import { Images } from 'lucide-vue-next'
import type { AdminSpecialist, AdminSpecialistCategory } from '~/types/api'
import * as adminApi from '~/services/admin'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'مدیریت متخصصان', description: 'افزودن، ویرایش و حذف مهندسان و پیمانکاران در پنل مدیریت هنربتن', path: '/admin/specialists', noindex: true })

const { can } = useAdmin()
const categories = ref<AdminSpecialistCategory[]>([])
const portfolioTarget = ref<AdminSpecialist | null>(null)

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
  { key: 'full_name', label: 'نام' },
  { key: 'specialist_type', label: 'نوع' },
  { key: 'category_details', label: 'تخصص‌ها' },
  { key: 'operating_cities', label: 'شهرهای فعالیت' },
  { key: 'experience_years', label: 'سابقه (سال)' },
  { key: 'is_active', label: 'وضعیت' },
]

const fields = computed<AdminField[]>(() => [
  { key: 'full_name', label: 'نام و نام خانوادگی', required: true },
  { key: 'slug', label: 'نامک (slug)', ltr: true, help: 'در صورت خالی بودن، از نام ساخته می‌شود.' },
  {
    key: 'specialist_type',
    label: 'نوع متخصص',
    type: 'select',
    required: true,
    options: [
      { value: 'ENGINEER', label: SPECIALIST_TYPE_LABEL.ENGINEER },
      { value: 'CONTRACTOR', label: SPECIALIST_TYPE_LABEL.CONTRACTOR },
    ],
  },
  {
    key: 'categories',
    label: 'دسته‌های تخصص',
    type: 'multiselect',
    full: true,
    options: categories.value.map((c) => ({ value: c.id, label: c.name })),
  },
  { key: 'operating_cities', label: 'شهرهای فعالیت', type: 'lines', help: 'هر خط یک شهر.' },
  { key: 'specialty_tags', label: 'برچسب‌های تخصص', type: 'lines', help: 'هر خط یک برچسب.' },
  { key: 'experience_years', label: 'سابقه (سال)', type: 'number', default: 0, ltr: true },
  { key: 'avatar_key', label: 'تصویر پروفایل', type: 'media' },
  { key: 'internal_phone', label: 'تلفن داخلی (مخفی از کاربران)', ltr: true, help: 'این شماره فقط در پنل مدیریت نمایش داده می‌شود.' },
  { key: 'bio', label: 'معرفی کوتاه', type: 'textarea', full: true },
  { key: 'resume_summary', label: 'خلاصه رزومه', type: 'textarea', full: true },
  { key: 'is_active', label: 'نمایش در سایت', type: 'checkbox', default: true },
])

function toForm(item: Record<string, any>) {
  return {
    full_name: item.full_name,
    slug: item.slug,
    specialist_type: item.specialist_type,
    categories: Array.isArray(item.categories) ? [...item.categories] : [],
    operating_cities: (item.operating_cities ?? []).join('\n'),
    specialty_tags: (item.specialty_tags ?? []).join('\n'),
    experience_years: item.experience_years ?? 0,
    avatar_key: item.avatar_key ?? '',
    internal_phone: item.internal_phone ?? '',
    bio: item.bio ?? '',
    resume_summary: item.resume_summary ?? '',
    is_active: item.is_active,
  }
}

const portfolioColumns: AdminColumn[] = [
  { key: 'title', label: 'عنوان' },
  { key: 'city', label: 'شهر' },
  { key: 'media_keys', label: 'تصاویر' },
]

const portfolioFields: AdminField[] = [
  { key: 'title', label: 'عنوان نمونه‌کار', required: true, full: true },
  { key: 'city', label: 'شهر' },
  { key: 'description', label: 'توضیحات', type: 'textarea', full: true },
  { key: 'media_keys', label: 'تصاویر نمونه‌کار', type: 'media', multiple: true, full: true },
]

function portfolioToForm(item: Record<string, any>) {
  return {
    title: item.title,
    city: item.city ?? '',
    description: item.description ?? '',
    media_keys: [...(item.media_keys ?? [])],
  }
}
</script>

<template>
  <div v-if="!can('specialists.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت متخصصان را ندارید.</div>
  <template v-else>
    <AdminCrud
      title="متخصصان"
      description="مهندسان و پیمانکارانی که در فهرست متخصصان نمایش داده می‌شوند. تلفن داخلی آن‌ها هرگز برای کاربران نمایش داده نمی‌شود."
      :list="adminApi.adminGetSpecialists"
      :create="adminApi.adminCreateSpecialist"
      :update="adminApi.adminUpdateSpecialist"
      :remove="adminApi.adminDeleteSpecialist"
      :columns="columns"
      :fields="fields"
      :to-form="toForm"
      searchable
      create-label="افزودن متخصص"
      edit-label="ویرایش متخصص"
      remove-label="حذف متخصص"
    >
      <template #cell-full_name="{ item }">
        <span class="font-medium text-ink">{{ item.full_name }}</span>
        <p class="mt-0.5 text-xs text-ink-3" dir="ltr">{{ item.slug }}</p>
      </template>
      <template #cell-specialist_type="{ item }">
        {{ SPECIALIST_TYPE_LABEL[item.specialist_type as keyof typeof SPECIALIST_TYPE_LABEL] ?? item.specialist_type }}
      </template>
      <template #cell-category_details="{ item }">
        <div class="flex flex-wrap justify-center gap-1">
          <span v-for="c in item.category_details" :key="c.id" class="badge bg-muted text-ink-2">{{ c.name }}</span>
          <span v-if="!item.category_details.length" class="text-ink-3">—</span>
        </div>
      </template>
      <template #cell-operating_cities="{ item }">
        {{ (item.operating_cities as string[]).join('، ') || '—' }}
      </template>
      <template #cell-experience_years="{ item }">
        <span class="tabular">{{ toFaDigits(item.experience_years) }}</span>
      </template>
      <template #cell-is_active="{ item }">
        <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
      </template>
      <template #actions="{ item }">
        <Hint content="نمونه‌کارها" :delay="150">
          <button
            type="button"
            class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
            aria-label="نمونه‌کارها"
            @click="portfolioTarget = item as AdminSpecialist"
          >
            <Images :size="17" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </Hint>
      </template>
    </AdminCrud>

    <AdminModalCrud
      :open="!!portfolioTarget"
      :title="`نمونه‌کارهای ${portfolioTarget?.full_name ?? ''}`"
      :list="() => adminApi.adminGetSpecialistPortfolio(portfolioTarget!.id)"
      :create="(p) => adminApi.adminCreateSpecialistPortfolioItem(portfolioTarget!.id, p)"
      :update="(id, p) => adminApi.adminUpdateSpecialistPortfolioItem(portfolioTarget!.id, id, p)"
      :remove="(id) => adminApi.adminDeleteSpecialistPortfolioItem(portfolioTarget!.id, id)"
      :columns="portfolioColumns"
      :fields="portfolioFields"
      :to-form="portfolioToForm"
      add-label="افزودن نمونه‌کار"
      empty-text="برای این متخصص هنوز نمونه‌کاری ثبت نشده است."
      @close="portfolioTarget = null"
    >
      <template #cell-media_keys="{ item }">
        <span class="tabular">{{ (item.media_keys as string[]).length ? `${toFaDigits((item.media_keys as string[]).length)} تصویر` : '—' }}</span>
      </template>
    </AdminModalCrud>
  </template>
</template>
