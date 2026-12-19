<script setup lang="ts">
import { Search, ShoppingCart, UserRound, Menu, X, LayoutDashboard, LogOut, Loader2, House, Package, Calculator, HardHat, Images, Info, Phone } from 'lucide-vue-next'
import type { Component } from 'vue'
import { AnimatePresence, Motion } from 'motion-v'
import type { PublicProduct } from '~/types/api'
import * as api from '~/services/api'
import { site } from '~/config/site'

const route = useRoute()
const auth = useAuthStore()
const cart = useCartStore()
const ui = useUiStore()

const search = ref('')
const searchOpen = ref(false)
const searchRoot = ref<HTMLElement | null>(null)
const searchInput = ref<HTMLInputElement | null>(null)
const catalog = ref<PublicProduct[]>([])
const catalogLoading = ref(false)
const catalogLoaded = ref(false)
const catalogError = ref(false)
const activeResult = ref(-1)
const mobileOpen = ref(false)
const mobileSearch = ref('')
const headerHidden = ref(false)
let hideTrigger: { kill: () => void } | null = null
const navRef = ref<HTMLElement | null>(null)
const indicator = ref({ left: 0, width: 0 })
const indicatorReady = ref(false)
const indicatorVisible = ref(false)

const activeNavIndex = computed(() => site.nav.findIndex((item) => isActive(item.to)))

// Icons for the mobile menu, keyed by nav route.
const navIcons: Record<string, Component> = {
  '/': House,
  '/products': Package,
  '/estimator': Calculator,
  '/specialists': HardHat,
  '/portfolio': Images,
  '/about': Info,
  '/contact': Phone,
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

watch(activeNavIndex, () => nextTick(measureIndicator))

const liveResults = computed(() => fuzzySearch(catalog.value, search.value, productSearchFields, 5))

function resultImage(p: PublicProduct) {
  const media = p.media.find((m) => m.is_primary) ?? p.media[0]
  return mediaUrl(media?.file_key, '/images/product_placeholder.webp')
}

async function ensureCatalog() {
  if (catalogLoaded.value || catalogLoading.value) return
  catalogLoading.value = true
  catalogError.value = false
  try {
    catalog.value = await api.getProducts()
    catalogLoaded.value = true
  } catch {
    catalogError.value = true
  } finally {
    catalogLoading.value = false
  }
}

function openSearch() {
  searchOpen.value = true
  void ensureCatalog()
  nextTick(() => searchInput.value?.focus())
}

function closeSearch() {
  searchOpen.value = false
  activeResult.value = -1
  search.value = ''
}

function onSearchIconClick() {
  if (searchOpen.value) searchInput.value?.focus()
  else openSearch()
}

function clearSearch() {
  search.value = ''
  activeResult.value = -1
  nextTick(() => searchInput.value?.focus())
}

function goToProduct(product: PublicProduct) {
  closeSearch()
  navigateTo(`/products/${product.slug}`)
}

function onSearchKeydown(e: KeyboardEvent) {
  const count = liveResults.value.length
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    if (!searchOpen.value) openSearch()
    if (count) activeResult.value = (activeResult.value + 1) % count
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    if (count) activeResult.value = activeResult.value <= 0 ? count - 1 : activeResult.value - 1
  } else if (e.key === 'Enter' && activeResult.value >= 0) {
    const product = liveResults.value[activeResult.value]
    if (product) {
      e.preventDefault()
      goToProduct(product)
    }
  } else if (e.key === 'Escape') {
    e.preventDefault()
    closeSearch()
    searchInput.value?.blur()
  }
}

function onDocumentPointerDown(e: MouseEvent) {
  if (!searchOpen.value) return
  const target = e.target as Node | null
  if (target && searchRoot.value?.contains(target)) return
  closeSearch()
}

function isActive(to: string) {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(`${to}/`)
}

