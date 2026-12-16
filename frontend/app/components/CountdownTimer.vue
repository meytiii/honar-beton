<script setup lang="ts">
import { Clock3 } from 'lucide-vue-next'

const props = defineProps<{ expiresAt: string | null; prefix?: string }>()
const emit = defineEmits<{ expired: [] }>()

const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null

const ms = computed(() => (props.expiresAt ? new Date(props.expiresAt).getTime() - now.value : 0))
const expired = computed(() => !props.expiresAt || ms.value <= 0)

const wasExpired = ref(expired.value)
watch(expired, (val) => {
  if (val && !wasExpired.value) emit('expired')
  wasExpired.value = val
})

onMounted(() => {
  timer = setInterval(() => {
    now.value = Date.now()
  }, 1000)
})

onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <span class="tabular inline-flex items-center gap-1 text-[13px]" :class="expired ? 'text-danger' : 'text-ink-2'">
    <Clock3 :size="14" :stroke-width="1.75" aria-hidden="true" />
    {{ prefix ?? 'اعتبار قیمت' }}: {{ expired ? 'منقضی شده' : formatRemaining(ms) }}
  </span>
</template>
