<script setup lang="ts">
import { Pencil, Plus, Trash2 } from 'lucide-vue-next'
import { useQueryClient } from '@tanstack/vue-query'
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
    deletePrompt?: string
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
    deletePrompt: 'آیا از حذف این مورد مطمئن هستید؟ این عملیات قابل بازگشت نیست.',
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

// ----- delete confirm -----
const deleteTarget = ref<Row | null>(null)
const deleting = ref(false)

function askDelete(item: Row) {
  deleteTarget.value = item
}

async function confirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await props.remove?.(keyOf(deleteTarget.value))
    deleteTarget.value = null
    ui.toast('حذف شد.')
    void queryClient.invalidateQueries()
    await load()
    emit('changed')
  } catch (e) {
    deleteTarget.value = null
    ui.toast(errorMessage(e, 'حذف ناموفق بود.'), 'error')
  } finally {
    deleting.value = false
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
      <p v-else-if="!filtered.length" class="p-8 text-center text-sm text-ink-2">{{ emptyText }}</p>
      <div v-else class="overflow-x-auto">
        <table class="w-full min-w-[640px] text-sm">
          <thead class="bg-canvas text-xs text-ink-2">
            <tr>
              <th v-for="col in columns" :key="col.key" scope="col" class="whitespace-nowrap px-4 py-3 text-center font-medium">{{ col.label }}</th>
              <th v-if="hasActions" scope="col" class="px-4 py-3 text-center font-medium">عملیات</th>
            </tr>
          </thead>
          <tbody v-auto-animate="{ animations: { add: false } }">
            <tr v-for="item in filtered" :key="keyOf(item)" class="border-t border-line align-middle">
              <td v-for="col in columns" :key="col.key" class="px-4 py-3 text-center align-middle text-ink" :class="col.class">
                <slot :name="`cell-${col.key}`" :item="item">{{ displayText(item, col.key) }}</slot>
              </td>
              <td v-if="hasActions" class="whitespace-nowrap px-4 py-3 text-center align-middle">
                <div class="inline-flex items-center justify-center gap-1">
                  <slot name="actions" :item="item" />
                  <template v-if="iconOnlyActions">
                    <Hint v-if="update && fields.length" content="ویرایش" :delay="150">
                      <button
                        type="button"
                        class="btn btn-ghost grid h-9 w-9 place-items-center p-0"
                        aria-label="ویرایش"
                        @click="openEdit(item)"
                      >
                        <Pencil :size="17" :stroke-width="1.75" aria-hidden="true" />
                      </button>
                    </Hint>
                    <Hint v-if="remove" :content="removeLabel" :delay="150">
                      <button
                        type="button"
                        class="btn btn-danger-ghost grid h-9 w-9 place-items-center p-0"
                        :aria-label="removeLabel"
                        @click="askDelete(item)"
                      >
                        <Trash2 :size="17" :stroke-width="1.75" aria-hidden="true" />
                      </button>
                    </Hint>
                  </template>
                  <template v-else>
                    <button v-if="update && fields.length" type="button" class="btn btn-ghost btn-sm" @click="openEdit(item)">
                      <Pencil :size="15" :stroke-width="1.75" aria-hidden="true" />
                      ویرایش
                    </button>
                    <button v-if="remove" type="button" class="btn btn-danger-ghost btn-sm" @click="askDelete(item)">
                      <Trash2 :size="15" :stroke-width="1.75" aria-hidden="true" />
                      {{ removeLabel }}
                    </button>
                  </template>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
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

    <BaseModal :open="!!deleteTarget" :title="removeLabel" size="sm" @close="deleteTarget = null">
      <p class="text-sm leading-7 text-ink-2">{{ deletePrompt }}</p>
      <template #footer>
        <div class="flex justify-end gap-2">
          <button type="button" class="btn btn-outline btn-sm" @click="deleteTarget = null">انصراف</button>
          <button type="button" class="btn btn-primary btn-sm" :disabled="deleting" @click="confirmDelete">
            {{ deleting ? 'در حال انجام…' : removeLabel }}
          </button>
        </div>
      </template>
    </BaseModal>
  </div>
</template>
