<script setup lang="ts">
import { ArrowDown, ArrowUp, ChevronsUpDown, Filter, Pencil, Plus, SlidersHorizontal, Trash2, X } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
import {
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useVueTable,
  type ColumnDef,
  type ColumnFiltersState,
  type PaginationState,
  type SortingState,
  type VisibilityState,
} from '@tanstack/vue-table'
import type { AdminColumn, AdminField } from '~/utils/admin'
import { errorMessage } from '~/services/errors'

type Row = Record<string, any>
const queryClient = useQueryClient()

const props = withDefaults(
  defineProps<{
    title: string
    description?: string
    list: () => Promise<Row[]>
    create?: (payload: Row) => Promise<unknown>
    update?: (id: string, payload: Row) => Promise<unknown>
    remove?: (id: string) => Promise<void>
    columns: AdminColumn[]
    fields?: AdminField[]
    toForm?: (item: Row) => Row
    toPayload?: (form: Row, editing: Row | null) => Row
    searchable?: boolean
    createLabel?: string
    editLabel?: string
    emptyText?: string
    rowKey?: string
    removeLabel?: string
    removeBusyLabel?: string
    iconOnlyActions?: boolean
  }>(),
  {
    description: undefined,
    fields: () => [],
    toForm: undefined,
    toPayload: undefined,
    searchable: false,
    createLabel: 'افزودن مورد جدید',
    editLabel: 'ویرایش',
    emptyText: 'موردی ثبت نشده است.',
    rowKey: 'id',
    removeLabel: 'حذف',
    removeBusyLabel: 'در حال حذف…',
    iconOnlyActions: true,
  },
)

const emit = defineEmits<{ changed: [] }>()
const slots = useSlots()
const ui = useUiStore()
const uid = useId()

const items = ref<Row[]>([])
const loading = ref(true)
const error = ref('')
const search = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = await props.list()
  } catch (e) {
    error.value = errorMessage(e, 'دریافت اطلاعات ناموفق بود.')
  } finally {
    loading.value = false
  }
}

onMounted(load)
defineExpose({ reload: load })

function flattenValue(v: unknown): string {
  if (v === null || v === undefined || v === '') return ''
  if (typeof v === 'boolean') return v ? 'فعال بله yes true' : 'غیرفعال خیر no false'
  if (Array.isArray(v)) return v.map(flattenValue).filter(Boolean).join(' ')
  if (typeof v === 'object') {
    const obj = v as Record<string, unknown>
    return [obj.name, obj.full_name, obj.title, obj.slug, obj.label].map(flattenValue).filter(Boolean).join(' ')
  }
  return String(v)
}

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return items.value
  return items.value.filter((item) => props.columns.some((c) => flattenValue(item[c.key]).toLowerCase().includes(q)))
})

const hasActions = computed(() => Boolean(props.remove || (props.update && props.fields.length) || slots.actions))
const canCreate = computed(() => Boolean(props.create && props.fields.length))

function keyOf(item: Row): string {
  return String(item[props.rowKey] ?? '')
}

function displayText(item: Row, key: string): string {
  const v = item[key]
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'boolean') return v ? 'بله' : 'خیر'
  if (Array.isArray(v)) return v.length ? v.join('، ') : '—'
  if (typeof v === 'object') return '—'
  return String(v)
}

// ----- table (sorting + column filters + pagination + column visibility on @tanstack/vue-table) -----
function compareValues(a: unknown, b: unknown): number {
  if (a === b) return 0
  const emptyA = a === null || a === undefined || a === ''
  const emptyB = b === null || b === undefined || b === ''
  if (emptyA) return 1
  if (emptyB) return -1
  if (typeof a === 'number' && typeof b === 'number') return a - b
  return flattenValue(a).localeCompare(flattenValue(b), 'fa', { numeric: true })
}

const columnDefs = computed<ColumnDef<Row, unknown>[]>(() =>
  props.columns.map((col) => ({
    id: col.key,
    accessorFn: (row: Row) => row[col.key],
    header: col.label,
    meta: { class: col.class },
    sortingFn: (a, b, columnId) => compareValues(a.getValue(columnId), b.getValue(columnId)),
    filterFn: (row, columnId, filterValue) => {
      const needle = String(filterValue ?? '').trim().toLowerCase()
      if (!needle) return true
      return flattenValue(row.getValue(columnId)).toLowerCase().includes(needle)
    },
  })),
)

