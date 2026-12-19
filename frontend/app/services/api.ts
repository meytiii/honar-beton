import { apiRequest } from './http'
import type {
  CartItemMutationResponse,
  CartResponse,
  CategoryFilter,
  CategoryTree,
  ContractPreview,
  ContractResponse,
  ContractSnapshot,
  DepositInitiationResponse,
  NotificationList,
  OrderCreateRequest,
  OrderDetail,
  OrderList,
  OTPRequestResponse,
  OTPVerifyResponse,
  PaymentHistory,
  PaymentReceiptUrl,
  Paginated,
  ProjectRequest,
  PublicProduct,
  PublicSpecialistDetail,
  PublicSpecialistList,
  PublicTeamPortfolio,
  PublicTeamService,
  QuoteItemRead,
  QuoteRequest,
  SpecialistCategoryTree,
  TeamServiceLead,
  UserProfile,
} from '~/types/api'

// ---------------------------------------------------------------------------
// Catalog
// ---------------------------------------------------------------------------

export type ProductQuery = {
  category?: string
  pricing_type?: 'FIXED' | 'QUOTE' | ''
  search?: string
  page?: string | number
  page_size?: string | number
  [key: string]: string | number | undefined
}

function toPaginated<T>(res: T[] | Paginated<T>): Paginated<T> {
  if (Array.isArray(res)) {
    return { count: res.length, next: null, previous: null, results: res }
  }
  return res
}

export async function getCategories(): Promise<CategoryTree[]> {
  return apiRequest('GET', '/catalog/categories/')
}

export async function getCategoryFilters(slug: string): Promise<CategoryFilter[]> {
  return apiRequest('GET', `/catalog/categories/${encodeURIComponent(slug)}/filters/`)
}

export async function getProductsPage(query: ProductQuery = {}): Promise<Paginated<PublicProduct>> {
  const res = await apiRequest<PublicProduct[] | Paginated<PublicProduct>>('GET', '/catalog/products/', { query })
  return toPaginated(res)
}

export async function getProducts(query: ProductQuery = {}): Promise<PublicProduct[]> {
  const res = await getProductsPage(query)
  return res.results
}

export async function getProduct(slug: string): Promise<PublicProduct> {
  return apiRequest('GET', `/catalog/products/${encodeURIComponent(slug)}/`)
}

// ---------------------------------------------------------------------------
// Cart
// ---------------------------------------------------------------------------

export async function getCart(): Promise<CartResponse> {
  return apiRequest('GET', '/cart/')
}

export async function addCartItem(variant_id: string, quantity: number): Promise<CartItemMutationResponse> {
  return apiRequest('POST', '/cart/items/', { body: { variant_id, quantity: String(quantity) } })
}

export async function updateCartItem(itemId: string, quantity: number): Promise<CartItemMutationResponse> {
  return apiRequest('PATCH', `/cart/items/${encodeURIComponent(itemId)}/`, { body: { quantity: String(quantity) } })
}

export async function removeCartItem(itemId: string): Promise<void> {
  await apiRequest('DELETE', `/cart/items/${encodeURIComponent(itemId)}/`)
}

// ---------------------------------------------------------------------------
// Quotes
// ---------------------------------------------------------------------------

export interface QuoteSubmitPayload {
  items: { variant_id: string; quantity: string }[]
  customer_note?: string
}

export async function submitQuote(payload: QuoteSubmitPayload): Promise<QuoteRequest> {
  return apiRequest('POST', '/quotes/', { body: payload, idempotency: true })
}

export async function getQuotes(): Promise<QuoteRequest[]> {
  const res = await apiRequest<QuoteRequest[] | Paginated<QuoteRequest>>('GET', '/quotes/')
  return Array.isArray(res) ? res : res.results
}

export async function getQuote(id: string): Promise<QuoteRequest> {
  return apiRequest('GET', `/quotes/${encodeURIComponent(id)}/`)
}

export async function decideQuoteItem(quoteId: string, itemId: string, decision: 'ACCEPT' | 'REJECT'): Promise<QuoteItemRead> {
  return apiRequest('POST', `/quotes/${encodeURIComponent(quoteId)}/items/${encodeURIComponent(itemId)}/decide/`, { body: { decision } })
}

