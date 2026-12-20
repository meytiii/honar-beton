<script setup lang="ts">
import { Pencil, Plus, Trash2 } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
import type { AdminColumn, AdminField } from '~/utils/admin'
import { errorMessage } from '~/services/errors'

type Row = Record<string, any>
const queryClient = useQueryClient()

// Compact list + add/edit form for nested collections (variants, attributes, specialist portfolio),
// shown inside a BaseModal.
const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    list: () => Promise<Row[]>
    create: (payload: Row) => Promise<unknown>
    update: (id: string, payload: Row) => Promise<unknown>
    remove: (id: string) => Promise<void>
    columns: AdminColumn[]
    fields: AdminField[]
    toForm?: (item: Row) => Row
    toPayload?: (form: Row, editing: Row | null) => Row
    addLabel?: string
    emptyText?: string
  }>(),
  {
    toForm: undefined,
    toPayload: undefined,
    addLabel: 'افزودن مورد جدید',
    emptyText: 'موردی ثبت نشده است.',
  },
)

const emit = defineEmits<{ close: []; changed: [] }>()
const ui = useUiStore()
const uid = useId()

const items = ref<Row[]>([])
const loading = ref(false)
const error = ref('')
const mode = ref<'list' | 'form'>('list')
const editing = ref<Row | null>(null)
const form = reactive<Row>({})
const saving = ref(false)
const formError = ref('')
const deletingId = ref<string | null>(null)
const page = ref(1)
const pageSize = ref(25)

const pagedItems = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return items.value.slice(start, start + pageSize.value)
})

const modalTitle = computed(() => {
  if (mode.value === 'list') return props.title
  return `${props.title} — ${editing.value ? 'ویرایش' : 'افزودن'}`
})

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

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return
    mode.value = 'list'
    void load()
  },
)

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

function startCreate() {
  editing.value = null
  formError.value = ''
  for (const key of Object.keys(form)) delete form[key]
  Object.assign(form, blankForm())
  mode.value = 'form'
}

function startEdit(item: Row) {
  editing.value = item
  formError.value = ''
  for (const key of Object.keys(form)) delete form[key]
  const values = props.toForm ? props.toForm(item) : { ...item }
  Object.assign(form, blankForm(), values)
  mode.value = 'form'
}

function backToList() {
  mode.value = 'list'
  formError.value = ''
}

function keyOf(item: Row): string {
  return String(item.id ?? '')
}

function displayText(item: Row, key: string): string {
  const v = item[key]
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'boolean') return v ? 'بله' : 'خیر'
  if (Array.isArray(v)) return v.length ? v.join('، ') : '—'
  if (typeof v === 'object') return '—'
  return String(v)
}

function buildPayload(): Row {
  const payload: Row = {}
  for (const f of props.fields) {
    const v = form[f.key]
    if (f.type === 'number') payload[f.key] = v === '' || v === null || v === undefined ? null : Number(v)
    else if (f.type === 'checkbox') payload[f.key] = Boolean(v)
    else if (f.type === 'lines') payload[f.key] = Array.isArray(v) ? v : String(v ?? '').split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
    else payload[f.key] = v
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
      Promise.resolve(editing.value ? props.update(keyOf(editing.value), payload) : props.create(payload)),
      { loading: 'در حال ذخیره…', success: wasEdit ? 'تغییرات ذخیره شد.' : 'با موفقیت ثبت شد.', error: false },
    )
    mode.value = 'list'
    void queryClient.invalidateQueries()
    await load()
    emit('changed')
  } catch (e) {
    formError.value = errorMessage(e, 'ذخیره تغییرات ناموفق بود.')
  } finally {
    saving.value = false
  }
}