const sorting = ref<SortingState>([])
const columnFilters = ref<ColumnFiltersState>([])
const columnVisibility = ref<VisibilityState>({})
const pagination = ref<PaginationState>({ pageIndex: 0, pageSize: 25 })
const filtersOpen = ref(false)

const activeFilterCount = computed(() => columnFilters.value.filter((f) => String(f.value ?? '').trim().length > 0).length)

const table = useVueTable({
  get data() {
    return filtered.value
  },
  get columns() {
    return columnDefs.value
  },
  getRowId: (row, index) => keyOf(row) || String(index),
  get state() {
    return {
      sorting: sorting.value,
      columnFilters: columnFilters.value,
      columnVisibility: columnVisibility.value,
      pagination: pagination.value,
    }
  },
  onSortingChange: (updater) => {
    sorting.value = typeof updater === 'function' ? updater(sorting.value) : updater
  },
  onColumnFiltersChange: (updater) => {
    columnFilters.value = typeof updater === 'function' ? updater(columnFilters.value) : updater
    pagination.value = { ...pagination.value, pageIndex: 0 }
  },
  onColumnVisibilityChange: (updater) => {
    columnVisibility.value = typeof updater === 'function' ? updater(columnVisibility.value) : updater
  },
  onPaginationChange: (updater) => {
    pagination.value = typeof updater === 'function' ? updater(pagination.value) : updater
  },
  getCoreRowModel: getCoreRowModel(),
  getFilteredRowModel: getFilteredRowModel(),
  getSortedRowModel: getSortedRowModel(),
  getPaginationRowModel: getPaginationRowModel(),
})

// Reading the controlled refs keeps these computed props reactive to sort/filter/pagination/visibility changes.
const filteredCount = computed(() => {
  void columnFilters.value
  void filtered.value
  return table.getFilteredRowModel().rows.length
})
const rows = computed(() => {
  void sorting.value
  void columnFilters.value
  void columnVisibility.value
  void pagination.value
  void filtered.value
  return table.getRowModel().rows
})
const headers = computed(() => {
  void sorting.value
  void columnVisibility.value
  void columnDefs.value
  return table.getHeaderGroups()[0]?.headers ?? []
})

const currentPage = computed({
  get: () => pagination.value.pageIndex + 1,
  set: (p: number) => {
    pagination.value = { ...pagination.value, pageIndex: Math.max(0, p - 1) }
  },
})

const currentPageSize = computed({
  get: () => pagination.value.pageSize,
  set: (s: number) => {
    pagination.value = { pageIndex: 0, pageSize: s }
  },
})

watch(search, () => {
  pagination.value = { ...pagination.value, pageIndex: 0 }
})

function setColumnFilter(id: string, value: string) {
  table.getColumn(id)?.setFilterValue(value || undefined)
}

function getColumnFilterValue(id: string): string {
  return String(table.getColumn(id)?.getFilterValue() ?? '')
}

function clearAllFilters() {
  columnFilters.value = []
  search.value = ''
  pagination.value = { ...pagination.value, pageIndex: 0 }
}

function columnClass(cell: { column: { columnDef: { meta?: unknown } } }): string | undefined {
  return (cell.column.columnDef.meta as { class?: string } | undefined)?.class
}

function ariaSort(header: { column: { getIsSorted: () => false | 'asc' | 'desc' } }): 'ascending' | 'descending' | 'none' {
  const dir = header.column.getIsSorted()
  return dir === 'asc' ? 'ascending' : dir === 'desc' ? 'descending' : 'none'
}

// ----- create / edit modal -----
const modalOpen = ref(false)
const editing = ref<Row | null>(null)
const form = reactive<Row>({})
const saving = ref(false)
const formError = ref('')

function blankForm(): Row {
  const out: Row = {}
  for (const f of props.fields) {
    if (f.default !== undefined) out[f.key] = Array.isArray(f.default) ? [...f.default] : f.default
    else if (f.type === 'checkbox') out[f.key] = false
    else if (f.type === 'multiselect') out[f.key] = []
    else out[f.key] = ''
  }
  return out
}

