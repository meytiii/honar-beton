<script setup lang="ts">
const auth = useAuthStore()
const cart = useCartStore()

onMounted(async () => {
  await auth.fetchMe()
  if (auth.isAuthenticated) await cart.fetchCart()
})
</script>

<template>
  <PageBackdrop />
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
  <LazyToastHost />
  <LazyAuthOtpModal />
  <LazyCartDrawer />
</template>
