<script setup lang="ts">
import { Loader2, UploadCloud, X } from 'lucide-vue-next'
import { adminUploadMedia } from '~/services/admin'
import { errorMessage } from '~/services/errors'

// Drag-and-drop image uploader for admin forms (same behaviour as the sample_project dropzone).
// v-model holds the media key(s); single mode is a string, multiple mode is string[].
const props = withDefaults(
  defineProps<{
    modelValue?: string | string[]
    multiple?: boolean
    inputId?: string
    label?: string
    maxSizeMb?: number
    disabled?: boolean
  }>(),
  { modelValue: '', multiple: false, inputId: undefined, label: 'تصاویر', maxSizeMb: 5, disabled: false },
)

const emit = defineEmits<{ 'update:modelValue': [value: string | string[]] }>()

const ui = useUiStore()
const items = computed<string[]>(() => (Array.isArray(props.modelValue) ? props.modelValue : props.modelValue ? [props.modelValue] : []))
const uploading = ref(false)
const error = ref('')
const dragOver = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)
let dragDepth = 0

const busy = computed(() => props.disabled || uploading.value)
const dropTitle = computed(() => (props.multiple ? 'تصاویر را اینجا بکشید یا انتخاب کنید' : 'تصویر را اینجا بکشید یا انتخاب کنید'))
const dropHint = computed(() => `JPG، PNG یا WebP — حداکثر ${toFaDigits(props.maxSizeMb)} مگابایت برای هر تصویر`)

function pick() {
  if (busy.value) return
  fileInput.value?.click()
}

async function addFiles(list: FileList | File[] | null) {
  if (!list || busy.value) return
  error.value = ''
  const files = Array.from(list)
  if (!files.length) return
  uploading.value = true
  try {
    let next = [...items.value]
    for (const file of files) {
      if (!file.type.startsWith('image/')) {
        error.value = `فایل «${file.name}» تصویر نیست.`
        continue
      }
      if (file.size > props.maxSizeMb * 1024 * 1024) {
        error.value = `حجم «${file.name}» بیشتر از ${toFaDigits(props.maxSizeMb)} مگابایت است.`
        continue
      }
      const { file_key } = await ui.toastPromise(adminUploadMedia(file), {
        loading: `در حال بارگذاری «${file.name}»…`,
        success: 'تصویر بارگذاری شد.',
        error: false,
      })
      if (props.multiple) next.push(file_key)
      else {
        next = [file_key]
        break
      }
    }
    emit('update:modelValue', props.multiple ? next : (next[0] ?? ''))
  } catch (e) {
    error.value = errorMessage(e, 'بارگذاری تصویر ناموفق بود.')
  } finally {
    uploading.value = false
    if (fileInput.value) fileInput.value.value = ''
  }
}

function remove(index: number) {
  if (props.disabled) return
  error.value = ''
  const next = items.value.filter((_, i) => i !== index)
  emit('update:modelValue', props.multiple ? next : '')
}

function onDragEnter(e: DragEvent) {
  if (busy.value) return
  e.preventDefault()
  dragDepth += 1
  dragOver.value = true
}

function onDragLeave(e: DragEvent) {
  e.preventDefault()
  dragDepth = Math.max(0, dragDepth - 1)
  if (dragDepth === 0) dragOver.value = false
}

function onDrop(e: DragEvent) {
  dragDepth = 0
  dragOver.value = false
  if (busy.value) return
  e.preventDefault()
  void addFiles(e.dataTransfer?.files ?? null)
}
</script>

<template>
  <div class="space-y-2">
    <input
      :id="inputId"
      ref="fileInput"
      type="file"
      accept="image/*"
      :multiple="multiple"
      class="sr-only"
      :disabled="disabled"
      tabindex="-1"
      @change="addFiles(($event.target as HTMLInputElement).files)"
    />

    <div v-if="items.length" class="flex flex-wrap items-center gap-2">
      <div v-for="(key, i) in items" :key="`${i}-${key.slice(-24)}`" class="relative h-20 w-20 shrink-0 overflow-hidden rounded-lg border border-line bg-canvas">
        <img :src="mediaUrl(key)" alt="" class="h-full w-full object-cover" />
        <button
          type="button"
          class="absolute top-1 end-1 grid h-6 w-6 place-items-center rounded-md bg-surface/90 text-ink-2 shadow-card transition-colors hover:text-danger disabled:opacity-50"
          :aria-label="`حذف تصویر ${toFaDigits(i + 1)}`"
          :disabled="disabled"
          @click="remove(i)"
        >
          <X :size="14" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </div>
      <button v-if="!multiple" type="button" class="btn btn-outline btn-sm" :disabled="busy" @click="pick">تغییر تصویر</button>
    </div>

    <div
      v-if="multiple || !items.length"
      role="button"
      tabindex="0"
      class="flex flex-col items-center justify-center gap-1.5 rounded-xl border-2 border-dashed px-4 py-5 text-center transition-colors"
      :class="[
        dragOver ? 'border-brand bg-brand-tint' : 'border-line-strong bg-canvas hover:border-brand hover:bg-brand-tint',
        busy ? 'pointer-events-none opacity-60' : 'cursor-pointer',
      ]"
      :aria-label="`بارگذاری ${label}`"
      :aria-disabled="busy ? 'true' : undefined"
      @click="pick"
      @keydown.enter.prevent="pick"
      @keydown.space.prevent="pick"
      @dragenter="onDragEnter"
      @dragover.prevent
      @dragleave="onDragLeave"
      @drop="onDrop"
    >
      <Loader2 v-if="uploading" :size="26" :stroke-width="1.75" class="animate-spin text-brand" aria-hidden="true" />
      <UploadCloud v-else :size="26" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
      <span class="text-sm font-medium text-ink">{{ uploading ? 'در حال بارگذاری…' : dropTitle }}</span>
      <span class="text-xs leading-6 text-ink-3">{{ dropHint }}</span>
    </div>

    <p v-if="error" class="field-error" role="alert">{{ error }}</p>
  </div>
</template>
