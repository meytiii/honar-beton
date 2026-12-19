import { useAuthStore } from '~/stores/auth'

/**
 * Admin RBAC helper mirroring backend HasAdminPermission:
 * the user must be active staff and hold "*" or the endpoint's permission code.
 */
export function useAdmin() {
  const auth = useAuthStore()

  function can(code: string): boolean {
    const u = auth.user
    if (!u?.is_staff || !u.is_active) return false
    return u.permissions.includes('*') || u.permissions.includes(code)
  }

  const isAdmin = computed(() => Boolean(auth.user?.is_staff && auth.user?.is_active))

  return { auth, can, isAdmin }
}
