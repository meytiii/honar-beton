<script setup lang="ts">
import { ClipboardList, SearchCheck, FileText, Handshake, Truck, ChevronLeft } from 'lucide-vue-next'
import { site } from '~/config/site'

const icons: Record<string, unknown> = {
  'clipboard-list': ClipboardList,
  'search-check': SearchCheck,
  'file-text': FileText,
  handshake: Handshake,
  truck: Truck,
}

const list = ref<HTMLElement | null>(null)
let cleanup: (() => void) | undefined

onMounted(async () => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const lines = list.value?.querySelectorAll('[data-process-line]')
  if (!lines?.length) return

  const [{ gsap }, { ScrollTrigger }] = await Promise.all([import('gsap'), import('gsap/ScrollTrigger')])
  gsap.registerPlugin(ScrollTrigger)
  if (!list.value?.isConnected) return

  // Connectors fill in one after another as the process row scrolls through the viewport.
  const tween = gsap.to(lines, {
    scaleX: 1,
    ease: 'none',
    stagger: 0.35,
    scrollTrigger: { trigger: list.value, start: 'top 82%', end: 'bottom 55%', scrub: 0.4 },
  })
  cleanup = () => {
    tween.scrollTrigger?.kill()
    tween.kill()
  }
})

onBeforeUnmount(() => cleanup?.())
</script>

<template>
  <ol ref="list" class="hidden items-start justify-between gap-1 md:flex">
    <template v-for="(step, i) in site.processSteps" :key="step.title">
      <li v-reveal="{ variant: 'step', delay: i * 75 }" class="flex w-[150px] shrink-0 flex-col items-center text-center lg:w-[172px]">
        <div v-if="step.image" class="h-16 w-16">
          <SmartImage
            :src="step.image"
            :alt="`${step.title}: ${step.description}`"
            :width="600"
            :height="600"
            loading="lazy"
            :fallback-src="step.image"
            img-class="h-full w-full object-contain"
          />
        </div>
        <span v-else class="grid h-12 w-12 place-items-center rounded-xl bg-brand-tint text-brand">
          <component :is="icons[step.icon]" :size="22" :stroke-width="1.5" aria-hidden="true" />
        </span>
        <p class="mt-3 text-sm font-bold text-ink">{{ step.title }}</p>
        <p class="mt-1 text-[13px] leading-6 text-ink-2">{{ step.description }}</p>
      </li>
      <li v-if="i < site.processSteps.length - 1" class="mt-6 flex flex-1 items-center text-line-strong" aria-hidden="true">
        <span class="relative h-px flex-1 border-t border-dashed border-line-strong">
          <span data-process-line class="absolute inset-x-0 -top-px h-[1.5px] origin-right scale-x-0 bg-brand" />
        </span>
        <ChevronLeft :size="16" :stroke-width="1.75" class="shrink-0" />
      </li>
    </template>
  </ol>

  <ol class="space-y-4 md:hidden">
    <li v-for="(step, i) in site.processSteps" :key="step.title" v-reveal="{ variant: 'step', delay: i * 70 }" class="flex items-start gap-3">
      <div v-if="step.image" class="h-12 w-12 shrink-0">
        <SmartImage
          :src="step.image"
          alt=""
          :width="600"
          :height="600"
          loading="lazy"
          :fallback-src="step.image"
          img-class="h-full w-full object-contain"
        />
      </div>
      <span v-else class="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-tint text-brand">
        <component :is="icons[step.icon]" :size="20" :stroke-width="1.5" aria-hidden="true" />
      </span>
      <div>
        <p class="text-sm font-bold text-ink">{{ step.title }}</p>
        <p class="mt-0.5 text-[13px] leading-6 text-ink-2">{{ step.description }}</p>
      </div>
    </li>
  </ol>
</template>
