import type {
  CartItem,
  CartItemMutationResponse,
  CartResponse,
  CategoryFilter,
  CategoryTree,
  ContractPreview,
  ContractResponse,
  ContractSnapshot,
  DepositInitiationResponse,
  Notification,
  NotificationList,
  OrderDetail,
  OrderItem,
  OrderList,
  OTPRequestResponse,
  OTPVerifyResponse,
  PaymentHistory,
  PaymentRecord,
  PriceUpdate,
  ProjectRequest,
  PublicProduct,
  PublicSpecialistDetail,
  PublicSpecialistList,
  PublicTeamPortfolio,
  PublicTeamService,
  QuoteItemRead,
  QuoteRequest,
  SpecialistProposal,
  TeamServiceLead,
  UserProfile,
} from '~/types/api'
import { ApiError } from '~/services/errors'
import {
  isValidIranMobile,
  normalizePhoneInput,
  toEnDigits,
  toFaDigits,
  toE164,
} from '~/utils/format'
import { calcEffectiveQuantity } from '~/utils/quantity'
import {
  mockCategories,
  mockCategoryAttributes,
  mockProducts,
  mockSpecialistCategories,
  mockSpecialists,
  mockTeamPortfolio,
  mockTeamServices,
  type MockAttribute,
} from './data'

// ---------------------------------------------------------------------------
// Persistent mock state (SPA only, localStorage)
// ---------------------------------------------------------------------------

interface CartRow {
  id: string
  variant_id: string
  requested: number
  effective: number
  unit_price_snapshot: number | null
  quote_item_id: string | null
  is_quote: boolean
  added_at: string
}

interface MockGuest {
  full_name?: string
  phone_number?: string
}

interface MockQuote extends QuoteRequest {
  guest?: MockGuest
}

interface MockOrder extends OrderDetail {
  contract_snapshot?: ContractSnapshot
}

interface MockProjectRequest extends ProjectRequest {
  guest?: MockGuest
}

interface MockLead extends TeamServiceLead {
  guest?: MockGuest
}

interface MockDB {
  user: UserProfile | null
  cart: CartRow[]
  quotes: MockQuote[]
  orders: MockOrder[]
  requests: MockProjectRequest[]
  leads: MockLead[]
  notifications: Notification[]
  otp: { phone: string; code: string; expires_at: number; attempts: number } | null
  seq: number
}

const STORAGE_KEY = 'hb.mock.db.v1'
let memoryDb: MockDB | null = null

function emptyDb(): MockDB {
  return {
    user: null,
    cart: [],
    quotes: [],
    orders: [],
    requests: [],
    leads: [],
    notifications: [],
    otp: null,
    seq: 1000,
  }
}

function load(): MockDB {
  if (typeof localStorage === 'undefined') {
    memoryDb ??= emptyDb()
    return memoryDb
  }
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return emptyDb()
    const parsed = JSON.parse(raw) as Partial<MockDB>
    return { ...emptyDb(), ...parsed }
  } catch {
    return emptyDb()
  }
}

function save(db: MockDB) {
  if (typeof localStorage === 'undefined') {
    memoryDb = db
    return
  }
  localStorage.setItem(STORAGE_KEY, JSON.stringify(db))
}

function nowIso(): string {
  return new Date().toISOString()
}

function nextSeq(db: MockDB): number {
  db.seq += 1
  return db.seq
}

function rid(prefix: string): string {
  return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
}

function escapeHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

// ---------------------------------------------------------------------------
// Lookups
// ---------------------------------------------------------------------------

function findVariant(variantId: string): { product: PublicProduct; variant: PublicProduct['variants'][number] } | null {
  for (const product of mockProducts) {
    const variant = product.variants.find((v) => v.id === variantId)
    if (variant) return { product, variant }
  }
  return null
}

function findProduct(slug: string): PublicProduct | undefined {
  return mockProducts.find((p) => p.slug === slug)
}

function flattenCategories(nodes: CategoryTree[] = mockCategories): CategoryTree[] {
  return nodes.flatMap((n) => [n, ...flattenCategories(n.children)])
}

function findCategory(slug: string): CategoryTree | undefined {
  return flattenCategories().find((c) => c.slug === slug)
}

function descendantSlugs(slug: string): string[] {
  const node = findCategory(slug)
  if (!node) return [slug]
  return [node.slug, ...node.children.flatMap((c) => descendantSlugs(c.slug))]
}

/** Chain from root to the category (inclusive) for a category slug. */
function categoryChain(slug: string): CategoryTree[] {
  const chain: CategoryTree[] = []
  const walk = (nodes: CategoryTree[], trail: CategoryTree[]): boolean => {
    for (const n of nodes) {
      const next = [...trail, n]
      if (n.slug === slug) {
        chain.push(...next)
        return true
      }
      if (walk(n.children, next)) return true
    }
    return false
  }
  walk(mockCategories, [])
  return chain
}

function attributesFor(slug: string): MockAttribute[] {
  const target = findCategory(slug)
  if (!target) return []
  // The category's own leaf attributes + those of its children (for parent category filters).
  const slugs = [slug, ...descendantSlugs(slug)]
  const seen = new Set<string>()
  const out: MockAttribute[] = []
  for (const s of slugs) {
    for (const a of mockCategoryAttributes[s] ?? []) {
      if (seen.has(a.code)) continue
      seen.add(a.code)
      out.push(a)
    }
  }
  return out
}

function specLabel(code: string): string {
  for (const defs of Object.values(mockCategoryAttributes)) {
    const found = defs.find((d) => d.code === code)
    if (found) return found.unit_label ? `${found.name} (${found.unit_label})` : found.name
  }
  return code
}

function flattenSpecialistCategories(nodes = mockSpecialistCategories): typeof mockSpecialistCategories {
  return nodes.flatMap((n) => [n, ...flattenSpecialistCategories(n.children as typeof mockSpecialistCategories)])
}

function specialistCategorySlugs(slug: string): string[] {
  const all = flattenSpecialistCategories()
  const node = all.find((c) => c.slug === slug)
  if (!node) return [slug]
  const out: string[] = [node.slug]
  const walk = (children: typeof mockSpecialistCategories) => {
    for (const c of children) {
      out.push(c.slug)
      walk(c.children as typeof mockSpecialistCategories)
    }
  }
  walk(node.children as typeof mockSpecialistCategories)
  return out
}

// ---------------------------------------------------------------------------
// Notifications & auth helpers
// ---------------------------------------------------------------------------

function pushNotification(db: MockDB, title: string, message: string, payload: Record<string, unknown> = {}) {
  db.notifications.unshift({
    id: rid('ntf'),
    title,
    message,
    payload,
    is_read: false,
    created_at: nowIso(),
  })
  db.notifications = db.notifications.slice(0, 50)
}

function requireUser(db: MockDB): UserProfile {
  if (!db.user) throw new ApiError(401, 'AUTHENTICATION_FAILED', 'برای ادامه ابتدا وارد حساب کاربری شوید.')
  return db.user
}

function guestFromBody(body: Record<string, unknown>): MockGuest {
  const full_name = typeof body.full_name === 'string' ? body.full_name.trim() : undefined
  const rawPhone = typeof body.phone_number === 'string' ? body.phone_number.trim() : undefined
  return { full_name, phone_number: rawPhone ? toE164(rawPhone) : undefined }
}

// ---------------------------------------------------------------------------
// Catalog
// ---------------------------------------------------------------------------

function productQuery(query: Record<string, string | undefined>): PublicProduct[] {
  let items = [...mockProducts]
  const category = query.category
  if (category) {
    const slugs = descendantSlugs(category)
    items = items.filter((p) => slugs.includes(p.category.slug))
  }
  if (query.pricing_type === 'FIXED' || query.pricing_type === 'QUOTE') {
    items = items.filter((p) => p.variants.some((v) => v.pricing_type === query.pricing_type))
  }
  if (query.search) {
    const q = query.search.trim().toLowerCase()
    items = items.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        p.variants.some((v) => v.sku.toLowerCase().includes(q) || v.variant_name.toLowerCase().includes(q)),
    )
  }
  for (const [key, value] of Object.entries(query)) {
    if (!key.startsWith('attr_') || value === undefined || value === '') continue
    const code = key.slice(5)
    items = items.filter((p) => {
      const spec = p.specifications[code]
      if (spec === undefined) return false
      if (typeof spec === 'boolean') return String(spec) === value.toLowerCase()
      return String(spec) === value
    })
  }
  return items
}

