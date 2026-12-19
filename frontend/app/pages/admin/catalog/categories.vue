<script setup lang="ts">
import { Download, FileSpreadsheet, SlidersHorizontal, Upload } from 'lucide-vue-next'
import type { AdminCategory } from '~/types/api'
import * as adminApi from '~/services/admin'
import { isMockMode } from '~/services/http'
import { errorMessage } from '~/services/errors'
import type { AdminColumn, AdminField } from '~/utils/admin'

usePageSeo({ title: 'مدیریت دسته‌بندی‌های کاتالوگ', description: 'مدیریت درختی دسته‌بندی‌ها، ویژگی‌های فنی و قالب ورود/خروجی محصولات', path: '/admin/catalog/categories', noindex: true })

const { can } = useAdmin()
const ui = useUiStore()
const categories = ref<AdminCategory[]>([])
const attrTarget = ref<AdminCategory | null>(null)
const downloading = ref<string | null>(null)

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
  { key: 'name', label: 'نام دسته' },
  { key: 'slug', label: 'نامک' },
  { key: 'path', label: 'مسیر' },
  { key: 'sort_order', label: 'ترتیب' },
  { key: 'is_active', label: 'وضعیت' },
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
  { key: 'is_active', label: 'دسته فعال است', type: 'checkbox', default: true },
])

function toForm(item: Record<string, any>) {
  return { name: item.name, slug: item.slug, parent: item.parent ?? '', sort_order: item.sort_order ?? 0, is_active: item.is_active }
}

const downloadExt = computed(() => (isMockMode() ? 'csv' : 'xlsx'))

async function downloadTemplate(category: AdminCategory) {
  downloading.value = `${category.id}-template`
  try {
    const blob = await adminApi.adminDownloadImportTemplate(category.id)
    downloadBlob(blob, `template-${category.slug}.${downloadExt.value}`)
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت قالب ناموفق بود.'), 'error')
  } finally {
    downloading.value = null
  }
}

async function downloadExport(category: AdminCategory) {
  downloading.value = `${category.id}-export`
  try {
    const blob = await adminApi.adminExportCategoryProducts(category.id)
    downloadBlob(blob, `export-${category.slug}.${downloadExt.value}`)
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت خروجی ناموفق بود.'), 'error')
  } finally {
    downloading.value = null
  }
}

const attrColumns: AdminColumn[] = [
  { key: 'name', label: 'نام ویژگی' },
  { key: 'code', label: 'کد' },
  { key: 'data_type', label: 'نوع داده' },
  { key: 'options', label: 'گزینه‌ها' },
  { key: 'unit_label', label: 'واحد' },
  { key: 'is_required', label: 'الزامی' },
  { key: 'is_filterable', label: 'فیلترپذیر' },
]

const attrFields: AdminField[] = [
  { key: 'name', label: 'نام ویژگی', required: true },
  { key: 'code', label: 'کد ویژگی', required: true, ltr: true, help: 'حروف لاتین کوچک، عدد و _؛ مثلاً strength', disabledWhenEditing: true },
  {
    key: 'data_type',
    label: 'نوع داده',
    type: 'select',
    required: true,
    options: (Object.keys(DATA_TYPE_LABEL) as (keyof typeof DATA_TYPE_LABEL)[]).map((k) => ({ value: k, label: DATA_TYPE_LABEL[k] })),
  },
  { key: 'unit_label', label: 'واحد', placeholder: 'MPa، سانتی‌متر…' },
  { key: 'options', label: 'گزینه‌ها (برای نوع انتخابی)', type: 'lines', full: true, help: 'هر خط یک گزینه.' },
  { key: 'is_required', label: 'پر کردن این ویژگی برای محصول الزامی است', type: 'checkbox' },
  { key: 'is_filterable', label: 'در فیلترهای کاتالوگ نمایش داده شود', type: 'checkbox', default: true },
]

function attrToForm(item: Record<string, any>) {
  return {
    name: item.name,
    code: item.code,
    data_type: item.data_type,
    unit_label: item.unit_label ?? '',
    options: (item.options ?? []).join('\n'),
    is_required: item.is_required,
    is_filterable: item.is_filterable,
  }
}
</script>

