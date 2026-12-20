<script setup lang="ts">
import { Check, Download, Eye, Upload } from 'lucide-vue-next'
import type { AdminCategory, ImportJob } from '~/types/api'
import * as adminApi from '~/services/admin'
import { isMockMode } from '~/services/http'
import { errorMessage } from '~/services/errors'

usePageSeo({ title: 'ورود گروهی محصولات', description: 'بارگذاری فایل قالب برای افزودن یا ویرایش گروهی محصولات کاتالوگ', path: '/admin/catalog/imports', noindex: true })

const { can } = useAdmin()
const ui = useUiStore()

const categories = ref<AdminCategory[]>([])
const categoryId = ref('')
const file = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const uploadError = ref('')

const jobs = ref<ImportJob[]>([])
const loadingJobs = ref(true)
const jobsError = ref('')
const activeJob = ref<ImportJob | null>(null)
const committing = ref(false)
const errorsPage = ref(1)
const errorsPageSize = ref(25)
const validPage = ref(1)
const validPageSize = ref(25)
const jobsPage = ref(1)
const jobsPageSize = ref(25)

const pagedErrors = computed(() => {
  const list = activeJob.value?.summary.row_errors ?? []
  return list.slice((errorsPage.value - 1) * errorsPageSize.value, errorsPage.value * errorsPageSize.value)
})
const pagedValid = computed(() => {
  const list = activeJob.value?.summary.valid_rows ?? []
  return list.slice((validPage.value - 1) * validPageSize.value, validPage.value * validPageSize.value)
})
const pagedJobs = computed(() => jobs.value.slice((jobsPage.value - 1) * jobsPageSize.value, jobsPage.value * jobsPageSize.value))

watch(activeJob, () => {
  errorsPage.value = 1
  validPage.value = 1
})

const categoryOptions = computed(() => categories.value.map((c) => ({ value: c.id, label: c.name })))
const selectedCategory = computed(() => categories.value.find((c) => c.id === categoryId.value) ?? null)

async function loadCategories() {
  if (!can('catalog.manage')) return
  try {
    categories.value = await adminApi.adminGetCategories()
  } catch {
    categories.value = []
  }
}

async function refreshJobs() {
  await Promise.all([loadCategories(), loadJobs()])
}

async function loadJobs() {
  if (!can('catalog.manage')) {
    loadingJobs.value = false
    return
  }
  loadingJobs.value = true
  jobsError.value = ''
  try {
    jobs.value = await adminApi.adminGetImportJobs()
  } catch (e) {
    jobsError.value = errorMessage(e, 'دریافت فهرست کارهای واردات ناموفق بود.')
  } finally {
    loadingJobs.value = false
  }
}

onMounted(() => {
  void loadCategories()
  void loadJobs()
})

function onFileChange(e: Event) {
  const target = e.target as HTMLInputElement
  file.value = target.files?.[0] ?? null
  uploadError.value = ''
}

async function downloadTemplate() {
  if (!selectedCategory.value) return
  try {
    const blob = await adminApi.adminDownloadImportTemplate(selectedCategory.value.id)
    downloadBlob(blob, `template-${selectedCategory.value.slug}.${isMockMode() ? 'csv' : 'xlsx'}`)
  } catch (e) {
    ui.toast(errorMessage(e, 'دریافت قالب ناموفق بود.'), 'error')
  }
}

async function upload() {
  uploadError.value = ''
  if (!categoryId.value) {
    uploadError.value = 'ابتدا دسته‌بندی مقصد را انتخاب کنید.'
    return
  }
  if (!file.value) {
    uploadError.value = 'فایل ورودی (CSV یا XLSX) را انتخاب کنید.'
    return
  }
  uploading.value = true
  try {
    const job = await adminApi.adminImportPreview(categoryId.value, file.value)
    activeJob.value = job
    file.value = null
    if (fileInput.value) fileInput.value.value = ''
    await loadJobs()
  } catch (e) {
    uploadError.value = errorMessage(e, 'بارگذاری فایل ناموفق بود.')
  } finally {
    uploading.value = false
  }
}