async function confirmDelete(item: Row) {
  const key = keyOf(item)
  if (deletingId.value) return
  deletingId.value = key
  try {
    await props.remove(key)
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
  <BaseModal :open="open" :title="modalTitle" size="2xl" @close="emit('close')">
    <div v-if="mode === 'list'">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <p class="text-sm text-ink-2">
          <span class="tabular font-bold text-ink">{{ toFaDigits(items.length) }}</span> مورد
        </p>
        <button type="button" class="btn btn-primary btn-sm" @click="startCreate">
          <Plus :size="16" :stroke-width="1.75" aria-hidden="true" />
          {{ addLabel }}
        </button>
      </div>

      <div v-if="loading" class="mt-4 space-y-3" aria-hidden="true">
        <div v-for="n in 3" :key="n" class="h-9 rounded skeleton-shimmer" />
      </div>
      <div v-else-if="error" class="mt-4">
        <p class="text-sm text-danger" role="alert">{{ error }}</p>
        <button type="button" class="btn btn-outline btn-sm mt-3" @click="load">تلاش دوباره</button>
      </div>
      <p v-else-if="!items.length" class="mt-4 rounded-xl border border-line p-6 text-center text-sm text-ink-2">{{ emptyText }}</p>
      <div v-else class="mt-4 overflow-hidden rounded-xl border border-line">
        <div class="overflow-x-auto lg:overflow-visible">
          <table class="w-full text-sm">
            <thead class="bg-canvas text-xs text-ink-2">
              <tr>
                <th v-for="col in columns" :key="col.key" scope="col" class="px-3 py-2 text-center font-medium">{{ col.label }}</th>
                <th scope="col" class="whitespace-nowrap px-3 py-2 text-center font-medium">عملیات</th>
              </tr>
            </thead>
            <tbody v-auto-animate="{ animations: { add: false } }">
              <tr v-for="item in pagedItems" :key="keyOf(item)" class="border-t border-line align-middle">
                <td v-for="col in columns" :key="col.key" class="px-3 py-2 text-center align-middle text-ink" :class="col.class">
                  <slot :name="`cell-${col.key}`" :item="item">{{ displayText(item, col.key) }}</slot>
                </td>
                <td class="whitespace-nowrap px-3 py-2 text-center align-middle">
                  <div class="inline-flex items-center justify-center gap-0.5">
                    <Hint content="ویرایش" :delay="150">
                      <button type="button" class="btn btn-ghost grid h-9 w-9 place-items-center p-0" aria-label="ویرایش" @click="startEdit(item)">
                        <Pencil :size="17" :stroke-width="1.75" aria-hidden="true" />
                      </button>
                    </Hint>
                    <Hint content="حذف" :delay="150">
                      <HoldConfirmButton
                        variant="ghost"
                        size="icon"
                        label="حذف"
                        hint-label="برای تأیید نگه دارید"
                        aria-label="حذف"
                        :loading="deletingId === keyOf(item)"
                        :hold-ms="1200"
                        @confirm="confirmDelete(item)"
                      >
                        <template #icon>
                          <Trash2 :size="17" :stroke-width="1.75" class="shrink-0" />
                        </template>
                      </HoldConfirmButton>
                    </Hint>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <AdminPagination
          v-if="items.length > pageSize || pageSize !== 25"
          v-model:page="page"
          v-model:page-size="pageSize"
          :total="items.length"
        />
      </div>
    </div>

    <form v-else :id="`${uid}-form`" novalidate @submit.prevent="submit">
      <AdminFormFields :fields="fields" :form="form" :uid="uid" :editing="!!editing" />
      <p v-if="formError" class="mt-4 text-sm text-danger" role="alert">{{ formError }}</p>
    </form>

    <template #footer>
      <div class="flex justify-end gap-2">
        <template v-if="mode === 'list'">
          <button type="button" class="btn btn-outline btn-sm" @click="emit('close')">بستن</button>
        </template>
        <template v-else>
          <button type="button" class="btn btn-outline btn-sm" @click="backToList">انصراف</button>
          <button type="submit" :form="`${uid}-form`" class="btn btn-primary btn-sm" :disabled="saving">
            {{ saving ? 'در حال ذخیره…' : 'ذخیره' }}
          </button>
        </template>
      </div>
    </template>
  </BaseModal>
</template>
