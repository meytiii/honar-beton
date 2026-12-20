<script setup lang="ts">
import { NuxtLink } from '#components'
import { ArrowLeft, Loader2, PhoneCall } from 'lucide-vue-next'

// Glossy slider CTA ported from Cue's BookCallButton, repainted in the Honar Beton palette:
// a brand-dark pill whose mint slider expands on hover/focus and swaps a dotted arrow for a
// ringing phone while the label fades out. Used for call and quote-request actions.
const props = withDefaults(
  defineProps<{
    label: string
    to?: string
    href?: string
    type?: 'button' | 'submit'
    size?: 'md' | 'sm'
    disabled?: boolean
    loading?: boolean
    // Visual only, inside a parent link (e.g. a clickable card): renders a span with no own action.
    decorative?: boolean
  }>(),
  { to: undefined, href: undefined, type: 'button', size: 'md', disabled: false, loading: false, decorative: false },
)

const tag = computed(() => (props.decorative ? 'span' : props.to ? NuxtLink : props.href ? 'a' : 'button'))
const tagAttrs = computed(() => {
  if (props.decorative) return {}
  if (props.to) return { to: props.to }
  if (props.href) return { href: props.href }
  return { type: props.type, disabled: props.disabled || props.loading }
})
</script>

<template>
  <component
    :is="tag"
    v-bind="tagAttrs"
    class="slider-cta"
    :class="[`slider-cta--${size}`, { 'is-loading': loading }]"
    :aria-hidden="decorative || undefined"
    :aria-busy="!decorative && loading ? 'true' : undefined"
  >
    <span class="slider-cta__slider" aria-hidden="true">
      <Loader2 v-if="loading" class="slider-cta__arrow animate-spin" :stroke-width="2" />
      <template v-else>
        <ArrowLeft class="slider-cta__arrow" :stroke-width="2" stroke-dasharray="0.1 5" />
        <PhoneCall class="slider-cta__phone" :stroke-width="2.2" />
      </template>
    </span>
    <span class="slider-cta__text">{{ label }}</span>
  </component>
</template>

<style scoped>
.slider-cta {
  --cta-h: 3rem;
  --cta-slider: 4rem;
  --cta-inset: 4px;
  --cta-gap: 0.875rem;
  --cta-arrow: 1.375rem;
  --cta-phone: 1.0625rem;
  --cta-font: 0.9375rem;
  --fwd: 1;
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 16rem;
  max-width: 100%;
  height: var(--cta-h);
  padding-block: 0;
  padding-inline: calc(var(--cta-inset) + var(--cta-slider) + var(--cta-gap)) var(--cta-gap);
  border: 3px solid var(--color-brand-dark-2);
  border-radius: 999px;
  background: var(--color-brand-dark);
  color: var(--color-surface);
  font-weight: 500;
  line-height: 1;
  overflow: hidden;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  box-shadow:
    inset 0 4px 8px rgba(0, 0, 0, 0.45),
    inset 0 1px 1px rgba(255, 255, 255, 0.12),
    0 14px 28px rgba(15, 41, 58, 0.22);
  transition:
    opacity 150ms var(--ease-brand),
    transform 150ms var(--ease-brand),
    border-color 150ms var(--ease-brand);
}
.slider-cta:dir(rtl) {
  --fwd: -1;
}
.slider-cta--sm {
  --cta-h: 2.25rem;
  --cta-slider: 2.25rem;
  --cta-inset: 2px;
  --cta-gap: 0.625rem;
  --cta-arrow: 0.9375rem;
  --cta-phone: 0.8125rem;
  --cta-font: 0.8125rem;
  width: auto;
  min-width: 9rem;
  border-width: 2px;
  box-shadow:
    inset 0 3px 5px rgba(0, 0, 0, 0.4),
    inset 0 1px 1px rgba(255, 255, 255, 0.12),
    0 6px 14px rgba(15, 41, 58, 0.18);
}

.slider-cta__slider {
  position: absolute;
  inset-block: var(--cta-inset);
  inset-inline-start: var(--cta-inset);
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  width: var(--cta-slider);
  border-radius: 999px;
  background: linear-gradient(180deg, var(--color-mint), var(--color-mint-ink));
  box-shadow:
    inset 0 3px 5px rgba(255, 255, 255, 0.45),
    inset 0 -3px 5px rgba(0, 0, 0, 0.18),
    0 4px 12px rgba(15, 41, 58, 0.3);
  transition: width 0.65s var(--ease-brand);
}

.slider-cta__arrow,
.slider-cta__phone {
  position: absolute;
  flex: none;
  color: var(--color-brand-dark);
}
.slider-cta__arrow {
  width: var(--cta-arrow);
  height: var(--cta-arrow);
  transition:
    opacity 0.4s ease,
    transform 0.55s var(--ease-brand);
}
.slider-cta__phone {
  width: var(--cta-phone);
  height: var(--cta-phone);
  opacity: 0;
  transform: translateX(calc(-40px * var(--fwd))) scale(0.7);
  transition:
    opacity 0.45s ease 0.1s,
    transform 0.6s var(--ease-brand);
}

.slider-cta__text {
  position: relative;
  z-index: 1;
  min-width: 0;
  font-size: var(--cta-font);
  color: var(--color-surface);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition:
    opacity 0.35s ease,
    transform 0.5s var(--ease-brand);
}

.slider-cta.is-loading .slider-cta__slider,
.slider-cta:not(.is-loading):focus-visible .slider-cta__slider {
  width: calc(100% - 2 * var(--cta-inset));
}
.slider-cta.is-loading .slider-cta__text,
.slider-cta:not(.is-loading):focus-visible .slider-cta__text {
  opacity: 0;
  transform: translateX(calc(-15px * var(--fwd)));
}
.slider-cta:not(.is-loading):focus-visible .slider-cta__arrow {
  opacity: 0;
  transform: translateX(calc(40px * var(--fwd)));
}
.slider-cta:not(.is-loading):focus-visible .slider-cta__phone {
  opacity: 1;
  transform: translateX(0) scale(1);
}

@media (hover: hover) {
  .slider-cta:not(.is-loading):hover .slider-cta__slider {
    width: calc(100% - 2 * var(--cta-inset));
  }
  .slider-cta:not(.is-loading):hover .slider-cta__text {
    opacity: 0;
    transform: translateX(calc(-15px * var(--fwd)));
  }
  .slider-cta:not(.is-loading):hover .slider-cta__arrow {
    opacity: 0;
    transform: translateX(calc(40px * var(--fwd)));
  }
  .slider-cta:not(.is-loading):hover .slider-cta__phone {
    opacity: 1;
    transform: translateX(0) scale(1);
  }
}

.slider-cta:active {
  transform: scale(0.98);
}
.slider-cta:focus-visible {
  border-radius: 999px;
}
.slider-cta:disabled,
.slider-cta[aria-disabled='true'] {
  opacity: 0.55;
  pointer-events: none;
}

@media (prefers-reduced-motion: reduce) {
  .slider-cta,
  .slider-cta * {
    transition: none !important;
  }
}
</style>
