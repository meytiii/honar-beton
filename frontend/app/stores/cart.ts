import { defineStore } from 'pinia'
import type { CartItemMutationResponse, CartResponse } from '~/types/api'
import * as api from '~/services/api'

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

  async function updateItem(itemId: string, quantity: number): Promise<CartItemMutationResponse> {
    mutating.value = true
    try {
      const res = await api.updateCartItem(itemId, quantity)
      await fetchCart()
      return res
    } finally {
      mutating.value = false
    }
  }

  async function removeItem(itemId: string) {
    mutating.value = true
    try {
      await api.removeCartItem(itemId)
      await fetchCart()
    } finally {
      mutating.value = false
    }
  }

  return { cart, loading, mutating, items, count, subtotal, canCheckout, blockers, fetchCart, clear, addItem, updateItem, removeItem }
})
