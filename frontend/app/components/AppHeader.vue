<script setup lang="ts">
import { Search, ShoppingCart, UserRound, Menu, X, LayoutDashboard, LogOut } from 'lucide-vue-next'
import { site } from '~/config/site'

const route = useRoute()
const auth = useAuthStore()
const cart = useCartStore()
const ui = useUiStore()

const search = ref('')
const mobileOpen = ref(false)
const mobileSearch = ref('')

function isActive(to: string) {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(`${to}/`)
}

function submitSearch() {
  const q = search.value.trim()
  navigateTo({ path: '/products', query: q ? { search: q } : {} })
}

function submitMobileSearch() {
  const q = mobileSearch.value.trim()
  mobileOpen.value = false
  mobileSearch.value = ''
  navigateTo({ path: '/products', query: q ? { search: q } : {} })
}

function onCartClick() {
  if (auth.isAuthenticated) {
    void cart.fetchCart()
    ui.openCart()
  } else {
    ui.openAuth()
  }
}

function openMobileAccount() {
  mobileOpen.value = false
  if (auth.isAuthenticated) navigateTo('/account')
  else ui.openAuth()
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') mobileOpen.value = false
}

watch(
  () => route.fullPath,
  () => {
    mobileOpen.value = false
  },
)

watch(mobileOpen, (open) => {
  if (typeof document === 'undefined') return
  document.body.style.overflow = open ? 'hidden' : ''
})

watch(
  () => auth.isAuthenticated,
  (authed) => {
    if (authed) void cart.fetchCart()
    else cart.clear()
  },
)

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  if (auth.isAuthenticated) void cart.fetchCart()
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  if (typeof document !== 'undefined') document.body.style.overflow = ''
})
</script>

