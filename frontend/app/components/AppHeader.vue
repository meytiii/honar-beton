<script setup lang="ts">
import { ShoppingCart, UserRound, Menu, X, LayoutDashboard, LogOut, House, Package, Calculator, HardHat, Images, Info, Phone, ShieldCheck } from 'lucide-vue-next'
import type { Component } from 'vue'
import { AnimatePresence, Motion } from 'motion-v'
import { site } from '~/config/site'

const route = useRoute()
const auth = useAuthStore()
const { isAdmin } = useAdmin()
const cart = useCartStore()
const ui = useUiStore()

const searchOpen = ref(false)
const mobileOpen = ref(false)
const reducedMotion = ref(false)
const headerHidden = ref(false)
let hideTrigger: { kill: () => void } | null = null
const navRef = ref<HTMLElement | null>(null)
const indicator = ref({ left: 0, width: 0 })
const indicatorReady = ref(false)
const indicatorVisible = ref(false)

const navItems = computed(() => (isAdmin.value ? [...site.nav, { label: 'ADMIN', to: '/admin' }] : site.nav))
const activeNavIndex = computed(() => navItems.value.findIndex((item) => isActive(item.to)))

// Icons for the desktop navbar and mobile menu, keyed by nav route.
const navIcons: Record<string, Component> = {
  '/': House,
  '/products': Package,
  '/estimator': Calculator,
  '/specialists': HardHat,
  '/portfolio': Images,
  '/about': Info,
  '/contact': Phone,
  '/admin': ShieldCheck,
}

function measureIndicator() {
  const nav = navRef.value
  const index = activeNavIndex.value
  if (!nav || index < 0) {
    indicatorVisible.value = false
    return
  }
  const link = nav.querySelectorAll<HTMLElement>('[data-nav-link]')[index]
  if (!link) return
  const inset = parseFloat(getComputedStyle(link).paddingLeft) || 8
  indicator.value = { left: link.offsetLeft + inset, width: Math.max(link.offsetWidth - inset * 2, 0) }
  indicatorReady.value = true
  indicatorVisible.value = true
}

watch([activeNavIndex, () => navItems.value.length], () => nextTick(measureIndicator))

function isActive(to: string) {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(`${to}/`)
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

watch([mobileOpen, searchOpen], ([menu, search]) => {
  if (menu || search) headerHidden.value = false
})

watch(
  () => auth.isAuthenticated,
  (authed) => {
    if (authed) void cart.fetchCart()
    else cart.clear()
  },
)

onMounted(() => {
  reducedMotion.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('resize', measureIndicator)
  if (auth.isAuthenticated) void cart.fetchCart()
  nextTick(measureIndicator)
  void document.fonts?.ready.then(measureIndicator)
  void trackHeader()
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', measureIndicator)
  if (typeof document !== 'undefined') document.body.style.overflow = ''
  hideTrigger?.kill()
})

// Header tucks away on scroll down and returns as soon as the user scrolls up.
async function trackHeader() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const [{ gsap }, { ScrollTrigger }] = await Promise.all([import('gsap'), import('gsap/ScrollTrigger')])
  gsap.registerPlugin(ScrollTrigger)
  hideTrigger = ScrollTrigger.create({
    start: 0,
    end: 'max',
    onUpdate: (self) => {
      if (mobileOpen.value || searchOpen.value) return
      if (self.direction === 1 && self.scroll() > 140) headerHidden.value = true
      else if (self.direction === -1) headerHidden.value = false
    },
  })
}
</script>

