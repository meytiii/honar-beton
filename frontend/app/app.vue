<script setup lang="ts">
import { ConfigProvider, TooltipProvider } from 'reka-ui'

const auth = useAuthStore()
const cart = useCartStore()
const ui = useUiStore()

// Shares Nuxt's single loading indicator with <NuxtLoadingIndicator> (same throttle).
const loading = useLoadingIndicator({ throttle: 150 })
watch(
  () => ui.pending,
  (n) => (n > 0 ? loading.start() : loading.finish()),
)

onMounted(async () => {
  await auth.fetchMe()
  if (auth.isAuthenticated) await cart.fetchCart()
})
</script>

<template>
  <ConfigProvider dir="rtl" locale="fa" :scroll-body="false">
    <TooltipProvider :delay-duration="500" :skip-delay-duration="300">
      <NuxtLoadingIndicator color="var(--color-mint)" :height="3" :throttle="150" />
      <PageBackdrop />
      <NuxtLayout>
        <NuxtPage />
      </NuxtLayout>
      <LazyToastHost />
      <LazyAuthOtpModal />
      <LazyCartDrawer />
    </TooltipProvider>
  </ConfigProvider>
</template>
