<script setup lang="ts">
import {
  ClipboardCheck,
  ClipboardList,
  FileSpreadsheet,
  FolderTree,
  HardHat,
  Images,
  Inbox,
  LayoutDashboard,
  Loader2,
  LogOut,
  Package,
  ReceiptText,
  ScrollText,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Tags,
  UserCog,
  Wrench,
} from 'lucide-vue-next'

const auth = useAuthStore()
const ui = useUiStore()
const route = useRoute()
const { can, isAdmin } = useAdmin()

const groups = [
  {
    label: '',
    items: [{ to: '/admin', label: 'داشبورد', icon: LayoutDashboard, exact: true, perm: '' }],
  },
  {
    label: 'فروش',
    items: [
      { to: '/admin/quotes', label: 'استعلام قیمت', icon: ClipboardList, perm: 'quotes.respond' },
      { to: '/admin/orders', label: 'سفارش‌ها و پرداخت‌ها', icon: ReceiptText, perm: 'orders.view' },
    ],
  },
  {
    label: 'کاتالوگ',
    items: [
      { to: '/admin/catalog/products', label: 'محصولات', icon: Package, perm: 'catalog.manage' },
      { to: '/admin/catalog/categories', label: 'دسته‌بندی‌ها و ویژگی‌ها', icon: FolderTree, perm: 'catalog.manage' },
      { to: '/admin/catalog/imports', label: 'ورود گروهی محصولات', icon: FileSpreadsheet, perm: 'catalog.manage' },
    ],
  },
  {
    label: 'متخصصان',
    items: [
      { to: '/admin/specialists', label: 'متخصصان', icon: HardHat, perm: 'specialists.manage' },
      { to: '/admin/specialists/requests', label: 'درخواست‌های پروژه', icon: ClipboardCheck, perm: 'specialists.manage' },
      { to: '/admin/specialists/categories', label: 'دسته‌های تخصص', icon: Tags, perm: 'specialists.manage' },
    ],
  },
  {
    label: 'محتوا',
    items: [
      { to: '/admin/cms/portfolio', label: 'نمونه‌کارها', icon: Images, perm: 'cms.manage' },
      { to: '/admin/cms/services', label: 'خدمات', icon: Wrench, perm: 'cms.manage' },
      { to: '/admin/cms/leads', label: 'درخواست‌های خدمات', icon: Inbox, perm: 'cms.manage' },
    ],
  },
  {
    label: 'مدیریت',
    items: [
      { to: '/admin/access/roles', label: 'نقش‌ها و مجوزها', icon: ShieldCheck, perm: 'roles.manage' },
      { to: '/admin/access/staff', label: 'کارکنان', icon: UserCog, perm: 'staff.manage' },
      { to: '/admin/audit-logs', label: 'گزارش رخدادها', icon: ScrollText, perm: 'audit_logs.view' },
      { to: '/admin/settings', label: 'تنظیمات سیستم', icon: Settings, perm: 'specialists.manage' },
    ],
  },
]

const visibleGroups = computed(() =>
  groups
    .map((g) => ({ ...g, items: g.items.filter((item) => !item.perm || can(item.perm)) }))
    .filter((g) => g.items.length > 0),
)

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
  <div class="flex min-h-svh flex-col">
    <AppHeader />
    <main id="main" class="flex-1">
      <div class="container-page py-6 lg:py-8">
        <div v-if="!auth.loaded" class="flex items-center justify-center gap-2 py-24 text-sm text-ink-2">
          <Loader2 :size="18" :stroke-width="1.75" class="animate-spin" aria-hidden="true" />
          در حال بارگذاری
        </div>

        <div v-else-if="!auth.isAuthenticated" class="mx-auto max-w-md py-16 text-center">
          <span class="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-brand-tint text-brand">
            <ShieldCheck :size="26" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h1 class="mt-4 text-xl font-bold text-ink">برای ورود به پنل مدیریت وارد شوید</h1>
          <p class="mt-2 text-sm leading-7 text-ink-2">پنل مدیریت فقط برای کارکنان هنربتن با نقش و مجوز تعریف‌شده در دسترس است.</p>
          <button type="button" class="btn btn-primary mt-5" @click="ui.openAuth()">ورود با کد پیامکی</button>
        </div>

        <div v-else-if="!isAdmin" class="mx-auto max-w-md py-16 text-center">
          <span class="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-danger-bg text-danger">
            <ShieldAlert :size="26" :stroke-width="1.5" aria-hidden="true" />
          </span>
          <h1 class="mt-4 text-xl font-bold text-ink">دسترسی به پنل مدیریت ندارید</h1>
          <p class="mt-2 text-sm leading-7 text-ink-2">حساب کاربری شما نقش مدیریتی فعالی ندارد. برای دریافت دسترسی با مدیر سیستم تماس بگیرید.</p>
          <NuxtLink to="/account" class="btn btn-outline mt-5">بازگشت به حساب کاربری</NuxtLink>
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
                  <p class="text-xs text-ink-3">{{ auth.user?.role?.name ?? 'بدون نقش' }}</p>
                </div>
              </div>

              <nav aria-label="منوی پنل مدیریت" class="mt-4">
                <div v-for="group in visibleGroups" :key="group.label" class="mt-3 first:mt-0 lg:mt-4">
                  <p v-if="group.label" class="hidden px-3 pb-1 text-[11px] font-medium text-ink-3 lg:block">{{ group.label }}</p>
                  <ul class="flex flex-wrap gap-1.5 lg:flex-col lg:gap-1">
                    <li v-for="item in group.items" :key="item.to">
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
                </div>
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
