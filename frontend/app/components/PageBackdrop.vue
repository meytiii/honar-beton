<script setup lang="ts">
// The plates are decorative (10–24% opacity) and pinned to the viewport edges, so they get
// 512/768/1024w variants plus the recompressed 1530w original instead of one large file.
const WIDTHS = [512, 768, 1024]
function srcset(name: string) {
  const base = `/images/${name}`
  return [...WIDTHS.map((w) => `${publicAsset(`${base}-${w}.webp`)} ${w}w`), `${publicAsset(`${base}.webp`)} 1530w`].join(', ')
}
</script>

<template>
  <!-- Fixed low-opacity architectural edge plates blended into the light #F3F6F8 canvas on all pages. -->
  <img
    :src="publicAsset('/images/left_bg.webp')"
    :srcset="srcset('left_bg')"
    sizes="(max-width: 639px) 62vw, 57vh"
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
    :srcset="srcset('right_bg')"
    sizes="(max-width: 639px) 62vw, 57vh"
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