/** Mock-only: simulate the admin pricing response. */
export async function mockRespondQuote(
  quoteId: string,
  payload: { items: { item_id: string; quoted_unit_price: number; validity_hours?: number }[]; validity_hours?: number; admin_note?: string },
): Promise<QuoteRequest> {
  return apiRequest('POST', `/mock/quotes/${encodeURIComponent(quoteId)}/respond/`, { body: payload })
}

// ---------------------------------------------------------------------------
// Orders, contracts, payments
// ---------------------------------------------------------------------------

export async function createOrder(payload: OrderCreateRequest): Promise<OrderDetail> {
  return apiRequest('POST', '/orders/', { body: payload, idempotency: true })
}

export async function getOrders(): Promise<OrderList[]> {
  const res = await apiRequest<OrderList[] | Paginated<OrderList>>('GET', '/orders/')
  return Array.isArray(res) ? res : res.results
}

export async function getOrder(orderNumber: string): Promise<OrderDetail> {
  return apiRequest('GET', `/orders/${encodeURIComponent(orderNumber)}/`)
}

export async function removeExpiredOrderItem(orderNumber: string, itemId: string): Promise<OrderDetail> {
  return apiRequest(
    'POST',
    `/orders/${encodeURIComponent(orderNumber)}/items/${encodeURIComponent(itemId)}/remove-expired/`,
  )
}

export async function getContractPreview(orderNumber: string): Promise<ContractPreview> {
  return apiRequest('GET', `/orders/${encodeURIComponent(orderNumber)}/contract-preview/`)
}

export async function acceptContract(orderNumber: string): Promise<ContractSnapshot> {
  return apiRequest('POST', `/orders/${encodeURIComponent(orderNumber)}/accept-contract/`, { idempotency: true })
}

export async function getContract(orderNumber: string, exportVersion = false): Promise<ContractResponse> {
  return apiRequest('GET', `/orders/${encodeURIComponent(orderNumber)}/contract/`, {
    query: exportVersion ? { export: 'true' } : undefined,
  })
}

export async function payDeposit(orderNumber: string): Promise<DepositInitiationResponse> {
  return apiRequest('POST', `/orders/${encodeURIComponent(orderNumber)}/pay-deposit/`, { idempotency: true })
}

export async function getOrderPayments(orderNumber: string): Promise<PaymentHistory> {
  return apiRequest('GET', `/orders/${encodeURIComponent(orderNumber)}/payments/`)
}

export async function getPaymentReceiptUrl(paymentId: string): Promise<PaymentReceiptUrl> {
  return apiRequest('GET', `/payments/${encodeURIComponent(paymentId)}/receipt-url/`)
}

/** Mock-only: simulate the admin setting the freight cost. */
export async function mockSetShipping(orderNumber: string, shipping_cost: number, shipping_note: string): Promise<OrderDetail> {
  return apiRequest('POST', `/mock/orders/${encodeURIComponent(orderNumber)}/set-shipping/`, {
    body: { shipping_cost, shipping_note },
  })
}

/** Mock-only: simulate the payment gateway callback. */
export async function mockPaymentCallback(paymentId: string, success: boolean): Promise<PaymentHistory> {
  return apiRequest('POST', `/mock/payments/${encodeURIComponent(paymentId)}/callback/`, { body: { success } })
}

// ---------------------------------------------------------------------------
// Specialists
// ---------------------------------------------------------------------------

export type SpecialistQuery = {
  type?: 'ENGINEER' | 'CONTRACTOR' | ''
  category?: string
  city?: string
  search?: string
  page?: string | number
  page_size?: string | number
}

export async function getSpecialistCategories(): Promise<SpecialistCategoryTree[]> {
  return apiRequest('GET', '/specialists/categories/')
}

export async function getSpecialistsPage(query: SpecialistQuery = {}): Promise<Paginated<PublicSpecialistList>> {
  const res = await apiRequest<PublicSpecialistList[] | Paginated<PublicSpecialistList>>('GET', '/specialists/', { query })
  return toPaginated(res)
}

export async function getSpecialists(query: SpecialistQuery = {}): Promise<PublicSpecialistList[]> {
  const res = await getSpecialistsPage(query)
  return res.results
}

