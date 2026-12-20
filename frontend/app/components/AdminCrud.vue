<script setup lang="ts">
import { ArrowDown, ArrowUp, ChevronsUpDown, Pencil, Plus, SlidersHorizontal, Trash2 } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
import {
  getCoreRowModel,
  getSortedRowModel,
  useVueTable,
  type ColumnDef,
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
    iconOnlyActions: false,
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

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  if (!q) return items.value
  return items.value.filter((item) => props.columns.some((c) => String(item[c.key] ?? '').toLowerCase().includes(q)))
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

// ----- table (sorting + column visibility on @tanstack/vue-table) -----
function compareValues(a: unknown, b: unknown): number {
  if (a === b) return 0
  const emptyA = a === null || a === undefined || a === ''
  const emptyB = b === null || b === undefined || b === ''
  if (emptyA) return 1
  if (emptyB) return -1
  if (typeof a === 'number' && typeof b === 'number') return a - b
  return String(a).localeCompare(String(b), 'fa', { numeric: true })
}

const columnDefs = computed<ColumnDef<Row, unknown>[]>(() =>
  props.columns.map((col) => ({
    id: col.key,
    accessorFn: (row: Row) => row[col.key],
    header: col.label,
    meta: { class: col.class },
    sortingFn: (a, b, columnId) => compareValues(a.getValue(columnId), b.getValue(columnId)),
  })),
)

const sorting = ref<SortingState>([])
const columnVisibility = ref<VisibilityState>({})

const table = useVueTable({
  get data() {
    return filtered.value
  },
  get columns() {
    return columnDefs.value
  },
  getRowId: (row, index) => keyOf(row) || String(index),
  get state() {
    return { sorting: sorting.value, columnVisibility: columnVisibility.value }
  },
  onSortingChange: (updater) => {
    sorting.value = typeof updater === 'function' ? updater(sorting.value) : updater
  },
  onColumnVisibilityChange: (updater) => {
    columnVisibility.value = typeof updater === 'function' ? updater(columnVisibility.value) : updater
  },
  getCoreRowModel: getCoreRowModel(),
  getSortedRowModel: getSortedRowModel(),
})

// Reading the controlled refs keeps these computed props reactive to sort/visibility changes.
const rows = computed(() => {
  void sorting.value
  void columnVisibility.value
  void filtered.value
  return table.getRowModel().rows
})
const headers = computed(() => {
  void sorting.value
  void columnVisibility.value
  void columnDefs.value
  return table.getHeaderGroups()[0]?.headers ?? []
})

function columnClass(cell: { column: { columnDef: { meta?: unknown } } }): string | undefined {
  return (cell.column.columnDef.meta as { class?: string } | undefined)?.class
}

function ariaSort(header: { column: { getIsSorted: () => false | 'asc' | 'desc' } }): 'ascending' | 'descending' | 'none' {
  const dir = header.column.getIsSorted()
  return dir === 'asc' ? 'ascending' : dir === 'desc' ? 'descending' : 'none'
}

// Horizontal scroll shadow cues (RTL scrollLeft is negative in Chromium/Firefox).
const scrollEl = ref<HTMLElement | null>(null)
const atStart = ref(true)
const atEnd = ref(true)
function updateScroll() {
  const el = scrollEl.value
  if (!el) return
  const max = Math.max(0, el.scrollWidth - el.clientWidth)
  const pos = Math.abs(el.scrollLeft)
  atStart.value = pos <= 2
  atEnd.value = max - pos <= 2
}
onMounted(() => window.addEventListener('resize', updateScroll))
onBeforeUnmount(() => window.removeEventListener('resize', updateScroll))
watch(
  [() => rows.value.length, loading, error],
  () => {
    void nextTick(updateScroll)
  },
  { flush: 'post' },
)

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

    <div class="card mt-4 overflow-hidden">
      <div v-if="loading" class="space-y-3 p-5" aria-hidden="true">
        <div v-for="n in 4" :key="n" class="h-9 rounded skeleton-shimmer" />
      </div>
      <div v-else-if="error" class="p-5">
        <p class="text-sm text-danger" role="alert">{{ error }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
      </div>
      <p v-else-if="!rows.length" class="p-8 text-center text-sm text-ink-2">
        {{ items.length ? 'موردی با این جست‌وجو پیدا نشد.' : emptyText }}
      </p>
      <div v-else class="relative">
        <div ref="scrollEl" class="max-h-[70vh] overflow-auto" @scroll.passive="updateScroll">
          <table class="w-full min-w-[640px] text-sm">
            <thead class="sticky top-0 z-10 bg-canvas text-xs text-ink-2 shadow-[inset_0_-1px_0_var(--color-line)]">
              <tr>
                <th
                  v-for="header in headers"
                  :key="header.id"
                  scope="col"
                  class="whitespace-nowrap px-4 py-3 text-center font-medium"
                  :aria-sort="ariaSort(header)"
                >
                  <button
                    type="button"
                    class="inline-flex items-center gap-1.5 rounded-md px-1 py-0.5 transition-colors hover:text-ink"
                    @click="header.column.getToggleSortingHandler()?.($event)"
                  >
                    {{ header.column.columnDef.header }}
                    <ArrowUp
                      v-if="header.column.getIsSorted() === 'asc'"
                      :size="14"
                      :stroke-width="2"
                      class="text-brand"
                      aria-hidden="true"
                    />
                    <ArrowDown
                      v-else-if="header.column.getIsSorted() === 'desc'"
                      :size="14"
                      :stroke-width="2"
                      class="text-brand"
                      aria-hidden="true"
                    />
                    <ChevronsUpDown v-else :size="14" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
                  </button>
                </th>
                <th v-if="hasActions" scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody v-auto-animate="{ animations: { add: false } }">
              <tr v-for="row in rows" :key="row.id" class="border-t border-line align-middle transition-colors hover:bg-canvas/60">
                <td
                  v-for="cell in row.getVisibleCells()"
                  :key="cell.id"
                  class="px-4 py-3 text-center align-middle text-ink"
                  :class="columnClass(cell)"
                >
                  <slot :name="`cell-${cell.column.id}`" :item="row.original">{{ displayText(row.original, cell.column.id) }}</slot>
                </td>
                <td v-if="hasActions" class="whitespace-nowrap px-4 py-3 text-center align-middle">
                  <div class="inline-flex items-center justify-center gap-1">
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
        <div
          v-if="!atStart"
          class="pointer-events-none absolute inset-y-0 start-0 z-20 w-6 bg-gradient-to-l from-brand-dark/10 to-transparent"
          aria-hidden="true"
        />
        <div
          v-if="!atEnd"
          class="pointer-events-none absolute inset-y-0 end-0 z-20 w-6 bg-gradient-to-r from-brand-dark/10 to-transparent"
          aria-hidden="true"
        />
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
