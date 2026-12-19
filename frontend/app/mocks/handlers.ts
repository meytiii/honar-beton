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
import { type MockAttribute } from './data'
import {
  publicCategories,
  publicPortfolio,
  publicProducts,
  publicServices,
  publicSpecialist,
  publicSpecialistCategories,
  publicSpecialists,
  seedAdminState,
  staffAuthFor,
  uniqueSlug,
  type MockAdminState,
} from './admin'
import type {
  AdminCategory,
  AdminCategoryAttribute,
  AdminProduct,
  AdminProductVariant,
  AdminProjectRequest,
  AdminQuoteRequest,
  AdminRole,
  AdminSpecialist,
  AdminSpecialistCategory,
  AdminSpecialistProposal,
  AdminTeamPortfolio,
  AdminTeamService,
  AdminTeamServiceLead,
  AuditLog,
  FinancialOverview,
  ImportJob,
  ImportJobSummary,
  PaymentStatus,
  PaymentType,
  PricingType,
  ProductMedia,
  SpecialistCategoryTree,
  StaffMember,
} from '~/types/api'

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
  admin?: MockAdminState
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

/** Admin-managed state, seeded from the static demo data on first use. */
function adminDb(db: MockDB): MockAdminState {
  if (!db.admin) db.admin = seedAdminState(db.leads)
  return db.admin
}

/** Mirrors backend HasAdminPermission: staff + active + role permission code (or "*"). */
function requireAdmin(db: MockDB, code: string): UserProfile {
  const user = requireUser(db)
  if (!user.is_staff || !user.is_active) {
    throw new ApiError(403, 'PERMISSION_DENIED', 'شما مجوز دسترسی به پنل مدیریت را ندارید.')
  }
  if (!user.permissions.includes('*') && !user.permissions.includes(code)) {
    throw new ApiError(403, 'PERMISSION_DENIED', 'شما مجوز انجام این عملیات را ندارید.')
  }
  return user
}

function audit(db: MockDB, state: MockAdminState, action: string, entityType: string, entityId: string, changes: unknown = {}) {
  state.audit.unshift({
    id: rid('aud'),
    actor_id: db.user?.id ?? '',
    actor_phone: db.user?.phone_number ?? '',
    action,
    entity_type: entityType,
    entity_id: entityId,
    changes,
    ip_address: '127.0.0.1',
    created_at: nowIso(),
  } satisfies AuditLog)
}

function bodyField(body: any, key: string): unknown {
  if (body && typeof body.get === 'function') return body.get(key)
  return body?.[key]
}

function textOf(value: unknown): string {
  return typeof value === 'string' ? value.trim() : ''
}

function linesOf(value: unknown): string[] {
  if (Array.isArray(value)) return value.map((v) => String(v).trim()).filter(Boolean)
  if (typeof value === 'string') return value.split(/\r?\n/).map((v) => v.trim()).filter((v) => v)
  return []
}

function intOf(value: unknown): number | null {
  if (value === null || value === undefined || value === '') return null
  const n = Number(value)
  return Number.isFinite(n) ? Math.round(n) : null
}

function invalid(message: string, field?: string): ApiError {
  return new ApiError(400, 'VALIDATION_ERROR', message, field ? { [field]: [message] } : {})
}

function syncStaffUser(db: MockDB, state: MockAdminState, member: StaffMember) {
  if (db.user?.phone_number !== member.phone_number) return
  const role = state.roles.find((r) => r.id === member.role?.id) ?? null
  db.user.is_staff = member.is_active
  db.user.role = member.is_active && role ? { id: role.id, name: role.name } : null
  db.user.permissions = member.is_active && role ? [...role.permissions] : []
}

