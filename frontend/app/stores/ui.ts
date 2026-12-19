import { defineStore } from 'pinia'
import { toast as sonner } from 'vue-sonner'
import { useAuthStore } from './auth'
import { useCartStore } from './cart'
import { errorMessage } from '~/services/errors'

export interface Toast {
  id: number
  type: 'success' | 'error' | 'info'
  message: string
}

export interface ToastPromiseOptions<T> {
  loading: string
  success: string | ((value: T) => string)
  /** Error text or mapper. Pass `false` when the caller already renders the error inline. */
  error?: string | ((e: unknown) => string) | false
}

export const useUiStore = defineStore('ui', () => {
  const cartOpen = ref(false)
  const authOpen = ref(false)
  /** In-flight toastPromise calls; app.vue shows the top progress bar while > 0. */
  const pending = ref(0)
  let pendingAuthAction: (() => void | Promise<void>) | null = null

  function toast(message: string, type: Toast['type'] = 'success') {
    if (type === 'error') sonner.error(message, { duration: 5000 })
    else if (type === 'info') sonner.info(message, { duration: 5000 })
    else sonner.success(message, { duration: 5000 })
  }

  /** loading → success/error toast for one async flow; always rejects to the caller like the original promise. */
  async function toastPromise<T>(promise: Promise<T>, opts: ToastPromiseOptions<T>): Promise<T> {
    pending.value++
    const id = sonner.loading(opts.loading)
    try {
      const value = await promise
      const message = typeof opts.success === 'function' ? opts.success(value) : opts.success
      sonner.success(message, { id, duration: 5000 })
      return value
    } catch (e) {
      if (opts.error === false) sonner.dismiss(id)
      else {
        const message =
          typeof opts.error === 'function' ? opts.error(e) : (opts.error ?? errorMessage(e, 'خطایی رخ داد.'))
        sonner.error(message, { id, duration: 5000 })
      }
      throw e
    } finally {
      pending.value--
    }
  }

  function dismissToast(id: number | string) {
    sonner.dismiss(id)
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
    cartOpen,
    authOpen,
    pending,
    toast,
    toastPromise,
    dismissToast,
    openCart,
    closeCart,
    openAuth,
    closeAuth,
    runPendingAuthAction,
    reset,
  }
})
