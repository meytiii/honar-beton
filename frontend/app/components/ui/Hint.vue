<script setup lang="ts">
// Headless tooltip on reka-ui: RTL-aware collision detection keeps it inside the viewport.
import { TooltipContent, TooltipPortal, TooltipProvider, TooltipRoot, TooltipTrigger } from 'reka-ui'

type HintSide = 'top' | 'bottom' | 'left' | 'right'

withDefaults(
  defineProps<{
    /** Plain text hint only (nothing interactive). */
    content: string
    /** Side relative to the trigger element. */
    side?: HintSide
    /** Delay before showing, in ms. */
    delay?: number
    /** Extra classes for the hint bubble. */
    bubbleClass?: string
  }>(),
  {
    side: 'top',
    delay: 500,
    bubbleClass: '',
  },
)
</script>

<template>
  <TooltipProvider>
    <TooltipRoot :delay-duration="delay">
      <TooltipTrigger as-child>
        <slot />
      </TooltipTrigger>
      <TooltipPortal>
        <TooltipContent
          :side="side"
          :side-offset="6"
          :collision-padding="8"
          :avoid-collisions="true"
          class="z-[80] w-max max-w-[min(20rem,calc(100vw-1rem))] rounded-md bg-brand-dark px-2.5 py-1 text-xs leading-4 font-medium text-white shadow-card"
          :class="bubbleClass"
        >
          {{ content }}
        </TooltipContent>
      </TooltipPortal>
    </TooltipRoot>
  </TooltipProvider>
</template>
