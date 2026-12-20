<script setup lang="ts">
import { ShoppingCart } from 'lucide-vue-next'
import { AnimatePresence, Motion } from 'motion-v'
import { DialogContent, DialogOverlay, DialogPortal, DialogRoot } from 'reka-ui'

const ui = useUiStore()
const cart = useCartStore()
const auth = useAuthStore()
const route = useRoute()

// shortcut: the rail starts at 1340px because the desktop header only fits beside its 60px strip from that width; narrow the header if it should start at lg.
const isDesktop = useMediaQuery('(min-width: 1340px)')
const isAdminRoute = computed(() => route.path.startsWith('/admin'))

const railRef = ref<HTMLElement | null>(null)
const hovering = ref(false)
const focused = ref(false)
const expanded = computed(() => ui.cartOpen || hovering.value || focused.value)
const dialogOpen = computed(() => ui.cartOpen && !isDesktop.value)

watch(
  () => ui.cartOpen,
  (open) => {
    if (open) void cart.fetchCart()
  },
)

watch(
  () => route.fullPath,
  () => {
    close()
  },
)

function close() {
  ui.closeCart()
  hovering.value = false
  focused.value = false
  const active = document.activeElement as HTMLElement | null
  if (active && railRef.value?.contains(active)) active.blur()
}

function onRailTabClick() {
  if (!auth.isAuthenticated) {
    ui.openAuth()
    return
  }
  void cart.fetchCart()
  ui.openCart()
}

function onFocusOut(e: FocusEvent) {
  const next = e.relatedTarget as Node | null
  if (!next || !railRef.value?.contains(next)) focused.value = false
}

// The rail is non-modal: a pinned panel closes on Escape or a press outside it.
function onDocPointerDown(e: PointerEvent) {
  if (!isDesktop.value || !ui.cartOpen) return
  if (railRef.value && !railRef.value.contains(e.target as Node)) ui.closeCart()
}

function onDocKeydown(e: KeyboardEvent) {
  if (e.key !== 'Escape' || !isDesktop.value || !expanded.value) return
  close()
}

onMounted(() => {
  document.addEventListener('pointerdown', onDocPointerDown, true)
  window.addEventListener('keydown', onDocKeydown)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onDocPointerDown, true)
  window.removeEventListener('keydown', onDocKeydown)
})

// Drawer opens from the end (left in RTL); dragging further out dismisses it, otherwise it springs back.
function onDragEnd(_event: unknown, info: { offset: { x: number }; velocity: { x: number } }) {
  if (info.offset.x < -80 || info.velocity.x < -400) ui.closeCart()
}
</script>

<template>
  <aside
    v-if="!isAdminRoute"
    ref="railRef"
    class="cart-rail fixed inset-y-0 end-0 z-50 hidden overflow-hidden border-s border-line bg-surface min-[1340px]:block"
    :class="{ 'is-open': expanded }"
    aria-label="سبد خرید"
    @mouseenter="hovering = true"
    @mouseleave="hovering = false"
    @focusin="focused = true"
    @focusout="onFocusOut"
  >
    <button
      type="button"
      class="cart-rail__tab"
      :tabindex="expanded ? -1 : undefined"
      :aria-label="cart.count ? `سبد خرید، ${toFaDigits(cart.count)} قلم` : 'سبد خرید'"
      :aria-expanded="expanded"
      @click="onRailTabClick"
    >
      <span class="relative grid h-10 w-10 place-items-center rounded-xl bg-brand-tint text-brand transition-colors hover:bg-muted">
        <ShoppingCart :size="20" :stroke-width="1.75" aria-hidden="true" />
        <span
          v-if="cart.count"
          class="tabular absolute -top-1.5 -end-1.5 grid h-5 min-w-5 place-items-center rounded-full bg-mint px-1 text-[11px] font-bold text-[#052E2B]"
          aria-hidden="true"
        >
          {{ toFaDigits(cart.count) }}
        </span>
      </span>
    </button>
    <div class="cart-rail__body" :inert="!expanded || undefined">
      <CartPanel mode="rail" @close="close" />
    </div>
  </aside>

  <DialogRoot :open="dialogOpen" @update:open="(open) => !open && ui.closeCart()">
    <DialogPortal>
      <DialogOverlay class="cart-overlay fixed inset-0 z-[65] bg-brand-dark/55" />
      <DialogContent as-child aria-modal="true">
        <Motion
          as="aside"
          class="cart-panel fixed inset-y-0 end-0 z-[65] flex w-full max-w-md flex-col bg-surface shadow-sheet focus:outline-none"
          drag="x"
          drag-direction-lock
          :drag-momentum="false"
          :drag-constraints="{ left: 0, right: 0 }"
          :drag-elastic="0.15"
          @drag-end="onDragEnd"
        >
          <CartPanel mode="drawer" @close="close" />
        </Motion>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.cart-rail {
  width: 60px;
  box-shadow: 8px 0 24px -8px rgba(15, 41, 58, 0.18);
  transition:
    width 480ms var(--ease-brand),
    box-shadow 480ms var(--ease-brand);
}
.cart-rail.is-open {
  width: 24rem;
  box-shadow: 12px 0 40px rgba(15, 41, 58, 0.22);
}
.cart-rail__tab {
  position: absolute;
  inset-block: 0;
  inset-inline-end: 0;
  display: flex;
  width: 60px;
  justify-content: center;
  padding-top: 16px;
  transition:
    opacity 160ms ease,
    transform 240ms var(--ease-brand);
}
.cart-rail.is-open .cart-rail__tab {
  opacity: 0;
  transform: scale(0.85);
  pointer-events: none;
}
.cart-rail__body {
  position: absolute;
  inset-block: 0;
  inset-inline-end: 0;
  display: flex;
  width: 24rem;
  flex-direction: column;
  opacity: 0;
  transform: translateX(-16px);
  pointer-events: none;
  transition:
    opacity 140ms ease,
    transform 240ms var(--ease-brand);
}
.cart-rail.is-open .cart-rail__body {
  opacity: 1;
  transform: none;
  pointer-events: auto;
  transition:
    opacity 300ms ease 120ms,
    transform 460ms var(--ease-brand);
}

.cart-overlay[data-state='open'] {
  animation: cart-overlay-in 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
.cart-overlay[data-state='closed'] {
  animation: cart-overlay-out 200ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
/* RTL drawer sits on the inline-end edge (left); it slides in from that edge. */
.cart-panel[data-state='open'] {
  animation: cart-panel-in 260ms cubic-bezier(0.22, 1, 0.36, 1);
}
.cart-panel[data-state='closed'] {
  animation: cart-panel-out 220ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
@keyframes cart-overlay-in {
  from {
    opacity: 0;
  }
}
@keyframes cart-overlay-out {
  to {
    opacity: 0;
  }
}
@keyframes cart-panel-in {
  from {
    transform: translateX(-100%);
  }
}
@keyframes cart-panel-out {
  to {
    transform: translateX(-100%);
  }
}
</style>
