import { defineStore } from 'pinia'
import type { UserProfile } from '~/types/api'
import * as api from '~/services/api'
import { queryKeys } from '~/services/queryKeys'
import { clearTokens, getAccessToken, setTokens } from '~/services/http'

export const useAuthStore = defineStore('auth', () => {
  const queryClient = useNuxtApp().$queryClient
  const user = ref<UserProfile | null>(null)
  const loaded = ref(false)
  const loading = ref(false)

  const isAuthenticated = computed(() => !!user.value)

  async function fetchMe() {
    if (!getAccessToken()) {
      user.value = null
      loaded.value = true
      return
    }
    loading.value = true
    try {
      user.value = await api.getMe()
    } catch {
      clearTokens()
      user.value = null
    } finally {
      loading.value = false
      loaded.value = true
    }
  }

  async function requestOtp(phone: string) {
    return api.requestOtp(phone)
  }

  async function verifyOtp(phone: string, code: string) {
    const res = await api.verifyOtp(phone, code)
    setTokens(res.access, res.refresh)
    user.value = res.user
    loaded.value = true
    // Personal data cached before sign-in (if any) must not leak across accounts.
    void queryClient.invalidateQueries({ queryKey: queryKeys.account.root() })
    return res
  }

  async function updateProfile(patch: Partial<Pick<UserProfile, 'full_name' | 'national_id' | 'company_name'>>) {
    const updated = await api.updateMe(patch)
    user.value = updated
    return updated
  }

  function logout() {
    clearTokens()
    user.value = null
    queryClient.removeQueries({ queryKey: queryKeys.account.root() })
    queryClient.removeQueries({ queryKey: queryKeys.admin.root() })
  }

  function displayName(): string {
    if (!user.value) return ''
    if (user.value.full_name) return user.value.full_name
    return 'کاربر هنربتن'
  }

  return { user, loaded, loading, isAuthenticated, fetchMe, requestOtp, verifyOtp, updateProfile, logout, displayName }
})
