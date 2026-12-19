// API shapes mirror backend/docs/openapi.yaml. Decimals are strings in API payloads.

export type PricingType = 'FIXED' | 'QUOTE'
export type DataType = 'TEXT' | 'INTEGER' | 'DECIMAL' | 'SELECT' | 'BOOLEAN'

export interface CategoryBrief {
  id: string
  name: string
  slug: string
}

export interface CategoryTree {
  id: string
  name: string
  slug: string
  sort_order: number
  children: CategoryTree[]
}

export interface CategoryFilter {
  code: string
  name: string
  data_type: DataType
  unit_label: string | null
  options: string[] | null
  values: (string | number | boolean)[]
}

export interface ProductMedia {
  id: string
  file_key: string
  is_primary: boolean
  sort_order: number
}

export interface ProductVariant {
  id: string
  sku: string
  variant_name: string
  pricing_type: PricingType
  fixed_price: number | null
  sales_unit: string
  allow_decimal_quantity: boolean
  package_step: string
  min_order_quantity: string | null
  stock_quantity: string | null
  is_default: boolean
}

export interface PublicProduct {
  id: string
  category: CategoryBrief
  name: string
  slug: string
  description: string
  specifications: Record<string, string | number | boolean>
  media: ProductMedia[]
  variants: ProductVariant[]
  created_at: string
  updated_at: string
}

export interface CartItem {
  id: string
  variant_id: string
  product_name: string
  variant_name: string
  sku: string
  sales_unit: string
  pricing_type: PricingType
  requested_quantity: string
  effective_quantity: string
  unit_price_snapshot: number | null
  quote_item_id: string | null
  quote_status: string | null
  quote_expires_at: string | null
  is_quote: boolean
  line_total: number | null
}

export interface PriceUpdate {
  item_id: string
  sku: string
  variant_name: string
  old_price: number
  new_price: number
}

export interface CartResponse {
  items: CartItem[]
  price_updated: boolean
  updated_items: PriceUpdate[]
  can_checkout: boolean
  checkout_blockers: string[]
  items_subtotal: number
}

export interface CartItemMutationResponse {
  item: CartItem
  was_rounded: boolean
  effective_quantity: string
}

export type QuoteRequestStatus = 'PENDING' | 'PARTIALLY_ANSWERED' | 'ANSWERED' | 'CLOSED' | 'EXPIRED'
export type QuoteItemStatus = 'PENDING' | 'QUOTED' | 'ACCEPTED' | 'REJECTED' | 'EXPIRED'

export interface QuoteItemRead {
  id: string
  quote_request_id: string
  variant_id: string
  product_name: string
  variant_name: string
  sku: string
  sales_unit: string
  pricing_type: string
  quantity: string
  status: QuoteItemStatus
  quoted_unit_price: number | null
  admin_note: string | null
  quoted_by: string | null
  quoted_at: string | null
  expires_at: string | null
  quote_request_status: string
}

export interface QuoteRequest {
  id: string
  tracking_code: string
  status: QuoteRequestStatus
  customer_note: string | null
  items: QuoteItemRead[]
  created_at: string
  updated_at: string
}

export type OrderStatus =
  | 'AWAITING_SHIPPING_QUOTE'
  | 'AWAITING_CONTRACT_ACCEPTANCE'
  | 'AWAITING_DEPOSIT_PAYMENT'
  | 'DEPOSIT_PAID_IN_PROGRESS'
  | 'COMPLETED'
  | 'CANCELLED'

export type ShippingMethod = 'CUSTOMER_PICKUP' | 'COMPANY_DELIVERY'
export type PaymentType = 'ONLINE_DEPOSIT' | 'MANUAL_CASH' | 'MANUAL_BANK_TRANSFER' | 'MANUAL_CHECK' | 'MANUAL_INSTALLMENT'
export type PaymentStatus = 'PENDING' | 'VERIFIED' | 'FAILED' | 'BOUNCED'

export interface ShippingAddress {
  Province?: string
  City?: string
  Street?: string
  PostalCode?: string
  Coordinates?: Record<string, unknown> | null
  ReceiverName?: string
  ReceiverPhone?: string
}

export interface OrderItem {
  id: string
  variant_id: string
  product_name_snapshot: string
  variant_name_snapshot: string
  sku_snapshot: string
  sales_unit_snapshot: string
  pricing_source: PricingType
  source_quote_item_id: string | null
  quote_expires_at: string | null
  quantity: string
  unit_price: number
  line_total: number
}

export interface OrderRevision {
  id: string
  edited_by: string
  reason: string
  previous_snapshot: unknown
  new_snapshot: unknown
  created_at: string
}

export interface ContractBrief {
  id: string
  accepted_at: string
  contract_total_snapshot: number
  deposit_amount_snapshot: number
}

export interface ContractSnapshot extends ContractBrief {
  order_number: string
  rendered_content_html: string
  contract_data: Record<string, unknown>
  accepted_by: string
  acceptor_ip: string | null
  acceptor_user_agent: string
}

export interface ContractPreview {
  order_number: string
  html: string
  contract_data: Record<string, unknown>
}