function categoryFilters(slug: string): CategoryFilter[] {
  const category = findCategory(slug)
  if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی پیدا نشد.')
  const slugs = descendantSlugs(slug)
  const products = mockProducts.filter((p) => slugs.includes(p.category.slug))
  return attributesFor(slug)
    .filter((a) => a.filterable !== false)
    .map((a) => {
      const distinct = Array.from(new Set(products.map((p) => p.specifications[a.code]).filter((v) => v !== undefined)))
      return {
        code: a.code,
        name: a.name,
        data_type: a.data_type,
        unit_label: a.unit_label ?? null,
        options: a.options ?? null,
        values: distinct.length ? distinct : (a.options ?? []),
      }
    })
}

// ---------------------------------------------------------------------------
// Cart & quotes
// ---------------------------------------------------------------------------

function recomputeQuoteStatus(quote: QuoteRequest) {
  const statuses = quote.items.map((i) => i.status)
  if (statuses.length && statuses.every((s) => s === 'EXPIRED')) quote.status = 'EXPIRED'
  else if (statuses.length && statuses.every((s) => ['ACCEPTED', 'REJECTED', 'EXPIRED'].includes(s))) quote.status = 'CLOSED'
  else if (statuses.every((s) => s !== 'PENDING')) quote.status = 'ANSWERED'
  else if (statuses.some((s) => s !== 'PENDING')) quote.status = 'PARTIALLY_ANSWERED'
  else quote.status = 'PENDING'
  quote.updated_at = nowIso()
}

function expireQuotes(db: MockDB) {
  const now = Date.now()
  for (const quote of db.quotes) {
    let changed = false
    for (const item of quote.items) {
      if ((item.status === 'QUOTED' || item.status === 'ACCEPTED') && item.expires_at && new Date(item.expires_at).getTime() <= now) {
        item.status = 'EXPIRED'
        changed = true
      }
    }
    if (changed) recomputeQuoteStatus(quote)
  }
}

function findQuoteItem(db: MockDB, quoteItemId: string): { quote: MockQuote; item: QuoteItemRead } | null {
  for (const quote of db.quotes) {
    const item = quote.items.find((i) => i.id === quoteItemId)
    if (item) return { quote, item }
  }
  return null
}

function buildCartItem(db: MockDB, row: CartRow): CartItem | null {
  const fv = findVariant(row.variant_id)
  if (!fv) return null
  const { product, variant } = fv
  const quoteHit = row.quote_item_id ? findQuoteItem(db, row.quote_item_id) : null
  const quoteItem = quoteHit?.item ?? null
  const isQuote = row.is_quote || variant.pricing_type === 'QUOTE'
  const quoteStatus = quoteItem?.status ?? null
  const unitPrice = !isQuote
    ? row.unit_price_snapshot ?? variant.fixed_price
    : quoteStatus === 'ACCEPTED'
      ? quoteItem?.quoted_unit_price ?? null
      : null
  const lineTotal = unitPrice != null && (!isQuote || quoteStatus === 'ACCEPTED') ? Math.round(row.effective * unitPrice) : null
  return {
    id: row.id,
    variant_id: row.variant_id,
    product_name: product.name,
    variant_name: variant.variant_name,
    sku: variant.sku,
    sales_unit: variant.sales_unit,
    pricing_type: variant.pricing_type,
    requested_quantity: String(row.requested),
    effective_quantity: String(row.effective),
    unit_price_snapshot: unitPrice,
    quote_item_id: row.quote_item_id,
    quote_status: quoteStatus,
    quote_expires_at: quoteItem?.expires_at ?? null,
    is_quote: isQuote,
    line_total: lineTotal,
  }
}

function buildCart(db: MockDB): CartResponse {
  expireQuotes(db)
  const updated: PriceUpdate[] = []
  for (const row of db.cart) {
    if (row.is_quote) continue
    const fv = findVariant(row.variant_id)
    if (!fv || fv.variant.pricing_type !== 'FIXED' || fv.variant.fixed_price == null) continue
    if (row.unit_price_snapshot !== fv.variant.fixed_price) {
      updated.push({
        item_id: row.id,
        sku: fv.variant.sku,
        variant_name: `${fv.product.name} — ${fv.variant.variant_name}`,
        old_price: row.unit_price_snapshot ?? 0,
        new_price: fv.variant.fixed_price,
      })
      row.unit_price_snapshot = fv.variant.fixed_price
    }
  }

  const items = db.cart.map((r) => buildCartItem(db, r)).filter((x): x is CartItem => x !== null)
  const blockers: string[] = []
  if (items.length === 0) blockers.push('سبد خرید شما خالی است.')
  for (const item of items) {
    if (!item.is_quote) continue
    const label = `«${item.product_name}»`
    if (item.quote_status === 'PENDING') {
      blockers.push(`${label} هنوز قیمت‌گذاری نشده است؛ تا پاسخ استعلام صبر کنید یا آن را از سبد حذف کنید.`)
    } else if (item.quote_status === 'QUOTED') {
      blockers.push(`قیمت ${label} اعلام شده اما هنوز تأیید نشده است؛ در صفحه استعلام‌ها آن را بپذیرید یا از سبد حذف کنید.`)
    } else if (item.quote_status === 'EXPIRED') {
      blockers.push(`اعتبار قیمت ${label} به پایان رسیده است؛ آن را از سبد حذف کنید یا استعلام جدید ثبت کنید.`)
    } else if (item.quote_status === 'REJECTED') {
      blockers.push(`${label} رد شده است؛ آن را از سبد حذف کنید.`)
    }
  }
  const subtotal = items.reduce((sum, i) => sum + (i.line_total ?? 0), 0)

  return {
    items,
    price_updated: updated.length > 0,
    updated_items: updated,
    can_checkout: blockers.length === 0,
    checkout_blockers: blockers,
    items_subtotal: subtotal,
  }
}

function validateQuantity(variant: PublicProduct['variants'][number], requested: number) {
  if (!Number.isFinite(requested) || requested <= 0) {
    throw new ApiError(400, 'VALIDATION_ERROR', 'مقدار واردشده باید بزرگ‌تر از صفر باشد.', { quantity: ['مقدار نامعتبر است.'] })
  }
  if (!variant.allow_decimal_quantity && !Number.isInteger(requested)) {
    throw new ApiError(400, 'VALIDATION_ERROR', `سفارش «${variant.sales_unit}» فقط به‌صورت عدد صحیح امکان‌پذیر است.`, {
      quantity: ['مقدار باید عدد صحیح باشد.'],
    })
  }
  const step = Number(variant.package_step) || 1
  const moq = variant.min_order_quantity ? Number(variant.min_order_quantity) : null
  return calcEffectiveQuantity(requested, moq, step)
}

// ---------------------------------------------------------------------------
// Orders & contracts
// ---------------------------------------------------------------------------

function orderWarnings(order: OrderDetail): string[] {
  const now = Date.now()
  return order.items
    .filter((i) => i.pricing_source === 'QUOTE' && i.quote_expires_at && new Date(i.quote_expires_at).getTime() <= now)
    .map(
      (i) =>
        `اعتبار قیمت «${i.product_name_snapshot}» به پایان رسیده است؛ برای ادامه آن را حذف کنید یا استعلام جدید ثبت کنید.`,
    )
}

function presentOrder(order: MockOrder): OrderDetail {
  const warnings = orderWarnings(order)
  const { contract_snapshot: _snapshot, ...rest } = order
  return {
    ...rest,
    quote_expiration_warnings: warnings,
    quote_locked_for_deposit:
      warnings.length > 0 && (order.status === 'AWAITING_CONTRACT_ACCEPTANCE' || order.status === 'AWAITING_DEPOSIT_PAYMENT'),
  }
}

function orderToListItem(order: MockOrder): OrderList {
  return {
    id: order.id,
    order_number: order.order_number,
    status: order.status,
    shipping_method: order.shipping_method,
    shipping_cost: order.shipping_cost,
    items_subtotal: order.items_subtotal,
    total_amount: order.total_amount,
    deposit_amount: order.deposit_amount,
    paid_amount: order.paid_amount,
    remaining_balance: order.remaining_balance,
    created_at: order.created_at,
    updated_at: order.updated_at,
  }
}