async function commit(job: ImportJob) {
  committing.value = true
  try {
    const updated = await adminApi.adminCommitImportJob(job.id)
    activeJob.value = updated
    ui.toast('ردیف‌های معتبر با موفقیت ثبت شدند.')
    await loadJobs()
  } catch (e) {
    ui.toast(errorMessage(e, 'ثبت واردات ناموفق بود.'), 'error')
  } finally {
    committing.value = false
  }
}
</script>

<template>
  <div v-if="!can('catalog.manage')" class="card p-5 text-sm text-ink-2">شما مجوز مشاهده و مدیریت کاتالوگ را ندارید.</div>
  <div v-else>
    <h1 class="text-xl font-bold text-ink sm:text-2xl">ورود گروهی محصولات</h1>
    <p class="mt-1.5 max-w-3xl text-sm leading-7 text-ink-2">
      ابتدا دسته‌بندی مقصد را انتخاب کنید و قالب آن را دانلود کنید. فایل را با ردیف‌های محصولات تکمیل کنید و بارگذاری کنید تا پیش‌نمایش و خطاهای هر ردیف نمایش داده شود؛ سپس ردیف‌های معتبر را ثبت کنید.
    </p>

    <section class="card mt-5 p-5" aria-labelledby="new-import-title">
      <h2 id="new-import-title" class="text-base font-bold text-ink">بارگذاری فایل جدید</h2>
      <div class="mt-4 grid gap-4 sm:grid-cols-2">
        <div>
          <label for="import-category" class="label">دسته‌بندی مقصد <span aria-hidden="true">*</span></label>
          <AnimatedDropdown id="import-category" v-model="categoryId" :options="categoryOptions" placeholder="انتخاب دسته‌بندی" block />
        </div>
        <div>
          <label for="import-file" class="label">فایل CSV یا XLSX <span aria-hidden="true">*</span></label>
          <input
            id="import-file"
            ref="fileInput"
            type="file"
            accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            class="block w-full rounded-[10px] border border-line bg-surface px-3 py-2 text-sm text-ink file:me-3 file:rounded-lg file:border-0 file:bg-brand-tint file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-brand"
            @change="onFileChange"
          />
          <p v-if="isMockMode()" class="mt-1 text-xs leading-6 text-ink-3">در حالت نمایشی فقط فایل CSV پردازش می‌شود؛ قالب دانلودی نیز CSV است.</p>
        </div>
      </div>
      <p v-if="uploadError" class="mt-3 text-sm text-danger" role="alert">{{ uploadError }}</p>
      <div class="mt-4 flex flex-wrap gap-2">
        <button type="button" class="btn btn-primary btn-sm" :disabled="uploading" @click="upload">
          <Upload :size="15" :stroke-width="1.75" aria-hidden="true" />
          {{ uploading ? 'در حال بارگذاری و بررسی…' : 'بارگذاری و پیش‌نمایش' }}
        </button>
        <button type="button" class="btn btn-outline btn-sm" :disabled="!selectedCategory" @click="downloadTemplate">
          <Download :size="15" :stroke-width="1.75" aria-hidden="true" />
          دانلود قالب {{ selectedCategory ? `«${selectedCategory.name}»` : '' }}
        </button>
      </div>
    </section>

    <section v-if="activeJob" class="card mt-4 p-5" aria-labelledby="job-preview-title">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="job-preview-title" class="text-base font-bold text-ink">پیش‌نمایش واردات — {{ activeJob.category.name }}</h2>
          <p class="mt-1 text-xs text-ink-3">شناسه کار: <span class="tabular" dir="ltr">{{ activeJob.id }}</span> — {{ formatDateTime(activeJob.created_at) }}</p>
        </div>
        <span class="badge" :class="TONE_CLASS[IMPORT_JOB_STATUS[activeJob.status].tone]">{{ IMPORT_JOB_STATUS[activeJob.status].label }}</span>
      </div>

      <p v-if="activeJob.summary.error" class="mt-3 rounded-xl bg-danger-bg p-3 text-sm text-danger" role="alert">{{ activeJob.summary.error }}</p>
      <template v-else>
        <dl class="mt-3 grid grid-cols-3 gap-3 text-sm">
          <div class="rounded-xl bg-canvas p-3">
            <dt class="text-xs text-ink-2">کل ردیف‌ها</dt>
            <dd class="tabular mt-1 text-lg font-bold text-ink">{{ toFaDigits(activeJob.summary.total_rows ?? 0) }}</dd>
          </div>
          <div class="rounded-xl bg-canvas p-3">
            <dt class="text-xs text-ink-2">ردیف‌های معتبر</dt>
            <dd class="tabular mt-1 text-lg font-bold text-success">{{ toFaDigits(activeJob.summary.valid_count ?? 0) }}</dd>
          </div>
          <div class="rounded-xl bg-canvas p-3">
            <dt class="text-xs text-ink-2">ردیف‌های دارای خطا</dt>
            <dd class="tabular mt-1 text-lg font-bold" :class="(activeJob.summary.error_count ?? 0) ? 'text-danger' : 'text-ink'">{{ toFaDigits(activeJob.summary.error_count ?? 0) }}</dd>
          </div>
        </dl>

        <div v-if="activeJob.summary.committed" class="mt-3 rounded-xl bg-success-bg p-3 text-sm text-success">
          ثبت شد: {{ toFaDigits(activeJob.summary.committed.created) }} مورد جدید، {{ toFaDigits(activeJob.summary.committed.updated) }} مورد به‌روزرسانی، از مجموع {{ toFaDigits(activeJob.summary.committed.total) }} ردیف.
        </div>

        <div v-if="activeJob.summary.row_errors?.length" class="mt-4">
          <h3 class="text-sm font-bold text-ink">خطاهای ردیف‌ها</h3>
          <div class="mt-2 overflow-hidden rounded-xl border border-line">
            <div class="overflow-x-auto lg:overflow-visible">
              <table class="w-full text-sm">
                <thead class="bg-canvas text-xs text-ink-2">
                  <tr>
                    <th scope="col" class="w-20 px-3 py-2 text-center font-medium">ردیف</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">خطا</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="e in pagedErrors" :key="e.row" class="border-t border-line align-middle">
                    <td class="tabular px-3 py-2 text-center text-ink">{{ toFaDigits(e.row) }}</td>
                    <td class="px-3 py-2 text-center text-danger">{{ Object.values(e.errors).join(' ') }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <AdminPagination
              v-model:page="errorsPage"
              v-model:page-size="errorsPageSize"
              :total="activeJob.summary.row_errors.length"
            />
          </div>
        </div>

        <div v-if="activeJob.summary.valid_rows?.length" class="mt-4">
          <h3 class="text-sm font-bold text-ink">ردیف‌های معتبر</h3>
          <div class="mt-2 overflow-hidden rounded-xl border border-line">
            <div class="overflow-x-auto lg:overflow-visible">
              <table class="w-full text-sm">
                <thead class="bg-canvas text-xs text-ink-2">
                  <tr>
                    <th scope="col" class="px-3 py-2 text-center font-medium">ردیف</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">عملیات</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">SKU</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">نام محصول</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">واریانت</th>
                    <th scope="col" class="px-3 py-2 text-center font-medium">نوع / قیمت</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, idx) in pagedValid" :key="idx" class="border-t border-line align-middle">
                    <td class="tabular px-3 py-2 text-center text-ink-2">{{ toFaDigits(Number(row.row ?? (validPage - 1) * validPageSize + idx + 2)) }}</td>
                    <td class="px-3 py-2 text-center">
                      <span class="badge" :class="row.action === 'UPDATE' ? TONE_CLASS.warning : TONE_CLASS.success">{{ row.action === 'UPDATE' ? 'به‌روزرسانی' : 'ایجاد' }}</span>
                    </td>
                    <td class="tabular px-3 py-2 text-center" dir="ltr">{{ row.sku }}</td>
                    <td class="px-3 py-2 text-center text-ink">{{ row.product_name }}</td>
                    <td class="px-3 py-2 text-center text-ink-2">{{ row.variant_name }}</td>
                    <td class="px-3 py-2 text-center text-ink-2">
                      {{ row.pricing_type === 'FIXED' ? formatToman(Number(row.fixed_price_toman ?? 0)) : 'استعلامی' }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <AdminPagination
              v-model:page="validPage"
              v-model:page-size="validPageSize"
              :total="activeJob.summary.valid_rows.length"
            />
          </div>
        </div>

        <div v-if="activeJob.status === 'PREVIEW_READY'" class="mt-4 flex flex-wrap items-center gap-3">
          <button
            type="button"
            class="btn btn-primary btn-sm"
            :disabled="committing || !(activeJob.summary.valid_count ?? 0)"
            @click="commit(activeJob)"
          >
            {{ committing ? 'در حال ثبت…' : `ثبت ${toFaDigits(activeJob.summary.valid_count ?? 0)} ردیف معتبر` }}
          </button>
          <button type="button" class="btn btn-ghost btn-sm" @click="activeJob = null">بستن پیش‌نمایش</button>
        </div>
      </template>

    </section>

    <section class="mt-8" aria-labelledby="jobs-title">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 id="jobs-title" class="text-base font-bold text-ink">کارهای واردات پیشین</h2>
        <RefreshButton :refresh="refreshJobs" />
      </div>
      <div class="card mt-3 overflow-hidden">
        <div v-if="loadingJobs" class="space-y-3 p-5" aria-hidden="true">
          <div v-for="n in 3" :key="n" class="h-9 rounded skeleton-shimmer" />
        </div>
        <div v-else-if="jobsError" class="p-5">
          <p class="text-sm text-danger" role="alert">{{ jobsError }}</p>
          <button type="button" class="btn btn-outline btn-sm mt-3" @click="loadJobs">تلاش دوباره</button>
        </div>
        <p v-else-if="!jobs.length" class="p-8 text-center text-sm text-ink-2">هنوز فایلی بارگذاری نشده است.</p>
        <div v-else>
          <div class="overflow-x-auto lg:overflow-visible">
            <table class="w-full text-sm">
              <thead class="bg-canvas text-xs text-ink-2">
                <tr>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">تاریخ</th>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">دسته‌بندی</th>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">وضعیت</th>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">نتیجه</th>
                  <th scope="col" class="px-3 py-2.5 text-center font-medium">عملیات</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="job in pagedJobs" :key="job.id" class="border-t border-line align-middle">
                  <td class="tabular whitespace-nowrap px-3 py-2.5 text-center text-ink-2">{{ formatDateTime(job.created_at) }}</td>
                  <td class="px-3 py-2.5 text-center font-medium text-ink">{{ job.category.name }}</td>
                  <td class="whitespace-nowrap px-3 py-2.5 text-center">
                    <span class="badge" :class="TONE_CLASS[IMPORT_JOB_STATUS[job.status].tone]">{{ IMPORT_JOB_STATUS[job.status].label }}</span>
                  </td>
                  <td class="px-3 py-2.5 text-center text-ink-2">
                    <template v-if="job.summary.error">{{ job.summary.error }}</template>
                    <template v-else-if="job.summary.committed">
                      {{ toFaDigits(job.summary.committed.created) }} جدید، {{ toFaDigits(job.summary.committed.updated) }} به‌روزرسانی
                    </template>
                    <template v-else>
                      {{ toFaDigits(job.summary.valid_count ?? 0) }} معتبر، {{ toFaDigits(job.summary.error_count ?? 0) }} خطا
                    </template>
                  </td>
                  <td class="whitespace-nowrap px-3 py-2.5 text-center">
                    <div class="inline-flex items-center justify-center gap-0.5">
                      <Hint content="مشاهده" :delay="150">
                        <button
                          type="button"
                          class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
                          aria-label="مشاهده"
                          @click="activeJob = job"
                        >
                          <Eye :size="17" :stroke-width="1.75" aria-hidden="true" />
                        </button>
                      </Hint>
                      <Hint v-if="job.status === 'PREVIEW_READY'" content="ثبت" :delay="150">
                        <button
                          type="button"
                          class="btn btn-primary grid h-9 w-9 place-items-center p-0"
                          aria-label="ثبت"
                          :disabled="committing || !(job.summary.valid_count ?? 0)"
                          @click="commit(job)"
                        >
                          <Check :size="17" :stroke-width="2" aria-hidden="true" />
                        </button>
                      </Hint>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <AdminPagination v-model:page="jobsPage" v-model:page-size="jobsPageSize" :total="jobs.length" />
        </div>
      </div>
    </section>
  </div>
</template>