<template>
  <a
    href="#main"
    class="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:start-3 focus:z-[100] focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-brand focus:shadow-card"
  >
    رفتن به محتوای اصلی
  </a>
  <header class="sticky top-0 z-40 bg-brand-dark text-white">
    <div class="container-page flex h-[72px] items-center gap-3">
      <AppLogo variant="light" />

      <nav aria-label="ناوبری اصلی" class="mx-auto hidden items-center gap-0.5 lg:flex xl:gap-1">
        <NuxtLink
          v-for="item in site.nav"
          :key="item.to"
          :to="item.to"
          class="relative rounded-md px-2 py-2 text-sm font-medium transition-colors xl:px-3"
          :class="isActive(item.to) ? 'text-white' : 'text-white/75 hover:text-white'"
          :aria-current="isActive(item.to) ? 'page' : undefined"
        >
          {{ item.label }}
          <span v-if="isActive(item.to)" class="absolute inset-x-2 -bottom-0.5 h-0.5 rounded-full bg-mint xl:inset-x-3" aria-hidden="true" />
        </NuxtLink>
      </nav>

      <div class="ms-auto flex items-center gap-1 sm:gap-2 lg:ms-0">
        <form class="relative hidden xl:block" role="search" @submit.prevent="submitSearch">
          <Search :size="18" :stroke-width="1.75" class="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-white/60" aria-hidden="true" />
          <input
            v-model="search"
            type="search"
            placeholder="جست‌وجوی محصولات"
            aria-label="جست‌وجوی محصولات"
            class="h-10 w-48 rounded-lg border border-transparent bg-white/10 pe-3 ps-9 text-sm text-white placeholder:text-white/60 transition-colors focus:border-white/40 focus:bg-white/15 focus:outline-none"
          />
        </form>

        <NuxtLink
          to="/products"
          class="grid h-10 w-10 place-items-center rounded-lg text-white/85 transition-colors hover:bg-white/10 hover:text-white xl:hidden"
          aria-label="جست‌وجوی محصولات"
        >
          <Search :size="20" :stroke-width="1.75" />
        </NuxtLink>

        <button
          type="button"
          class="relative grid h-10 w-10 place-items-center rounded-lg text-white/85 transition-colors hover:bg-white/10 hover:text-white"
          :aria-label="cart.count ? `سبد خرید، ${toFaDigits(cart.count)} قلم` : 'سبد خرید'"
          @click="onCartClick"
        >
          <ShoppingCart :size="20" :stroke-width="1.75" />
          <span
            v-if="cart.count"
            class="tabular absolute -top-0.5 -end-0.5 grid h-5 min-w-5 place-items-center rounded-full bg-mint px-1 text-xs font-bold text-[#052E2B]"
            aria-hidden="true"
          >
            {{ toFaDigits(cart.count) }}
          </span>
        </button>

        <button
          v-if="!auth.isAuthenticated"
          type="button"
          class="hidden h-10 items-center gap-2 rounded-lg px-3 text-sm font-medium text-white/85 transition-colors hover:bg-white/10 hover:text-white sm:inline-flex"
          @click="ui.openAuth()"
        >
          <UserRound :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span class="hidden xl:inline">ورود / حساب کاربری</span>
          <span class="xl:hidden">ورود</span>
        </button>
        <NuxtLink
          v-else
          to="/account"
          class="hidden h-10 items-center gap-2 rounded-lg px-3 text-sm font-medium text-white/85 transition-colors hover:bg-white/10 hover:text-white sm:inline-flex"
        >
          <UserRound :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span class="hidden max-w-32 truncate xl:inline">{{ auth.displayName() }}</span>
          <span class="xl:hidden">حساب</span>
        </NuxtLink>

        <button
          type="button"
          class="grid h-10 w-10 place-items-center rounded-lg text-white/90 transition-colors hover:bg-white/10 lg:hidden"
          aria-label="باز کردن منو"
          :aria-expanded="mobileOpen"
          @click="mobileOpen = true"
        >
          <Menu :size="22" :stroke-width="1.75" />
        </button>
      </div>
    </div>
  </header>

  <Teleport to="body">
    <Transition name="menu">
      <div v-if="mobileOpen" class="fixed inset-0 z-[60] lg:hidden">
        <div class="absolute inset-0 bg-brand-dark/55" aria-hidden="true" @click="mobileOpen = false" />
        <aside
          class="absolute inset-y-0 start-0 flex w-[88%] max-w-sm flex-col bg-surface shadow-sheet"
          role="dialog"
          aria-modal="true"
          aria-label="منوی ناوبری"
        >
          <div class="flex items-center justify-between border-b border-line px-5 py-4">
            <AppLogo variant="dark" />
            <button
              type="button"
              class="grid h-9 w-9 place-items-center rounded-lg text-ink-2 transition-colors hover:bg-muted hover:text-ink"
              aria-label="بستن منو"
              @click="mobileOpen = false"
            >
              <X :size="20" :stroke-width="1.75" />
            </button>
          </div>

          <div class="flex-1 overflow-y-auto px-5 py-5">
            <form role="search" class="relative" @submit.prevent="submitMobileSearch">
              <Search :size="18" :stroke-width="1.75" class="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-ink-3" aria-hidden="true" />
              <input
                v-model="mobileSearch"
                type="search"
                placeholder="جست‌وجوی محصولات"
                aria-label="جست‌وجوی محصولات"
                class="input ps-9"
              />
            </form>

            <nav aria-label="ناوبری موبایل" class="mt-4">
              <ul class="divide-y divide-line">
                <li v-for="item in site.nav" :key="item.to">
                  <NuxtLink
                    :to="item.to"
                    class="flex items-center justify-between py-3 text-[15px] font-medium transition-colors"
                    :class="isActive(item.to) ? 'text-brand' : 'text-ink hover:text-brand'"
                    :aria-current="isActive(item.to) ? 'page' : undefined"
                  >
                    {{ item.label }}
                    <span v-if="isActive(item.to)" class="h-1.5 w-1.5 rounded-full bg-mint" aria-hidden="true" />
                  </NuxtLink>
                </li>
              </ul>
            </nav>
          </div>

          <div class="border-t border-line p-5">
            <button type="button" class="btn btn-block" :class="auth.isAuthenticated ? 'btn-outline' : 'btn-primary'" @click="openMobileAccount">
              <LayoutDashboard v-if="auth.isAuthenticated" :size="18" :stroke-width="1.75" aria-hidden="true" />
              <UserRound v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
              {{ auth.isAuthenticated ? 'حساب کاربری من' : 'ورود / ثبت‌نام با پیامک' }}
            </button>
            <button
              v-if="auth.isAuthenticated"
              type="button"
              class="btn btn-ghost btn-block mt-2"
              @click="
                () => {
                  auth.logout()
                  mobileOpen = false
                }
              "
            >
              <LogOut :size="18" :stroke-width="1.75" aria-hidden="true" />
              خروج از حساب
            </button>
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.menu-enter-active,
.menu-leave-active {
  transition: opacity 200ms cubic-bezier(0.22, 1, 0.36, 1);
}
.menu-enter-active aside,
.menu-leave-active aside {
  transition: transform 260ms cubic-bezier(0.22, 1, 0.36, 1);
}
.menu-enter-from,
.menu-leave-to {
  opacity: 0;
}
.menu-enter-from aside,
.menu-leave-to aside {
  transform: translateX(100%);
}
</style>