export interface ContractResponse {
  contract: ContractSnapshot
  export_url: string | null
  export_expires_in: number | null
}

export interface PaymentRecord {
  id: string
  order_number: string
  payment_type: PaymentType
  status: PaymentStatus
  amount: number
  gateway_name: string | null
  reference_number: string | null
  check_due_date: string | null
  notes: string | null
  paid_at: string | null
  created_at: string
  has_attachment: boolean
}

export interface PaymentReceiptUrl {
  payment_id: string
  url: string
  expires_in: number
}

export interface OrderDetail {
  id: string
  order_number: string
  status: OrderStatus
  shipping_method: ShippingMethod
  shipping_cost: number
  items_subtotal: number
  total_amount: number
  deposit_amount: number
  paid_amount: number
  remaining_balance: number
  created_at: string
  updated_at: string
  shipping_address: ShippingAddress | null
  shipping_note: string | null
  items: OrderItem[]
  revisions: OrderRevision[]
  contract: ContractBrief | null
  payments: PaymentRecord[]
  quote_expiration_warnings: string[]
  quote_locked_for_deposit: boolean
}

export type OrderList = Omit<
  OrderDetail,
  'shipping_address' | 'shipping_note' | 'items' | 'revisions' | 'contract' | 'payments' | 'quote_expiration_warnings' | 'quote_locked_for_deposit'
>

export interface PaymentHistory {
  order_number: string
  status: OrderStatus
  items_subtotal: number
  shipping_cost: number
  total_amount: number
  deposit_amount: number
  paid_amount: number
  remaining_balance: number
  payments: PaymentRecord[]
}

export interface DepositInitiationResponse {
  payment_id: string
  order_number: string
  amount: number
  status: PaymentStatus
  gateway_name: string
  authority: string
  redirect_url: string
  created: boolean
}

export interface OrderCreateRequest {
  shipping_method: ShippingMethod
  shipping_address?: ShippingAddress | null
}

export type SpecialistType = 'ENGINEER' | 'CONTRACTOR'

export interface SpecialistCategoryBrief {
  id: string
  name: string
  slug: string
}

export interface SpecialistCategoryTree {
  id: string
  parent: string | null
  name: string
  slug: string
  path: string
  sort_order: number
  children: SpecialistCategoryTree[]
}

export interface SpecialistPortfolioItem {
  id: string
  title: string
  description?: string
  city?: string
  media_keys: string[]
  created_at?: string
  updated_at?: string
}

export interface PublicSpecialistList {
  id: string
  full_name: string
  slug: string
  specialist_type: SpecialistType
  categories: SpecialistCategoryBrief[]
  operating_cities: string[]
  bio: string
  specialty_tags: string[]
  experience_years: number
  avatar_key: string | null
}

export interface PublicSpecialistDetail extends PublicSpecialistList {
  resume_summary: string
  portfolio_items: SpecialistPortfolioItem[]
}

export interface SpecialistProposal {
  id: string
  proposed_price: number
  estimated_duration: string
  execution_terms: string
  admin_notes: string
  created_at: string
  updated_at: string
}

export type ProjectRequestStatus =
  | 'SUBMITTED'
  | 'UNDER_REVIEW'
  | 'PROPOSAL_RECEIVED'
  | 'SELECTED'
  | 'REJECTED_BY_EMPLOYER'
  | 'CANCELLED'

export interface ProjectRequest {
  id: string
  tracking_code: string
  status: ProjectRequestStatus
  specialist: PublicSpecialistDetail
  project_city: string
  property_type: string
  area_sqm: string
  operation_type: string
  description: string
  attachments: string[]
  attachment_urls: { file_key: string; url: string; expires_in: number }[]
  proposal: SpecialistProposal | null
  created_at: string
  updated_at: string
}

export interface PublicTeamPortfolio {
  id: string
  title: string
  slug: string
  category_label: string
  description: string
  location: string
  completion_year: number | null
  media_keys: string[]
}

export interface PublicTeamService {
  id: string
  title: string
  slug: string
  summary: string
  description: string
  features: string[]
  media_keys: string[]
}

export interface TeamServiceLead {
  id: string
  tracking_code: string
  service_type: string
  project_city: string
  area_sqm: string
  description: string
  status: 'NEW' | 'CONTACTED' | 'ARCHIVED'
  created_at: string
  updated_at?: string
}

export interface RoleBrief {
  id: string
  name: string
}

export interface UserProfile {
  id: string
  phone_number: string
  full_name: string | null
  national_id: string | null
  company_name: string | null
  is_active: boolean
  is_staff: boolean
  role: RoleBrief | null
  permissions: string[]
  date_joined: string
}

export interface OTPRequestResponse {
  message: string
  expires_in: number
  resend_after: number
}

export interface OTPVerifyResponse {
  access: string
  refresh: string
  user: UserProfile
}

export interface Notification {
  id: string
  title: string
  message: string
  payload: Record<string, unknown>
  is_read: boolean
  created_at: string
}

export interface NotificationList {
  unread_count: number
  results: Notification[]
}

export interface ApiErrorEnvelope {
  error: {
    code: string
    message: string
    details?: Record<string, unknown>
  }
}

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}