function openCreate() {
  editing.value = null
  formError.value = ''
  for (const key of Object.keys(form)) delete form[key]
  Object.assign(form, blankForm())
  modalOpen.value = true
}

function openEdit(item: Row) {
  editing.value = item
  formError.value = ''
  for (const key of Object.keys(form)) delete form[key]
  const values = props.toForm ? props.toForm(item) : { ...item }
  Object.assign(form, blankForm(), values)
  modalOpen.value = true
}

function closeModal() {
  modalOpen.value = false
}

function buildPayload(): Row {
  const payload: Row = {}
  for (const f of props.fields) {
    const v = form[f.key]
    if (f.type === 'number') payload[f.key] = v === '' || v === null || v === undefined ? null : Number(v)
    else if (f.type === 'checkbox') payload[f.key] = Boolean(v)
    else if (f.type === 'lines') payload[f.key] = Array.isArray(v) ? v : String(v ?? '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
    else if (f.type === 'json') {
      if (!String(v ?? '').trim()) payload[f.key] = {}
      else {
        try {
          payload[f.key] = JSON.parse(String(v))
        } catch {
          throw new Error(`مقدار «${f.label}» باید JSON معتبر باشد.`)
        }
      }
    } else payload[f.key] = v
  }
  return payload
}

async function submit() {
  formError.value = ''
  for (const f of props.fields) {
    const v = form[f.key]
    const empty = v === '' || v === null || v === undefined || (Array.isArray(v) && v.length === 0)
    if (f.required && empty) {
      formError.value = `«${f.label}» الزامی است.`
      return
    }
  }
  let payload: Row
  try {
    payload = props.toPayload ? props.toPayload({ ...form }, editing.value) : buildPayload()
  } catch (e) {
    formError.value = errorMessage(e, 'مقادیر واردشده معتبر نیستند.')
    return
  }
  saving.value = true
  try {
    const wasEdit = Boolean(editing.value)
    await ui.toastPromise(
      Promise.resolve(editing.value ? props.update?.(keyOf(editing.value), payload) : props.create?.(payload)),
      { loading: 'در حال ذخیره…', success: wasEdit ? 'تغییرات ذخیره شد.' : 'با موفقیت ثبت شد.', error: false },
    )
    modalOpen.value = false
    void queryClient.invalidateQueries()
    await load()
    emit('changed')
  } catch (e) {
    formError.value = errorMessage(e, 'ذخیره تغییرات ناموفق بود.')
  } finally {
    saving.value = false
  }
}

// ----- delete (hold to confirm, so a stray tap never removes a row) -----
const deletingId = ref<string | null>(null)

async function removeItem(item: Row) {
  const key = keyOf(item)
  if (deletingId.value) return
  deletingId.value = key
  try {
    await props.remove?.(key)
    ui.toast('حذف شد.')
    void queryClient.invalidateQueries()
    await load()
    emit('changed')
  } catch (e) {
    ui.toast(errorMessage(e, 'حذف ناموفق بود.'), 'error')
  } finally {
    deletingId.value = null
  }
}
</script>

<template>
  <div>
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-ink sm:text-2xl">{{ title }}</h1>
        <p v-if="description" class="mt-1.5 max-w-2xl text-sm leading-7 text-ink-2">{{ description }}</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <slot name="toolbar" />
        <RefreshButton :refresh="load" />
        <button
          v-if="columns.length > 1 && !loading && !error"
          type="button"
          class="btn btn-outline btn-sm"
          :class="filtersOpen || activeFilterCount ? 'border-brand bg-brand-tint text-brand' : ''"
          :aria-expanded="filtersOpen"
          @click="filtersOpen = !filtersOpen"
        >
          <Filter :size="15" :stroke-width="1.75" aria-hidden="true" />
          فیلتر ستون‌ها
          <span v-if="activeFilterCount" class="tabular rounded-full bg-brand px-1.5 py-0.5 text-[11px] font-bold leading-none text-white">
            {{ toFaDigits(activeFilterCount) }}
          </span>
        </button>
        <details v-if="columns.length > 1 && !loading && !error" class="relative">
          <summary class="btn btn-outline btn-sm cursor-pointer list-none">
            <SlidersHorizontal :size="15" :stroke-width="1.75" aria-hidden="true" />
            ستون‌ها
          </summary>
          <div class="absolute end-0 z-30 mt-2 w-56 rounded-xl border border-line bg-surface p-2 shadow-dropdown">
            <label
              v-for="col in table.getAllLeafColumns()"
              :key="col.id"
              class="flex cursor-pointer items-center gap-2 rounded-lg px-2.5 py-1.5 text-[13px] text-ink transition-colors hover:bg-muted"
            >
              <input type="checkbox" class="accent-brand" :checked="col.getIsVisible()" @change="col.toggleVisibility()" />
              <span>{{ col.columnDef.header }}</span>
            </label>
            <button
              type="button"
              class="mt-1 w-full rounded-lg px-2.5 py-1.5 text-start text-[13px] font-medium text-brand transition-colors hover:bg-muted"
              @click="table.resetColumnVisibility()"
            >
              نمایش همه ستون‌ها
            </button>
          </div>
        </details>
        <button v-if="canCreate" type="button" class="btn btn-primary btn-sm" @click="openCreate">
          <Plus :size="16" :stroke-width="1.75" aria-hidden="true" />
          {{ createLabel }}
        </button>
      </div>
    </div>

    <slot name="notice" />

    <SearchBox v-if="searchable" v-model="search" :id-prefix="`${uid}-search`" label="جست‌وجو در فهرست" class="mt-4" />

    <div
      v-if="filtersOpen && !loading && !error"
      class="card mt-3 grid grid-cols-[repeat(auto-fit,minmax(160px,1fr))] gap-2.5 p-3"
    >
      <div v-for="col in headers" :key="`filter-${col.id}`">
        <label :for="`${uid}-filter-${col.id}`" class="mb-1 block text-xs font-medium text-ink-2">
          {{ col.column.columnDef.header }}
        </label>
        <input
          :id="`${uid}-filter-${col.id}`"
          type="text"
          class="input h-9 text-xs"
          :value="getColumnFilterValue(col.id)"
          :placeholder="`فیلتر ${col.column.columnDef.header}…`"
          @input="setColumnFilter(col.id, ($event.target as HTMLInputElement).value)"
        />
      </div>
      <div v-if="activeFilterCount || search.trim()" class="flex items-end">
        <button type="button" class="btn btn-ghost btn-sm text-xs" @click="clearAllFilters">
          <X :size="14" :stroke-width="1.75" aria-hidden="true" />
          پاک کردن فیلترها
        </button>
      </div>
    </div>

    <div class="card mt-4 overflow-hidden">
      <div v-if="loading" class="space-y-3 p-5" aria-hidden="true">
        <div v-for="n in 4" :key="n" class="h-9 rounded skeleton-shimmer" />
      </div>
      <div v-else-if="error" class="p-5">
        <p class="text-sm text-danger" role="alert">{{ error }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
      </div>
      <p v-else-if="!filteredCount" class="p-8 text-center text-sm text-ink-2">
        {{ items.length ? 'موردی با این جست‌وجو یا فیلتر پیدا نشد.' : emptyText }}
      </p>
      <div v-else>
        <div class="overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2 shadow-[inset_0_-1px_0_var(--color-line)]">
              <tr>
                <th
                  v-for="header in headers"
                  :key="header.id"
                  scope="col"
                  class="px-2.5 py-2.5 text-center font-medium"
                  :aria-sort="ariaSort(header)"
                >
                  <button
                    type="button"
                    class="inline-flex items-center justify-center gap-1 rounded-md px-1 py-0.5 transition-colors hover:text-ink"
                    @click="header.column.getToggleSortingHandler()?.($event)"
                  >
                    {{ header.column.columnDef.header }}
                    <ArrowUp
                      v-if="header.column.getIsSorted() === 'asc'"
                      :size="13"
                      :stroke-width="2"
                      class="shrink-0 text-brand"
                      aria-hidden="true"
                    />
                    <ArrowDown
                      v-else-if="header.column.getIsSorted() === 'desc'"
                      :size="13"
                      :stroke-width="2"
                      class="shrink-0 text-brand"
                      aria-hidden="true"
                    />
                    <ChevronsUpDown v-else :size="13" :stroke-width="1.75" class="shrink-0 text-ink-3" aria-hidden="true" />
                  </button>
                </th>
                <th v-if="hasActions" scope="col" class="whitespace-nowrap px-2.5 py-2.5 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody v-auto-animate="{ animations: { add: false } }">
              <tr v-for="row in rows" :key="row.id" class="border-t border-line align-middle transition-colors hover:bg-canvas/60">
                <td
                  v-for="cell in row.getVisibleCells()"
                  :key="cell.id"
                  class="px-2.5 py-2.5 text-center align-middle text-ink"
                  :class="columnClass(cell)"
                >
                  <slot :name="`cell-${cell.column.id}`" :item="row.original">{{ displayText(row.original, cell.column.id) }}</slot>
                </td>
                <td v-if="hasActions" class="whitespace-nowrap px-2.5 py-2.5 text-center align-middle">
                  <div class="inline-flex items-center justify-center gap-0.5">
                    <slot name="actions" :item="row.original" />
                    <template v-if="iconOnlyActions">
                      <Hint v-if="update && fields.length" content="ویرایش" :delay="150">
                        <button
                          type="button"
                          class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
                          aria-label="ویرایش"
                          @click="openEdit(row.original)"
                        >
                          <Pencil :size="17" :stroke-width="1.75" aria-hidden="true" />
                        </button>
                      </Hint>
                      <Hint v-if="remove" :content="removeLabel" :delay="150">
                        <HoldConfirmButton
                          variant="ghost"
                          size="icon"
                          :label="removeLabel"
                          :busy-label="removeBusyLabel"
                          hint-label="برای تأیید نگه دارید"
                          :aria-label="removeLabel"
                          :loading="deletingId === keyOf(row.original)"
                          :hold-ms="1200"
                          @confirm="removeItem(row.original)"
                        >
                          <template #icon>
                            <Trash2 :size="17" :stroke-width="1.75" class="shrink-0" />
                          </template>
                        </HoldConfirmButton>
                      </Hint>
                    </template>
                    <template v-else>
                      <button v-if="update && fields.length" type="button" class="btn btn-ghost btn-sm" @click="openEdit(row.original)">
                        <Pencil :size="15" :stroke-width="1.75" aria-hidden="true" />
                        ویرایش
                      </button>
                      <HoldConfirmButton
                        v-if="remove"
                        variant="ghost"
                        :label="removeLabel"
                        :busy-label="removeBusyLabel"
                        hint-label="برای تأیید نگه دارید"
                        :aria-label="removeLabel"
                        :loading="deletingId === keyOf(row.original)"
                        :hold-ms="1200"
                        @confirm="removeItem(row.original)"
                      >
                        <template #icon>
                          <Trash2 :size="15" :stroke-width="1.75" class="shrink-0" />
                        </template>
                      </HoldConfirmButton>
                    </template>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <AdminPagination v-model:page="currentPage" v-model:page-size="currentPageSize" :total="filteredCount" />
      </div>
    </div>

    <BaseModal :open="modalOpen" :title="editing ? editLabel : createLabel" size="xl" @close="closeModal">
      <form :id="`${uid}-form`" class="grid gap-4 sm:grid-cols-2" novalidate @submit.prevent="submit">
        <div class="sm:col-span-2">
          <AdminFormFields :fields="fields" :form="form" :uid="uid" :editing="!!editing" />
        </div>
        <p v-if="formError" class="text-sm text-danger sm:col-span-2" role="alert">{{ formError }}</p>
      </form>
      <template #footer>
        <div class="flex justify-end gap-2">
          <button type="button" class="btn btn-outline btn-sm" @click="closeModal">انصراف</button>
          <button type="submit" :form="`${uid}-form`" class="btn btn-primary btn-sm" :disabled="saving">
            {{ saving ? 'در حال ذخیره…' : 'ذخیره' }}
          </button>
        </div>
      </template>
    </BaseModal>

  </div>
</template>
