import { defineStore } from 'pinia'
import { useAuthStore } from './auth'
import { useCartStore } from './cart'

export interface Toast {
  id: number
  type: 'success' | 'error' | 'info'
  message: string
}

export const useUiStore = defineStore('ui', () => {
  const toasts = ref<Toast[]>([])
  const cartOpen = ref(false)
  const authOpen = ref(false)
  let toastSeq = 0
  let pendingAuthAction: (() => void | Promise<void>) | null = null

  function toast(message: string, type: Toast['type'] = 'success') {
    const id = ++toastSeq
    toasts.value.push({ id, type, message })
    setTimeout(() => dismissToast(id), 5000)
  }

  function dismissToast(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  function openCart() {
    cartOpen.value = true
  }

  function closeCart() {
    cartOpen.value = false
  }

  function openAuth(action?: () => void | Promise<void>) {
    const auth = useAuthStore()
    if (auth.isAuthenticated) {
      if (action) void action()
      return
    }
    pendingAuthAction = action ?? null
    cartOpen.value = false
    authOpen.value = true
  }

  function closeAuth() {
    authOpen.value = false
    pendingAuthAction = null
  }

  async function runPendingAuthAction() {
    const action = pendingAuthAction
    pendingAuthAction = null
    authOpen.value = false
    const auth = useAuthStore()
    const cart = useCartStore()
    await cart.fetchCart().catch(() => {})
    if (action) await action()
    void auth
  }

  function reset() {
    pendingAuthAction = null
  }

  return {
    toasts,
    cartOpen,
    authOpen,
    toast,
    dismissToast,
    openCart,
    closeCart,
    openAuth,
    closeAuth,
    runPendingAuthAction,
    reset,
  }
})