<template>
  <div v-if="!can('catalog.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت کاتالوگ را ندارید.</div>
  <template v-else>
    <AdminCrud
      title="دسته‌بندی‌های کاتالوگ"
      description="دسته‌بندی درختی محصولات. ویژگی‌های فنی هر دسته در فیلترهای صفحه محصولات و قالب ورود گروهی استفاده می‌شوند."
      :list="adminApi.adminGetCategories"
      :create="(p) => adminApi.adminCreateCategory(p as Partial<AdminCategory> & { name: string })"
      :update="adminApi.adminUpdateCategory"
      :remove="adminApi.adminDeleteCategory"
      :columns="columns"
      :fields="fields"
      :to-form="toForm"
      searchable
      icon-only-actions
      create-label="افزودن دسته"
      edit-label="ویرایش دسته"
      remove-label="حذف دسته"
      delete-prompt="آیا از حذف این دسته مطمئن هستید؟ دسته‌های دارای زیرمجموعه یا محصول قابل حذف نیستند."
      @changed="loadCategories"
    >
      <template #toolbar>
        <NuxtLink to="/admin/catalog/imports" class="btn btn-outline btn-sm">
          <Upload :size="15" :stroke-width="1.75" aria-hidden="true" />
          ورود گروهی محصولات
        </NuxtLink>
      </template>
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
      <template #cell-is_active="{ item }">
        <span class="badge" :class="item.is_active ? TONE_CLASS.success : TONE_CLASS.neutral">{{ item.is_active ? 'فعال' : 'غیرفعال' }}</span>
      </template>
      <template #actions="{ item }">
        <Hint content="ویژگی‌ها" :delay="150">
          <button
            type="button"
            class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
            aria-label="ویژگی‌ها"
            @click="attrTarget = item as AdminCategory"
          >
            <SlidersHorizontal :size="17" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </Hint>
        <Hint content="قالب" :delay="150">
          <button
            type="button"
            class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
            aria-label="قالب"
            :disabled="downloading === `${item.id}-template`"
            @click="downloadTemplate(item as AdminCategory)"
          >
            <FileSpreadsheet :size="17" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </Hint>
        <Hint content="خروجی" :delay="150">
          <button
            type="button"
            class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
            aria-label="خروجی"
            :disabled="downloading === `${item.id}-export`"
            @click="downloadExport(item as AdminCategory)"
          >
            <Download :size="17" :stroke-width="1.75" aria-hidden="true" />
          </button>
        </Hint>
      </template>
    </AdminCrud>

    <AdminModalCrud
      :open="!!attrTarget"
      :title="`ویژگی‌های دسته «${attrTarget?.name ?? ''}»`"
      :list="() => adminApi.adminGetCategoryAttributes(attrTarget!.id)"
      :create="(p) => adminApi.adminCreateCategoryAttribute(attrTarget!.id, p as any)"
      :update="(id, p) => adminApi.adminUpdateCategoryAttribute(attrTarget!.id, id, p)"
      :remove="(id) => adminApi.adminDeleteCategoryAttribute(attrTarget!.id, id)"
      :columns="attrColumns"
      :fields="attrFields"
      :to-form="attrToForm"
      add-label="افزودن ویژگی"
      empty-text="برای این دسته هنوز ویژگی فنی تعریف نشده است."
      @close="attrTarget = null"
    >
      <template #cell-code="{ item }">
        <span dir="ltr">{{ item.code }}</span>
      </template>
      <template #cell-data_type="{ item }">
        {{ DATA_TYPE_LABEL[item.data_type as keyof typeof DATA_TYPE_LABEL] ?? item.data_type }}
      </template>
      <template #cell-options="{ item }">
        {{ (item.options ?? []).join('، ') || '—' }}
      </template>
      <template #cell-is_required="{ item }">
        {{ item.is_required ? 'بله' : 'خیر' }}
      </template>
      <template #cell-is_filterable="{ item }">
        {{ item.is_filterable ? 'بله' : 'خیر' }}
      </template>
    </AdminModalCrud>
  </template>
</template>
