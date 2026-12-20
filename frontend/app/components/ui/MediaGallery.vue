<script setup lang="ts">
import { ChevronLeft, ChevronRight, Maximize2 } from 'lucide-vue-next'
import emblaCarouselVue from 'embla-carousel-vue'
import type { EmblaCarouselType } from 'embla-carousel'
import type PhotoSwipeLightbox from 'photoswipe/lightbox'

export interface GalleryMedia {
  src: string
  alt?: string
  width?: number
  height?: number
}

const props = withDefaults(
  defineProps<{
    media: GalleryMedia[]
    label?: string
    /** 'product' = 4:3, 'wide' = 16:10 */
    ratio?: 'product' | 'wide'
    imgClass?: string
    /** First slide loads eagerly; use for above-the-fold galleries. */
    eager?: boolean
  }>(),
  {
    label: 'گالری تصاویر',
    ratio: 'product',
    imgClass: 'h-full w-full object-cover',
    eager: false,
  },
)

const aspectClass = computed(() => (props.ratio === 'wide' ? 'aspect-[16/10]' : 'aspect-[4/3]'))
const hasMultiple = computed(() => props.media.length > 1)

// RTL carousel: slides flow right-to-left, so ArrowLeft goes to the next slide.
const emblaOptions = computed(() => ({
  direction: 'rtl' as const,
  loop: hasMultiple.value,
  align: 'start' as const,
  containScroll: 'trimSnaps' as const,
  duration: 22,
}))
const [viewportRef, emblaApi] = emblaCarouselVue(emblaOptions)

const selected = ref(0)
const canPrev = ref(false)
const canNext = ref(false)

function sync(api: EmblaCarouselType | undefined) {
  if (!api) return
  selected.value = api.selectedScrollSnap()
  canPrev.value = api.canScrollPrev()
  canNext.value = api.canScrollNext()
}

onMounted(() => {
  const api = emblaApi.value
  if (!api) return
  sync(api)
  api.on('select', () => sync(api))
  api.on('reInit', () => sync(api))
})

// Embla re-inits when the options (direction/loop) change; reset the indicator for a new media list.
watch(
  () => props.media,
  () => {
    selected.value = 0
    nextTick(() => sync(emblaApi.value))
  },
)

function onKeydown(e: KeyboardEvent) {
  if (!hasMultiple.value) return
  if (e.key === 'ArrowLeft') {
    e.preventDefault()
    emblaApi.value?.scrollNext()
  } else if (e.key === 'ArrowRight') {
    e.preventDefault()
    emblaApi.value?.scrollPrev()
  }
}

const lightboxItems = computed(() =>
  props.media.map((m) => ({
    src: m.src,
    width: m.width ?? 1600,
    height: m.height ?? 1200,
    alt: m.alt ?? '',
  })),
)

let lightboxPromise: Promise<PhotoSwipeLightbox> | null = null
function getLightbox() {
  // Client-only dynamic import keeps PhotoSwipe (and its stylesheet) out of the SSR bundle, initial chunk and render-blocking CSS.
  lightboxPromise ??= Promise.all([import('photoswipe/lightbox'), import('photoswipe/style.css')]).then(([{ default: PhotoSwipeLightbox }]) => {
    const lb = new PhotoSwipeLightbox({
      pswpModule: () => import('photoswipe'),
      bgOpacity: 0.92,
      showHideAnimationType: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'none' : 'zoom',
      wheelToZoom: true,
    })
    lb.init()
    return lb
  })
  return lightboxPromise
}

const zooming = ref(false)
async function openLightbox(index = selected.value) {
  if (!import.meta.client || !props.media.length || zooming.value) return
  zooming.value = true
  try {
    const lb = await getLightbox()
    lb.loadAndOpen(index, lightboxItems.value)
  } catch {
    lightboxPromise = null
  } finally {
    zooming.value = false
  }
}
</script>

<template>
  <div class="relative" role="region" aria-roledescription="carousel" :aria-label="label" :tabindex="hasMultiple ? 0 : undefined" @keydown="onKeydown">
    <div ref="viewportRef" class="overflow-hidden bg-canvas">
      <div class="flex touch-pan-y">
        <div v-for="(item, i) in media" :key="`${item.src}-${i}`" class="min-w-0 flex-[0_0_100%]">
          <div class="relative w-full" :class="aspectClass">
            <SmartImage
              :src="item.src"
              :alt="item.alt ?? ''"
              :width="item.width ?? 1600"
              :height="item.height ?? 1200"
              :loading="eager && i === 0 ? 'eager' : 'lazy'"
              :fetchpriority="eager && i === 0 ? 'high' : 'auto'"
              :fallback-src="item.src"
              :img-class="imgClass"
            />
          </div>
        </div>
      </div>
    </div>

    <template v-if="hasMultiple">
      <button
        type="button"
        class="absolute start-3 top-1/2 grid h-10 w-10 -translate-y-1/2 place-items-center rounded-full bg-surface/90 text-ink shadow-card transition-colors hover:bg-surface disabled:pointer-events-none disabled:opacity-40"
        aria-label="تصویر قبلی"
        :disabled="!canPrev"
        @click="emblaApi?.scrollPrev()"
      >
        <ChevronRight :size="20" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <button
        type="button"
        class="absolute end-3 top-1/2 grid h-10 w-10 -translate-y-1/2 place-items-center rounded-full bg-surface/90 text-ink shadow-card transition-colors hover:bg-surface disabled:pointer-events-none disabled:opacity-40"
        aria-label="تصویر بعدی"
        :disabled="!canNext"
        @click="emblaApi?.scrollNext()"
      >
        <ChevronLeft :size="20" :stroke-width="1.75" aria-hidden="true" />
      </button>
    </template>

    <button
      type="button"
      class="absolute bottom-3 end-3 inline-flex items-center gap-1.5 rounded-full bg-brand-dark/75 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-brand-dark"
      :aria-label="`بزرگنمایی تصویر ${toFaDigits(selected + 1)}`"
      @click="openLightbox()"
    >
      <Maximize2 :size="14" :stroke-width="1.75" aria-hidden="true" />
      بزرگنمایی
    </button>

    <div v-if="hasMultiple" class="mt-2 flex gap-2 overflow-x-auto pb-1" role="group" aria-label="تصاویر بندانگشتی">
      <button
        v-for="(item, i) in media"
        :key="`thumb-${item.src}-${i}`"
        type="button"
        class="relative h-14 w-20 shrink-0 overflow-hidden rounded-lg border-2 transition-colors"
        :class="i === selected ? 'border-brand' : 'border-line hover:border-line-strong'"
        :aria-label="`نمایش تصویر ${toFaDigits(i + 1)}`"
        :aria-current="i === selected ? 'true' : undefined"
        @click="emblaApi?.scrollTo(i)"
      >
        <SmartImage :src="item.src" alt="" :width="160" :height="120" loading="lazy" :fallback-src="item.src" img-class="h-full w-full object-cover" />
      </button>
    </div>
  </div>
</template>
