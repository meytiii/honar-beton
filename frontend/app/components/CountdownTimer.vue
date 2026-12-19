<script setup lang="ts">
import { Clock3 } from 'lucide-vue-next'

const props = defineProps<{ expiresAt: string | null; prefix?: string }>()
const emit = defineEmits<{ expired: [] }>()

const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null

const ms = computed(() => (props.expiresAt ? new Date(props.expiresAt).getTime() - now.value : 0))
const expired = computed(() => !props.expiresAt || ms.value <= 0)

// mm:ss is the only branch that ticks every second; longer spans keep the textual format.
const clock = computed(() => {
  const total = Math.max(0, Math.floor(ms.value / 1000))
  return { hours: Math.floor(total / 3600), minutes: Math.floor((total % 3600) / 60), seconds: total % 60 }
})
const showClock = computed(() => !expired.value && clock.value.hours === 0)
const twoDigits = (n: number) => toFaDigits(String(Math.round(n)).padStart(2, '0'))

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
    {{ prefix ?? 'اعتبار قیمت' }}:
    <template v-if="expired">منقضی شده</template>
    <span v-else-if="showClock" class="tabular inline-flex items-center" dir="ltr">
      <CountUp :value="clock.minutes" :format="twoDigits" :duration="0.35" />
      <span aria-hidden="true">:</span>
      <CountUp :value="clock.seconds" :format="twoDigits" :duration="0.35" />
    </span>
    <template v-else>{{ formatRemaining(ms) }}</template>
  </span>
</template>