function cleanPermissions(value: unknown): string[] {
  const list = Array.isArray(value) ? value.map((v) => String(v).trim()).filter(Boolean) : []
  const re = /^(?:\*|[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)$/
  const out: string[] = []
  for (const code of list) {
    if (!re.test(code)) throw invalid(`کد مجوز نامعتبر است: ${code}`, 'permissions')
    if (!out.includes(code)) out.push(code)
  }
  return out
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
  for (const product of publicProducts(adminDb(load()))) {
    const variant = product.variants.find((v) => v.id === variantId)
    if (variant) return { product, variant }
  }
  return null
}

function findProduct(slug: string): PublicProduct | undefined {
  return publicProducts(adminDb(load())).find((p) => p.slug === slug)
}

function flattenCategories(nodes: CategoryTree[] = publicCategories(adminDb(load()))): CategoryTree[] {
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
  walk(publicCategories(adminDb(load())), [])
  return chain
}

function attributesFor(slug: string): MockAttribute[] {
  const state = adminDb(load())
  const all = flattenCategories(publicCategories(state))
  if (!all.some((c) => c.slug === slug)) return []
  // The category's own attributes + those of its children (for parent category filters).
  const slugs = [slug, ...descendantSlugs(slug)]
  const seen = new Set<string>()
  const out: MockAttribute[] = []
  for (const s of slugs) {
    const id = all.find((c) => c.slug === s)?.id
    if (!id) continue
    for (const a of state.attributes[id] ?? []) {
      if (seen.has(a.code)) continue
      seen.add(a.code)
      out.push({ code: a.code, name: a.name, data_type: a.data_type, unit_label: a.unit_label, options: a.options, filterable: a.is_filterable })
    }
  }
  return out
}

function specLabel(code: string): string {
  for (const defs of Object.values(adminDb(load()).attributes)) {
    const found = defs.find((d) => d.code === code)
    if (found) return found.unit_label ? `${found.name} (${found.unit_label})` : found.name
  }
  return code
}

function flattenSpecialistCategories(nodes: SpecialistCategoryTree[] = publicSpecialistCategories(adminDb(load()))): SpecialistCategoryTree[] {
  return nodes.flatMap((n) => [n, ...flattenSpecialistCategories(n.children)])
}

function specialistCategorySlugs(slug: string): string[] {
  const all = flattenSpecialistCategories()
  const node = all.find((c) => c.slug === slug)
  if (!node) return [slug]
  const out: string[] = [node.slug]
  const walk = (children: SpecialistCategoryTree[]) => {
    for (const c of children) {
      out.push(c.slug)
      walk(c.children)
    }
  }
  walk(node.children)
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
  let items = [...publicProducts(adminDb(load()))]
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
  const products = publicProducts(adminDb(load())).filter((p) => slugs.includes(p.category.slug))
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
  const found = publicSpecialists(adminDb(load())).find((s) => s.slug === slugOrId || s.id === slugOrId)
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

// ---------------------------------------------------------------------------
// Admin mock helpers (mirror backend /api/v1/admin/** rules)
// ---------------------------------------------------------------------------

function adminQuoteUser(db: MockDB, q: MockQuote): AdminQuoteRequest['user'] {
  if (q.guest) return { id: `guest-${q.id}`, phone_number: q.guest.phone_number ?? '', full_name: q.guest.full_name ?? null }
  return { id: db.user?.id ?? 'user', phone_number: db.user?.phone_number ?? '', full_name: db.user?.full_name ?? null }
}

function adminQuoteView(db: MockDB, q: MockQuote): AdminQuoteRequest {
  const { guest: _g, ...rest } = q
  return { ...rest, user: adminQuoteUser(db, q) }
}

function adminProjectRequestView(db: MockDB, r: MockProjectRequest): AdminProjectRequest {
  const employer = r.guest
    ? { id: `guest-${r.id}`, phone_number: r.guest.phone_number ?? '', full_name: r.guest.full_name ?? '' }
    : { id: db.user?.id ?? 'user', phone_number: db.user?.phone_number ?? '', full_name: db.user?.full_name ?? '' }
  const spec = adminDb(db).specialists.find((s) => s.id === r.specialist.id)
  return {
    id: r.id,
    tracking_code: r.tracking_code,
    status: r.status,
    employer,
    specialist: spec
      ? {
          id: spec.id,
          full_name: spec.full_name,
          slug: spec.slug,
          specialist_type: spec.specialist_type,
          categories: spec.category_details,
          operating_cities: spec.operating_cities,
          internal_phone: spec.internal_phone,
          is_active: spec.is_active,
        }
      : {
          id: r.specialist.id,
          full_name: r.specialist.full_name,
          slug: r.specialist.slug,
          specialist_type: r.specialist.specialist_type,
          categories: r.specialist.categories,
          operating_cities: r.specialist.operating_cities,
          internal_phone: null,
          is_active: true,
        },
    project_city: r.project_city,
    property_type: r.property_type,
    area_sqm: r.area_sqm,
    operation_type: r.operation_type,
    description: r.description,
    attachments: r.attachments,
    attachment_urls: r.attachment_urls,
    proposal: r.proposal ? { ...r.proposal, project_request: r.id, submitted_by: db.user?.id ?? 'admin' } : null,
    created_at: r.created_at,
    updated_at: r.updated_at,
  }
}

function specificationsOf(raw: unknown): Record<string, string | number | boolean> {
  const out: Record<string, string | number | boolean> = {}
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return out
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (v === null || v === undefined || v === '') continue
    if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') out[k] = v
  }
  return out
}

function mediaFromPayload(raw: unknown, existing: ProductMedia[] = []): ProductMedia[] {
  if (!Array.isArray(raw)) return existing
  return raw
    .map((m, i) => ({
      file_key: textOf((m as Record<string, unknown>)?.file_key),
      is_primary: Boolean((m as Record<string, unknown>)?.is_primary),
      sort_order: intOf((m as Record<string, unknown>)?.sort_order) ?? i,
    }))
    .filter((m) => m.file_key)
    .map((m) => ({ id: rid('med'), ...m }))
}

function allSkus(state: MockAdminState, excludeId?: string): string[] {
  return state.products.flatMap((p) => p.variants.filter((v) => v.id !== excludeId).map((v) => v.sku))
}

function uniqueSku(state: MockAdminState, base: string): string {
  const taken = new Set(allSkus(state))
  let candidate = base
  let n = 2
  while (taken.has(candidate)) candidate = `${base}-${n++}`
  return candidate
}

function normalizeVariant(state: MockAdminState, raw: any, productId: string, existing?: AdminProductVariant): AdminProductVariant {
  const sku = textOf(raw?.sku) || existing?.sku || ''
  if (!sku) throw invalid('کد SKU الزامی است.', 'sku')
  if (allSkus(state, existing?.id).includes(sku)) throw invalid('این کد SKU قبلاً ثبت شده است.', 'sku')
  const pricing_type = (textOf(raw?.pricing_type) || existing?.pricing_type || '') as PricingType
  if (pricing_type !== 'FIXED' && pricing_type !== 'QUOTE') throw invalid('نوع قیمت‌گذاری نامعتبر است.', 'pricing_type')
  let fixed_price: number | null = null
  if (pricing_type === 'FIXED') {
    const fp = intOf(raw?.fixed_price !== undefined ? raw.fixed_price : existing?.fixed_price)
    if (fp === null || fp <= 0) throw invalid('برای واریانت قیمت‌ثابت، مبلغ قیمت الزامی و باید مثبت باشد.', 'fixed_price')
    fixed_price = fp
  }
  const sales_unit = textOf(raw?.sales_unit) || existing?.sales_unit || ''
  if (!sales_unit) throw invalid('واحد فروش الزامی است.', 'sales_unit')
  const package_step = textOf(raw?.package_step) || existing?.package_step || '1.000'
  if (!Number.isFinite(Number(package_step)) || Number(package_step) <= 0) throw invalid('گام بسته‌بندی باید عددی مثبت باشد.', 'package_step')
  const minRaw = raw?.min_order_quantity !== undefined ? raw.min_order_quantity : existing?.min_order_quantity
  const stockRaw = raw?.stock_quantity !== undefined ? raw.stock_quantity : existing?.stock_quantity
  const now = nowIso()
  return {
    id: existing?.id ?? rid('var'),
    product: productId,
    sku,
    variant_name: textOf(raw?.variant_name) || existing?.variant_name || 'پیش‌فرض',
    pricing_type,
    fixed_price,
    sales_unit,
    allow_decimal_quantity: raw?.allow_decimal_quantity !== undefined ? Boolean(raw.allow_decimal_quantity) : (existing?.allow_decimal_quantity ?? true),
    package_step,
    min_order_quantity: minRaw === null || minRaw === undefined || minRaw === '' ? null : String(Number(minRaw)),
    stock_quantity: stockRaw === null || stockRaw === undefined || stockRaw === '' ? null : String(Number(stockRaw)),
    is_active: raw?.is_active !== undefined ? Boolean(raw.is_active) : (existing?.is_active ?? true),
    is_default: raw?.is_default !== undefined ? Boolean(raw.is_default) : (existing?.is_default ?? false),
    created_at: existing?.created_at ?? now,
    updated_at: now,
  }
}

function ensureSingleDefault(product: AdminProduct) {
  const active = product.variants.filter((v) => v.is_active)
  const current = active.find((v) => v.is_default)
  for (const v of product.variants) v.is_default = active.length ? v.id === current?.id : v.is_default
  if (active.length && !current) active[0]!.is_default = true
}

function refreshCategoryPaths(state: MockAdminState) {
  const byId = new Map(state.categories.map((c) => [c.id, c]))
  const pathOf = (c: AdminCategory, seen: Set<string>): string => {
    if (seen.has(c.id)) return `${c.id}/`
    seen.add(c.id)
    const parent = c.parent ? byId.get(c.parent) : undefined
    return `${parent ? pathOf(parent, seen) : ''}${c.id}/`
  }
  for (const c of state.categories) c.path = pathOf(c, new Set())
}

function categoriesDescendantIds(state: MockAdminState, id: string): string[] {
  const out = [id]
  const walk = (parent: string) => {
    for (const c of state.categories) {
      if (c.parent === parent) {
        out.push(c.id)
        walk(c.id)
      }
    }
  }
  walk(id)
  return out
}

function csvCell(value: unknown): string {
  const s = value === null || value === undefined ? '' : String(value)
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

function csvBlob(rows: unknown[][]): Blob {
  const text = `﻿${rows.map((r) => r.map(csvCell).join(',')).join('\r\n')}\r\n`
  return new Blob([text], { type: 'text/csv;charset=utf-8' })
}

function parseCsv(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = []
  let cell = ''
  let inQuotes = false
  const src = text.replace(/^﻿/, '')
  for (let i = 0; i < src.length; i++) {
    const ch = src[i]!
    if (inQuotes) {
      if (ch === '"') {
        if (src[i + 1] === '"') {
          cell += '"'
          i++
        } else inQuotes = false
      } else cell += ch
    } else if (ch === '"') inQuotes = true
    else if (ch === ',') {
      row.push(cell)
      cell = ''
    } else if (ch === '\n') {
      row.push(cell)
      rows.push(row)
      row = []
      cell = ''
    } else if (ch !== '\r') cell += ch
  }
  if (cell !== '' || row.length) {
    row.push(cell)
    rows.push(row)
  }
  return rows.filter((r) => r.some((c) => c.trim() !== ''))
}

const IMPORT_FIXED_COLUMNS = [
  'sku',
  'product_name',
  'variant_name',
  'description',
  'pricing_type',
  'fixed_price_toman',
  'sales_unit',
  'allow_decimal',
  'package_step',
  'min_order_qty',
  'stock_qty',
]

function importHeaders(state: MockAdminState, categoryId: string): string[] {
  return [...IMPORT_FIXED_COLUMNS, ...(state.attributes[categoryId] ?? []).map((a) => `attr:${a.code}${a.is_required ? '*' : ''}`)]
}

function boolCell(value: unknown): boolean {
  const s = String(value ?? '').trim().toLowerCase()
  return ['true', '1', 'yes', 'y', 'بله', 'دارد'].includes(s)
}

interface ImportRow {
  row: number
  action: 'CREATE' | 'UPDATE'
  sku: string
  product_name: string
  variant_name: string
  description: string
  pricing_type: string
  fixed_price_toman: number | null
  sales_unit: string
  allow_decimal: boolean
  package_step: number
  min_order_qty: number | null
  stock_qty: number | null
  specifications: Record<string, string | number | boolean>
}

function previewImport(state: MockAdminState, categoryId: string, headers: string[], dataRows: string[][]): ImportJobSummary {
  const index: Record<string, number> = {}
  headers.forEach((h, i) => {
    index[h.trim().replace(/\*$/, '')] = i
  })
  if (index.product_name === undefined) throw invalid('ستون product_name در ردیف عنوان پیدا نشد.', 'file')
  const cell = (row: string[], key: string): string => {
    const i = index[key]
    return i === undefined ? '' : String(row[i] ?? '').trim()
  }
  const valid_rows: ImportRow[] = []
  const row_errors: { row: number; errors: Record<string, string> }[] = []
  const seenSkus = new Map<string, number>()
  const existingSkus = new Set(allSkus(state))
  dataRows.forEach((row, i) => {
    const rowNumber = i + 2
    const errors: Record<string, string> = {}
    const product_name = cell(row, 'product_name')
    if (!product_name) errors.product_name = 'نام محصول الزامی است.'
    const sku = cell(row, 'sku')
    if (sku) {
      if (seenSkus.has(sku)) errors.sku = `مقدار sku در فایل تکراری است (اولین بار در ردیف ${toFaDigits(seenSkus.get(sku)!)}).`
      else seenSkus.set(sku, rowNumber)
    }
    const pricing_type = cell(row, 'pricing_type').toUpperCase()
    if (pricing_type !== 'FIXED' && pricing_type !== 'QUOTE') errors.pricing_type = 'نوع قیمت‌گذاری باید FIXED یا QUOTE باشد.'
    const priceRaw = cell(row, 'fixed_price_toman').replace(/,/g, '')
    const fixed_price_toman = priceRaw === '' ? null : Number(priceRaw)
    if (pricing_type === 'FIXED' && (fixed_price_toman === null || !Number.isFinite(fixed_price_toman) || fixed_price_toman <= 0)) {
      errors.fixed_price_toman = 'برای قیمت ثابت، مبلغ قیمت (تومان) الزامی و باید مثبت باشد.'
    }
    const sales_unit = cell(row, 'sales_unit')
    if (!sales_unit) errors.sales_unit = 'واحد فروش الزامی است.'
    const stepRaw = cell(row, 'package_step') || '1'
    const package_step = Number(stepRaw)
    if (!Number.isFinite(package_step) || package_step <= 0) errors.package_step = 'گام بسته‌بندی باید عددی مثبت باشد.'
    const minRaw = cell(row, 'min_order_qty')
    const stockRaw = cell(row, 'stock_qty')
    const specifications: Record<string, string | number | boolean> = {}
    for (const [key, idx] of Object.entries(index)) {
      if (!key.startsWith('attr:')) continue
      const code = key.slice(5)
      const value = String(row[idx] ?? '').trim()
      if (!value) continue
      const attr = (state.attributes[categoryId] ?? []).find((a) => a.code === code)
      if (!attr) continue
      if (attr.data_type === 'BOOLEAN') specifications[code] = boolCell(value)
      else if (attr.data_type === 'INTEGER' || attr.data_type === 'DECIMAL') {
        const n = Number(value)
        if (!Number.isFinite(n)) errors[`attr:${code}`] = 'مقدار باید عددی باشد.'
        else specifications[code] = n
      } else specifications[code] = value
    }
    if (Object.keys(errors).length) {
      row_errors.push({ row: rowNumber, errors })
      return
    }
    valid_rows.push({
      row: rowNumber,
      action: sku && existingSkus.has(sku) ? 'UPDATE' : 'CREATE',
      sku: sku || uniqueSku(state, `AUTO-${rid('imp').toUpperCase()}`),
      product_name,
      variant_name: cell(row, 'variant_name') || 'پیش‌فرض',
      description: cell(row, 'description'),
      pricing_type,
      fixed_price_toman: pricing_type === 'FIXED' ? fixed_price_toman : null,
      sales_unit,
      allow_decimal: boolCell(cell(row, 'allow_decimal') || 'true'),
      package_step,
      min_order_qty: minRaw === '' ? null : Number(minRaw),
      stock_qty: stockRaw === '' ? null : Number(stockRaw),
      specifications,
    })
  })
  return { total_rows: dataRows.length, valid_count: valid_rows.length, error_count: row_errors.length, valid_rows: valid_rows as unknown as Record<string, unknown>[], row_errors }
}

function syncOrderPayments(order: MockOrder) {
  order.paid_amount = order.payments.filter((p) => p.status === 'VERIFIED').reduce((s, p) => s + p.amount, 0)
  order.remaining_balance = order.total_amount - order.paid_amount
  order.updated_at = nowIso()
}

function recalcOrderKeepingDeposit(order: MockOrder) {
  const deposit = order.deposit_amount
  recalcOrder(order)
  order.deposit_amount = deposit
  order.remaining_balance = order.total_amount - order.paid_amount
}

function applySpecialistFields(state: MockAdminState, spec: AdminSpecialist, body: any) {
  if (body?.full_name !== undefined) {
    const full_name = textOf(body.full_name)
    if (!full_name) throw invalid('نام و نام خانوادگی الزامی است.', 'full_name')
    spec.full_name = full_name
  }
  if (body?.specialist_type !== undefined) {
    const type = textOf(body.specialist_type).toUpperCase()
    if (type !== 'ENGINEER' && type !== 'CONTRACTOR') throw invalid('نوع متخصص معتبر نیست.', 'specialist_type')
    spec.specialist_type = type
  }
  if (body?.categories !== undefined) {
    const ids = Array.isArray(body.categories) ? body.categories.map(String) : []
    spec.categories = ids.filter((id: string) => state.specialistCategories.some((c) => c.id === id))
    spec.category_details = state.specialistCategories
      .filter((c) => spec.categories.includes(c.id))
      .map((c) => ({ id: c.id, name: c.name, slug: c.slug }))
  }
  if (body?.operating_cities !== undefined) spec.operating_cities = linesOf(body.operating_cities)
  if (body?.specialty_tags !== undefined) spec.specialty_tags = linesOf(body.specialty_tags)
  if (body?.bio !== undefined) spec.bio = textOf(body.bio)
  if (body?.resume_summary !== undefined) spec.resume_summary = textOf(body.resume_summary)
  if (body?.experience_years !== undefined) spec.experience_years = Math.max(0, intOf(body.experience_years) ?? 0)
  if (body?.avatar_key !== undefined) spec.avatar_key = textOf(body.avatar_key) || null
  if (body?.internal_phone !== undefined) spec.internal_phone = textOf(body.internal_phone) || null
  if (body?.is_active !== undefined) spec.is_active = Boolean(body.is_active)
  spec.updated_at = nowIso()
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
      const staffAccount = staffAuthFor(phone, adminDb(db))
      if (staffAccount) {
        db.user.is_staff = true
        db.user.is_active = true
        db.user.role = staffAccount.role
        db.user.permissions = staffAccount.permissions
        if (!db.user.full_name) db.user.full_name = staffAccount.full_name
      } else {
        db.user.is_staff = false
        db.user.role = null
        db.user.permissions = []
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
  { method: 'GET', pattern: /^\/catalog\/categories\/$/, handler: () => publicCategories(adminDb(load())) },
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
  { method: 'GET', pattern: /^\/specialists\/categories\/$/, handler: () => publicSpecialistCategories(adminDb(load())) },
  {
    method: 'GET',
    pattern: /^\/specialists\/$/,
    handler: ({ query }) => {
      let items = [...publicSpecialists(adminDb(load()))]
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
      let items = [...publicPortfolio(adminDb(load()))]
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
      const item = publicPortfolio(adminDb(load())).find((p) => p.slug === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      return item
    },
  },
  { method: 'GET', pattern: /^\/team\/services\/$/, handler: () => publicServices(adminDb(load())) },
  {
    method: 'GET',
    pattern: /^\/team\/services\/([^/]+)\/$/,
    handler: ({ params }) => {
      const item = publicServices(adminDb(load())).find((s) => s.slug === decodeURIComponent(params[0]))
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
      const state = adminDb(db)
      const now = nowIso()
      const id = rid('led')
      const lead: AdminTeamServiceLead = {
        id,
        tracking_code: `TL-${nextSeq(db)}`,
        user: {
          id: db.user?.id ?? `guest-${id}`,
          phone_number: db.user?.phone_number ?? guest.phone_number ?? '',
          full_name: db.user?.full_name ?? guest.full_name ?? '',
        },
        service_type,
        project_city,
        area_sqm: String(area),
        description: typeof body?.description === 'string' ? body.description.trim() : '',
        status: 'NEW',
        created_at: now,
        updated_at: now,
      }
      state.leads.unshift(lead)
      save(db)
      const { user: _u, ...view } = lead
      return view
    },
  },
  // ----- admin: billing overview -----
  {
    method: 'GET',
    pattern: /^\/admin\/billing\/overview\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'orders.view')
      const payments = db.orders.flatMap((o) => o.payments)
      const sum = (list: PaymentRecord[]) => list.reduce((s, p) => s + p.amount, 0)
      const byType = new Map<PaymentType, { payment_type: PaymentType; count: number; total_amount: number; verified_amount: number }>()
      for (const p of payments) {
        const row = byType.get(p.payment_type) ?? { payment_type: p.payment_type, count: 0, total_amount: 0, verified_amount: 0 }
        row.count += 1
        row.total_amount += p.amount
        if (p.status === 'VERIFIED') row.verified_amount += p.amount
        byType.set(p.payment_type, row)
      }
      const byStatus = new Map<PaymentStatus, { status: PaymentStatus; count: number; total_amount: number }>()
      for (const p of payments) {
        const row = byStatus.get(p.status) ?? { status: p.status, count: 0, total_amount: 0 }
        row.count += 1
        row.total_amount += p.amount
        byStatus.set(p.status, row)
      }
      const active = db.orders.filter((o) => o.status !== 'CANCELLED')
      return {
        orders: {
          count: active.length,
          cancelled_count: db.orders.length - active.length,
          total_contract_amount: active.reduce((s, o) => s + o.total_amount, 0),
          total_paid_amount: active.reduce((s, o) => s + o.paid_amount, 0),
          total_remaining_balance: active.reduce((s, o) => s + o.remaining_balance, 0),
        },
        payments: {
          verified_total: sum(payments.filter((p) => p.status === 'VERIFIED')),
          pending_total: sum(payments.filter((p) => p.status === 'PENDING')),
          bounced_total: sum(payments.filter((p) => p.status === 'BOUNCED')),
          failed_total: sum(payments.filter((p) => p.status === 'FAILED')),
          by_type: [...byType.values()],
          by_status: [...byStatus.values()],
        },
      } satisfies FinancialOverview
    },
  },

  // ----- admin: roles -----
  {
    method: 'GET',
    pattern: /^\/admin\/roles\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'roles.manage')
      return adminDb(db).roles
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/roles\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'roles.manage')
      const state = adminDb(db)
      const name = textOf(body?.name)
      if (!name) throw invalid('نام نقش الزامی است.', 'name')
      if (state.roles.some((r) => r.name === name)) throw invalid('نقشی با این نام از قبل وجود دارد.', 'name')
      const role: AdminRole = { id: rid('role'), name, permissions: cleanPermissions(body?.permissions) }
      state.roles.push(role)
      audit(db, state, 'role.create', 'AdminRole', role.id, { after: role })
      save(db)
      return role
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/roles\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'roles.manage')
      const role = adminDb(db).roles.find((r) => r.id === decodeURIComponent(params[0]))
      if (!role) throw new ApiError(404, 'NOT_FOUND', 'نقش مورد نظر پیدا نشد.')
      return role
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/roles\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'roles.manage')
      const state = adminDb(db)
      const role = state.roles.find((r) => r.id === decodeURIComponent(params[0]))
      if (!role) throw new ApiError(404, 'NOT_FOUND', 'نقش مورد نظر پیدا نشد.')
      if (body?.name !== undefined) {
        const name = textOf(body.name)
        if (!name) throw invalid('نام نقش الزامی است.', 'name')
        if (state.roles.some((r) => r.id !== role.id && r.name === name)) throw invalid('نقشی با این نام از قبل وجود دارد.', 'name')
        role.name = name
      }
      if (body?.permissions !== undefined) role.permissions = cleanPermissions(body.permissions)
      for (const member of state.staff) {
        if (member.role?.id === role.id) {
          member.role = { id: role.id, name: role.name }
          member.role_name = role.name
        }
      }
      if (db.user?.role?.id === role.id) {
        db.user.role = { id: role.id, name: role.name }
        db.user.permissions = [...role.permissions]
      }
      audit(db, state, 'role.update', 'AdminRole', role.id, { after: role })
      save(db)
      return role
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/roles\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'roles.manage')
      const state = adminDb(db)
      const index = state.roles.findIndex((r) => r.id === decodeURIComponent(params[0]))
      if (index < 0) throw new ApiError(404, 'NOT_FOUND', 'نقش مورد نظر پیدا نشد.')
      const role = state.roles[index]!
      if (state.staff.some((m) => m.role?.id === role.id)) {
        throw new ApiError(409, 'CONFLICT', 'این نقش به کارکنان اختصاص داده شده و قابل حذف نیست.')
      }
      state.roles.splice(index, 1)
      audit(db, state, 'role.delete', 'AdminRole', role.id, { before: role })
      save(db)
      return undefined
    },
  },

  // ----- admin: staff -----
  {
    method: 'GET',
    pattern: /^\/admin\/staff\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'staff.manage')
      return adminDb(db).staff
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/staff\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'staff.manage')
      const state = adminDb(db)
      const rawPhone = String(body?.phone_number ?? '')
      if (!isValidIranMobile(rawPhone)) throw invalid('شماره موبایل معتبر نیست.', 'phone_number')
      const phone = toE164(rawPhone)
      if (state.staff.some((m) => m.phone_number === phone)) throw invalid('کارمندی با این شماره موبایل از قبل وجود دارد.', 'phone_number')
      const role = state.roles.find((r) => r.id === String(body?.role ?? '')) ?? null
      const member: StaffMember = {
        id: rid('staff'),
        phone_number: phone,
        full_name: textOf(body?.full_name) || null,
        role: role ? { id: role.id, name: role.name } : null,
        role_name: role?.name ?? null,
        is_active: true,
        is_staff: true,
        date_joined: nowIso(),
      }
      state.staff.unshift(member)
      syncStaffUser(db, state, member)
      audit(db, state, 'staff.create', 'User', member.id, { after: { phone_number: phone, role: member.role_name } })
      save(db)
      return member
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/staff\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'staff.manage')
      const state = adminDb(db)
      const member = state.staff.find((m) => m.id === decodeURIComponent(params[0]))
      if (!member) throw new ApiError(404, 'NOT_FOUND', 'کارمند مورد نظر پیدا نشد.')
      if (body?.full_name !== undefined) member.full_name = textOf(body.full_name) || null
      if (body?.role !== undefined) {
        const role = state.roles.find((r) => r.id === String(body.role ?? '')) ?? null
        member.role = role ? { id: role.id, name: role.name } : null
        member.role_name = role?.name ?? null
      }
      if (body?.is_active !== undefined) member.is_active = Boolean(body.is_active)
      syncStaffUser(db, state, member)
      audit(db, state, 'staff.update', 'User', member.id, { after: { full_name: member.full_name, role: member.role_name, is_active: member.is_active } })
      save(db)
      return member
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/staff\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      const actor = requireAdmin(db, 'staff.manage')
      const state = adminDb(db)
      const member = state.staff.find((m) => m.id === decodeURIComponent(params[0]))
      if (!member) throw new ApiError(404, 'NOT_FOUND', 'کارمند مورد نظر پیدا نشد.')
      if (member.phone_number === actor.phone_number) throw new ApiError(409, 'CONFLICT', 'نمی‌توانید حساب مدیریتی خود را غیرفعال کنید.')
      member.is_active = false
      syncStaffUser(db, state, member)
      audit(db, state, 'staff.deactivate', 'User', member.id, {})
      save(db)
      return undefined
    },
  },

  // ----- admin: audit logs -----
  {
    method: 'GET',
    pattern: /^\/admin\/audit-logs\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'audit_logs.view')
      let items = adminDb(db).audit
      if (query.action) items = items.filter((l) => l.action.toLowerCase().includes(query.action!.toLowerCase()))
      if (query.entity_type) items = items.filter((l) => l.entity_type.toLowerCase().includes(query.entity_type!.toLowerCase()))
      return items
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/audit-logs\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'audit_logs.view')
      const log = adminDb(db).audit.find((l) => l.id === decodeURIComponent(params[0]))
      if (!log) throw new ApiError(404, 'NOT_FOUND', 'رخداد مورد نظر پیدا نشد.')
      return log
    },
  },

  // ----- admin: catalog categories & attributes -----
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/categories\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      return [...adminDb(db).categories].sort((a, b) => a.path.localeCompare(b.path))
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/categories\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const name = textOf(body?.name)
      if (!name) throw invalid('نام دسته‌بندی الزامی است.', 'name')
      const parentId = textOf(body?.parent) || null
      const parent = parentId ? state.categories.find((c) => c.id === parentId) : null
      if (parentId && !parent) throw invalid('دسته‌بندی والد معتبر نیست.', 'parent')
      let slug = textOf(body?.slug)
      if (slug) {
        if (state.categories.some((c) => c.slug === slug)) throw invalid('دسته‌بندی دیگری با این نامک وجود دارد.', 'slug')
      } else slug = uniqueSlug(state.categories.map((c) => c.slug), name)
      const id = rid('cat')
      const now = nowIso()
      const category: AdminCategory = {
        id,
        parent: parent?.id ?? null,
        name,
        slug,
        path: `${parent?.path ?? ''}${id}/`,
        sort_order: intOf(body?.sort_order) ?? 0,
        is_active: body?.is_active !== undefined ? Boolean(body.is_active) : true,
        created_at: now,
        updated_at: now,
      }
      state.categories.push(category)
      audit(db, state, 'catalog.category.create', 'Category', category.id, { after: { name, slug, parent: category.parent } })
      save(db)
      return category
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const category = adminDb(db).categories.find((c) => c.id === decodeURIComponent(params[0]))
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      return category
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const category = state.categories.find((c) => c.id === decodeURIComponent(params[0]))
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      if (body?.name !== undefined) {
        const name = textOf(body.name)
        if (!name) throw invalid('نام دسته‌بندی الزامی است.', 'name')
        category.name = name
      }
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک نمی‌تواند خالی باشد.', 'slug')
        if (state.categories.some((c) => c.id !== category.id && c.slug === slug)) throw invalid('دسته‌بندی دیگری با این نامک وجود دارد.', 'slug')
        category.slug = slug
      }
      if (body?.parent !== undefined) {
        const parentId = textOf(body.parent) || null
        if (parentId && !state.categories.some((c) => c.id === parentId)) throw invalid('دسته‌بندی والد معتبر نیست.', 'parent')
        if (parentId && categoriesDescendantIds(state, category.id).includes(parentId)) throw invalid('دسته‌بندی نمی‌تواند زیرمجموعهٔ خودش باشد.', 'parent')
        category.parent = parentId
      }
      if (body?.sort_order !== undefined) category.sort_order = intOf(body.sort_order) ?? 0
      if (body?.is_active !== undefined) category.is_active = Boolean(body.is_active)
      category.updated_at = nowIso()
      refreshCategoryPaths(state)
      for (const p of state.products) {
        const cat = state.categories.find((c) => c.id === p.category.id)
        if (cat) p.category = { id: cat.id, name: cat.name, slug: cat.slug }
      }
      audit(db, state, 'catalog.category.update', 'Category', category.id, { after: { name: category.name, slug: category.slug, parent: category.parent } })
      save(db)
      return category
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const category = state.categories.find((c) => c.id === id)
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      if (state.categories.some((c) => c.parent === id)) throw new ApiError(409, 'CONFLICT', 'ابتدا زیردسته‌ها را حذف یا جابه‌جا کنید.')
      if (state.products.some((p) => p.category.id === id)) throw new ApiError(409, 'CONFLICT', 'این دسته‌بندی محصول دارد و قابل حذف نیست.')
      state.categories = state.categories.filter((c) => c.id !== id)
      delete state.attributes[id]
      audit(db, state, 'catalog.category.delete', 'Category', id, { before: { name: category.name } })
      save(db)
      return undefined
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/attributes\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      return adminDb(db).attributes[decodeURIComponent(params[0])] ?? []
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/attributes\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      if (!state.categories.some((c) => c.id === categoryId)) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      const name = textOf(body?.name)
      const code = textOf(body?.code)
      if (!name) throw invalid('نام ویژگی الزامی است.', 'name')
      if (!/^[a-z][a-z0-9_]*$/.test(code)) throw invalid('کد ویژگی باید با حرف لاتین کوچک شروع شود و فقط شامل حروف کوچک، عدد و _ باشد.', 'code')
      const list = state.attributes[categoryId] ?? []
      if (list.some((a) => a.code === code)) throw invalid('ویژگی دیگری با این کد در این دسته وجود دارد.', 'code')
      const data_type = textOf(body?.data_type).toUpperCase()
      if (!['TEXT', 'INTEGER', 'DECIMAL', 'SELECT', 'BOOLEAN'].includes(data_type)) throw invalid('نوع داده معتبر نیست.', 'data_type')
      const now = nowIso()
      const attribute: AdminCategoryAttribute = {
        id: rid('attr'),
        category: categoryId,
        name,
        code,
        data_type: data_type as AdminCategoryAttribute['data_type'],
        options: data_type === 'SELECT' ? linesOf(body?.options) : null,
        unit_label: textOf(body?.unit_label) || null,
        is_required: Boolean(body?.is_required),
        is_filterable: Boolean(body?.is_filterable),
        created_at: now,
        updated_at: now,
      }
      if (data_type === 'SELECT' && !attribute.options?.length) throw invalid('برای ویژگی انتخابی حداقل یک گزینه وارد کنید.', 'options')
      state.attributes[categoryId] = [...list, attribute]
      audit(db, state, 'catalog.attribute.create', 'CategoryAttribute', attribute.id, { after: { name, code } })
      save(db)
      return attribute
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/attributes\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      const list = state.attributes[categoryId] ?? []
      const attribute = list.find((a) => a.id === decodeURIComponent(String(params[1] ?? '')))
      if (!attribute) throw new ApiError(404, 'NOT_FOUND', 'ویژگی مورد نظر پیدا نشد.')
      if (body?.name !== undefined) {
        const name = textOf(body.name)
        if (!name) throw invalid('نام ویژگی الزامی است.', 'name')
        attribute.name = name
      }
      if (body?.code !== undefined) {
        const code = textOf(body.code)
        if (!/^[a-z][a-z0-9_]*$/.test(code)) throw invalid('کد ویژگی باید با حرف لاتین کوچک شروع شود و فقط شامل حروف کوچک، عدد و _ باشد.', 'code')
        if (list.some((a) => a.id !== attribute.id && a.code === code)) throw invalid('ویژگی دیگری با این کد در این دسته وجود دارد.', 'code')
        attribute.code = code
      }
      if (body?.data_type !== undefined) {
        const data_type = textOf(body.data_type).toUpperCase()
        if (!['TEXT', 'INTEGER', 'DECIMAL', 'SELECT', 'BOOLEAN'].includes(data_type)) throw invalid('نوع داده معتبر نیست.', 'data_type')
        attribute.data_type = data_type as AdminCategoryAttribute['data_type']
      }
      if (body?.options !== undefined) attribute.options = linesOf(body.options)
      if (attribute.data_type === 'SELECT' && !attribute.options?.length) throw invalid('برای ویژگی انتخابی حداقل یک گزینه وارد کنید.', 'options')
      if (attribute.data_type !== 'SELECT') attribute.options = null
      if (body?.unit_label !== undefined) attribute.unit_label = textOf(body.unit_label) || null
      if (body?.is_required !== undefined) attribute.is_required = Boolean(body.is_required)
      if (body?.is_filterable !== undefined) attribute.is_filterable = Boolean(body.is_filterable)
      attribute.updated_at = nowIso()
      audit(db, state, 'catalog.attribute.update', 'CategoryAttribute', attribute.id, { after: { name: attribute.name, code: attribute.code } })
      save(db)
      return attribute
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/attributes\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      const id = decodeURIComponent(String(params[1] ?? ''))
      const list = state.attributes[categoryId] ?? []
      if (!list.some((a) => a.id === id)) throw new ApiError(404, 'NOT_FOUND', 'ویژگی مورد نظر پیدا نشد.')
      state.attributes[categoryId] = list.filter((a) => a.id !== id)
      audit(db, state, 'catalog.attribute.delete', 'CategoryAttribute', id, {})
      save(db)
      return undefined
    },
  },

  // ----- admin: catalog import / export -----
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/import-template\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      if (!state.categories.some((c) => c.id === categoryId)) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      return csvBlob([importHeaders(state, categoryId)])
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/export\/$/,
    handler: ({ params, query }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      const category = state.categories.find((c) => c.id === categoryId)
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      refreshCategoryPaths(state)
      const descendants = categoriesDescendantIds(state, category.id)
      const headers = importHeaders(state, categoryId)
      const attrCodes = headers.filter((h) => h.startsWith('attr:')).map((h) => h.replace(/^attr:/, '').replace(/\*$/, ''))
      const search = (query.search ?? '').trim().toLowerCase()
      const rows: unknown[][] = [headers]
      for (const p of state.products) {
        if (!descendants.includes(p.category.id)) continue
        if (query.is_active === 'true' && !p.is_active) continue
        if (query.is_active === 'false' && p.is_active) continue
        if (query.pricing_type && !p.variants.some((v) => v.pricing_type === query.pricing_type)) continue
        if (search && !(`${p.name} ${p.slug}`.toLowerCase().includes(search) || p.variants.some((v) => v.sku.toLowerCase().includes(search)))) continue
        for (const v of p.variants) {
          rows.push([
            v.sku,
            p.name,
            v.variant_name,
            p.description,
            v.pricing_type,
            v.fixed_price ?? '',
            v.sales_unit,
            v.allow_decimal_quantity,
            v.package_step,
            v.min_order_quantity ?? '',
            v.stock_quantity ?? '',
            ...attrCodes.map((code) => p.specifications[code] ?? ''),
          ])
        }
      }
      return csvBlob(rows)
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/categories\/([^/]+)\/import-preview\/$/,
    handler: async ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const categoryId = decodeURIComponent(params[0])
      const category = state.categories.find((c) => c.id === categoryId)
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      const file = bodyField(body, 'file')
      if (!(typeof File !== 'undefined' && file instanceof File) || !file.size) throw invalid('فایل ورودی الزامی است.', 'file')
      const now = nowIso()
      const job: ImportJob = {
        id: rid('imp'),
        category: { id: category.id, name: category.name, slug: category.slug },
        uploaded_by: db.user?.id ?? '',
        file_key: `imports/${rid('file')}-${file.name}`,
        status: 'PREVIEW_READY',
        summary: {},
        created_at: now,
        updated_at: now,
      }
      if (!/\.csv$/i.test(file.name)) {
        job.status = 'FAILED'
        job.summary = { error: 'در حالت نمایشی فقط فایل CSV قابل پردازش است؛ قالب را دانلود کنید و در قالب CSV ذخیره و بارگذاری کنید.' }
      } else {
        try {
          const table = parseCsv(await file.text())
          if (!table.length) throw invalid('فایل ارسالی خالی است.', 'file')
          job.summary = previewImport(state, categoryId, table[0]!, table.slice(1))
        } catch (err) {
          if (err instanceof ApiError) throw err
          job.status = 'FAILED'
          job.summary = { error: 'خواندن فایل ناموفق بود.' }
        }
      }
      state.importJobs.unshift(job)
      audit(db, state, 'catalog.import.preview', 'ImportJob', job.id, { status: job.status, category: category.name })
      save(db)
      return job
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/import-jobs\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      return adminDb(db).importJobs
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/import-jobs\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const job = adminDb(db).importJobs.find((j) => j.id === decodeURIComponent(params[0]))
      if (!job) throw new ApiError(404, 'NOT_FOUND', 'کار واردات مورد نظر پیدا نشد.')
      return job
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/import-jobs\/([^/]+)\/commit\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const job = state.importJobs.find((j) => j.id === decodeURIComponent(params[0]))
      if (!job) throw new ApiError(404, 'NOT_FOUND', 'کار واردات مورد نظر پیدا نشد.')
      if (job.status === 'COMPLETED') return job
      if (job.status !== 'PREVIEW_READY') throw invalid('این کار واردات آماده ثبت نیست.', 'status')
      const rows = (job.summary.valid_rows ?? []) as unknown as ImportRow[]
      if (!rows.length) throw invalid('هیچ ردیف معتبری برای ثبت وجود ندارد.', 'valid_rows')
      const category = state.categories.find((c) => c.id === job.category.id)
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی مورد نظر پیدا نشد.')
      const now = nowIso()
      let created = 0
      let updated = 0
      for (const row of rows) {
        let product = state.products.find((p) => p.variants.some((v) => v.sku === row.sku))
        if (product) {
          const variant = product.variants.find((v) => v.sku === row.sku)!
          variant.variant_name = row.variant_name || variant.variant_name
          variant.pricing_type = row.pricing_type as PricingType
          variant.fixed_price = row.pricing_type === 'FIXED' ? row.fixed_price_toman : null
          variant.sales_unit = row.sales_unit
          variant.allow_decimal_quantity = row.allow_decimal
          variant.package_step = String(row.package_step)
          variant.min_order_quantity = row.min_order_qty === null ? null : String(row.min_order_qty)
          variant.stock_quantity = row.stock_qty === null ? null : String(row.stock_qty)
          variant.updated_at = now
          if (row.description) product.description = row.description
          product.specifications = { ...product.specifications, ...row.specifications }
          product.updated_at = now
          updated += 1
          continue
        }
        product = state.products.find((p) => p.category.id === category.id && p.name === row.product_name)
        if (!product) {
          product = {
            id: rid('prd'),
            category: { id: category.id, name: category.name, slug: category.slug },
            name: row.product_name,
            slug: uniqueSlug(state.products.map((p) => p.slug), row.product_name),
            description: row.description,
            specifications: { ...row.specifications },
            is_active: true,
            media: [],
            variants: [],
            created_at: now,
            updated_at: now,
          }
          state.products.unshift(product)
        }
        product.variants.push({
          id: rid('var'),
          product: product.id,
          sku: row.sku,
          variant_name: row.variant_name,
          pricing_type: row.pricing_type as PricingType,
          fixed_price: row.pricing_type === 'FIXED' ? row.fixed_price_toman : null,
          sales_unit: row.sales_unit,
          allow_decimal_quantity: row.allow_decimal,
          package_step: String(row.package_step),
          min_order_quantity: row.min_order_qty === null ? null : String(row.min_order_qty),
          stock_quantity: row.stock_qty === null ? null : String(row.stock_qty),
          is_active: true,
          is_default: product.variants.length === 0,
          created_at: now,
          updated_at: now,
        })
        created += 1
      }
      job.status = 'COMPLETED'
      job.summary = { ...job.summary, committed: { created, updated, total: rows.length } }
      job.updated_at = now
      audit(db, state, 'catalog.import.commit', 'ImportJob', job.id, { created, updated })
      save(db)
      return job
    },
  },

  // ----- admin: catalog products & variants -----
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/products\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      return adminDb(db).products
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/products\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const category = state.categories.find((c) => c.id === textOf(body?.category))
      if (!category) throw invalid('دسته‌بندی انتخاب‌شده معتبر نیست.', 'category')
      const name = textOf(body?.name)
      if (!name) throw invalid('نام محصول الزامی است.', 'name')
      let slug = textOf(body?.slug)
      if (slug) {
        if (state.products.some((p) => p.slug === slug)) throw invalid('محصول دیگری با این نامک وجود دارد.', 'slug')
      } else slug = uniqueSlug(state.products.map((p) => p.slug), name)
      const now = nowIso()
      const id = rid('prd')
      const product: AdminProduct = {
        id,
        category: { id: category.id, name: category.name, slug: category.slug },
        name,
        slug,
        description: textOf(body?.description),
        specifications: specificationsOf(body?.specifications),
        is_active: body?.is_active !== undefined ? Boolean(body.is_active) : true,
        media: mediaFromPayload(body?.media),
        variants: [],
        created_at: now,
        updated_at: now,
      }
      state.products.unshift(product)
      const variantsIn = Array.isArray(body?.variants) ? body.variants : []
      for (const raw of variantsIn) product.variants.push(normalizeVariant(state, raw, id))
      if (product.variants.filter((v) => v.is_default).length > 1) throw invalid('فقط یک واریانت می‌تواند پیش‌فرض باشد.', 'variants')
      if (product.variants.length) ensureSingleDefault(product)
      else {
        // Backend auto-creates a default QUOTE variant when none are supplied.
        product.variants.push({
          id: rid('var'),
          product: id,
          sku: uniqueSku(state, `AUTO-${rid('x').slice(-6).toUpperCase()}`),
          variant_name: 'پیش‌فرض',
          pricing_type: 'QUOTE',
          fixed_price: null,
          sales_unit: 'عدد',
          allow_decimal_quantity: true,
          package_step: '1.000',
          min_order_quantity: null,
          stock_quantity: null,
          is_active: true,
          is_default: true,
          created_at: now,
          updated_at: now,
        })
      }
      audit(db, state, 'catalog.product.create', 'Product', product.id, { after: { name, slug } })
      save(db)
      return product
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const product = adminDb(db).products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      return product
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const product = state.products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      if (body?.category !== undefined) {
        const category = state.categories.find((c) => c.id === textOf(body.category))
        if (!category) throw invalid('دسته‌بندی انتخاب‌شده معتبر نیست.', 'category')
        product.category = { id: category.id, name: category.name, slug: category.slug }
      }
      if (body?.name !== undefined) {
        const name = textOf(body.name)
        if (!name) throw invalid('نام محصول الزامی است.', 'name')
        product.name = name
      }
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک نمی‌تواند خالی باشد.', 'slug')
        if (state.products.some((p) => p.id !== product.id && p.slug === slug)) throw invalid('محصول دیگری با این نامک وجود دارد.', 'slug')
        product.slug = slug
      }
      if (body?.description !== undefined) product.description = textOf(body.description)
      if (body?.specifications !== undefined) product.specifications = specificationsOf(body.specifications)
      if (body?.is_active !== undefined) product.is_active = Boolean(body.is_active)
      if (body?.media !== undefined) product.media = mediaFromPayload(body.media, product.media)
      product.updated_at = nowIso()
      audit(db, state, 'catalog.product.update', 'Product', product.id, { after: { name: product.name, slug: product.slug } })
      save(db)
      return product
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const product = state.products.find((p) => p.id === id)
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      state.products = state.products.filter((p) => p.id !== id)
      audit(db, state, 'catalog.product.delete', 'Product', id, { before: { name: product.name } })
      save(db)
      return undefined
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/variants\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const product = adminDb(db).products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      return product.variants
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/variants\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const product = state.products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      const variant = normalizeVariant(state, body ?? {}, product.id)
      if (variant.is_default && product.variants.some((v) => v.is_default)) throw invalid('فقط یک واریانت می‌تواند پیش‌فرض باشد.', 'is_default')
      product.variants.push(variant)
      ensureSingleDefault(product)
      product.updated_at = nowIso()
      audit(db, state, 'catalog.variant.create', 'ProductVariant', variant.id, { after: { sku: variant.sku, product: product.name } })
      save(db)
      return variant
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/variants\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const product = state.products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      const index = product.variants.findIndex((v) => v.id === decodeURIComponent(String(params[1] ?? '')))
      if (index < 0) throw new ApiError(404, 'NOT_FOUND', 'واریانت مورد نظر پیدا نشد.')
      const existing = product.variants[index]!
      const updated = normalizeVariant(state, body ?? {}, product.id, existing)
      if (updated.is_default && !existing.is_default && product.variants.some((v) => v.is_default)) throw invalid('فقط یک واریانت می‌تواند پیش‌فرض باشد.', 'is_default')
      product.variants[index] = updated
      ensureSingleDefault(product)
      product.updated_at = nowIso()
      audit(db, state, 'catalog.variant.update', 'ProductVariant', updated.id, { after: { sku: updated.sku, product: product.name } })
      save(db)
      return updated
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/catalog\/products\/([^/]+)\/variants\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'catalog.manage')
      const state = adminDb(db)
      const product = state.products.find((p) => p.id === decodeURIComponent(params[0]))
      if (!product) throw new ApiError(404, 'NOT_FOUND', 'محصول مورد نظر پیدا نشد.')
      const id = decodeURIComponent(String(params[1] ?? ''))
      if (!product.variants.some((v) => v.id === id)) throw new ApiError(404, 'NOT_FOUND', 'واریانت مورد نظر پیدا نشد.')
      if (product.variants.length <= 1) throw new ApiError(409, 'CONFLICT', 'هر محصول باید حداقل یک واریانت داشته باشد.')
      product.variants = product.variants.filter((v) => v.id !== id)
      ensureSingleDefault(product)
      product.updated_at = nowIso()
      audit(db, state, 'catalog.variant.delete', 'ProductVariant', id, { before: { product: product.name } })
      save(db)
      return undefined
    },
  },

  // ----- admin: quotes -----
  {
    method: 'GET',
    pattern: /^\/admin\/quotes\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'quotes.respond')
      expireQuotes(db)
      let items = [...db.quotes]
      if (query.status) items = items.filter((q) => q.status === query.status)
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        items = items.filter((q) => {
          const user = adminQuoteUser(db, q)
          return q.tracking_code.toLowerCase().includes(s) || user.phone_number.toLowerCase().includes(s) || (user.full_name ?? '').toLowerCase().includes(s)
        })
      }
      return items.sort((a, b) => b.created_at.localeCompare(a.created_at)).map((q) => adminQuoteView(db, q))
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/quotes\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'quotes.respond')
      expireQuotes(db)
      const quote = db.quotes.find((q) => q.id === decodeURIComponent(params[0]))
      if (!quote) throw new ApiError(404, 'NOT_FOUND', 'درخواست استعلام پیدا نشد.')
      return adminQuoteView(db, quote)
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/quotes\/([^/]+)\/items\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      const actor = requireAdmin(db, 'quotes.respond')
      expireQuotes(db)
      const quote = db.quotes.find((q) => q.id === decodeURIComponent(params[0]))
      if (!quote) throw new ApiError(404, 'NOT_FOUND', 'درخواست استعلام پیدا نشد.')
      const item = quote.items.find((i) => i.id === decodeURIComponent(String(params[1] ?? '')))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'قلم استعلام پیدا نشد.')
      if (item.status !== 'PENDING') throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'فقط اقلام در انتظار قیمت قابل پاسخ هستند.')
      const price = intOf(body?.quoted_unit_price)
      if (price === null || price < 1) throw invalid('قیمت اعلام‌شده باید عددی مثبت (تومان) باشد.', 'quoted_unit_price')
      const hours = intOf(body?.validity_hours) ?? adminDb(db).settings.default_quote_validity_hours
      if (hours < 1 || hours > 8760) throw invalid('مدت اعتبار باید بین ۱ تا ۸۷۶۰ ساعت باشد.', 'validity_hours')
      const now = Date.now()
      item.status = 'QUOTED'
      item.quoted_unit_price = price
      item.admin_note = textOf(body?.admin_note) || null
      item.quoted_by = actor.id
      item.quoted_at = new Date(now).toISOString()
      item.expires_at = new Date(now + hours * 3600_000).toISOString()
      recomputeQuoteStatus(quote)
      for (const i of quote.items) i.quote_request_status = quote.status
      audit(db, adminDb(db), 'quote.respond_item', 'QuoteRequestItem', item.id, { quote: quote.tracking_code, price })
      pushNotification(db, 'پاسخ استعلام ثبت شد', `استعلام ${quote.tracking_code} پاسخ داده شد.`, { type: 'quote_answered', tracking_code: quote.tracking_code })
      save(db)
      return item
    },
  },

  // ----- admin: orders & payments -----
  {
    method: 'GET',
    pattern: /^\/admin\/orders\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'orders.view')
      expireQuotes(db)
      let items = [...db.orders]
      if (query.status) items = items.filter((o) => o.status === query.status)
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        const phone = (db.user?.phone_number ?? '').toLowerCase()
        const name = (db.user?.full_name ?? '').toLowerCase()
        items = items.filter(
          (o) =>
            o.order_number.toLowerCase().includes(s) ||
            o.items.some((i) => i.sku_snapshot.toLowerCase().includes(s)) ||
            (phone && phone.includes(s)) ||
            (name && name.includes(s)),
        )
      }
      return items.sort((a, b) => b.created_at.localeCompare(a.created_at)).map(orderToListItem)
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/orders\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'orders.view')
      return presentOrder(findOrder(db, decodeURIComponent(params[0])))
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/orders\/([^/]+)\/set-shipping\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'orders.set_shipping')
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'AWAITING_SHIPPING_QUOTE') throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'برای این سفارش هزینه حمل قابل اعلام نیست.')
      const cost = intOf(body?.shipping_cost)
      if (cost === null || cost < 0) throw invalid('هزینه حمل باید عددی مثبت یا صفر باشد.', 'shipping_cost')
      order.shipping_cost = cost
      order.shipping_note = textOf(body?.shipping_note) || null
      order.status = 'AWAITING_CONTRACT_ACCEPTANCE'
      recalcOrder(order)
      audit(db, adminDb(db), 'order.set_shipping', 'Order', order.id, { order_number: order.order_number, shipping_cost: cost })
      pushNotification(db, 'هزینه حمل اعلام شد', `هزینه حمل سفارش ${order.order_number} اعلام شد. برای ادامه، قرارداد را بررسی و تأیید کنید.`, {
        type: 'shipping_set',
        order_number: order.order_number,
      })
      save(db)
      return presentOrder(order)
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/orders\/([^/]+)\/status\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'orders.change_status')
      const order = findOrder(db, decodeURIComponent(params[0]))
      const target = textOf(body?.status).toUpperCase()
      if (target !== 'COMPLETED' && target !== 'CANCELLED') throw invalid('وضعیت انتخاب‌شده معتبر نیست.', 'status')
      if (order.status === 'COMPLETED' || order.status === 'CANCELLED') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'وضعیت این سفارش نهایی است و قابل تغییر نیست.', { status: ['وضعیت نهایی است.'] })
      }
      if (target === 'COMPLETED') {
        if (order.status !== 'DEPOSIT_PAID_IN_PROGRESS') {
          throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'سفارش تنها پس از پرداخت بیعانه و در وضعیت «در حال انجام» قابل تکمیل است.', { status: ['وضعیت نامعتبر است.'] })
        }
        if (order.remaining_balance > 0) {
          throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'تا زمان تسویه کامل مانده قرارداد، سفارش قابل تکمیل نیست.', { remaining_balance: ['مانده قرارداد صفر نیست.'] })
        }
      }
      order.status = target
      order.updated_at = nowIso()
      audit(db, adminDb(db), 'order.update_status', 'Order', order.id, { order_number: order.order_number, status: target })
      if (target === 'CANCELLED') {
        pushNotification(db, 'سفارش لغو شد', `سفارش ${order.order_number} توسط پشتیبانی لغو شد.`, { type: 'order_cancelled', order_number: order.order_number })
      }
      save(db)
      return presentOrder(order)
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/orders\/([^/]+)\/revise-items\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'orders.edit_post_deposit')
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'DEPOSIT_PAID_IN_PROGRESS') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'ویرایش اقلام فقط پس از پرداخت بیعانه و در وضعیت در حال انجام مجاز است.')
      }
      const reason = textOf(body?.reason)
      if (!reason) throw invalid('ثبت دلیل ویرایش الزامی است.', 'reason')
      const updates: { item_id: string; quantity: string }[] = Array.isArray(body?.items) ? body.items : []
      const adds: { variant_id: string; quantity: string }[] = Array.isArray(body?.add_items) ? body.add_items : []
      const removals: string[] = Array.isArray(body?.remove_item_ids) ? body.remove_item_ids.map(String) : []
      if (!updates.length && !adds.length && !removals.length) throw invalid('حداقل یک تغییر برای ویرایش سفارش الزامی است.')
      const before = order.items.map((i) => ({ id: i.id, sku: i.sku_snapshot, quantity: i.quantity, line_total: i.line_total }))
      for (const u of updates) {
        const item = order.items.find((i) => i.id === String(u.item_id))
        if (!item) throw invalid('آیتم مورد نظر در این سفارش یافت نشد.', 'items')
        const fv = findVariant(item.variant_id)
        if (!fv) throw invalid('واریانت مربوط به آیتم سفارش یافت نشد.', 'items')
        const qty = validateQuantity(fv.variant, Number(u.quantity)).effective
        item.quantity = String(qty)
        item.line_total = Math.round(qty * item.unit_price)
      }
      for (const id of removals) {
        if (!order.items.some((i) => i.id === id)) throw invalid('آیتم مورد نظر در این سفارش یافت نشد.', 'items')
        order.items = order.items.filter((i) => i.id !== id)
      }
      for (const a of adds) {
        const fv = findVariant(String(a.variant_id))
        if (!fv) throw invalid('واریانت انتخابی فعال نیست.', 'add_items')
        if (fv.variant.pricing_type !== 'FIXED' || fv.variant.fixed_price === null) throw invalid('افزودن واریانت استعلامی در ویرایش سفارش مجاز نیست.', 'add_items')
        const qty = validateQuantity(fv.variant, Number(a.quantity)).effective
        order.items.push({
          id: rid('oit'),
          variant_id: fv.variant.id,
          product_name_snapshot: fv.product.name,
          variant_name_snapshot: fv.variant.variant_name,
          sku_snapshot: fv.variant.sku,
          sales_unit_snapshot: fv.variant.sales_unit,
          pricing_source: 'FIXED',
          source_quote_item_id: null,
          quote_expires_at: null,
          quantity: String(qty),
          unit_price: fv.variant.fixed_price,
          line_total: Math.round(qty * fv.variant.fixed_price),
        })
      }
      if (!order.items.length) throw invalid('سفارش باید حداقل یک آیتم داشته باشد.', 'items')
      recalcOrderKeepingDeposit(order)
      order.revisions.unshift({
        id: rid('rev'),
        edited_by: db.user?.id ?? '',
        reason,
        previous_snapshot: { items: before, total_amount: before.reduce((s, i) => s + i.line_total, 0) + order.shipping_cost },
        new_snapshot: {
          items: order.items.map((i) => ({ id: i.id, sku: i.sku_snapshot, quantity: i.quantity, line_total: i.line_total })),
          total_amount: order.total_amount,
        },
        created_at: nowIso(),
      })
      audit(db, adminDb(db), 'order.revise_items', 'Order', order.id, { order_number: order.order_number, reason })
      save(db)
      return presentOrder(order)
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/orders\/([^/]+)\/payments\/manual\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'payments.record_manual')
      const order = findOrder(db, decodeURIComponent(params[0]))
      if (order.status !== 'DEPOSIT_PAID_IN_PROGRESS') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'ثبت پرداخت دستی تنها پس از پرداخت بیعانه و در وضعیت در حال انجام مجاز است.')
      }
      const payment_type = textOf(bodyField(body, 'payment_type')) as PaymentRecord['payment_type']
      if (!['MANUAL_CASH', 'MANUAL_BANK_TRANSFER', 'MANUAL_CHECK', 'MANUAL_INSTALLMENT'].includes(payment_type)) {
        throw invalid('نوع پرداخت دستی معتبر نیست.', 'payment_type')
      }
      const amount = intOf(bodyField(body, 'amount'))
      if (amount === null || amount <= 0) throw invalid('مبلغ پرداخت باید عددی مثبت باشد.', 'amount')
      let status = textOf(bodyField(body, 'status')).toUpperCase()
      if (!status) status = payment_type === 'MANUAL_CASH' || payment_type === 'MANUAL_BANK_TRANSFER' ? 'VERIFIED' : 'PENDING'
      if (status !== 'PENDING' && status !== 'VERIFIED') throw invalid('وضعیت اولیه پرداخت دستی باید PENDING یا VERIFIED باشد.', 'status')
      const rawDue = textOf(bodyField(body, 'check_due_date'))
      if (payment_type === 'MANUAL_CHECK' && !rawDue) throw invalid('برای پرداخت چکی، تاریخ سررسید الزامی است.', 'check_due_date')
      const attachment = bodyField(body, 'attachment')
      const hasAttachment = typeof File !== 'undefined' && attachment instanceof File && attachment.size > 0
      if (hasAttachment && (attachment as File).size > 5 * 1024 * 1024) throw invalid('حجم فایل پیوست نباید بیشتر از ۵ مگابایت باشد.', 'attachment')
      const now = nowIso()
      const payment: PaymentRecord = {
        id: rid('pay'),
        order_number: order.order_number,
        payment_type,
        status: status as PaymentRecord['status'],
        amount,
        gateway_name: null,
        reference_number: textOf(bodyField(body, 'reference_number')) || null,
        check_due_date: payment_type === 'MANUAL_CHECK' ? rawDue : null,
        notes: textOf(bodyField(body, 'notes')) || null,
        paid_at: textOf(bodyField(body, 'paid_at')) || now,
        created_at: now,
        has_attachment: hasAttachment,
      }
      order.payments.unshift(payment)
      syncOrderPayments(order)
      audit(db, adminDb(db), 'payment.record_manual', 'PaymentRecord', payment.id, { order_number: order.order_number, amount, payment_type, status })
      save(db)
      return payment
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/payments\/([^/]+)\/status\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'payments.update_status')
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
      if (!order || !payment) throw new ApiError(404, 'NOT_FOUND', 'پرداخت مورد نظر پیدا نشد.')
      const rawTarget = textOf(body?.status).toUpperCase()
      const target = rawTarget === 'CLEARED' ? 'VERIFIED' : rawTarget
      if (target !== 'PENDING' && target !== 'VERIFIED' && target !== 'BOUNCED') {
        throw invalid('وضعیت پرداخت باید PENDING، VERIFIED یا BOUNCED باشد.', 'status')
      }
      if (!payment.payment_type.startsWith('MANUAL_')) {
        throw invalid('وضعیت پرداخت‌های آنلاین فقط از طریق درگاه قابل تغییر است.', 'payment_type')
      }
      if (payment.status !== target) {
        payment.status = target as PaymentRecord['status']
        if (target === 'VERIFIED' && !payment.paid_at) payment.paid_at = nowIso()
        syncOrderPayments(order)
        audit(db, adminDb(db), 'payment.update_status', 'PaymentRecord', payment.id, { order_number: order.order_number, status: target })
        save(db)
      }
      return payment
    },
  },

  // ----- admin: specialist categories -----
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/categories\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      return [...adminDb(db).specialistCategories].sort((a, b) => a.path.localeCompare(b.path))
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/specialists\/categories\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const name = textOf(body?.name)
      if (!name) throw invalid('نام دسته‌بندی الزامی است.', 'name')
      const parentId = textOf(body?.parent) || null
      const parent = parentId ? state.specialistCategories.find((c) => c.id === parentId) : null
      if (parentId && !parent) throw invalid('دسته‌بندی والد معتبر نیست.', 'parent')
      let slug = textOf(body?.slug)
      if (slug) {
        if (state.specialistCategories.some((c) => c.slug === slug)) throw invalid('دسته‌بندی تخصصی دیگری با این نامک وجود دارد.', 'slug')
      } else slug = uniqueSlug(state.specialistCategories.map((c) => c.slug), name)
      const id = rid('spc-cat')
      const now = nowIso()
      const category: AdminSpecialistCategory = {
        id,
        parent: parent?.id ?? null,
        name,
        slug,
        path: `${parent ? `${parent.path}/` : ''}${slug}`,
        sort_order: intOf(body?.sort_order) ?? 0,
        created_at: now,
        updated_at: now,
      }
      state.specialistCategories.push(category)
      audit(db, state, 'specialists.category.create', 'SpecialistCategory', id, { after: { name, slug } })
      save(db)
      return category
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/specialists\/categories\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const category = state.specialistCategories.find((c) => c.id === decodeURIComponent(params[0]))
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی تخصصی مورد نظر پیدا نشد.')
      if (body?.name !== undefined) {
        const name = textOf(body.name)
        if (!name) throw invalid('نام دسته‌بندی الزامی است.', 'name')
        category.name = name
      }
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک نمی‌تواند خالی باشد.', 'slug')
        if (state.specialistCategories.some((c) => c.id !== category.id && c.slug === slug)) throw invalid('دسته‌بندی تخصصی دیگری با این نامک وجود دارد.', 'slug')
        category.slug = slug
      }
      if (body?.parent !== undefined) {
        const parentId = textOf(body.parent) || null
        if (parentId) {
          if (!state.specialistCategories.some((c) => c.id === parentId)) throw invalid('دسته‌بندی والد معتبر نیست.', 'parent')
          let cursor: AdminSpecialistCategory | undefined = category
          while (cursor) {
            if (cursor.id === parentId) throw invalid('دسته‌بندی نمی‌تواند زیرمجموعهٔ خودش باشد.', 'parent')
            const parentIdOfCursor: string | null = cursor.parent
            cursor = parentIdOfCursor ? state.specialistCategories.find((c) => c.id === parentIdOfCursor) : undefined
          }
        }
        category.parent = parentId
      }
      if (body?.sort_order !== undefined) category.sort_order = intOf(body.sort_order) ?? 0
      category.updated_at = nowIso()
      const pathOf = (c: AdminSpecialistCategory, seen: Set<string>): string => {
        if (seen.has(c.id)) return c.slug
        seen.add(c.id)
        const parent = c.parent ? state.specialistCategories.find((x) => x.id === c.parent) : undefined
        return parent ? `${pathOf(parent, seen)}/${c.slug}` : c.slug
      }
      for (const c of state.specialistCategories) c.path = pathOf(c, new Set())
      for (const spec of state.specialists) {
        spec.category_details = state.specialistCategories
          .filter((c) => spec.categories.includes(c.id))
          .map((c) => ({ id: c.id, name: c.name, slug: c.slug }))
      }
      audit(db, state, 'specialists.category.update', 'SpecialistCategory', category.id, { after: { name: category.name, slug: category.slug } })
      save(db)
      return category
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/specialists\/categories\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const category = state.specialistCategories.find((c) => c.id === id)
      if (!category) throw new ApiError(404, 'NOT_FOUND', 'دسته‌بندی تخصصی مورد نظر پیدا نشد.')
      if (state.specialistCategories.some((c) => c.parent === id) || state.specialists.some((s) => s.categories.includes(id))) {
        throw new ApiError(409, 'CONFLICT', 'این دسته‌بندی قابل حذف نیست؛ ابتدا زیرمجموعه‌ها یا متخصصان مرتبط را جابه‌جا کنید.')
      }
      state.specialistCategories = state.specialistCategories.filter((c) => c.id !== id)
      audit(db, state, 'specialists.category.delete', 'SpecialistCategory', id, { before: { name: category.name } })
      save(db)
      return undefined
    },
  },

  // ----- admin: specialist project requests & settings -----
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/requests\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      let items = [...db.requests]
      if (query.status) items = items.filter((r) => r.status === query.status)
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        items = items.filter((r) => {
          const view = adminProjectRequestView(db, r)
          return (
            r.tracking_code.toLowerCase().includes(s) ||
            r.project_city.toLowerCase().includes(s) ||
            view.employer.phone_number.toLowerCase().includes(s) ||
            view.employer.full_name.toLowerCase().includes(s) ||
            view.specialist.full_name.toLowerCase().includes(s)
          )
        })
      }
      return items.sort((a, b) => b.created_at.localeCompare(a.created_at)).map((r) => adminProjectRequestView(db, r))
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/requests\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const request = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!request) throw new ApiError(404, 'NOT_FOUND', 'درخواست پروژه مورد نظر پیدا نشد.')
      return adminProjectRequestView(db, request)
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/specialists\/requests\/([^/]+)\/proposal\/$/,
    handler: ({ params, body }) => {
      const db = load()
      const actor = requireAdmin(db, 'specialists.manage')
      const request = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!request) throw new ApiError(404, 'NOT_FOUND', 'درخواست پروژه مورد نظر پیدا نشد.')
      if (!['SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED'].includes(request.status)) {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'برای این درخواست دیگر نمی‌توان پیشنهاد ثبت کرد.')
      }
      const price = intOf(body?.proposed_price)
      if (price === null || price <= 0) throw invalid('قیمت پیشنهادی باید عددی مثبت باشد.', 'proposed_price')
      const duration = textOf(body?.estimated_duration)
      const terms = textOf(body?.execution_terms)
      if (!duration) throw invalid('مدت زمان اجرا را وارد کنید.', 'estimated_duration')
      if (!terms) throw invalid('شرایط اجرا را وارد کنید.', 'execution_terms')
      const now = nowIso()
      const existing = request.proposal
      const proposal: SpecialistProposal = {
        id: existing?.id ?? rid('prp'),
        proposed_price: price,
        estimated_duration: duration,
        execution_terms: terms,
        admin_notes: textOf(body?.admin_notes),
        created_at: existing?.created_at ?? now,
        updated_at: now,
      }
      request.proposal = proposal
      request.status = 'PROPOSAL_RECEIVED'
      request.updated_at = now
      audit(db, adminDb(db), existing ? 'specialists.request.proposal_update' : 'specialists.request.proposal', 'ProjectRequest', request.id, { proposed_price: price })
      pushNotification(db, 'پیشنهاد اجرا ثبت شد', `برای درخواست ${request.tracking_code} پیشنهاد اجرا ثبت شد.`, {
        type: 'specialist_proposal_submitted',
        request_id: request.id,
      })
      save(db)
      return { ...proposal, project_request: request.id, submitted_by: actor.id } satisfies AdminSpecialistProposal
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/specialists\/requests\/([^/]+)\/status\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const request = db.requests.find((r) => r.id === decodeURIComponent(params[0]))
      if (!request) throw new ApiError(404, 'NOT_FOUND', 'درخواست پروژه مورد نظر پیدا نشد.')
      const target = textOf(body?.status).toUpperCase()
      if (target !== 'UNDER_REVIEW' && target !== 'CANCELLED') throw invalid('وضعیت انتخاب‌شده معتبر نیست.', 'status')
      if (request.status !== 'SUBMITTED') {
        throw new ApiError(409, 'INVALID_STATE_TRANSITION', 'تغییر وضعیت دستی تنها برای درخواست‌های ثبت‌شده و در انتظار بررسی امکان‌پذیر است.')
      }
      request.status = target
      request.updated_at = nowIso()
      audit(db, adminDb(db), 'specialists.request.status', 'ProjectRequest', request.id, { status: target })
      if (target === 'CANCELLED') {
        pushNotification(db, 'درخواست پروژه لغو شد', `درخواست ${request.tracking_code} توسط پشتیبانی لغو شد.`, { type: 'specialist_request_cancelled', request_id: request.id })
      }
      save(db)
      return adminProjectRequestView(db, request)
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/system-settings\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      return adminDb(db).settings
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/system-settings\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const next = { ...state.settings }
      if (body?.default_quote_validity_hours !== undefined) {
        const n = intOf(body.default_quote_validity_hours)
        if (n === null || n < 1) throw invalid('مدت اعتبار پیش‌فرض استعلام باید حداقل ۱ ساعت باشد.', 'default_quote_validity_hours')
        next.default_quote_validity_hours = n
      }
      if (body?.deposit_percentage !== undefined) {
        const raw = String(body.deposit_percentage).trim()
        const n = Number(raw)
        if (!raw || !Number.isFinite(n) || n < 0 || n > 999.99) throw invalid('درصد بیعانه معتبر نیست.', 'deposit_percentage')
        next.deposit_percentage = n.toFixed(2)
      }
      if (body?.max_active_specialist_requests_per_user !== undefined) {
        const n = intOf(body.max_active_specialist_requests_per_user)
        if (n === null || n < 1) throw invalid('سقف درخواست‌های فعال باید حداقل ۱ باشد.', 'max_active_specialist_requests_per_user')
        next.max_active_specialist_requests_per_user = n
      }
      if (body?.contract_template_html !== undefined) next.contract_template_html = typeof body.contract_template_html === 'string' ? body.contract_template_html : ''
      next.updated_at = nowIso()
      state.settings = next
      audit(db, state, 'settings.update', 'SystemSetting', next.id, { after: { ...next } })
      save(db)
      return next
    },
  },

  // ----- admin: specialists & portfolio items -----
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      let items = [...adminDb(db).specialists]
      if (query.type === 'ENGINEER' || query.type === 'CONTRACTOR') items = items.filter((s) => s.specialist_type === query.type)
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        items = items.filter((x) => x.full_name.toLowerCase().includes(s) || x.slug.toLowerCase().includes(s) || (x.internal_phone ?? '').includes(s))
      }
      return items.sort((a, b) => Number(b.is_active) - Number(a.is_active) || a.full_name.localeCompare(b.full_name, 'fa'))
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/specialists\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const full_name = textOf(body?.full_name)
      if (!full_name) throw invalid('نام و نام خانوادگی الزامی است.', 'full_name')
      const specialist_type = textOf(body?.specialist_type).toUpperCase()
      if (specialist_type !== 'ENGINEER' && specialist_type !== 'CONTRACTOR') throw invalid('نوع متخصص معتبر نیست.', 'specialist_type')
      let slug = textOf(body?.slug)
      if (slug) {
        if (state.specialists.some((s) => s.slug === slug)) throw invalid('متخصصی با این نامک از قبل وجود دارد.', 'slug')
      } else slug = uniqueSlug(state.specialists.map((s) => s.slug), full_name)
      const now = nowIso()
      const specialist: AdminSpecialist = {
        id: rid('spc'),
        full_name,
        slug,
        specialist_type,
        categories: [],
        category_details: [],
        operating_cities: [],
        bio: '',
        specialty_tags: [],
        experience_years: 0,
        resume_summary: '',
        avatar_key: null,
        internal_phone: null,
        is_active: true,
        portfolio_items: [],
        created_at: now,
        updated_at: now,
      }
      applySpecialistFields(state, specialist, { ...body, full_name, specialist_type, slug })
      state.specialists.push(specialist)
      audit(db, state, 'specialists.specialist.create', 'Specialist', specialist.id, { after: { full_name, slug } })
      save(db)
      return specialist
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const specialist = adminDb(db).specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      return specialist
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/specialists\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const specialist = state.specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک نمی‌تواند خالی باشد.', 'slug')
        if (state.specialists.some((s) => s.id !== specialist.id && s.slug === slug)) throw invalid('متخصصی با این نامک از قبل وجود دارد.', 'slug')
        specialist.slug = slug
      }
      applySpecialistFields(state, specialist, body ?? {})
      audit(db, state, 'specialists.specialist.update', 'Specialist', specialist.id, { after: { full_name: specialist.full_name, slug: specialist.slug } })
      save(db)
      return specialist
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/specialists\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const specialist = state.specialists.find((s) => s.id === id)
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      state.specialists = state.specialists.filter((s) => s.id !== id)
      audit(db, state, 'specialists.specialist.delete', 'Specialist', id, { before: { full_name: specialist.full_name } })
      save(db)
      return undefined
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/specialists\/([^/]+)\/portfolio\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const specialist = adminDb(db).specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      return specialist.portfolio_items
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/specialists\/([^/]+)\/portfolio\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const specialist = state.specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      const title = textOf(body?.title)
      if (!title) throw invalid('عنوان نمونه‌کار الزامی است.', 'title')
      const now = nowIso()
      const item = {
        id: rid('spf'),
        title,
        description: textOf(body?.description),
        city: textOf(body?.city),
        media_keys: linesOf(body?.media_keys),
        created_at: now,
        updated_at: now,
      }
      specialist.portfolio_items.push(item)
      specialist.updated_at = now
      audit(db, state, 'specialists.portfolio.create', 'SpecialistPortfolioItem', item.id, { specialist: specialist.full_name, title })
      save(db)
      return item
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/specialists\/([^/]+)\/portfolio\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const specialist = state.specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      const item = specialist.portfolio_items.find((p) => p.id === decodeURIComponent(String(params[1] ?? '')))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      if (body?.title !== undefined) {
        const title = textOf(body.title)
        if (!title) throw invalid('عنوان نمونه‌کار الزامی است.', 'title')
        item.title = title
      }
      if (body?.description !== undefined) item.description = textOf(body.description)
      if (body?.city !== undefined) item.city = textOf(body.city)
      if (body?.media_keys !== undefined) item.media_keys = linesOf(body.media_keys)
      item.updated_at = nowIso()
      specialist.updated_at = item.updated_at
      audit(db, state, 'specialists.portfolio.update', 'SpecialistPortfolioItem', item.id, { specialist: specialist.full_name, title: item.title })
      save(db)
      return item
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/specialists\/([^/]+)\/portfolio\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'specialists.manage')
      const state = adminDb(db)
      const specialist = state.specialists.find((s) => s.id === decodeURIComponent(params[0]))
      if (!specialist) throw new ApiError(404, 'NOT_FOUND', 'متخصص مورد نظر پیدا نشد.')
      const id = decodeURIComponent(String(params[1] ?? ''))
      if (!specialist.portfolio_items.some((p) => p.id === id)) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      specialist.portfolio_items = specialist.portfolio_items.filter((p) => p.id !== id)
      specialist.updated_at = nowIso()
      audit(db, state, 'specialists.portfolio.delete', 'SpecialistPortfolioItem', id, { specialist: specialist.full_name })
      save(db)
      return undefined
    },
  },

  // ----- admin: CMS portfolio, services, leads -----
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/portfolio\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      let items = [...adminDb(db).portfolio]
      if (query.category) items = items.filter((p) => p.category_label.toLowerCase() === query.category!.toLowerCase())
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        items = items.filter((p) => p.title.toLowerCase().includes(s) || p.slug.toLowerCase().includes(s) || p.description.toLowerCase().includes(s))
      }
      return items.sort((a, b) => a.sort_order - b.sort_order || b.created_at.localeCompare(a.created_at))
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/cms\/portfolio\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const title = textOf(body?.title)
      const slug = textOf(body?.slug)
      const category_label = textOf(body?.category_label)
      if (!title) throw invalid('عنوان پروژه الزامی است.', 'title')
      if (!slug) throw invalid('نامک (slug) الزامی است.', 'slug')
      if (!category_label) throw invalid('دسته‌بندی پروژه الزامی است.', 'category_label')
      if (state.portfolio.some((p) => p.slug === slug)) throw invalid('نمونه‌کاری با این نامک از قبل وجود دارد.', 'slug')
      const now = nowIso()
      const item: AdminTeamPortfolio = {
        id: rid('tp'),
        title,
        slug,
        category_label,
        description: textOf(body?.description),
        location: textOf(body?.location),
        completion_year: intOf(body?.completion_year),
        media_keys: linesOf(body?.media_keys),
        is_active: body?.is_active !== undefined ? Boolean(body.is_active) : true,
        sort_order: intOf(body?.sort_order) ?? 0,
        created_at: now,
        updated_at: now,
      }
      state.portfolio.push(item)
      audit(db, state, 'cms.portfolio.create', 'TeamPortfolio', item.id, { after: { title, slug } })
      save(db)
      return item
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/portfolio\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const item = adminDb(db).portfolio.find((p) => p.id === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      return item
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/cms\/portfolio\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const item = state.portfolio.find((p) => p.id === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      if (body?.title !== undefined) {
        const title = textOf(body.title)
        if (!title) throw invalid('عنوان پروژه الزامی است.', 'title')
        item.title = title
      }
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک (slug) الزامی است.', 'slug')
        if (state.portfolio.some((p) => p.id !== item.id && p.slug === slug)) throw invalid('نمونه‌کاری با این نامک از قبل وجود دارد.', 'slug')
        item.slug = slug
      }
      if (body?.category_label !== undefined) {
        const label = textOf(body.category_label)
        if (!label) throw invalid('دسته‌بندی پروژه الزامی است.', 'category_label')
        item.category_label = label
      }
      if (body?.description !== undefined) item.description = textOf(body.description)
      if (body?.location !== undefined) item.location = textOf(body.location)
      if (body?.completion_year !== undefined) item.completion_year = intOf(body.completion_year)
      if (body?.media_keys !== undefined) item.media_keys = linesOf(body.media_keys)
      if (body?.is_active !== undefined) item.is_active = Boolean(body.is_active)
      if (body?.sort_order !== undefined) item.sort_order = intOf(body.sort_order) ?? 0
      item.updated_at = nowIso()
      audit(db, state, 'cms.portfolio.update', 'TeamPortfolio', item.id, { after: { title: item.title, slug: item.slug } })
      save(db)
      return item
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/cms\/portfolio\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const item = state.portfolio.find((p) => p.id === id)
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'نمونه‌کار مورد نظر پیدا نشد.')
      state.portfolio = state.portfolio.filter((p) => p.id !== id)
      audit(db, state, 'cms.portfolio.delete', 'TeamPortfolio', id, { before: { title: item.title } })
      save(db)
      return undefined
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/services\/$/,
    handler: () => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      return [...adminDb(db).services].sort((a, b) => a.sort_order - b.sort_order)
    },
  },
  {
    method: 'POST',
    pattern: /^\/admin\/cms\/services\/$/,
    handler: ({ body }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const title = textOf(body?.title)
      const slug = textOf(body?.slug)
      if (!title) throw invalid('عنوان خدمت الزامی است.', 'title')
      if (!slug) throw invalid('نامک (slug) الزامی است.', 'slug')
      if (state.services.some((s) => s.slug === slug)) throw invalid('خدمتی با این نامک از قبل وجود دارد.', 'slug')
      const now = nowIso()
      const item: AdminTeamService = {
        id: rid('ts'),
        title,
        slug,
        summary: textOf(body?.summary),
        description: textOf(body?.description),
        features: linesOf(body?.features),
        media_keys: linesOf(body?.media_keys),
        is_active: body?.is_active !== undefined ? Boolean(body.is_active) : true,
        sort_order: intOf(body?.sort_order) ?? 0,
        created_at: now,
        updated_at: now,
      }
      state.services.push(item)
      audit(db, state, 'cms.service.create', 'TeamService', item.id, { after: { title, slug } })
      save(db)
      return item
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/services\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const item = adminDb(db).services.find((s) => s.id === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'خدمت مورد نظر پیدا نشد.')
      return item
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/cms\/services\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const item = state.services.find((s) => s.id === decodeURIComponent(params[0]))
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'خدمت مورد نظر پیدا نشد.')
      if (body?.title !== undefined) {
        const title = textOf(body.title)
        if (!title) throw invalid('عنوان خدمت الزامی است.', 'title')
        item.title = title
      }
      if (body?.slug !== undefined) {
        const slug = textOf(body.slug)
        if (!slug) throw invalid('نامک (slug) الزامی است.', 'slug')
        if (state.services.some((s) => s.id !== item.id && s.slug === slug)) throw invalid('خدمتی با این نامک از قبل وجود دارد.', 'slug')
        item.slug = slug
      }
      if (body?.summary !== undefined) item.summary = textOf(body.summary)
      if (body?.description !== undefined) item.description = textOf(body.description)
      if (body?.features !== undefined) item.features = linesOf(body.features)
      if (body?.media_keys !== undefined) item.media_keys = linesOf(body.media_keys)
      if (body?.is_active !== undefined) item.is_active = Boolean(body.is_active)
      if (body?.sort_order !== undefined) item.sort_order = intOf(body.sort_order) ?? 0
      item.updated_at = nowIso()
      audit(db, state, 'cms.service.update', 'TeamService', item.id, { after: { title: item.title, slug: item.slug } })
      save(db)
      return item
    },
  },
  {
    method: 'DELETE',
    pattern: /^\/admin\/cms\/services\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const id = decodeURIComponent(params[0])
      const item = state.services.find((s) => s.id === id)
      if (!item) throw new ApiError(404, 'NOT_FOUND', 'خدمت مورد نظر پیدا نشد.')
      state.services = state.services.filter((s) => s.id !== id)
      audit(db, state, 'cms.service.delete', 'TeamService', id, { before: { title: item.title } })
      save(db)
      return undefined
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/leads\/$/,
    handler: ({ query }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      let items = [...adminDb(db).leads]
      if (query.status) items = items.filter((l) => l.status === query.status)
      if (query.search) {
        const s = query.search.trim().toLowerCase()
        items = items.filter(
          (l) =>
            l.service_type.toLowerCase().includes(s) ||
            l.project_city.toLowerCase().includes(s) ||
            l.description.toLowerCase().includes(s) ||
            l.user.phone_number.toLowerCase().includes(s) ||
            l.user.full_name.toLowerCase().includes(s),
        )
      }
      return items.sort((a, b) => b.created_at.localeCompare(a.created_at))
    },
  },
  {
    method: 'GET',
    pattern: /^\/admin\/cms\/leads\/([^/]+)\/$/,
    handler: ({ params }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const lead = adminDb(db).leads.find((l) => l.id === decodeURIComponent(params[0]))
      if (!lead) throw new ApiError(404, 'NOT_FOUND', 'سرنخ مورد نظر پیدا نشد.')
      return lead
    },
  },
  {
    method: 'PATCH',
    pattern: /^\/admin\/cms\/leads\/([^/]+)\/$/,
    handler: ({ params, body }) => {
      const db = load()
      requireAdmin(db, 'cms.manage')
      const state = adminDb(db)
      const lead = state.leads.find((l) => l.id === decodeURIComponent(params[0]))
      if (!lead) throw new ApiError(404, 'NOT_FOUND', 'سرنخ مورد نظر پیدا نشد.')
      const target = textOf(body?.status).toUpperCase()
      if (target !== 'NEW' && target !== 'CONTACTED' && target !== 'ARCHIVED') throw invalid('وضعیت انتخاب‌شده معتبر نیست.', 'status')
      lead.status = target
      lead.updated_at = nowIso()
      audit(db, state, 'cms.lead.status', 'TeamServiceLead', lead.id, { status: target })
      save(db)
      return lead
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