export async function getSpecialist(slug: string): Promise<PublicSpecialistDetail> {
  return apiRequest('GET', `/specialists/${encodeURIComponent(slug)}/`)
}

export interface ProjectRequestPayload {
  specialist_id?: string
  specialist_ids?: string[]
  project_city: string
  property_type: string
  area_sqm: string
  operation_type: string
  description?: string
  attachments?: string[]
}

export async function submitProjectRequest(payload: ProjectRequestPayload): Promise<ProjectRequest | ProjectRequest[]> {
  return apiRequest('POST', '/specialists/requests/', { body: payload })
}

export async function uploadProjectAttachment(file: File): Promise<{ file_key: string }> {
  const form = new FormData()
  form.append('file', file)
  return apiRequest('POST', '/specialists/requests/upload-attachment/', { body: form })
}

export async function getProjectRequests(): Promise<ProjectRequest[]> {
  const res = await apiRequest<ProjectRequest[] | Paginated<ProjectRequest>>('GET', '/specialists/requests/')
  return Array.isArray(res) ? res : res.results
}

export async function getProjectRequest(id: string): Promise<ProjectRequest> {
  return apiRequest('GET', `/specialists/requests/${encodeURIComponent(id)}/`)
}

export async function decideProjectRequest(id: string, decision: 'SELECT' | 'REJECT'): Promise<ProjectRequest> {
  return apiRequest('POST', `/specialists/requests/${encodeURIComponent(id)}/decide/`, { body: { decision } })
}

/** Mock-only: simulate the admin submitting a proposal. */
export async function mockSubmitProposal(
  id: string,
  payload: { proposed_price: number; estimated_duration: string; execution_terms: string; admin_notes?: string },
): Promise<ProjectRequest> {
  return apiRequest('POST', `/mock/requests/${encodeURIComponent(id)}/proposal/`, { body: payload })
}

// ---------------------------------------------------------------------------
// Team (portfolio, services, leads)
// ---------------------------------------------------------------------------

export type PortfolioQuery = { category?: string; location?: string; year?: string; search?: string }

export async function getPortfolio(query: PortfolioQuery = {}): Promise<PublicTeamPortfolio[]> {
  const res = await apiRequest<PublicTeamPortfolio[] | Paginated<PublicTeamPortfolio>>('GET', '/team/portfolio/', { query })
  return Array.isArray(res) ? res : res.results
}

export async function getPortfolioItem(slug: string): Promise<PublicTeamPortfolio> {
  return apiRequest('GET', `/team/portfolio/${encodeURIComponent(slug)}/`)
}

export async function getTeamServices(): Promise<PublicTeamService[]> {
  const res = await apiRequest<PublicTeamService[] | Paginated<PublicTeamService>>('GET', '/team/services/')
  return Array.isArray(res) ? res : res.results
}

export async function getTeamService(slug: string): Promise<PublicTeamService> {
  return apiRequest('GET', `/team/services/${encodeURIComponent(slug)}/`)
}

export interface LeadPayload {
  service_type: string
  project_city: string
  area_sqm: string
  description?: string
}

export async function submitLead(payload: LeadPayload): Promise<TeamServiceLead> {
  return apiRequest('POST', '/team/leads/', { body: payload })
}

// ---------------------------------------------------------------------------
// Auth, profile, notifications
// ---------------------------------------------------------------------------

export async function requestOtp(phone_number: string): Promise<OTPRequestResponse> {
  return apiRequest('POST', '/auth/otp/request/', { body: { phone_number } })
}

export async function verifyOtp(phone_number: string, code: string): Promise<OTPVerifyResponse> {
  return apiRequest('POST', '/auth/otp/verify/', { body: { phone_number, code } })
}

export async function getMe(): Promise<UserProfile> {
  return apiRequest('GET', '/me/')
}

export async function updateMe(patch: Partial<Pick<UserProfile, 'full_name' | 'national_id' | 'company_name'>>): Promise<UserProfile> {
  return apiRequest('PATCH', '/me/', { body: patch })
}

export async function getNotifications(): Promise<NotificationList> {
  return apiRequest('GET', '/me/notifications/')
}

export async function markNotificationsRead(payload: { notification_ids?: string[]; mark_all?: boolean }): Promise<unknown> {
  return apiRequest('POST', '/me/notifications/mark-read/', { body: payload })
}
