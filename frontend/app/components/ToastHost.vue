<script setup lang="ts">
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-vue-next'

const ui = useUiStore()
</script>

<template>
  <Teleport to="body">
    <div class="pointer-events-none fixed inset-x-0 bottom-4 z-[90] flex flex-col items-center gap-2 px-4" aria-live="polite" aria-atomic="false">
      <TransitionGroup name="toast">
        <div
          v-for="t in ui.toasts"
          :key="t.id"
          class="pointer-events-auto flex w-full max-w-md items-start gap-2.5 rounded-xl border px-4 py-3 text-sm shadow-card"
          :class="{
            'border-success-line bg-[#F0FDF4] text-success': t.type === 'success',
            'border-danger-line bg-[#FEF2F2] text-danger': t.type === 'error',
            'border-info-line bg-[#EFF6FF] text-info': t.type === 'info',
          }"
          role="status"
        >
          <CheckCircle2 v-if="t.type === 'success'" :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
          <AlertCircle v-else-if="t.type === 'error'" :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
          <Info v-else :size="18" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
          <p class="flex-1 leading-6">{{ t.message }}</p>
          <button type="button" class="-me-1 grid h-6 w-6 shrink-0 place-items-center rounded-md hover:bg-black/5" aria-label="بستن پیام" @click="ui.dismissToast(t.id)">
            <X :size="16" :stroke-width="1.75" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
.toast-move {
  transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
</style>
