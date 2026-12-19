<script setup lang="ts">
import { Check, Copy } from 'lucide-vue-next'

const props = withDefaults(defineProps<{ value: string; label?: string }>(), { label: 'کپی' })
const ui = useUiStore()
const { copy, copied, isSupported } = useClipboard({ source: () => props.value, legacy: true })

async function onCopy() {
  if (!isSupported.value) {
    ui.toast('مرورگر از کپی خودکار پشتیبانی نمی‌کند.', 'error')
    return
  }
  try {
    await copy()
    ui.toast('کپی شد.', 'success')
  } catch {
    ui.toast('کپی ناموفق بود.', 'error')
  }
}
</script>

<template>
  <button
    type="button"
    class="inline-grid h-6 w-6 shrink-0 place-items-center rounded-md text-ink-3 transition-colors hover:bg-brand-tint hover:text-brand"
    :aria-label="copied ? 'کپی شد' : label"
    @click="onCopy"
  >
    <Check v-if="copied" :size="14" :stroke-width="1.75" class="text-success" aria-hidden="true" />
    <Copy v-else :size="14" :stroke-width="1.75" aria-hidden="true" />
  </button>
</template>
