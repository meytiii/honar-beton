import { apiDownload, apiRequest, isMockMode } from './http'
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
  OrderDetail,
  OrderList,
  Paginated,
  PaymentRecord,
  QuoteItemRead,
  SpecialistPortfolioItem,
  StaffMember,
  SystemSetting,
} from '~/types/api'

const MEDIA_MAX_BYTES = 5 * 1024 * 1024
const MEDIA_MAX_SIDE = 1280

function readAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(new Error('خواندن فایل تصویر ناموفق بود.'))
    reader.readAsDataURL(file)
  })
}

// Mock upload: downscale to a small data URL so it fits in the localStorage mock DB and
// mediaUrl() passes it straight to <img>. Real mode has no public-media upload endpoint yet.
async function mockImageKey(file: File): Promise<string> {
  const url = URL.createObjectURL(file)
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const image = new Image()
      image.onload = () => resolve(image)
      image.onerror = () => reject(new Error('تصویر انتخاب‌شده قابل خواندن نیست.'))
      image.src = url
    })
    const scale = Math.min(1, MEDIA_MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale))
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale))
    const ctx = canvas.getContext('2d')
    if (!ctx) return readAsDataUrl(file)
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    const out = canvas.toDataURL('image/webp', 0.82)
    return out.startsWith('data:image/') ? out : readAsDataUrl(file)
  } finally {
    URL.revokeObjectURL(url)
  }
}

/** Uploads an admin media image; returns the key to store in the product/specialist/CMS payload. */
export async function adminUploadMedia(file: File): Promise<{ file_key: string }> {
  if (!file.type.startsWith('image/')) throw new Error('فقط فایل تصویری مجاز است.')
  if (file.size > MEDIA_MAX_BYTES) throw new Error('حجم تصویر نباید بیشتر از ۵ مگابایت باشد.')
  // shortcut: mock keeps the image inline as a data URL; swap for the backend upload endpoint once it exists
  if (isMockMode()) return { file_key: await mockImageKey(file) }
  throw new Error('آپلود تصویر هنوز در بک‌اند پیاده‌سازی نشده است.')
}

// Typed admin-panel endpoints (mirrors backend /api/v1/admin/**, see backend/docs/openapi.yaml).
// Admin lists are plain arrays (no pagination), except the fallback guard below.

type AdminQuery = Record<string, string | number | boolean | undefined>

async function adminList<T>(path: string, query?: AdminQuery): Promise<T[]> {
  const res = await apiRequest<T[] | Paginated<T>>('GET', path, { query })
  return Array.isArray(res) ? res : res.results
}

function enc(v: string): string {
  return encodeURIComponent(v)
}

export function adminGetBillingOverview(): Promise<FinancialOverview> {
  return apiRequest('GET', '/admin/billing/overview/')
}

// ----- Roles, staff, audit logs -----

export function adminGetRoles(): Promise<AdminRole[]> {
  return adminList('/admin/roles/')
}
export function adminCreateRole(payload: { name: string; permissions: string[] }): Promise<AdminRole> {
  return apiRequest('POST', '/admin/roles/', { body: payload })
}
export function adminUpdateRole(id: string, payload: { name?: string; permissions?: string[] }): Promise<AdminRole> {
  return apiRequest('PATCH', `/admin/roles/${enc(id)}/`, { body: payload })
}
export async function adminDeleteRole(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/roles/${enc(id)}/`)
}

export function adminGetStaff(): Promise<StaffMember[]> {
  return adminList('/admin/staff/')
}
export function adminCreateStaff(payload: { phone_number: string; full_name?: string | null; role?: string | null }): Promise<StaffMember> {
  return apiRequest('POST', '/admin/staff/', { body: payload })
}
export function adminUpdateStaff(id: string, payload: { full_name?: string | null; role?: string | null; is_active?: boolean }): Promise<StaffMember> {
  return apiRequest('PATCH', `/admin/staff/${enc(id)}/`, { body: payload })
}
export async function adminDeactivateStaff(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/staff/${enc(id)}/`)
}

export function adminGetAuditLogs(query?: { action?: string; entity_type?: string }): Promise<AuditLog[]> {
  return adminList('/admin/audit-logs/', query)
}

