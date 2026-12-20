<script setup lang="ts">
import { Toaster } from 'vue-sonner'
import 'vue-sonner/style.css'
import { AlertCircle, CheckCircle2, Info, Loader2, X } from 'lucide-vue-next'

// Desktop bottom-left, mobile bottom-center (matches the responsive toast placement in DESIGN_SYSTEM.md).
const isDesktop = useMediaQuery('(min-width: 640px)')
</script>

<template>
  <!-- client-only: vue-sonner teleports into body, which would hydrate against the dev server's own teleport anchors -->
  <ClientOnly>
    <Teleport to="body">
      <Toaster
        :position="isDesktop ? 'bottom-left' : 'bottom-center'"
        dir="rtl"
        theme="light"
        :rich-colors="true"
        :close-button="true"
        :duration="5000"
        :offset="16"
        :mobile-offset="16"
        container-aria-label="پیام‌ها"
      >
        <template #success-icon>
          <CheckCircle2 :size="18" :stroke-width="1.75" aria-hidden="true" />
        </template>
        <template #error-icon>
          <AlertCircle :size="18" :stroke-width="1.75" aria-hidden="true" />
        </template>
        <template #warning-icon>
          <AlertCircle :size="18" :stroke-width="1.75" aria-hidden="true" />
        </template>
        <template #info-icon>
          <Info :size="18" :stroke-width="1.75" aria-hidden="true" />
        </template>
        <template #loading-icon>
          <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
        </template>
        <template #close-icon>
          <X :size="16" :stroke-width="1.75" aria-hidden="true" />
        </template>
      </Toaster>
    </Teleport>
  </ClientOnly>
</template>
