<script setup lang="ts">
withDefaults(defineProps<{ variant?: 'light' | 'dark'; loading?: 'lazy' | 'eager' }>(), {
  variant: 'light',
  loading: 'eager',
})
</script>

<template>
  <NuxtLink to="/" class="inline-flex items-center gap-2.5 rounded-lg" aria-label="هنربتن — صفحه اصلی">
    <div
      class="h-10 w-10 shrink-0 rounded-full"
      :class="variant === 'light' ? 'ring-1 ring-white/25' : 'ring-1 ring-line'"
    >
      <SmartImage
        src="/images/logo-128.webp"
        alt=""
        :width="40"
        :height="40"
        :loading="loading"
        rounded="full"
        fallback-src="/images/logo-128.webp"
        img-class="h-full w-full object-cover"
      />
    </div>
    <span class="text-xl font-extrabold leading-none" :class="variant === 'light' ? 'text-white' : 'text-ink'">هنربتن</span>
  </NuxtLink>
</template>