<template>
  <a
    href="#main"
    class="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:start-3 focus:z-[100] focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-brand focus:shadow-card"
  >
    رفتن به محتوای اصلی
  </a>
  <header
    class="sticky top-0 z-40 bg-brand-dark text-white transition-transform duration-200 ease-brand focus-within:translate-y-0"
    :class="headerHidden ? '-translate-y-full' : 'translate-y-0'"
  >
    <!-- Decorative end-cap artwork: full 4:1 image fitted to the bar height, anchored to each outer edge -->
    <img
      :src="publicAsset('/images/navbar_right.webp')"
      alt=""
      aria-hidden="true"
      width="1600"
      height="400"
      class="pointer-events-none absolute inset-y-0 start-0 hidden h-full w-auto max-w-none select-none lg:block"
    />
    <img
      :src="publicAsset('/images/navbar_left.webp')"
      alt=""
      aria-hidden="true"
      width="1600"
      height="400"
      class="pointer-events-none absolute inset-y-0 end-0 hidden h-full w-auto max-w-none select-none lg:block"
    />
    <!-- Below 2xl the nav content underlaps the artwork; these scrims keep it legible -->
    <div
      class="pointer-events-none absolute inset-y-0 end-0 hidden w-[288px] bg-gradient-to-r from-brand-dark/85 via-brand-dark/45 to-transparent lg:block min-[1728px]:hidden"
      aria-hidden="true"
    />
    <div
      class="pointer-events-none absolute inset-y-0 start-0 hidden w-[288px] bg-gradient-to-l from-brand-dark/85 via-brand-dark/45 to-transparent lg:block min-[1728px]:hidden"
      aria-hidden="true"
    />
    <div class="container-page relative z-10 flex h-[72px] items-center gap-2 xl:gap-3">
      <AppLogo variant="light" />

      <nav ref="navRef" aria-label="ناوبری اصلی" class="relative mx-auto hidden items-center gap-0 lg:flex xl:gap-1">
        <NuxtLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          data-nav-link
          class="group relative inline-flex items-center gap-1 whitespace-nowrap rounded-md px-1.5 py-2 text-xs font-medium transition-colors xl:gap-1.5 xl:px-3 xl:text-sm"
          :class="isActive(item.to) ? 'text-white' : 'text-white/75 hover:text-white'"
          :aria-current="isActive(item.to) ? 'page' : undefined"
        >
          <component
            :is="navIcons[item.to]"
            :size="15"
            :stroke-width="1.75"
            class="shrink-0 transition-colors"
            :class="isActive(item.to) ? 'text-mint' : 'text-white/70 group-hover:text-white'"
            aria-hidden="true"
          />
          <ShimmeringText v-if="isActive(item.to)" :text="item.label" :duration="1.5" />
          <span v-else>{{ item.label }}</span>
        </NuxtLink>
        <span
          v-if="indicatorReady"
          aria-hidden="true"
          class="nav-indicator pointer-events-none absolute -bottom-0.5 left-0 h-0.5 rounded-full bg-mint"
          :class="indicatorVisible ? 'opacity-100' : 'opacity-0'"
          :style="{ transform: `translateX(${indicator.left}px)`, width: `${indicator.width}px` }"
        />
      </nav>

      <div class="ms-auto flex items-center gap-1 sm:gap-2 lg:ms-0">
        <HeaderSearch v-model:open="searchOpen" overlay-on-narrow />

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
    <AnimatePresence>
      <template v-if="mobileOpen">
        <Motion
          key="menu-backdrop"
          class="fixed inset-0 z-[60] bg-brand-dark/55 lg:hidden"
          aria-hidden="true"
          :initial="{ opacity: 0 }"
          :animate="{ opacity: 1 }"
          :exit="{ opacity: 0 }"
          :transition="{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }"
          @click="mobileOpen = false"
        />
        <Motion
          key="menu-panel"
          as="aside"
          class="fixed inset-0 z-[60] flex w-full flex-col bg-surface lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="منوی ناوبری"
          :initial="reducedMotion ? false : { x: '100%', opacity: 0 }"
          :animate="{ x: 0, opacity: 1 }"
          :exit="reducedMotion ? { opacity: 0, transition: { duration: 0 } } : { x: '100%', opacity: 0 }"
          :transition="{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }"
        >
          <Motion
            class="relative flex h-[72px] shrink-0 items-center gap-2 overflow-hidden border-b border-brand-dark-2 bg-[#112c39] ps-4 pe-2.5 text-white"
            :initial="reducedMotion ? false : { opacity: 0, y: -12 }"
            :animate="{ opacity: 1, y: 0 }"
            :transition="{ duration: 0.4, ease: [0.22, 1, 0.36, 1], delay: 0.08 }"
          >
            <AppLogo variant="light" class="relative z-10 shrink-0" />
            <div class="flex h-full min-w-0 flex-1 items-end justify-end overflow-hidden" aria-hidden="true">
              <div class="relative aspect-[2.08/1] max-h-full w-full overflow-hidden">
                <img
                  :src="publicAsset('/images/navbar_left.webp')"
                  alt=""
                  width="1600"
                  height="400"
                  class="pointer-events-none absolute inset-y-0 end-0 h-full w-auto max-w-none select-none"
                />
              </div>
            </div>
            <button
              type="button"
              class="relative z-10 grid h-10 w-10 shrink-0 place-items-center rounded-lg text-white/85 transition-colors hover:bg-white/10 hover:text-white"
              aria-label="بستن منو"
              @click="mobileOpen = false"
            >
              <X :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </Motion>

          <div class="flex-1 overflow-y-auto px-5 py-5">
            <Motion
              :initial="reducedMotion ? false : { opacity: 0, y: 14 }"
              :animate="{ opacity: 1, y: 0 }"
              :transition="{ duration: 0.4, ease: [0.22, 1, 0.36, 1], delay: 0.14 }"
            >
              <HeaderSearch id-prefix="mobile-search" variant="light" panel-width="full" @navigate="mobileOpen = false" />
            </Motion>

            <nav aria-label="ناوبری موبایل" class="mt-4">
              <ul class="divide-y divide-line">
                <Motion
                  v-for="(item, i) in navItems"
                  :key="item.to"
                  as="li"
                  :initial="reducedMotion ? false : { opacity: 0, x: 28 }"
                  :animate="{ opacity: 1, x: 0 }"
                  :transition="{ duration: 0.4, ease: [0.22, 1, 0.36, 1], delay: 0.18 + i * 0.05 }"
                >
                  <NuxtLink
                    :to="item.to"
                    class="flex items-center justify-between py-3 text-[15px] font-medium transition-colors"
                    :class="isActive(item.to) ? 'text-brand' : 'text-ink hover:text-brand'"
                    :aria-current="isActive(item.to) ? 'page' : undefined"
                  >
                    <span class="flex items-center gap-3">
                      <component
                        :is="navIcons[item.to]"
                        :size="18"
                        :stroke-width="1.75"
                        class="shrink-0"
                        :class="isActive(item.to) ? 'text-brand' : 'text-ink-3'"
                        aria-hidden="true"
                      />
                      {{ item.label }}
                    </span>
                    <span v-if="isActive(item.to)" class="h-1.5 w-1.5 rounded-full bg-mint" aria-hidden="true" />
                  </NuxtLink>
                </Motion>
              </ul>
            </nav>
          </div>

          <Motion
            class="border-t border-line p-5"
            :initial="reducedMotion ? false : { opacity: 0, y: 18 }"
            :animate="{ opacity: 1, y: 0 }"
            :transition="{ duration: 0.4, ease: [0.22, 1, 0.36, 1], delay: 0.18 + navItems.length * 0.05 + 0.06 }"
          >
            <button type="button" class="btn btn-block" :class="auth.isAuthenticated ? 'btn-outline' : 'btn-primary'" @click="openMobileAccount">
              <LayoutDashboard v-if="auth.isAuthenticated" :size="18" :stroke-width="1.75" aria-hidden="true" />
              <UserRound v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
              {{ auth.isAuthenticated ? 'حساب کاربری من' : 'ورود / ثبت‌نام' }}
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
          </Motion>
        </Motion>
      </template>
    </AnimatePresence>
  </Teleport>
</template>

<style scoped>
.nav-indicator {
  transition:
    transform 380ms cubic-bezier(0.65, 0, 0.35, 1),
    width 380ms cubic-bezier(0.65, 0, 0.35, 1),
    opacity 200ms linear;
  will-change: transform, width;
}
</style>