function submitSearch() {
  const q = search.value.trim()
  closeSearch()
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
  if (e.key === 'Escape') {
    mobileOpen.value = false
    if (searchOpen.value) closeSearch()
  }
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

watch(search, () => {
  activeResult.value = -1
  if (searchOpen.value && search.value.trim()) void ensureCatalog()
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
  window.addEventListener('resize', measureIndicator)
  document.addEventListener('mousedown', onDocumentPointerDown)
  if (auth.isAuthenticated) void cart.fetchCart()
  nextTick(measureIndicator)
  void document.fonts?.ready.then(measureIndicator)
  void trackHeader()
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', measureIndicator)
  document.removeEventListener('mousedown', onDocumentPointerDown)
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
      src="/images/navbar_right.webp"
      alt=""
      aria-hidden="true"
      width="1600"
      height="400"
      class="pointer-events-none absolute inset-y-0 start-0 hidden h-full w-auto max-w-none select-none lg:block"
    />
    <img
      src="/images/navbar_left.webp"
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
    <div class="container-page relative z-10 flex h-[72px] items-center gap-3">
      <AppLogo variant="light" />

      <nav ref="navRef" aria-label="ناوبری اصلی" class="relative mx-auto hidden items-center gap-0.5 lg:flex xl:gap-1">
        <NuxtLink
          v-for="item in site.nav"
          :key="item.to"
          :to="item.to"
          data-nav-link
          class="relative rounded-md px-2 py-2 text-sm font-medium transition-colors xl:px-3"
          :class="isActive(item.to) ? 'text-white' : 'text-white/75 hover:text-white'"
          :aria-current="isActive(item.to) ? 'page' : undefined"
        >
          {{ item.label }}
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
        <form
          ref="searchRoot"
          class="relative hidden xl:block"
          role="search"
          @submit.prevent="submitSearch"
        >
          <div
            class="relative z-10 h-10 overflow-hidden rounded-lg border transition-[width,border-color,background-color] duration-300 ease-[var(--ease-brand)]"
            :class="
              searchOpen
                ? 'w-64 border-white/40 bg-white/15'
                : 'w-10 border-transparent bg-transparent hover:bg-white/10'
            "
          >
            <div class="flex h-full items-center">
              <button
                type="button"
                class="grid h-10 w-10 shrink-0 place-items-center rounded-lg text-white/80 transition-colors hover:text-white"
                :aria-label="searchOpen ? 'جست‌وجوی محصولات' : 'باز کردن جست‌وجو'"
                :aria-expanded="searchOpen"
                aria-controls="header-search-input"
                @click="onSearchIconClick"
              >
                <Search :size="18" :stroke-width="1.75" aria-hidden="true" />
              </button>
              <input
                id="header-search-input"
                ref="searchInput"
                v-model="search"
                type="search"
                placeholder="جست‌وجوی محصولات"
                aria-label="جست‌وجوی محصولات"
                autocomplete="off"
                role="combobox"
                aria-controls="header-search-panel"
                :aria-expanded="searchOpen && !!search.trim()"
                :aria-activedescendant="activeResult >= 0 ? `header-search-opt-${activeResult}` : undefined"
                :tabindex="searchOpen ? 0 : -1"
                class="search-input h-full min-w-0 flex-1 bg-transparent pe-1 text-sm text-white transition-opacity duration-200 placeholder:text-white/60 focus:outline-none"
                :class="searchOpen ? 'opacity-100' : 'pointer-events-none opacity-0'"
                @keydown="onSearchKeydown"
              />
              <button
                v-if="search"
                type="button"
                class="grid h-10 w-8 shrink-0 place-items-center text-white/60 transition-colors hover:text-white"
                aria-label="پاک کردن جست‌وجو"
                :tabindex="searchOpen ? 0 : -1"
                @click="clearSearch"
              >
                <X :size="15" :stroke-width="1.75" aria-hidden="true" />
              </button>
            </div>
          </div>

          <Transition name="t-pop">
            <div
              v-if="searchOpen && search.trim()"
              id="header-search-panel"
              class="absolute end-0 top-[calc(100%+0.5rem)] z-50 w-[22rem] max-w-[calc(100vw-2rem)] overflow-hidden rounded-xl border border-line bg-surface text-ink shadow-dropdown"
              role="listbox"
              aria-label="نتیجه‌های جست‌وجو"
            >
              <div v-if="catalogError" class="px-3.5 py-3 text-sm text-ink-2">دریافت محصولات ناموفق بود.</div>
              <div v-else-if="catalogLoading && !catalogLoaded" class="flex items-center gap-2 px-3.5 py-3 text-sm text-ink-2">
                <Loader2 :size="16" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
                در حال جست‌وجو…
              </div>
              <p v-else-if="!liveResults.length" class="px-3.5 py-3 text-sm text-ink-2">
                نتیجه‌ای برای «{{ search.trim() }}» پیدا نشد.
              </p>
              <div v-else class="dropdown-stagger" role="presentation">
                <NuxtLink
                  v-for="(product, index) in liveResults"
                  :id="`header-search-opt-${index}`"
                  :key="product.id"
                  :to="`/products/${product.slug}`"
                  role="option"
                  :aria-selected="index === activeResult"
                  :data-active="index === activeResult"
                  :style="{ '--i': String(index) }"
                  class="flex w-full items-center gap-3 border-b border-line px-3.5 py-2.5 text-start text-sm font-medium text-ink no-underline transition-colors duration-150 last:border-b-0"
                  :class="index === activeResult ? 'bg-brand-tint/70' : 'hover:bg-canvas'"
                  @mouseenter="activeResult = index"
                  @click="closeSearch"
                >
                  <span class="h-10 w-10 shrink-0 overflow-hidden rounded-lg border border-line bg-canvas">
                    <SmartImage
                      :src="resultImage(product)"
                      alt=""
                      :width="1600"
                      :height="1200"
                      loading="lazy"
                      fallback-src="/images/product_placeholder.webp"
                      img-class="h-full w-full object-cover"
                    />
                  </span>
                  <span class="min-w-0 flex-1 truncate">{{ product.name }}</span>
                  <span class="shrink-0 text-[11px] font-normal text-ink-3">{{ product.category?.name }}</span>
                </NuxtLink>
              </div>
            </div>
          </Transition>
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
          class="fixed inset-y-0 start-0 z-[60] flex w-[88%] max-w-sm flex-col bg-surface shadow-sheet lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="منوی ناوبری"
          :initial="{ x: '100%' }"
          :animate="{ x: 0 }"
          :exit="{ x: '100%' }"
          :transition="{ duration: 0.26, ease: [0.22, 1, 0.36, 1] }"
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
        </Motion>
      </template>
    </AnimatePresence>
  </Teleport>
</template>

<style scoped>
.search-input::-webkit-search-cancel-button,
.search-input::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
}
.nav-indicator {
  transition:
    transform 380ms cubic-bezier(0.65, 0, 0.35, 1),
    width 380ms cubic-bezier(0.65, 0, 0.35, 1),
    opacity 200ms linear;
  will-change: transform, width;
}
</style>
