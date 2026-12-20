<script setup lang="ts">
import { UserRound, ReceiptText, ClipboardList, ClipboardCheck, Bell, LogOut, Loader2, ShieldCheck } from 'lucide-vue-next'

const auth = useAuthStore()
const ui = useUiStore()
const route = useRoute()

const nav = computed(() => {
  const items = [
    { to: '/account', label: 'پروفایل', icon: UserRound, exact: true },
    { to: '/account/orders', label: 'سفارش‌ها', icon: ReceiptText },
    { to: '/account/quotes', label: 'استعلام‌ها', icon: ClipboardList },
    { to: '/account/requests', label: 'درخواست‌های پروژه', icon: ClipboardCheck },
    { to: '/account/notifications', label: 'اعلان‌ها', icon: Bell },
  ]
  if (auth.user?.is_staff && auth.user?.is_active) {
    items.push({ to: '/admin', label: 'پنل مدیریت', icon: ShieldCheck })
  }
  return items
})

onMounted(() => {
  if (!auth.loaded) void auth.fetchMe()
})

function isActive(item: { to: string; exact?: boolean }) {
  if (item.exact) return route.path === item.to || route.path === `${item.to}/`
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

function logout() {
  auth.logout()
  const cart = useCartStore()
  cart.clear()
  ui.toast('از حساب کاربری خارج شدید.', 'info')
  navigateTo('/')
}
</script>

<template>
  <div class="flex min-h-svh flex-col min-[1340px]:pe-[60px]">
    <AppHeader />
    <main id="main" class="flex-1">
      <div class="container-page py-6 lg:py-8">
        <div v-if="!auth.loaded" class="flex items-center justify-center gap-2 py-24 text-sm text-ink-2">
          <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
          در حال بارگذاری
        </div>

        <div v-else-if="!auth.isAuthenticated" class="mx-auto max-w-md py-16 text-center">
          <span class="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
            <UserRound :size="26" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h1 class="mt-4 text-xl font-bold text-ink">برای مشاهده این بخش وارد شوید</h1>
          <p class="mt-2 text-sm leading-7 text-ink-2">سبد خرید، سفارش‌ها، استعلام‌ها و درخواست‌های شما پس از ورود با کد پیامکی نمایش داده می‌شود.</p>
          <button type="button" class="btn btn-primary mt-5" @click="ui.openAuth()">ورود / ثبت‌نام با پیامک</button>
        </div>

        <div v-else class="grid gap-6 lg:grid-cols-[260px_1fr]">
          <aside>
            <div class="card p-4">
              <div class="flex items-center gap-3">
                <span class="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-brand-tint text-base font-bold text-brand" aria-hidden="true">
                  {{ (auth.user?.full_name || 'ک').trim().slice(0, 1) }}
                </span>
                <div class="min-w-0">
                  <p class="truncate text-sm font-bold text-ink">{{ auth.displayName() }}</p>
                  <p class="tabular text-xs text-ink-3" dir="ltr">{{ displayPhone(auth.user?.phone_number) }}</p>
                </div>
              </div>

              <nav aria-label="منوی حساب کاربری" class="mt-4">
                <ul class="flex flex-wrap gap-1.5 lg:flex-col lg:gap-1">
                  <li v-for="item in nav" :key="item.to">
                    <NuxtLink
                      :to="item.to"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors"
                      :class="isActive(item) ? 'bg-brand-tint text-brand' : 'text-ink-2 hover:bg-muted hover:text-ink'"
                      :aria-current="isActive(item) ? 'page' : undefined"
                    >
                      <component :is="item.icon" :size="18" :stroke-width="1.75" aria-hidden="true" />
                      {{ item.label }}
                    </NuxtLink>
                  </li>
                </ul>
              </nav>

              <button type="button" class="btn btn-ghost btn-sm mt-4 w-full justify-start text-ink-2 hover:text-danger" @click="logout">
                <LogOut :size="17" :stroke-width="1.75" aria-hidden="true" />
                خروج از حساب
              </button>
            </div>
          </aside>

          <div class="min-w-0">
            <slot />
          </div>
        </div>
      </div>
    </main>
    <AppFooter />
  </div>
</template>
