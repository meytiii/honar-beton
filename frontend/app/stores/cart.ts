import { defineStore } from 'pinia'
import type { CartItemMutationResponse, CartResponse } from '~/types/api'
import * as api from '~/services/api'

function cloneCart(cart: CartResponse | null): CartResponse | null {
  return cart ? JSON.parse(JSON.stringify(cart)) : null
}

function recomputeSubtotal(cart: CartResponse) {
  cart.items_subtotal = cart.items.reduce((sum, item) => sum + (item.line_total ?? 0), 0)
}

export const useCartStore = defineStore('cart', () => {
  const cart = ref<CartResponse | null>(null)
  const loading = ref(false)
  const mutating = ref(false)

  const items = computed(() => cart.value?.items ?? [])
  const count = computed(() => items.value.length)
  const subtotal = computed(() => cart.value?.items_subtotal ?? 0)
  const canCheckout = computed(() => Boolean(cart.value?.can_checkout))
  const blockers = computed(() => cart.value?.checkout_blockers ?? [])

  async function fetchCart() {
    loading.value = true
    try {
      cart.value = await api.getCart()
    } catch {
      cart.value = null
    } finally {
      loading.value = false
    }
  }

  function clear() {
    cart.value = null
  }

  async function addItem(variantId: string, quantity: number): Promise<CartItemMutationResponse> {
    mutating.value = true
    try {
      const res = await api.addCartItem(variantId, quantity)
      await fetchCart()
      return res
    } finally {
      mutating.value = false
    }
  }

  // Quantity changes apply immediately and roll back to the snapshot if the API rejects them.
  async function updateItem(itemId: string, quantity: number): Promise<CartItemMutationResponse> {
    mutating.value = true
    const snapshot = cloneCart(cart.value)
    const item = cart.value?.items.find((i) => i.id === itemId)
    if (cart.value && item && !item.is_quote) {
      item.requested_quantity = String(quantity)
      if (item.unit_price_snapshot != null) item.line_total = Math.round(item.unit_price_snapshot * quantity)
      recomputeSubtotal(cart.value)
    }
    try {
      const res = await api.updateCartItem(itemId, quantity)
      await fetchCart()
      return res
    } catch (e) {
      cart.value = snapshot
      throw e
    } finally {
      mutating.value = false
    }
  }

  async function removeItem(itemId: string) {
    mutating.value = true
    const snapshot = cloneCart(cart.value)
    if (cart.value) {
      cart.value.items = cart.value.items.filter((i) => i.id !== itemId)
      recomputeSubtotal(cart.value)
    }
    try {
      await api.removeCartItem(itemId)
      await fetchCart()
    } catch (e) {
      cart.value = snapshot
      throw e
    } finally {
      mutating.value = false
    }
  }

  return { cart, loading, mutating, items, count, subtotal, canCheckout, blockers, fetchCart, clear, addItem, updateItem, removeItem }
})
