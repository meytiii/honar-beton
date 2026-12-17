<script setup lang="ts">
withDefaults(defineProps<{ count?: number }>(), { count: 3 })
</script>

<template>
  <div class="mt-5 space-y-3" aria-hidden="true">
    <div v-for="n in count" :key="n" class="card p-4 sm:p-5">
      <div class="flex items-center justify-between gap-3">
        <Skeleton class="h-4 w-28" />
        <Skeleton class="h-5 w-20 rounded-full" />
      </div>
      <Skeleton class="mt-3 h-3.5 w-3/5" />
      <div class="mt-4 flex items-center justify-between gap-3 border-t border-line pt-3">
        <Skeleton class="h-3.5 w-1/3" />
        <Skeleton class="h-3.5 w-24" />
      </div>
    </div>
  </div>
</template>
