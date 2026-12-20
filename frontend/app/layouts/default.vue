<template>
  <div class="flex min-h-svh flex-col min-[1340px]:pe-[60px]">
    <AppHeader />
    <main id="main" class="flex-1">
      <slot />
    </main>
    <AppFooter />
  </div>
</template>