function recalcOrder(order: MockOrder) {
  order.items_subtotal = order.items.reduce((s, i) => s + i.line_total, 0)
  order.total_amount = order.items_subtotal + order.shipping_cost
  order.deposit_amount = Math.round((order.total_amount * 5) / 100)
  order.remaining_balance = order.total_amount - order.paid_amount
  order.updated_at = nowIso()
}

function findOrder(db: MockDB, orderNumber: string): MockOrder {
  const order = db.orders.find((o) => o.order_number === orderNumber)
  if (!order) throw new ApiError(404, 'NOT_FOUND', 'سفارش مورد نظر پیدا نشد.')
  return order
}

function buildContractData(db: MockDB, order: MockOrder) {
  const items = order.items.map((i) => ({
    name: i.product_name_snapshot,
    variant: i.variant_name_snapshot,
    sku: i.sku_snapshot,
    quantity: Number(i.quantity),
    unit: i.sales_unit_snapshot,
    unit_price: i.unit_price,
    line_total: i.line_total,
  }))
  return {
    order_number: order.order_number,
    customer_name: db.user?.full_name ?? '',
    national_id: db.user?.national_id ?? '',
    phone: db.user?.phone_number ?? '',
    company_name: db.user?.company_name ?? '',
    date: new Date().toISOString(),
    items,
    items_subtotal: order.items_subtotal,
    shipping_cost: order.shipping_cost,
    shipping_note: order.shipping_note,
    shipping_method: order.shipping_method,
    shipping_address: order.shipping_address,
    total_amount: order.total_amount,
    deposit_amount: order.deposit_amount,
    paid_amount: order.paid_amount,
    remaining_balance: order.remaining_balance,
  }
}

function renderContractHtml(data: ReturnType<typeof buildContractData>): string {
  const rows = data.items
    .map(
      (i) => `<tr>
        <td>${escapeHtml(i.name)}${i.variant && i.variant !== 'پیش‌فرض' ? ` — ${escapeHtml(i.variant)}` : ''}<br><small>کد کالا: ${escapeHtml(i.sku)}</small></td>
        <td>${escapeHtml(i.quantity)} ${escapeHtml(i.unit)}</td>
        <td>${escapeHtml(toFaDigits(i.unit_price.toLocaleString('en-US')))} تومان</td>
        <td>${escapeHtml(toFaDigits(i.line_total.toLocaleString('en-US')))} تومان</td>
      </tr>`,
    )
    .join('')
  const address = data.shipping_address
    ? [data.shipping_address.Province, data.shipping_address.City, data.shipping_address.Street, data.shipping_address.PostalCode]
        .filter(Boolean)
        .map(escapeHtml)
        .join('، ')
    : ''
  const delivery =
    data.shipping_method === 'CUSTOMER_PICKUP'
      ? 'تحویل حضوری در محل مجموعه (زنجان، قیدار)'
      : `ارسال با باربری به نشانی: ${address}${data.shipping_note ? ` — ${escapeHtml(data.shipping_note)}` : ''}`
  return `<article>
    <h1>قرارداد فروش مصالح ساختمانی — هنربتن</h1>
    <p>شماره سفارش: <strong>${escapeHtml(data.order_number)}</strong> — تاریخ تنظیم: ${escapeHtml(toFaDigits(new Intl.DateTimeFormat('fa-IR-u-ca-persian', { year: 'numeric', month: 'long', day: 'numeric' }).format(new Date(data.date))))}</p>
    <h2>مشخصات خریدار</h2>
    <p>نام و نام خانوادگی: <strong>${escapeHtml(data.customer_name)}</strong>${data.national_id ? ` — کد ملی: <strong>${escapeHtml(toFaDigits(data.national_id))}</strong>` : ''} — شماره تماس: <strong dir="ltr">${escapeHtml(toFaDigits(data.phone))}</strong>${data.company_name ? ` — شرکت: ${escapeHtml(data.company_name)}` : ''}</p>
    <h2>اقلام سفارش</h2>
    <table>
      <thead><tr><th>شرح کالا</th><th>مقدار</th><th>قیمت واحد</th><th>جمع</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <h2>شرایط مالی و تحویل</h2>
    <p>جمع اقلام: <strong>${escapeHtml(toFaDigits(data.items_subtotal.toLocaleString('en-US')))} تومان</strong> — هزینه حمل: <strong>${escapeHtml(toFaDigits(data.shipping_cost.toLocaleString('en-US')))} تومان</strong></p>
    <p>مبلغ کل قرارداد: <strong>${escapeHtml(toFaDigits(data.total_amount.toLocaleString('en-US')))} تومان</strong></p>
    <p>پیش‌پرداخت آنلاین (۵٪ مبلغ قرارداد): <strong>${escapeHtml(toFaDigits(data.deposit_amount.toLocaleString('en-US')))} تومان</strong> — مانده پس از پیش‌پرداخت: <strong>${escapeHtml(toFaDigits(data.remaining_balance.toLocaleString('en-US')))} تومان</strong></p>
    <p>روش تحویل: ${delivery}</p>
    <p>هزینه حمل مصالح سنگین به‌صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌شود. تسویه مانده قرارداد به‌صورت آفلاین (نقدی، چک یا حواله) و با هماهنگی واحد مالی هنربتن انجام می‌گیرد.</p>
    <p>با تأیید این قرارداد، خریدار شرایط فوق را می‌پذیرد. نسخه ثابت این سند به‌عنوان مرجع توافق طرفین نگهداری می‌شود و اصلاحات بعدی سفارش، این سند را تغییر نمی‌دهد.</p>
  </article>`
}

function buildContractPreview(db: MockDB, order: MockOrder): ContractPreview {
  const data = buildContractData(db, order)
  return { order_number: order.order_number, html: renderContractHtml(data), contract_data: data }
}

// ---------------------------------------------------------------------------
// Static list handlers
// ---------------------------------------------------------------------------

function specialistDetail(slugOrId: string): PublicSpecialistDetail {
  const found = mockSpecialists.find((s) => s.slug === slugOrId || s.id === slugOrId)
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
  return found
}

function publicSpecialistList(s: PublicSpecialistDetail): PublicSpecialistList {
  const { resume_summary: _r, portfolio_items: _p, ...rest } = s
  return rest
}

function projectRequestView(r: MockProjectRequest): ProjectRequest {
  const { guest: _g, ...rest } = r
  return rest
}

// ---------------------------------------------------------------------------
// Route handling
// ---------------------------------------------------------------------------

export interface MockRequestOptions {
  body?: unknown
  query?: Record<string, string | undefined>
  headers?: Record<string, string>
}

type RouteParams = [string, ...string[]]
type Handler = (ctx: { params: RouteParams; body: any; query: Record<string, string | undefined>; headers?: Record<string, string> }) => unknown

interface Route {
  method: string
  pattern: RegExp
  handler: Handler
}