// ----- Catalog: categories and attributes -----

export function adminGetCategories(): Promise<AdminCategory[]> {
  return adminList('/admin/catalog/categories/')
}
export function adminCreateCategory(payload: Partial<AdminCategory> & { name: string }): Promise<AdminCategory> {
  return apiRequest('POST', '/admin/catalog/categories/', { body: payload })
}
export function adminUpdateCategory(id: string, payload: Partial<AdminCategory>): Promise<AdminCategory> {
  return apiRequest('PATCH', `/admin/catalog/categories/${enc(id)}/`, { body: payload })
}
export async function adminDeleteCategory(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/catalog/categories/${enc(id)}/`)
}

export function adminGetCategoryAttributes(categoryId: string): Promise<AdminCategoryAttribute[]> {
  return adminList(`/admin/catalog/categories/${enc(categoryId)}/attributes/`)
}
export function adminCreateCategoryAttribute(
  categoryId: string,
  payload: Partial<AdminCategoryAttribute> & { name: string; code: string; data_type: string },
): Promise<AdminCategoryAttribute> {
  return apiRequest('POST', `/admin/catalog/categories/${enc(categoryId)}/attributes/`, { body: payload })
}
export function adminUpdateCategoryAttribute(categoryId: string, id: string, payload: Partial<AdminCategoryAttribute>): Promise<AdminCategoryAttribute> {
  return apiRequest('PATCH', `/admin/catalog/categories/${enc(categoryId)}/attributes/${enc(id)}/`, { body: payload })
}
export async function adminDeleteCategoryAttribute(categoryId: string, id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/catalog/categories/${enc(categoryId)}/attributes/${enc(id)}/`)
}

// ----- Catalog: bulk import/export -----

export function adminDownloadImportTemplate(categoryId: string): Promise<Blob> {
  return apiDownload(`/admin/catalog/categories/${enc(categoryId)}/import-template/`)
}
export function adminExportCategoryProducts(categoryId: string, query?: AdminQuery): Promise<Blob> {
  return apiDownload(`/admin/catalog/categories/${enc(categoryId)}/export/`, query)
}
export function adminImportPreview(categoryId: string, file: File): Promise<ImportJob> {
  const form = new FormData()
  form.append('file', file)
  return apiRequest('POST', `/admin/catalog/categories/${enc(categoryId)}/import-preview/`, { body: form })
}
export function adminGetImportJobs(): Promise<ImportJob[]> {
  return adminList('/admin/catalog/import-jobs/')
}
export function adminCommitImportJob(jobId: string): Promise<ImportJob> {
  return apiRequest('POST', `/admin/catalog/import-jobs/${enc(jobId)}/commit/`)
}

// ----- Catalog: products and variants -----

export function adminGetProducts(): Promise<AdminProduct[]> {
  return adminList('/admin/catalog/products/')
}
export function adminCreateProduct(payload: Record<string, unknown>): Promise<AdminProduct> {
  return apiRequest('POST', '/admin/catalog/products/', { body: payload })
}
export function adminUpdateProduct(id: string, payload: Record<string, unknown>): Promise<AdminProduct> {
  return apiRequest('PATCH', `/admin/catalog/products/${enc(id)}/`, { body: payload })
}
export async function adminDeleteProduct(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/catalog/products/${enc(id)}/`)
}
export function adminCreateVariant(productId: string, payload: Record<string, unknown>): Promise<AdminProductVariant> {
  return apiRequest('POST', `/admin/catalog/products/${enc(productId)}/variants/`, { body: payload })
}
export function adminUpdateVariant(productId: string, id: string, payload: Record<string, unknown>): Promise<AdminProductVariant> {
  return apiRequest('PATCH', `/admin/catalog/products/${enc(productId)}/variants/${enc(id)}/`, { body: payload })
}
export async function adminDeleteVariant(productId: string, id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/catalog/products/${enc(productId)}/variants/${enc(id)}/`)
}

// ----- Quotes -----

