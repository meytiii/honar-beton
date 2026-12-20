<script setup lang="ts">
import { X, Trash2, Minus, Plus, AlertCircle, Info, Loader2, ChevronLeft } from 'lucide-vue-next'
import { AnimatePresence, Motion } from 'motion-v'
import { DialogClose, DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import type { CartItem } from '~/types/api'
import { errorMessage } from '~/services/errors'

const ui = useUiStore()
const cart = useCartStore()
const route = useRoute()

const drafts = reactive<Record<string, string>>({})
const busyId = ref<string | null>(null)
const formatCount = (n: number) => toFaDigits(Math.round(n))

watch(
  () => cart.cart,
  (c) => {
    if (!c) return
    for (const item of c.items) {
      drafts[item.id] = String(Number(item.requested_quantity))
    }
  },
  { immediate: true, deep: true },
)

watch(
  () => ui.cartOpen,
  (open) => {
    if (open) void cart.fetchCart()
  },
)

watch(
  () => route.fullPath,
  () => {
    if (ui.cartOpen) ui.closeCart()
  },
)

function resetDraft(item: CartItem) {
  // Optimistic rollback swaps the cart snapshot, so the row passed in may be stale.
  const fresh = cart.items.find((i) => i.id === item.id) ?? item
  drafts[item.id] = String(Number(fresh.requested_quantity))
}

async function applyQuantity(item: CartItem, value: number) {
  if (!Number.isFinite(value) || value <= 0) {
    resetDraft(item)
    ui.toast('مقدار واردشده باید بزرگ‌تر از صفر باشد.', 'error')
    return
  }
  if (Math.abs(value - Number(item.requested_quantity)) < 1e-9) return
  busyId.value = item.id
  try {
    const res = await cart.updateItem(item.id, value)
    drafts[item.id] = String(Number(res.item.requested_quantity))
    if (res.was_rounded) {
      ui.toast(
        `مقدار «${item.product_name}» بر اساس بسته‌بندی به ${formatQty(res.effective_quantity)} ${item.sales_unit} گرد شد.`,
        'info',
      )
    }
  } catch (e) {
    resetDraft(item)
    ui.toast(errorMessage(e), 'error')
  } finally {
    busyId.value = null
  }
}

function stepQuantity(item: CartItem, delta: number) {
  const current = parseNumberInput(drafts[item.id])
  const base = Number.isFinite(current) ? current : Number(item.requested_quantity)
  void applyQuantity(item, Math.max(0.001, Math.round((base + delta) * 1000) / 1000))
}

async function removeItem(item: CartItem) {
  busyId.value = item.id
  try {
    await cart.removeItem(item.id)
    ui.toast(`«${item.product_name}» از سبد حذف شد.`, 'info')
  } catch (e) {
    ui.toast(errorMessage(e), 'error')
  } finally {
    busyId.value = null
  }
}

function goCheckout() {
  ui.closeCart()
  navigateTo('/checkout')
}

function goProducts() {
  ui.closeCart()
  navigateTo('/products')
}

function goQuotes() {
  ui.closeCart()
  navigateTo('/account/quotes')
}

// Drawer opens from the end (left in RTL); dragging further out dismisses it, otherwise it springs back.
function onDragEnd(_event: unknown, info: { offset: { x: number }; velocity: { x: number } }) {
  if (info.offset.x < -80 || info.velocity.x < -400) ui.closeCart()
}
</script>

<template>
  <DialogRoot :open="ui.cartOpen" @update:open="(open) => !open && ui.closeCart()">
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
          <div class="flex items-center justify-between gap-3 border-b border-line px-5 py-4">
            <DialogTitle as="h2" class="flex items-center gap-2 text-lg font-bold text-ink">
              سبد خرید
              <span v-if="cart.count" class="tabular badge bg-brand-tint text-brand"><CountUp :value="cart.count" :format="formatCount" /> قلم</span>
            </DialogTitle>
            <DialogDescription class="sr-only">اقلام سبد خرید شما و جمع تقریبی آن‌ها</DialogDescription>
            <DialogClose as-child>
              <button
                type="button"
                class="grid h-9 w-9 place-items-center rounded-lg text-ink-2 transition-colors hover:bg-muted hover:text-ink"
                aria-label="بستن سبد خرید"
              >
                <X :size="20" :stroke-width="1.75" />
              </button>
            </DialogClose>
          </div>

          <div class="flex-1 overflow-y-auto px-5 py-5">
            <div v-if="cart.loading && !cart.cart" class="flex items-center justify-center gap-2 py-16 text-sm text-ink-2">
              <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
              در حال بارگذاری سبد خرید
            </div>

            <div v-else-if="!cart.items.length" class="flex flex-col items-center py-14 text-center">
              <div class="h-28 w-28">
                <SmartImage
                  src="/images/Empty_Shopping_Cart.webp"
                  alt="سبد خرید خالی"
                  :width="800"
                  :height="800"
                  loading="lazy"
                  fallback-src="/images/Empty_Shopping_Cart.webp"
                  img-class="h-full w-full object-contain mix-blend-multiply"
                />
              </div>
              <h3 class="mt-4 text-base font-bold text-ink">سبد خرید خالی است</h3>
              <p class="mt-1.5 max-w-xs text-sm leading-7 text-ink-2">از کاتالوگ محصولات، مصالح قیمت‌ثابت را به سبد اضافه کنید یا برای اقلام استعلامی درخواست قیمت ثبت کنید.</p>
              <button type="button" class="btn btn-primary mt-5" @click="goProducts">مشاهده محصولات</button>
            </div>

            <template v-else>
              <div v-if="cart.cart?.price_updated && cart.cart.updated_items.length" class="mb-4 rounded-xl border border-warning-line bg-warning-bg p-3.5 text-[13px] leading-6 text-warning" role="status">
                <p class="font-bold">قیمت برخی اقلام به‌روز شد</p>
                <ul class="mt-1.5 space-y-1">
                  <li v-for="u in cart.cart.updated_items" :key="u.item_id" class="tabular">
                    {{ u.variant_name }}:
                    <span class="line-through opacity-75">{{ formatToman(u.old_price) }}</span>
                    ← <span class="font-bold">{{ formatToman(u.new_price) }}</span>
                  </li>
                </ul>
              </div>

              <!-- Motion handles item enter/exit; auto-animate moves the remaining rows. -->
              <ul v-auto-animate="{ animations: { add: false, remove: false } }" class="flex flex-col gap-3">
                <AnimatePresence :initial="false">
                  <Motion
                    v-for="item in cart.items"
                    :key="item.id"
                    as="li"
                    :initial="{ opacity: 0, y: 8 }"
                    :animate="{ opacity: 1, y: 0 }"
                    :exit="{ opacity: 0, scale: 0.97 }"
                    :transition="{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }"
                    class="rounded-xl border border-line bg-surface p-4"
                  >
                  <div class="flex items-start justify-between gap-3">
                    <div class="min-w-0">
                      <NuxtLink
                        :to="`/products`"
                        class="text-sm font-bold leading-6 text-ink transition-colors hover:text-brand"
                        @click="ui.closeCart()"
                      >
                        {{ item.product_name }}
                      </NuxtLink>
                      <p class="mt-0.5 text-xs leading-5 text-ink-3">
                        <template v-if="item.variant_name && item.variant_name !== 'پیش‌فرض'">{{ item.variant_name }} — </template>
                        کد کالا: <bdi class="tabular">{{ item.sku }}</bdi>
                      </p>
                    </div>
                    <HoldConfirmButton
                      v-if="item.is_quote"
                      label="حذف (نگه دارید)"
                      busy-label="در حال حذف..."
                      :loading="busyId === item.id"
                      size="sm"
                      :aria-label="`حذف قلم استعلامی ${item.product_name} از سبد (نگه دارید)`"
                      @confirm="removeItem(item)"
                    />
                    <button
                      v-else
                      type="button"
                      class="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-ink-3 transition-colors hover:bg-danger-bg hover:text-danger"
                      :aria-label="`حذف ${item.product_name} از سبد`"
                      :disabled="busyId === item.id"
                      @click="removeItem(item)"
                    >
                      <Trash2 :size="17" :stroke-width="1.75" />
                    </button>
                  </div>

                  <!-- Quote item: quantity is locked, price comes from the quote -->
                  <template v-if="item.is_quote">
                    <div class="mt-3 flex flex-wrap items-center gap-2">
                      <span
                        class="badge"
                        :class="{
                          'border border-warning-line bg-warning-bg text-warning': item.quote_status === 'PENDING' || item.quote_status === 'QUOTED',
                          'border border-success-line bg-success-bg text-success': item.quote_status === 'ACCEPTED',
                          'border border-danger-line bg-danger-bg text-danger': item.quote_status === 'EXPIRED' || item.quote_status === 'REJECTED',
                        }"
                      >
                        {{ CART_QUOTE_STATUS_LABEL[item.quote_status ?? ''] ?? 'استعلامی' }}
                      </span>
                      <span class="tabular text-xs text-ink-2">{{ formatQty(item.effective_quantity) }} {{ item.sales_unit }}</span>
                    </div>
                    <div class="mt-2 flex items-end justify-between gap-3">
                      <CountdownTimer v-if="item.quote_expires_at && (item.quote_status === 'ACCEPTED' || item.quote_status === 'QUOTED')" :expires-at="item.quote_expires_at" />
                      <button
                        v-if="item.quote_status !== 'ACCEPTED'"
                        type="button"
                        class="inline-flex items-center gap-1 text-[13px] font-medium text-brand hover:text-brand-hover"
                        @click="goQuotes"
                      >
                        پیگیری استعلام
                        <ChevronLeft :size="15" :stroke-width="1.75" aria-hidden="true" />
                      </button>
                      <span v-else class="tabular text-sm font-bold text-ink">
                        <CountUp v-if="item.line_total != null" :value="item.line_total" :format="formatToman" />
                        <template v-else>—</template>
                      </span>
                    </div>
                  </template>

                  <!-- Fixed item: quantity stepper -->
                  <template v-else>
                    <div class="mt-3 flex items-end justify-between gap-3">
                      <div>
                        <div class="inline-flex items-center rounded-lg border border-line-strong bg-surface">
                          <button
                            type="button"
                            class="grid h-9 w-9 place-items-center text-ink-2 transition-colors hover:text-brand disabled:opacity-40"
                            :aria-label="`کاهش مقدار ${item.product_name}`"
                            :disabled="busyId === item.id"
                            @click="stepQuantity(item, -1)"
                          >
                            <Minus :size="16" :stroke-width="1.75" />
                          </button>
                          <input
                            v-model="drafts[item.id]"
                            type="text"
                            inputmode="decimal"
                            dir="ltr"
                            :aria-label="`مقدار ${item.product_name} به ${item.sales_unit}`"
                            class="tabular h-9 w-14 border-x border-line bg-transparent text-center text-sm font-medium text-ink focus:outline-none"
                            :disabled="busyId === item.id"
                            @change="applyQuantity(item, parseNumberInput(drafts[item.id]))"
                            @keydown.enter.prevent="applyQuantity(item, parseNumberInput(drafts[item.id]))"
                          />
                          <button
                            type="button"
                            class="grid h-9 w-9 place-items-center text-ink-2 transition-colors hover:text-brand disabled:opacity-40"
                            :aria-label="`افزایش مقدار ${item.product_name}`"
                            :disabled="busyId === item.id"
                            @click="stepQuantity(item, 1)"
                          >
                            <Plus :size="16" :stroke-width="1.75" />
                          </button>
                        </div>
                        <p class="mt-1 text-xs text-ink-3">
                          {{ item.sales_unit }}
                          <template v-if="Number(item.effective_quantity) !== Number(item.requested_quantity)">
                            — مقدار مؤثر: <span class="tabular font-medium text-ink-2">{{ formatQty(item.effective_quantity) }}</span>
                          </template>
                        </p>
                      </div>
                      <div class="text-end">
                        <p class="tabular text-sm font-bold text-ink">
                          <CountUp v-if="item.line_total != null" :value="item.line_total" :format="formatToman" />
                          <template v-else>—</template>
                        </p>
                        <p class="tabular mt-0.5 text-xs text-ink-3">
                          {{ item.unit_price_snapshot != null ? `${formatToman(item.unit_price_snapshot)} / ${item.sales_unit}` : '' }}
                        </p>
                      </div>
                    </div>
                  </template>
                  </Motion>
                </AnimatePresence>
              </ul>

              <div v-if="cart.blockers.length" class="mt-4 rounded-xl border border-warning-line bg-warning-bg p-3.5 text-[13px] leading-6 text-warning" role="alert">
                <p class="flex items-center gap-1.5 font-bold">
                  <AlertCircle :size="16" :stroke-width="1.75" aria-hidden="true" />
                  برای ادامه، موارد زیر را برطرف کنید
                </p>
                <ul class="mt-1.5 list-disc space-y-1 ps-5">
                  <li v-for="(b, i) in cart.blockers" :key="i">{{ b }}</li>
                </ul>
              </div>

              <div class="mt-4 flex items-start gap-2.5 rounded-xl border border-info-line bg-info-bg p-3.5 text-[13px] leading-6 text-info">
                <Info :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0" aria-hidden="true" />
                <p>هزینه حمل مصالح سنگین به صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌شود. پس از ثبت سفارش، هزینه حمل توسط هنربتن اعلام و به مبلغ قرارداد اضافه می‌شود.</p>
              </div>
            </template>
          </div>

          <div v-if="cart.items.length" class="border-t border-line bg-canvas/60 px-5 py-4">
            <div class="flex items-center justify-between">
              <span class="text-sm text-ink-2">جمع اقلام</span>
              <span class="tabular text-lg font-extrabold text-ink"><CountUp :value="cart.subtotal" :format="formatToman" /></span>
            </div>
            <p class="mt-1 text-xs leading-5 text-ink-3">هزینه حمل و پیش‌پرداخت ۵٪ در مرحله بعد محاسبه می‌شود.</p>
            <button type="button" class="btn btn-primary btn-block btn-lg mt-3" :disabled="!cart.canCheckout" @click="goCheckout">
              ادامه و ثبت سفارش
            </button>
            <button type="button" class="btn btn-ghost btn-block mt-1.5" @click="ui.closeCart()">ادامه خرید</button>
          </div>
        </Motion>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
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