const routes: Route[] = [
  // ----- auth & profile -----
  {
    method: 'POST',
    pattern: /^\/auth\/otp\/request\/$/,
    handler: ({ body }) => {
      const rawPhone = String(body?.phone_number ?? '')
      if (!isValidIranMobile(rawPhone)) {
        throw new ApiError(400, 'VALIDATION_ERROR', 'شماره موبایل معتبر نیست. نمونه درست: ۰۹۱۲۱۲۳۴۵۶۷', { phone_number: ['شماره موبایل نامعتبر است.'] })
      }
      const db = load()
      const phone = toE164(rawPhone)
      db.otp = { phone, code: '12345', expires_at: Date.now() + 120_000, attempts: 0 }
      save(db)
      return { message: 'کد تأیید به شماره شما پیامک شد.', expires_in: 120, resend_after: 120 } satisfies OTPRequestResponse
    },
  },
  {
    method: 'POST',
    pattern: /^\/auth\/otp\/verify\/$/,
    handler: ({ body }) => {
      const db = load()
      const phone = toE164(String(body?.phone_number ?? ''))
      const code = toEnDigits(String(body?.code ?? '')).trim()
      if (!db.otp || db.otp.phone !== phone) {
        throw new ApiError(400, 'INVALID_OTP', 'کد تأیید منقضی شده است. لطفاً کد جدید دریافت کنید.', { remaining_attempts: 5 })
      }
      if (Date.now() > db.otp.expires_at) {
        db.otp = null
        save(db)
        throw new ApiError(400, 'INVALID_OTP', 'کد تأیید منقضی شده است. لطفاً کد جدید دریافت کنید.', { remaining_attempts: 5 })
      }
      if (code !== db.otp.code) {
        db.otp.attempts += 1
        const remaining = Math.max(0, 5 - db.otp.attempts)
        if (remaining === 0) {
          db.otp = null
          save(db)
          throw new ApiError(400, 'INVALID_OTP', 'کد تأیید نامعتبر است. لطفاً کد جدید دریافت کنید.', { remaining_attempts: 0 })
        }
        save(db)
        throw new ApiError(400, 'INVALID_OTP', `کد تأیید نادرست است. ${toFaDigits(remaining)} تلاش باقی مانده است.`, { remaining_attempts: remaining })
      }
      db.otp = null
      if (!db.user || db.user.phone_number !== phone) {
        db.user = {
          id: rid('usr'),
          phone_number: phone,
          full_name: null,
          national_id: null,
          company_name: null,
          is_active: true,
          is_staff: false,
          role: null,
          permissions: [],
          date_joined: nowIso(),
        }
      }
      save(db)
      const response: OTPVerifyResponse = {
        access: `mock-access-${rid('tok')}`,
        refresh: `mock-refresh-${rid('tok')}`,
        user: db.user,
      }
      return response
    },
  },
  {
    method: 'GET',
    pattern: /^\/me\/$/,
    handler: () => requireUser(load()),
  },
  {
    method: 'PATCH',
    pattern: /^\/me\/$/,
    handler: ({ body }) => {
      const db = load()
      const user = requireUser(db)
      if (typeof body?.full_name === 'string') {
        const name = body.full_name.trim()
        if (name.length > 150) throw new ApiError(400, 'VALIDATION_ERROR', 'نام طولانی‌تر از حد مجاز است.', { full_name: ['حداکثر ۱۵۰ نویسه'] })
        user.full_name = name || null
      }
      if (typeof body?.national_id === 'string') {
        const nid = toEnDigits(body.national_id).trim()
        if (nid && !/^\d{10}$/.test(nid)) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'کد ملی باید ۱۰ رقم باشد.', { national_id: ['کد ملی باید ۱۰ رقم باشد.'] })
        }
        user.national_id = nid || null
      }
      if (typeof body?.company_name === 'string') {
        const company = body.company_name.trim()
        if (company.length > 150) throw new ApiError(400, 'VALIDATION_ERROR', 'نام شرکت طولانی‌تر از حد مجاز است.', { company_name: ['حداکثر ۱۵۰ نویسه'] })
        user.company_name = company || null
      }
      save(db)
      return user
    },
  },
  {
    method: 'GET',
    pattern: /^\/me\/notifications\/$/,
    handler: () => {
      const db = load()
      requireUser(db)
      const results = [...db.notifications].sort((a, b) => b.created_at.localeCompare(a.created_at))
      return { unread_count: results.filter((n) => !n.is_read).length, results } satisfies NotificationList
    },
  },
  {
    method: 'POST',
    pattern: /^\/me\/notifications\/mark-read\/$/,
    handler: ({ body }) => {
      const db = load()
      requireUser(db)
      const ids: string[] = Array.isArray(body?.notification_ids) ? body.notification_ids : []
      for (const n of db.notifications) {
        if (body?.mark_all || ids.includes(n.id)) n.is_read = true
      }
      save(db)
      return { updated: db.notifications.filter((n) => n.is_read).length }
    },
  },

  // ----- catalog -----
  { method: 'GET', pattern: /^\/catalog\/categories\/$/, handler: () => mockCategories },
  {
    method: 'GET',
    pattern: /^\/catalog\/categories\/([^/]+)\/filters\/$/,
    handler: ({ params }) => categoryFilters(decodeURIComponent(params[0])),
  },
  {
    method: 'GET',
    pattern: /^\/catalog\/products\/$/,
    handler: ({ query }) => productQuery(query),
  },
  {
    method: 'GET',
    pattern: /^\/catalog\/products\/([^/]+)\/$/,
    handler: ({ params }) => {
      const product = findProduct(decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      return product
    },
  },

  // ----- cart -----
  {
    method: 'GET',
    pattern: /^\/cart\/$/,
    handler: () => {
      const db = load()
      requireUser(db)
      const cart = buildCart(db)
      save(db)
      return cart
    },
  },
  {
    method: 'POST',
    pattern: /^\/cart\/items\/$/,
    handler: ({ body }) => {
      const db = load()
      requireUser(db)
      const fv = findVariant(String(body?.variant_id ?? ''))
      if (!fv) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      if (fv.variant.pricing_type !== 'FIXED') {
        throw new ApiError(400, 'VALIDATION_ERROR', 'این محصول قیمت ثابت ندارد؛ برای دریافت قیمت، درخواست استعلام ثبت کنید.')
      }
      const requested = Number(body?.quantity)
      const result = validateQuantity(fv.variant, requested)
      let row = db.cart.find((r) => !r.is_quote && r.variant_id === fv.variant.id)
      if (row) {
        row.requested = requested
        row.effective = result.effective
        row.unit_price_snapshot = fv.variant.fixed_price
      } else {
        row = {
          id: rid('cit'),
          variant_id: fv.variant.id,
          requested,
          effective: result.effective,
          unit_price_snapshot: fv.variant.fixed_price,
          quote_item_id: null,
          is_quote: false,
          added_at: nowIso(),
        }
        db.cart.push(row)
      }
      const item = buildCartItem(db, row)!
      save(db)
      return { item, was_rounded: result.wasRounded, effective_quantity: String(result.effective) } satisfies CartItemMutationResponse
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/cart\/items\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireUser(db)
      const row = db.cart.find((r) => r.id === decodeURIComponent(params[0]))
      if (!row) throw new ApiError(404, 'NOT_FOUND', 'قلم سبد خرید پیدا نشد.')
      if (row.is_quote) throw new ApiError(400, 'VALIDATION_ERROR', 'مقدار اقلام استعلامی از این صفحه قابل تغییر نیست.')
      const fv = findVariant(row.variant_id)
      if (!fv) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      const requested = Number(body?.quantity)
      const result = validateQuantity(fv.variant, requested)
      row.requested = requested
      row.effective = result.effective
      row.unit_price_snapshot = fv.variant.fixed_price
      const item = buildCartItem(db, row)!
      save(db)
      return { item, was_rounded: result.wasRounded, effective_quantity: String(result.effective) } satisfies CartItemMutationResponse
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/cart\/items\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      const id = decodeURIComponent(params[0])
      const index = db.cart.findIndex((r) => r.id === id)
      if (index === -1) throw new ApiError(404, 'NOT_FOUND', 'قلم سبد خرید پیدا نشد.')
      db.cart.splice(index, 1)
      save(db)
      return null
    },
  },

  // ----- quotes -----
  {
    method: 'POST',
    pattern: /^\/quotes\/$/,
    handler: ({ body }) => {
      const db = load()
      const items: { variant_id: string; quantity: unknown }[] = Array.isArray(body?.items) ? body.items : []
      if (items.length === 0) throw new ApiError(400, 'VALIDATION_ERROR', 'حداقل یک محصول برای استعلام انتخاب کنید.')
      const guest = guestFromBody(body ?? {})
      if (!db.user) {
        if (!guest.full_name || guest.full_name.length < 2) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'نام و نام خانوادگی را وارد کنید.', { full_name: ['نام را وارد کنید.'] })
        }
        if (!guest.phone_number || !isValidIranMobile(guest.phone_number)) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'شماره موبایل معتبر وارد کنید.', { phone_number: ['شماره موبایل نامعتبر است.'] })
        }
      }
      const created = [] as QuoteRequest['items']
      const seen = new Set<string>()
      for (const entry of items) {
        const fv = findVariant(String(entry.variant_id ?? ''))
        if (!fv) throw new ApiError(400, 'VALIDATION_ERROR', 'یکی از محصولات انتخاب‌شده پیدا نشد.')
        if (fv.variant.pricing_type !== 'QUOTE') {
          throw new ApiError(400, 'VALIDATION_ERROR', `«${fv.product.name}» قیمت ثابت دارد و از طریق سبد خرید قابل ثبت است.`)
        }
        if (seen.has(fv.variant.id)) continue
        seen.add(fv.variant.id)
        const requested = Number(entry.quantity)
        const result = validateQuantity(fv.variant, requested)
        created.push({
          id: rid('qit'),
          quote_request_id: '',
          variant_id: fv.variant.id,
          product_name: fv.product.name,
          variant_name: fv.variant.variant_name,
          sku: fv.variant.sku,
          sales_unit: fv.variant.sales_unit,
          pricing_type: 'QUOTE',
          quantity: String(result.effective),
          status: 'PENDING',
          quoted_unit_price: null,
          admin_note: null,
          quoted_by: null,
          quoted_at: null,
          expires_at: null,
          quote_request_status: 'PENDING',
        })
      }
      const quoteId = rid('qte')
      const now = nowIso()
      const quote: MockQuote = {
        id: quoteId,
        tracking_code: `QR-${nextSeq(db)}`,
        status: 'PENDING',
        customer_note: typeof body?.customer_note === 'string' && body.customer_note.trim() ? body.customer_note.trim() : null,
        items: created.map((i) => ({ ...i, quote_request_id: quoteId })),
        created_at: now,
        updated_at: now,
        guest: db.user ? undefined : guest,
      }
      db.quotes.unshift(quote)
      save(db)
      const { guest: _g, ...view } = quote
      return view
    },
  },
  {
    method: 'GET',
    pattern: /^\/quotes\/$/,
    handler: () => {
      const db = load()
      expireQuotes(db)
      save(db)
      return db.quotes.map(({ guest: _g, ...q }) => q)
    },
  },
  {
    method: 'GET',
    pattern: /^\/quotes\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      expireQuotes(db)
      save(db)
      const id = decodeURIComponent(params[0])
      const quote = db.quotes.find((q) => q.id === id)
      if (!quote) throw new ApiError(404, 'NOT_FOUND', 'درخواست استعلام پیدا نشد.')
      const { guest: _g, ...view } = quote
      return view
    },
  },
  {
    method: 'POST',
    pattern: /^\/quotes\/([^/]+)\/items\/([^/]+)\/decide\/$/,
    handler: ({ params, body }) => {
      const db = load()
      expireQuotes(db)
      const quote = db.quotes.find((q) => q.id === decodeURIComponent(params[0]))
      if (!quote) throw new ApiError(404, 'NOT_FOUND', 'درخواست استعلام پیدا نشد.')
      const item = quote.items.find((i) => i.id === decodeURIComponent(params[1] ?? ''))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'قلم استعلام پیدا نشد.')
      const decision = body?.decision
      if (decision !== 'ACCEPT' && decision !== 'REJECT') {
        throw new ApiError(400, 'VALIDATION_ERROR', 'تصمیم باید ACCEPT یا REJECT باشد.')
      }
      if (item.status !== 'QUOTED') {
        if (item.status === 'EXPIRED') throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'اعتبار این قیمت به پایان رسیده است.')
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'برای این قلم هنوز قیمتی اعلام نشده یا قبلاً تصمیم‌گیری شده است.')
      }
      if (decision === 'REJECT') {
        item.status = 'REJECTED'
        db.cart = db.cart.filter((r) => r.quote_item_id !== item.id)
      } else {
        if (item.expires_at && new Date(item.expires_at).getTime() <= Date.now()) {
          item.status = 'EXPIRED'
          recomputeQuoteStatus(quote)
          save(db)
          throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'اعتبار این قیمت به پایان رسیده است.')
        }
        const fv = findVariant(item.variant_id)
        if (!fv) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
        item.status = 'ACCEPTED'
        const requested = Number(item.quantity)
        const step = Number(fv.variant.package_step) || 1
        const moq = fv.variant.min_order_quantity ? Number(fv.variant.min_order_quantity) : null
        const result = calcEffectiveQuantity(requested, moq, step)
        let row = db.cart.find((r) => r.quote_item_id === item.id)
        if (row) {
          row.requested = requested
          row.effective = result.effective
        } else {
          row = {
            id: rid('cit'),
            variant_id: item.variant_id,
            requested,
            effective: result.effective,
            unit_price_snapshot: item.quoted_unit_price,
            quote_item_id: item.id,
            is_quote: true,
            added_at: nowIso(),
          }
          db.cart.push(row)
        }
      }
      recomputeQuoteStatus(quote)
      for (const i of quote.items) i.quote_request_status = quote.status
      save(db)
      return item
    },
  },
  {
    // mock-only: simulate the admin pricing response so the full quote → cart flow is testable
    method: 'POST',
    pattern: /^\/mock\/quotes\/([^/]+)\/respond\/$/,
    handler: ({ params, body }) => {
      const db = load()
      const quote = db.quotes.find((q) => q.id === decodeURIComponent(params[0]))
      if (!quote) throw new ApiError(404, 'NOT_FOUND', 'درخواست استعلام پیدا نشد.')
      const entries: { item_id: string; quoted_unit_price: number | string; validity_hours?: number }[] = Array.isArray(body?.items)
        ? body.items
        : []
      const validityDefault = Math.max(1, Math.min(720, Number(body?.validity_hours) || 48))
      const now = Date.now()
      for (const entry of entries) {
        const item = quote.items.find((i) => i.id === entry.item_id)
        if (!item || item.status !== 'PENDING') continue
        const price = Math.round(Number(entry.quoted_unit_price))
        if (!Number.isFinite(price) || price <= 0) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'قیمت اعلام‌شده باید عددی مثبت باشد.')
        }
        const hours = Math.max(1, Math.min(720, Number(entry.validity_hours) || validityDefault))
        item.status = 'QUOTED'
        item.quoted_unit_price = price
        item.admin_note = typeof body?.admin_note === 'string' && body.admin_note.trim() ? body.admin_note.trim() : null
        item.quoted_by = 'mock-admin'
        item.quoted_at = new Date(now).toISOString()
        item.expires_at = new Date(now + hours * 3600_000).toISOString()
      }
      recomputeQuoteStatus(quote)
      for (const i of quote.items) i.quote_request_status = quote.status
      save(db)
      pushNotification(db, 'پاسخ استعلام ثبت شد', `استعلام ${quote.tracking_code} پاسخ داده شد.`, { type: 'quote_answered', tracking_code: quote.tracking_code })
      save(db)
      const { guest: _g, ...view } = quote
      return view
    },
  },

  // ----- orders & payments -----
  {
    method: 'POST',
    pattern: /^\/orders\/$/,
    handler: ({ body }) => {
      const db = load()
      const user = requireUser(db)
      const cart = buildCart(db)
      if (cart.checkout_blockers.length > 0) {
        save(db)
        throw new ApiError(409, 'CHECKOUT_LOCKED', 'امکان ثبت سفارش وجود ندارد؛ ابتدا موارد زیر را برطرف کنید.', {
          blockers: cart.checkout_blockers,
        })
      }
      if (cart.price_updated) {
        save(db)
        throw new ApiError(409, 'PRICE_CHANGED', 'قیمت برخی اقلام تغییر کرده است. لطفاً قیمت‌های جدید را تأیید کنید.', {
          price_updated: true,
          updated_items: cart.updated_items,
          message: 'قیمت برخی اقلام تغییر کرده است.',
        })
      }
      const method = body?.shipping_method === 'SELF_PICKUP' ? 'CUSTOMER_PICKUP' : body?.shipping_method
      if (method !== 'CUSTOMER_PICKUP' && method !== 'COMPANY_DELIVERY') {
        throw new ApiError(400, 'VALIDATION_ERROR', 'روش تحویل را انتخاب کنید.', { shipping_method: ['روش تحویل نامعتبر است.'] })
      }
      const address = body?.shipping_address
      const hasAddress = address && typeof address === 'object' && Object.values(address).some((v) => typeof v === 'string' && v.trim())
      if (method === 'COMPANY_DELIVERY' && !hasAddress) {
        throw new ApiError(400, 'VALIDATION_ERROR', 'برای ارسال با باربری، نشانی تحویل را وارد کنید.', { shipping_address: ['نشانی تحویل الزامی است.'] })
      }

      const orderNumber = `HB-1405-${nextSeq(db)}`
      const now = nowIso()
      const items: OrderItem[] = cart.items.map((ci) => ({
        id: rid('oit'),
        variant_id: ci.variant_id,
        product_name_snapshot: ci.product_name,
        variant_name_snapshot: ci.variant_name,
        sku_snapshot: ci.sku,
        sales_unit_snapshot: ci.sales_unit,
        pricing_source: ci.pricing_type,
        source_quote_item_id: ci.quote_item_id,
        quote_expires_at: ci.quote_expires_at,
        quantity: ci.effective_quantity,
        unit_price: ci.unit_price_snapshot ?? 0,
        line_total: ci.line_total ?? 0,
      }))
      const subtotal = items.reduce((s, i) => s + i.line_total, 0)
      const order: MockOrder = {
        id: rid('ord'),
        order_number: orderNumber,
        status: method === 'CUSTOMER_PICKUP' ? 'AWAITING_CONTRACT_ACCEPTANCE' : 'AWAITING_SHIPPING_QUOTE',
        shipping_method: method,
        shipping_cost: 0,
        items_subtotal: subtotal,
        total_amount: subtotal,
        deposit_amount: Math.round((subtotal * 5) / 100),
        paid_amount: 0,
        remaining_balance: subtotal,
        created_at: now,
        updated_at: now,
        shipping_address: method === 'COMPANY_DELIVERY' ? address : null,
        shipping_note: null,
        items,
        revisions: [],
        contract: null,
        payments: [],
        quote_expiration_warnings: [],
        quote_locked_for_deposit: false,
      }
      db.orders.unshift(order)
      db.cart = []
      pushNotification(db, 'سفارش ثبت شد', `سفارش ${orderNumber} با موفقیت ثبت شد.`, { type: 'order_created', order_number: orderNumber })
      save(db)
      return presentOrder(order) satisfies OrderDetail
    },
  },
  {
    method: 'GET',
    pattern: /^\/orders\/$/,
    handler: () => {
      const db = load()
      requireUser(db)
      return db.orders.map(orderToListItem)
    },
  },
  {
    method: 'GET',
    pattern: /^\/orders\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      return presentOrder(findOrder(db, decodeURIComponent(params[0])))
    },
  },
  {
    method: 'POST',
    pattern: /^\/orders\/([^/]+)\/items\/([^/]+)\/remove-expired\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (!['AWAITING_SHIPPING_QUOTE', 'AWAITING_CONTRACT_ACCEPTANCE'].includes(order.status)) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'حذف قلم از سفارش پس از تأیید قرارداد امکان‌پذیر نیست.')
      }
      const itemId = decodeURIComponent(params[1] ?? '')
      const item = order.items.find((i) => i.id === itemId)
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'قلم سفارش پیدا نشد.')
      if (item.pricing_source !== 'QUOTE' || !item.quote_expires_at || new Date(item.quote_expires_at).getTime() > Date.now()) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'تنها اقلام استعلامی منقضی‌شده قابل حذف هستند.')
      }
      if (order.items.length <= 1) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'حداقل یک قلم باید در سفارش باقی بماند؛ برای لغو کامل با پشتیبانی هماهنگ کنید.')
      }
      order.items = order.items.filter((i) => i.id !== itemId)
      recalcOrder(order)
      save(db)
      return presentOrder(order)
    },
  },
  {
    method: 'GET',
    pattern: /^\/orders\/([^/]+)\/contract-preview\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (!['AWAITING_CONTRACT_ACCEPTANCE', 'AWAITING_DEPOSIT_PAYMENT', 'DEPOSIT_PAID_IN_PROGRESS', 'COMPLETED'].includes(order.status)) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'قرارداد این سفارش هنوز آماده نیست.')
      }
      return buildContractPreview(db, order)
    },
  },
  {
    method: 'POST',
    pattern: /^\/orders\/([^/]+)\/accept-contract\/$/,
    handler: ({ params, headers }) => {
      const db = load()
      const user = requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'AWAITING_CONTRACT_ACCEPTANCE') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'قرارداد این سفارش در وضعیت فعلی قابل تأیید نیست.')
      }
      const warnings = orderWarnings(order)
      if (warnings.length > 0) {
        throw new ApiError(409, 'CHECKOUT_LOCKED', 'اعتبار قیمت برخی اقلام استعلامی به پایان رسیده است.', { blockers: warnings })
      }
      if (!user.full_name) {
        throw new ApiError(400, 'VALIDATION_ERROR', 'برای تنظیم قرارداد، نام و نام خانوادگی خود را در پروفایل تکمیل کنید.', {
          profile: ['نام و نام خانوادگی الزامی است.'],
        })
      }
      const preview = buildContractPreview(db, order)
      const now = nowIso()
      const snapshot: ContractSnapshot = {
        id: rid('ctr'),
        order_number: order.order_number,
        rendered_content_html: preview.html,
        contract_data: preview.contract_data,
        contract_total_snapshot: order.total_amount,
        deposit_amount_snapshot: order.deposit_amount,
        accepted_by: user.id,
        accepted_at: now,
        acceptor_ip: '127.0.0.1',
        acceptor_user_agent: headers?.['user-agent'] ?? 'mock',
      }
      order.contract_snapshot = snapshot
      order.contract = {
        id: snapshot.id,
        accepted_at: now,
        contract_total_snapshot: order.total_amount,
        deposit_amount_snapshot: order.deposit_amount,
      }
      order.status = 'AWAITING_DEPOSIT_PAYMENT'
      order.updated_at = now
      pushNotification(db, 'قرارداد تأیید شد', `قرارداد سفارش ${order.order_number} ثبت شد. اکنون می‌توانید بیعانه ۵٪ را پرداخت کنید.`, {
        type: 'contract_accepted',
        order_number: order.order_number,
      })
      save(db)
      return snapshot
    },
  },
  {
    method: 'GET',
    pattern: /^\/orders\/([^/]+)\/contract\/$/,
    handler: ({ params, query }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (!order.contract_snapshot) throw new ApiError(404, 'NOT_FOUND', 'قراردادی برای این سفارش ثبت نشده است.')
      const wantsExport = query.export === 'true'
      return {
        contract: order.contract_snapshot,
        export_url: wantsExport ? `data:text/html;charset=utf-8,${encodeURIComponent(order.contract_snapshot.rendered_content_html)}` : null,
        export_expires_in: wantsExport ? 900 : null,
      } satisfies ContractResponse
    },
  },
  {
    method: 'POST',
    pattern: /^\/orders\/([^/]+)\/pay-deposit\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'AWAITING_DEPOSIT_PAYMENT') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'در وضعیت فعلی سفارش، پرداخت بیعانه امکان‌پذیر نیست.')
      }
      const warnings = orderWarnings(order)
      if (warnings.length > 0) {
        throw new ApiError(409, 'CHECKOUT_LOCKED', 'اعتبار قیمت برخی اقلام استعلامی به پایان رسیده است.', { blockers: warnings })
      }
      const existing = order.payments.find((p) => p.payment_type === 'ONLINE_DEPOSIT' && p.status === 'PENDING')
      if (existing) {
        return {
          payment_id: existing.id,
          order_number: order.order_number,
          amount: existing.amount,
          status: existing.status,
          gateway_name: existing.gateway_name ?? 'mock',
          authority: existing.reference_number ?? '',
          redirect_url: `/mock-gateway?order=${order.order_number}&payment=${existing.id}`,
          created: false,
        } satisfies DepositInitiationResponse
      }
      const authority = `MOCK${Date.now().toString(36).toUpperCase()}`
      const payment: PaymentRecord = {
        id: rid('pay'),
        order_number: order.order_number,
        payment_type: 'ONLINE_DEPOSIT',
        status: 'PENDING',
        amount: order.deposit_amount,
        gateway_name: 'mock',
        reference_number: authority,
        check_due_date: null,
        notes: null,
        paid_at: null,
        created_at: nowIso(),
        has_attachment: false,
      }
      order.payments.unshift(payment)
      order.updated_at = nowIso()
      save(db)
      return {
        payment_id: payment.id,
        order_number: order.order_number,
        amount: payment.amount,
        status: payment.status,
        gateway_name: 'mock',
        authority,
        redirect_url: `/mock-gateway?order=${order.order_number}&payment=${payment.id}`,
        created: true,
      } satisfies DepositInitiationResponse
    },
  },
  {
    method: 'GET',
    pattern: /^\/orders\/([^/]+)\/payments\/$/,
    handler: ({ params }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      return {
        order_number: order.order_number,
        status: order.status,
        items_subtotal: order.items_subtotal,
        shipping_cost: order.shipping_cost,
        total_amount: order.total_amount,
        deposit_amount: order.deposit_amount,
        paid_amount: order.paid_amount,
        remaining_balance: order.remaining_balance,
        payments: order.payments,
      } satisfies PaymentHistory
    },
  },
  {
    // mock-only: simulate the admin setting the freight cost
    method: 'POST',
    pattern: /^\/mock\/orders\/([^/]+)\/set-shipping\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireUser(db)
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'AWAITING_SHIPPING_QUOTE') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'برای این سفارش هزینه حمل قابل اعلام نیست.')
      }
      const cost = Math.round(Number(body?.shipping_cost))
      if (!Number.isFinite(cost) || cost < 0) {
        throw new ApiError(400, 'VALIDATION_ERROR', 'هزینه حمل باید عددی مثبت یا صفر باشد.')
      }
      order.shipping_cost = cost
      order.shipping_note = typeof body?.shipping_note === 'string' && body.shipping_note.trim() ? body.shipping_note.trim() : null
      order.status = 'AWAITING_CONTRACT_ACCEPTANCE'
      recalcOrder(order)
      pushNotification(db, 'هزینه حمل اعلام شد', `هزینه حمل سفارش ${order.order_number} اعلام شد. برای ادامه، قرارداد را بررسی و تأیید کنید.`, {
        type: 'shipping_set',
        order_number: order.order_number,
      })
      save(db)
      return presentOrder(order)
    },
  },
  {
    // mock-only: simulate the payment gateway callback
    method: 'POST',
    pattern: /^\/mock\/payments\/([^/]+)\/callback\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireUser(db)
      const paymentId = decodeURIComponent(params[0])
      let order: MockOrder | undefined
      let payment: PaymentRecord | undefined
      for (const o of db.orders) {
        const p = o.payments.find((x) => x.id === paymentId)
        if (p) {
          order = o
          payment = p
          break
        }
      }
      if (!order || !payment) throw new ApiError(404, 'NOT_FOUND', 'تراکنش پیدا نشد.')
      const success = Boolean(body?.success)
      if (payment.status === 'PENDING') {
        if (success) {
          payment.status = 'VERIFIED'
          payment.reference_number = `REF-${Date.now().toString(36).toUpperCase()}`
          payment.paid_at = nowIso()
          order.paid_amount += payment.amount
          order.remaining_balance = order.total_amount - order.paid_amount
          order.status = 'DEPOSIT_PAID_IN_PROGRESS'
          order.updated_at = nowIso()
          pushNotification(db, 'پرداخت بیعانه تأیید شد', `بیعانه سفارش ${order.order_number} پرداخت شد. مانده قرارداد در بخش مالی سفارش قابل مشاهده است.`, {
            type: 'deposit_verified',
            order_number: order.order_number,
          })
        } else {
          payment.status = 'FAILED'
          order.updated_at = nowIso()
        }
        save(db)
      }
      return {
        order_number: order.order_number,
        status: order.status,
        items_subtotal: order.items_subtotal,
        shipping_cost: order.shipping_cost,
        total_amount: order.total_amount,
        deposit_amount: order.deposit_amount,
        paid_amount: order.paid_amount,
        remaining_balance: order.remaining_balance,
        payments: order.payments,
      } satisfies PaymentHistory
    },
  },

  // ----- specialists -----
  { method: 'GET', pattern: /^\/specialists\/categories\/$/, handler: () => mockSpecialistCategories },
  {
    method: 'GET',
    pattern: /^\/specialists\/$/,
    handler: ({ query }) => {
      let items = [...mockSpecialists]
      if (query.type === 'ENGINEER' || query.type === 'CONTRACTOR') {
        items = items.filter((s) => s.specialist_type === query.type)
      }
      if (query.category) {
        const slugs = specialistCategorySlugs(query.category)
        items = items.filter((s) => s.categories.some((c) => slugs.includes(c.slug)))
      }
      if (query.city) items = items.filter((s) => s.operating_cities.includes(query.city!))
      if (query.search) {
        const q = query.search.trim().toLowerCase()
        items = items.filter(
          (s) =>
            s.full_name.toLowerCase().includes(q) ||
            s.bio.toLowerCase().includes(q) ||
            s.specialty_tags.some((t) => t.toLowerCase().includes(q)),
        )
      }
      return items.map(publicSpecialistList)
    },
  },
  {
    method: 'GET',
    pattern: /^\/specialists\/([^/]+)\/$/,
    handler: ({ params }) => specialistDetail(decodeURIComponent(params[0])),
  },
  {
    method: 'POST',
    pattern: /^\/specialists\/requests\/upload-attachment\/$/,
    handler: () => ({ file_key: `mock/attachments/${rid('att')}.jpg` }),
  },
  {
    method: 'POST',
    pattern: /^\/specialists\/requests\/$/,
    handler: ({ body }) => {
      const db = load()
      const ids: string[] = []
      if (typeof body?.specialist_id === 'string') ids.push(body.specialist_id)
      if (Array.isArray(body?.specialist_ids)) ids.push(...body.specialist_ids.map(String))
      if (Array.isArray(body?.specialists)) ids.push(...body.specialists.map(String))
      const uniqueIds = Array.from(new Set(ids.filter(Boolean)))
      if (uniqueIds.length === 0) throw new ApiError(400, 'VALIDATION_ERROR', 'حداقل یک متخصص را انتخاب کنید.')

      const project_city = String(body?.project_city ?? '').trim()
      const property_type = String(body?.property_type ?? '').trim()
      const operation_type = String(body?.operation_type ?? '').trim()
      const area = Number(body?.area_sqm)
      if (!project_city) throw new ApiError(400, 'VALIDATION_ERROR', 'شهر پروژه را وارد کنید.', { project_city: ['الزامی است.'] })
      if (!property_type) throw new ApiError(400, 'VALIDATION_ERROR', 'نوع ملک را انتخاب کنید.', { property_type: ['الزامی است.'] })
      if (!operation_type) throw new ApiError(400, 'VALIDATION_ERROR', 'نوع عملیات را وارد کنید.', { operation_type: ['الزامی است.'] })
      if (!Number.isFinite(area) || area <= 0) throw new ApiError(400, 'VALIDATION_ERROR', 'متراژ پروژه باید عددی بزرگ‌تر از صفر باشد.', { area_sqm: ['متراژ نامعتبر است.'] })

      const guest = guestFromBody(body ?? {})
      if (!db.user) {
        if (!guest.full_name || guest.full_name.length < 2) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'نام و نام خانوادگی را وارد کنید.', { full_name: ['الزامی است.'] })
        }
        if (!guest.phone_number || !isValidIranMobile(guest.phone_number)) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'شماره موبایل معتبر وارد کنید.', { phone_number: ['شماره موبایل نامعتبر است.'] })
        }
      }
      const identity = db.user?.phone_number ?? guest.phone_number
      const activeStatuses = ['SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED']
      const activeForIdentity = db.requests.filter(
        (r) => r.guest?.phone_number === identity || (!r.guest?.phone_number && db.user && identity === db.user.phone_number),
      )
      const activeCount = activeForIdentity.filter((r) => activeStatuses.includes(r.status)).length
      const LIMIT = 10
      const created: ProjectRequest[] = []
      for (const id of uniqueIds) {
        const specialist = specialistDetail(id)
        const dup = activeForIdentity.some((r) => r.specialist.id === specialist.id && activeStatuses.includes(r.status))
        if (dup) {
          throw new ApiError(409, 'CONFLICT', 'شما در حال حاضر یک درخواست باز برای این متخصص دارید.', { specialist_id: specialist.id })
        }
        if (activeCount + created.length >= LIMIT) {
          throw new ApiError(429, 'RATE_LIMITED', `سقف درخواست‌های فعال شما (${toFaDigits(LIMIT)} درخواست) تکمیل شده است.`, {
            limit: LIMIT,
            active_count: activeCount + created.length,
          })
        }
        const now = nowIso()
        const request: MockProjectRequest = {
          id: rid('prq'),
          tracking_code: `PR-${nextSeq(db)}`,
          status: 'SUBMITTED',
          specialist,
          project_city,
          property_type,
          area_sqm: String(area),
          operation_type,
          description: typeof body?.description === 'string' ? body.description.trim() : '',
          attachments: Array.isArray(body?.attachments) ? body.attachments.map(String) : [],
          attachment_urls: [],
          proposal: null,
          created_at: now,
          updated_at: now,
          guest: db.user ? undefined : guest,
        }
        db.requests.unshift(request)
        created.push(projectRequestView(request))
      }
      save(db)
      return created.length === 1 ? created[0] : created
    },
  },
  {
    method: 'GET',
    pattern: /^\/specialists\/requests\/$/,
    handler: () => {
      const db = load()
      return db.requests.map(projectRequestView)
    },
  },
  {
    method: 'GET',
    pattern: /^\/specialists\/requests\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      const req = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!req) throw new ApiError(404, 'NOT_FOUND', 'درخواست پیدا نشد.')
      return projectRequestView(req)
    },
  },
  {
    method: 'POST',
    pattern: /^\/specialists\/requests\/([^/]+)\/decide\/$/,
    handler: ({ params, body }) => {
      const db = load()
      const req = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!req) throw new ApiError(404, 'NOT_FOUND', 'درخواست پیدا نشد.')
      const decision = body?.decision
      if (decision !== 'SELECT' && decision !== 'REJECT') {
        throw new ApiError(400, 'VALIDATION_ERROR', 'تصمیم باید SELECT یا REJECT باشد.')
      }
      if (req.status !== 'PROPOSAL_RECEIVED') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'امکان ثبت این تصمیم در وضعیت فعلی درخواست وجود ندارد.')
      }
      req.status = decision === 'SELECT' ? 'SELECTED' : 'REJECTED_BY_EMPLOYER'
      req.updated_at = nowIso()
      save(db)
      return projectRequestView(req)
    },
  },
  {
    // mock-only: simulate the admin submitting a contractor proposal
    method: 'POST',
    pattern: /^\/mock\/requests\/([^/]+)\/proposal\/$/,
    handler: ({ params, body }) => {
      const db = load()
      const req = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!req) throw new ApiError(404, 'NOT_FOUND', 'درخواست پیدا نشد.')
      if (!['SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED'].includes(req.status)) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'برای این درخواست دیگر نمی‌توان پیشنهاد ثبت کرد.')
      }
      const price = Math.round(Number(body?.proposed_price))
      if (!Number.isFinite(price) || price <= 0) throw new ApiError(400, 'VALIDATION_ERROR', 'قیمت پیشنهادی باید مثبت باشد.')
      const duration = String(body?.estimated_duration ?? '').trim()
      const terms = String(body?.execution_terms ?? '').trim()
      if (!duration || !terms) throw new ApiError(400, 'VALIDATION_ERROR', 'مدت زمان و شرایط اجرا را وارد کنید.')
      const now = nowIso()
      const existing = req.proposal
      const proposal: SpecialistProposal = {
        id: existing?.id ?? rid('prp'),
        proposed_price: price,
        estimated_duration: duration,
        execution_terms: terms,
        admin_notes: typeof body?.admin_notes === 'string' ? body.admin_notes.trim() : '',
        created_at: existing?.created_at ?? now,
        updated_at: now,
      }
      req.proposal = proposal
      req.status = 'PROPOSAL_RECEIVED'
      req.updated_at = now
      save(db)
      return projectRequestView(req)
    },
  },

  // ----- team (portfolio, services, leads) -----
  {
    method: 'GET',
    pattern: /^\/team\/portfolio\/$/,
    handler: ({ query }) => {
      let items = [...mockTeamPortfolio]
      if (query.category) items = items.filter((p) => p.category_label === query.category)
      if (query.location) items = items.filter((p) => p.location.includes(query.location!))
      if (query.year) items = items.filter((p) => String(p.completion_year ?? '') === query.year)
      if (query.search) {
        const q = query.search.trim().toLowerCase()
        items = items.filter((p) => p.title.toLowerCase().includes(q) || p.description.toLowerCase().includes(q))
      }
      return items
    },
  },
  {
    method: 'GET',
    pattern: /^\/team\/portfolio\/([^/]+)\/$/,
    handler: ({ params }) => {
      const item = mockTeamPortfolio.find((p) => p.slug === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      return item
    },
  },
  { method: 'GET', pattern: /^\/team\/services\/$/, handler: () => mockTeamServices },
  {
    method: 'GET',
    pattern: /^\/team\/services\/([^/]+)\/$/,
    handler: ({ params }) => {
      const item = mockTeamServices.find((s) => s.slug === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'خدمت مورد نظر پیدا نشد.')
      return item
    },
  },
  {
    method: 'POST',
    pattern: /^\/team\/leads\/$/,
    handler: ({ body }) => {
      const db = load()
      const service_type = String(body?.service_type ?? '').trim()
      const project_city = String(body?.project_city ?? '').trim()
      const area = Number(body?.area_sqm)
      if (!service_type) throw new ApiError(400, 'VALIDATION_ERROR', 'نوع خدمت را انتخاب کنید.', { service_type: ['الزامی است.'] })
      if (!project_city) throw new ApiError(400, 'VALIDATION_ERROR', 'شهر پروژه را وارد کنید.', { project_city: ['الزامی است.'] })
      if (!Number.isFinite(area) || area <= 0) throw new ApiError(400, 'VALIDATION_ERROR', 'متراژ پروژه باید عددی بزرگ‌تر از صفر باشد.', { area_sqm: ['متراژ نامعتبر است.'] })
      const guest = guestFromBody(body ?? {})
      if (!db.user) {
        if (!guest.full_name || guest.full_name.length < 2) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'نام و نام خانوادگی را وارد کنید.', { full_name: ['الزامی است.'] })
        }
        if (!guest.phone_number || !isValidIranMobile(guest.phone_number)) {
          throw new ApiError(400, 'VALIDATION_ERROR', 'شماره موبایل معتبر وارد کنید.', { phone_number: ['شماره موبایل نامعتبر است.'] })
        }
      }
      const lead: MockLead = {
        id: rid('led'),
        tracking_code: `TL-${nextSeq(db)}`,
        service_type,
        project_city,
        area_sqm: String(area),
        description: typeof body?.description === 'string' ? body.description.trim() : '',
        status: 'NEW',
        created_at: nowIso(),
        guest: db.user ? undefined : guest,
      }
      db.leads.unshift(lead)
      save(db)
      const { guest: _g, ...view } = lead
      return view
    },
  },
]

// ---------------------------------------------------------------------------
// Dispatcher
// ---------------------------------------------------------------------------

export async function mockHandle<T>(method: string, path: string, opts: MockRequestOptions = {}): Promise<T> {
  const m = method.toUpperCase()
  const cleanPath = path.split('?')[0] ?? path
  const normalized = cleanPath.endsWith('/') ? cleanPath : `${cleanPath}/`
  for (const route of routes) {
    if (route.method !== m) continue
    const match = normalized.match(route.pattern)
    if (!match) continue
    const result = route.handler({
      params: match.slice(1).map((p) => p ?? '') as RouteParams,
      body: opts.body,
      query: opts.query ?? {},
      headers: opts.headers,
    })
    // Simulate a little network latency so loading states are visible in the mock demo.
    await new Promise((resolve) => setTimeout(resolve, 120))
    return result as T
  }
  throw new ApiError(404, 'NOT_FOUND', `مسیر mock برای ${m} ${path} تعریف نشده است.`)
}

/** Debug helper used from the mock-mode footer only. */
export function resetMockDb() {
  if (typeof localStorage !== 'undefined') localStorage.removeItem(STORAGE_KEY)
  memoryDb = null
}

export { normalizePhoneInput, specLabel }