export function adminGetQuotes(query?: { status?: string; search?: string }): Promise<AdminQuoteRequest[]> {
  return adminList('/admin/quotes/', query)
}
export function adminGetQuote(id: string): Promise<AdminQuoteRequest> {
  return apiRequest('GET', `/admin/quotes/${enc(id)}/`)
}
export function adminRespondQuoteItem(
  quoteId: string,
  itemId: string,
  payload: { quoted_unit_price: number; validity_hours?: number; admin_note?: string },
): Promise<QuoteItemRead> {
  return apiRequest('PATCH', `/admin/quotes/${enc(quoteId)}/items/${enc(itemId)}/`, { body: payload })
}

// ----- Orders and payments -----

export function adminGetOrders(query?: { status?: string; search?: string }): Promise<OrderList[]> {
  return adminList('/admin/orders/', query)
}
export function adminGetOrder(orderNumber: string): Promise<OrderDetail> {
  return apiRequest('GET', `/admin/orders/${enc(orderNumber)}/`)
}
export function adminSetShipping(orderNumber: string, payload: { shipping_cost: number; shipping_note?: string | null }): Promise<OrderDetail> {
  return apiRequest('POST', `/admin/orders/${enc(orderNumber)}/set-shipping/`, { body: payload })
}
export function adminSetOrderStatus(orderNumber: string, status: 'COMPLETED' | 'CANCELLED'): Promise<OrderDetail> {
  return apiRequest('PATCH', `/admin/orders/${enc(orderNumber)}/status/`, { body: { status } })
}
export function adminReviseOrderItems(
  orderNumber: string,
  payload: {
    reason: string
    items?: { item_id: string; quantity: string }[]
    add_items?: { variant_id: string; quantity: string }[]
    remove_item_ids?: string[]
  },
): Promise<OrderDetail> {
  return apiRequest('POST', `/admin/orders/${enc(orderNumber)}/revise-items/`, { body: payload })
}

export interface ManualPaymentPayload {
  payment_type: 'MANUAL_CASH' | 'MANUAL_BANK_TRANSFER' | 'MANUAL_CHECK' | 'MANUAL_INSTALLMENT'
  amount: number
  paid_at?: string | null
  reference_number?: string | null
  check_due_date?: string | null
  status?: 'PENDING' | 'VERIFIED'
  notes?: string | null
  attachment?: File | null
}

export function adminRecordManualPayment(orderNumber: string, payload: ManualPaymentPayload): Promise<PaymentRecord> {
  const { attachment, ...fields } = payload
  let body: unknown = fields
  if (attachment) {
    const form = new FormData()
    for (const [k, v] of Object.entries(fields)) {
      if (v !== undefined && v !== null && v !== '') form.append(k, String(v))
    }
    form.append('attachment', attachment)
    body = form
  }
  return apiRequest('POST', `/admin/orders/${enc(orderNumber)}/payments/manual/`, { body })
}
export function adminUpdatePaymentStatus(paymentId: string, status: 'PENDING' | 'VERIFIED' | 'BOUNCED'): Promise<PaymentRecord> {
  return apiRequest('PATCH', `/admin/payments/${enc(paymentId)}/status/`, { body: { status } })
}

// ----- Specialists, categories, portfolio items, project requests, system settings -----

export function adminGetSpecialists(query?: { type?: string; search?: string }): Promise<AdminSpecialist[]> {
  return adminList('/admin/specialists/', query)
}
export function adminCreateSpecialist(payload: Record<string, unknown>): Promise<AdminSpecialist> {
  return apiRequest('POST', '/admin/specialists/', { body: payload })
}
export function adminUpdateSpecialist(id: string, payload: Record<string, unknown>): Promise<AdminSpecialist> {
  return apiRequest('PATCH', `/admin/specialists/${enc(id)}/`, { body: payload })
}
export async function adminDeleteSpecialist(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/specialists/${enc(id)}/`)
}

export function adminGetSpecialistCategories(): Promise<AdminSpecialistCategory[]> {
  return adminList('/admin/specialists/categories/')
}
export function adminCreateSpecialistCategory(payload: Record<string, unknown>): Promise<AdminSpecialistCategory> {
  return apiRequest('POST', '/admin/specialists/categories/', { body: payload })
}
export function adminUpdateSpecialistCategory(id: string, payload: Record<string, unknown>): Promise<AdminSpecialistCategory> {
  return apiRequest('PATCH', `/admin/specialists/categories/${enc(id)}/`, { body: payload })
}
export async function adminDeleteSpecialistCategory(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/specialists/categories/${enc(id)}/`)
}

