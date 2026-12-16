<script setup lang="ts">
withDefaults(defineProps<{ variant?: 'light' | 'dark' }>(), { variant: 'light' })
</script>

<template>
  <NuxtLink to="/" class="inline-flex items-center gap-2.5 rounded-lg" aria-label="هنربتن — صفحه اصلی">
    <img
      src="/images/logo.png"
      alt=""
      width="40"
      height="40"
      class="h-10 w-10 shrink-0 rounded-full"
      :class="variant === 'light' ? 'ring-1 ring-white/25' : 'ring-1 ring-line'"
    />
    <span class="text-xl font-extrabold leading-none" :class="variant === 'light' ? 'text-white' : 'text-ink'">هنربتن</span>
  </NuxtLink>
</template>
