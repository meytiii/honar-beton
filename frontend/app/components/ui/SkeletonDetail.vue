<template>
  <div aria-hidden="true">
    <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <Skeleton class="h-6 w-48" />
        <Skeleton class="h-5 w-20 rounded-full" />
      </div>
      <Skeleton class="h-3.5 w-36" />
    </div>

    <div class="mt-5 grid gap-5 lg:grid-cols-12">
      <div class="space-y-5 lg:col-span-8">
        <div class="card p-5">
          <Skeleton class="h-4 w-32" />
          <div class="mt-4 space-y-3">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-11/12" />
            <Skeleton class="h-3.5 w-2/3" />
          </div>
          <div class="mt-5 flex items-center gap-3 border-t border-line pt-4">
            <Skeleton class="h-14 w-14 rounded-lg" />
            <div class="flex-1 space-y-2">
              <Skeleton class="h-3.5 w-1/2" />
              <Skeleton class="h-3 w-1/3" />
            </div>
          </div>
          <div class="mt-4 flex items-center gap-3 border-t border-line pt-4">
            <Skeleton class="h-14 w-14 rounded-lg" />
            <div class="flex-1 space-y-2">
              <Skeleton class="h-3.5 w-2/5" />
              <Skeleton class="h-3 w-1/4" />
            </div>
          </div>
        </div>
        <div class="card p-5">
          <Skeleton class="h-4 w-28" />
          <div class="mt-4 space-y-3">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-4/5" />
          </div>
        </div>
      </div>
      <div class="lg:col-span-4">
        <div class="card p-5">
          <Skeleton class="h-4 w-28" />
          <div class="mt-4 space-y-3">
            <Skeleton class="h-3.5 w-full" />
            <Skeleton class="h-3.5 w-5/6" />
            <Skeleton class="h-3.5 w-3/4" />
            <Skeleton class="h-3.5 w-2/3" />
          </div>
          <Skeleton class="mt-5 h-10 w-full rounded-lg" />
        </div>
      </div>
    </div>
  </div>
</template>
