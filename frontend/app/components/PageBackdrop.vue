<template>
  <!-- Fixed low-opacity architectural edge plates blended into the light #F3F6F8 canvas on all pages. -->
  <img
    :src="publicAsset('/images/left_bg.webp')"
    alt=""
    aria-hidden="true"
    width="1530"
    height="2720"
    loading="eager"
    decoding="async"
    draggable="false"
    class="page-backdrop page-backdrop--left"
  />
  <img
    :src="publicAsset('/images/right_bg.webp')"
    alt=""
    aria-hidden="true"
    width="1530"
    height="2720"
    loading="eager"
    decoding="async"
    draggable="false"
    class="page-backdrop page-backdrop--right"
  />
</template>

<style scoped>
.page-backdrop {
  position: fixed;
  bottom: 0;
  z-index: -1;
  width: auto;
  height: 100svh;
  max-width: none;
  pointer-events: none;
  user-select: none;
  mix-blend-mode: multiply;
  opacity: 0.18;
}

.page-backdrop--left {
  left: 0;
  object-position: left bottom;
}

.page-backdrop--right {
  right: 0;
  object-position: right bottom;
}

@media (max-width: 1023px) {
  .page-backdrop {
    opacity: 0.14;
  }
}

@media (max-width: 639px) {
  .page-backdrop {
    width: 62vw;
    height: auto;
    opacity: 0.1;
  }
}

@media (min-width: 1600px) {
  .page-backdrop {
    opacity: 0.24;
  }
}

@media print {
  .page-backdrop {
    display: none;
  }
}
</style>