export function adminGetSpecialistPortfolio(specialistId: string): Promise<SpecialistPortfolioItem[]> {
  return adminList(`/admin/specialists/${enc(specialistId)}/portfolio/`)
}
export function adminCreateSpecialistPortfolioItem(specialistId: string, payload: Record<string, unknown>): Promise<SpecialistPortfolioItem> {
  return apiRequest('POST', `/admin/specialists/${enc(specialistId)}/portfolio/`, { body: payload })
}
export function adminUpdateSpecialistPortfolioItem(specialistId: string, id: string, payload: Record<string, unknown>): Promise<SpecialistPortfolioItem> {
  return apiRequest('PATCH', `/admin/specialists/${enc(specialistId)}/portfolio/${enc(id)}/`, { body: payload })
}
export async function adminDeleteSpecialistPortfolioItem(specialistId: string, id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/specialists/${enc(specialistId)}/portfolio/${enc(id)}/`)
}

export function adminGetProjectRequests(query?: { status?: string; search?: string }): Promise<AdminProjectRequest[]> {
  return adminList('/admin/specialists/requests/', query)
}
export function adminGetProjectRequest(id: string): Promise<AdminProjectRequest> {
  return apiRequest('GET', `/admin/specialists/requests/${enc(id)}/`)
}
export function adminSubmitProposal(
  requestId: string,
  payload: { proposed_price: number; estimated_duration: string; execution_terms: string; admin_notes?: string },
): Promise<AdminSpecialistProposal> {
  return apiRequest('POST', `/admin/specialists/requests/${enc(requestId)}/proposal/`, { body: payload })
}
export function adminSetProjectRequestStatus(requestId: string, status: 'UNDER_REVIEW' | 'CANCELLED'): Promise<AdminProjectRequest> {
  return apiRequest('PATCH', `/admin/specialists/requests/${enc(requestId)}/status/`, { body: { status } })
}

export function adminGetSystemSettings(): Promise<SystemSetting> {
  return apiRequest('GET', '/admin/system-settings/')
}
export function adminUpdateSystemSettings(patch: Partial<SystemSetting>): Promise<SystemSetting> {
  return apiRequest('PATCH', '/admin/system-settings/', { body: patch })
}

// ----- CMS: portfolio, services, leads -----

export function adminGetPortfolio(query?: { category?: string; search?: string }): Promise<AdminTeamPortfolio[]> {
  return adminList('/admin/cms/portfolio/', query)
}
export function adminCreatePortfolioItem(payload: Record<string, unknown>): Promise<AdminTeamPortfolio> {
  return apiRequest('POST', '/admin/cms/portfolio/', { body: payload })
}
export function adminUpdatePortfolioItem(id: string, payload: Record<string, unknown>): Promise<AdminTeamPortfolio> {
  return apiRequest('PATCH', `/admin/cms/portfolio/${enc(id)}/`, { body: payload })
}
export async function adminDeletePortfolioItem(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/cms/portfolio/${enc(id)}/`)
}

export function adminGetServices(): Promise<AdminTeamService[]> {
  return adminList('/admin/cms/services/')
}
export function adminCreateService(payload: Record<string, unknown>): Promise<AdminTeamService> {
  return apiRequest('POST', '/admin/cms/services/', { body: payload })
}
export function adminUpdateService(id: string, payload: Record<string, unknown>): Promise<AdminTeamService> {
  return apiRequest('PATCH', `/admin/cms/services/${enc(id)}/`, { body: payload })
}
export async function adminDeleteService(id: string): Promise<void> {
  await apiRequest('DELETE', `/admin/cms/services/${enc(id)}/`)
}

export function adminGetLeads(query?: { status?: string; search?: string }): Promise<AdminTeamServiceLead[]> {
  return adminList('/admin/cms/leads/', query)
}
export function adminUpdateLeadStatus(id: string, status: 'NEW' | 'CONTACTED' | 'ARCHIVED'): Promise<AdminTeamServiceLead> {
  return apiRequest('PATCH', `/admin/cms/leads/${enc(id)}/`, { body: { status } })
}
