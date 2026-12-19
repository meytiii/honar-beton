import type {
  AdminCategory,
  AdminCategoryAttribute,
  AdminProduct,
  AdminProductVariant,
  AdminRole,
  AdminSpecialist,
  AdminSpecialistCategory,
  AdminTeamPortfolio,
  AdminTeamService,
  AdminTeamServiceLead,
  AuditLog,
  CategoryTree,
  ImportJob,
  PublicProduct,
  PublicSpecialistDetail,
  PublicSpecialistList,
  PublicTeamPortfolio,
  PublicTeamService,
  RoleBrief,
  SpecialistCategoryTree,
  StaffMember,
  SystemSetting,
  TeamLeadStatus,
} from '~/types/api'
import {
  mockCategories,
  mockCategoryAttributes,
  mockProducts,
  mockSpecialistCategories,
  mockSpecialists,
  mockTeamPortfolio,
  mockTeamServices,
} from './data'

// Admin-managed mock state (persisted in MockDB.admin) plus projections back to the public API shapes,
// so edits made in the mock admin panel show up on the public pages too.

const T = '2026-11-01T10:00:00Z'

export interface LegacyLead {
  id: string
  tracking_code: string
  service_type: string
  project_city: string
  area_sqm: string
  description: string
  status: TeamLeadStatus
  created_at: string
  updated_at?: string
  guest?: { full_name?: string; phone_number?: string }
}

export interface MockAdminState {
  categories: AdminCategory[]
  attributes: Record<string, AdminCategoryAttribute[]>
  products: AdminProduct[]
  specialistCategories: AdminSpecialistCategory[]
  specialists: AdminSpecialist[]
  portfolio: AdminTeamPortfolio[]
  services: AdminTeamService[]
  leads: AdminTeamServiceLead[]
  roles: AdminRole[]
  staff: StaffMember[]
  audit: AuditLog[]
  settings: SystemSetting
  importJobs: ImportJob[]
}

export const BUILTIN_ROLES: AdminRole[] = [
  { id: 'role-super-admin', name: 'SuperAdmin', permissions: ['*'] },
  {
    id: 'role-sales-manager',
    name: 'SalesManager',
    permissions: [
      'catalog.manage',
      'quotes.respond',
      'orders.view',
      'orders.set_shipping',
      'orders.edit_post_deposit',
      'orders.change_status',
      'payments.record_manual',
      'payments.update_status',
      'specialists.manage',
      'cms.manage',
      'reports.view',
    ],
  },
  {
    id: 'role-order-operator',
    name: 'OrderOperator',
    permissions: ['orders.view', 'orders.set_shipping', 'orders.change_status', 'payments.record_manual', 'payments.update_status'],
  },
  { id: 'role-content-manager', name: 'ContentManager', permissions: ['catalog.manage', 'specialists.manage', 'cms.manage'] },
]

// Demo staff accounts, mirroring the backend `seed_demo_data` phones.
export const DEMO_STAFF: { phone: string; full_name: string; roleId: string }[] = [
  { phone: '+989120000000', full_name: 'مدیر سیستم', roleId: 'role-super-admin' },
  { phone: '+989120000001', full_name: 'مدیر فروش', roleId: 'role-sales-manager' },
  { phone: '+989120000002', full_name: 'کارشناس سفارش‌ها', roleId: 'role-order-operator' },
  { phone: '+989120000003', full_name: 'مدیر محتوا', roleId: 'role-content-manager' },
]

function seedCategories(): { categories: AdminCategory[]; attributes: Record<string, AdminCategoryAttribute[]> } {
  const categories: AdminCategory[] = []
  const walk = (nodes: CategoryTree[], parentPath: string) => {
    for (const n of nodes) {
      const path = `${parentPath}${n.id}/`
      categories.push({
        id: n.id,
        parent: parentPath ? (categories.find((c) => c.path === parentPath)?.id ?? null) : null,
        name: n.name,
        slug: n.slug,
        path,
        sort_order: n.sort_order,
        is_active: true,
        created_at: T,
        updated_at: T,
      })
      walk(n.children, path)
    }
  }
  walk(mockCategories, '')

  const attributes: Record<string, AdminCategoryAttribute[]> = {}
  for (const [slug, list] of Object.entries(mockCategoryAttributes)) {
    const cat = categories.find((c) => c.slug === slug)
    if (!cat) continue
    attributes[cat.id] = list.map((a) => ({
      id: `attr-${slug}-${a.code}`,
      category: cat.id,
      name: a.name,
      code: a.code,
      data_type: a.data_type,
      options: a.options ?? null,
      unit_label: a.unit_label ?? null,
      is_required: false,
      is_filterable: a.filterable ?? false,
      created_at: T,
      updated_at: T,
    }))
  }
  return { categories, attributes }
}

function seedSpecialistCategories(): AdminSpecialistCategory[] {
  const out: AdminSpecialistCategory[] = []
  const walk = (nodes: SpecialistCategoryTree[]) => {
    for (const n of nodes) {
      out.push({
        id: n.id,
        parent: n.parent,
        name: n.name,
        slug: n.slug,
        path: n.path,
        sort_order: n.sort_order,
        created_at: T,
        updated_at: T,
      })
      walk(n.children)
    }
  }
  walk(mockSpecialistCategories)
  return out
}

export function seedAdminState(legacyLeads: LegacyLead[] = []): MockAdminState {
  const { categories, attributes } = seedCategories()
  const specialistCategories = seedSpecialistCategories()
  const roles = BUILTIN_ROLES.map((r) => ({ ...r, permissions: [...r.permissions] }))

  const staff: StaffMember[] = DEMO_STAFF.map((d, i) => {
    const role = roles.find((r) => r.id === d.roleId)!
    return {
      id: `staff-${i + 1}`,
      phone_number: d.phone,
      full_name: d.full_name,
      role: { id: role.id, name: role.name },
      role_name: role.name,
      is_active: true,
      is_staff: true,
      date_joined: T,
    }
  })

  const leads: AdminTeamServiceLead[] = legacyLeads.map((l) => ({
    id: l.id,
    tracking_code: l.tracking_code,
    user: { id: `guest-${l.id}`, phone_number: l.guest?.phone_number ?? '', full_name: l.guest?.full_name ?? '' },
    service_type: l.service_type,
    project_city: l.project_city,
    area_sqm: l.area_sqm,
    description: l.description,
    status: l.status,
    created_at: l.created_at,
    updated_at: l.updated_at ?? l.created_at,
  }))

  return {
    categories,
    attributes,
    products: mockProducts.map((p) => ({
      id: p.id,
      category: p.category,
      name: p.name,
      slug: p.slug,
      description: p.description,
      specifications: p.specifications,
      is_active: true,
      media: p.media.map((m) => ({ ...m })),
      variants: p.variants.map(
        (v): AdminProductVariant => ({ ...v, product: p.id, is_active: true, created_at: T, updated_at: T }),
      ),
      created_at: p.created_at,
      updated_at: p.updated_at,
    })),
    specialistCategories,
    specialists: mockSpecialists.map(
      (s): AdminSpecialist => ({
        id: s.id,
        full_name: s.full_name,
        slug: s.slug,
        specialist_type: s.specialist_type,
        categories: s.categories.map((c) => specialistCategories.find((x) => x.slug === c.slug)?.id ?? c.id),
        category_details: s.categories,
        operating_cities: s.operating_cities,
        bio: s.bio,
        specialty_tags: s.specialty_tags,
        experience_years: s.experience_years,
        resume_summary: s.resume_summary,
        avatar_key: s.avatar_key,
        internal_phone: null,
        is_active: true,
        portfolio_items: s.portfolio_items.map((item) => ({ ...item, media_keys: [...item.media_keys] })),
        created_at: T,
        updated_at: T,
      }),
    ),
    portfolio: mockTeamPortfolio.map((p, i) => ({ ...p, media_keys: [...p.media_keys], is_active: true, sort_order: i + 1, created_at: T, updated_at: T })),
    services: mockTeamServices.map((s, i) => ({
      ...s,
      features: [...s.features],
      media_keys: [...s.media_keys],
      is_active: true,
      sort_order: i + 1,
      created_at: T,
      updated_at: T,
    })),
    leads,
    roles,
    staff,
    audit: [],
    settings: {
      id: 'setting-1',
      default_quote_validity_hours: 48,
      deposit_percentage: '5.00',
      max_active_specialist_requests_per_user: 10,
      contract_template_html: '',
      updated_at: T,
    },
    importJobs: [],
  }
}

// ----- Auth: a staff phone signs in with its role/permissions -----

export function staffAuthFor(phone: string, state: MockAdminState): { is_staff: boolean; role: RoleBrief | null; permissions: string[]; full_name: string | null } | null {
  const member = state.staff.find((s) => s.phone_number === phone && s.is_active && s.is_staff)
  if (!member) return null
  const role = state.roles.find((r) => r.id === member.role?.id) ?? null
  if (!role) return null
  return { is_staff: true, role: { id: role.id, name: role.name }, permissions: [...role.permissions], full_name: member.full_name }
}

// ----- Slugs -----

export function uniqueSlug(existing: Iterable<string>, source: string): string {
  const taken = new Set(existing)
  const base = source.trim().toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '') || 'item'
  let candidate = base
  let n = 2
  while (taken.has(candidate)) candidate = `${base}-${n++}`
  return candidate
}

// ----- Projections to the public API shapes -----

export function publicCategories(state: MockAdminState): CategoryTree[] {
  const active = state.categories.filter((c) => c.is_active)
  const build = (parent: string | null): CategoryTree[] =>
    active
      .filter((c) => (c.parent ?? null) === parent)
      .sort((a, b) => a.sort_order - b.sort_order || a.name.localeCompare(b.name, 'fa'))
      .map((c) => ({ id: c.id, name: c.name, slug: c.slug, sort_order: c.sort_order, children: build(c.id) }))
  return build(null)
}

export function publicProduct(p: AdminProduct): PublicProduct {
  return {
    id: p.id,
    category: p.category,
    name: p.name,
    slug: p.slug,
    description: p.description,
    specifications: p.specifications as PublicProduct['specifications'],
    media: p.media,
    variants: p.variants
      .filter((v) => v.is_active)
      .map((v) => ({
        id: v.id,
        sku: v.sku,
        variant_name: v.variant_name,
        pricing_type: v.pricing_type,
        fixed_price: v.fixed_price,
        sales_unit: v.sales_unit,
        allow_decimal_quantity: v.allow_decimal_quantity,
        package_step: v.package_step,
        min_order_quantity: v.min_order_quantity,
        stock_quantity: v.stock_quantity,
        is_default: v.is_default,
      })),
    created_at: p.created_at,
    updated_at: p.updated_at,
  }
}

export function publicProducts(state: MockAdminState): PublicProduct[] {
  return state.products.filter((p) => p.is_active).map(publicProduct)
}

export function publicSpecialistCategories(state: MockAdminState): SpecialistCategoryTree[] {
  const build = (parent: string | null): SpecialistCategoryTree[] =>
    state.specialistCategories
      .filter((c) => (c.parent ?? null) === parent)
      .sort((a, b) => a.sort_order - b.sort_order || a.name.localeCompare(b.name, 'fa'))
      .map((c) => ({
        id: c.id,
        parent: c.parent,
        name: c.name,
        slug: c.slug,
        path: c.path,
        sort_order: c.sort_order,
        children: build(c.id),
      }))
  return build(null)
}

export function publicSpecialist(s: AdminSpecialist): PublicSpecialistDetail {
  return {
    id: s.id,
    full_name: s.full_name,
    slug: s.slug,
    specialist_type: s.specialist_type,
    categories: s.category_details,
    operating_cities: s.operating_cities,
    bio: s.bio,
    specialty_tags: s.specialty_tags,
    experience_years: s.experience_years,
    avatar_key: s.avatar_key,
    resume_summary: s.resume_summary,
    portfolio_items: s.portfolio_items,
  }
}

export function publicSpecialists(state: MockAdminState): PublicSpecialistDetail[] {
  return state.specialists.filter((s) => s.is_active).map(publicSpecialist)
}

export function publicSpecialistList(s: PublicSpecialistDetail): PublicSpecialistList {
  const { resume_summary: _r, portfolio_items: _p, ...rest } = s
  return rest
}

export function publicPortfolio(state: MockAdminState): PublicTeamPortfolio[] {
  return [...state.portfolio]
    .filter((p) => p.is_active)
    .sort((a, b) => a.sort_order - b.sort_order)
    .map(({ is_active: _a, sort_order: _s, created_at: _c, updated_at: _u, ...rest }) => rest)
}

export function publicServices(state: MockAdminState): PublicTeamService[] {
  return [...state.services]
    .filter((s) => s.is_active)
    .sort((a, b) => a.sort_order - b.sort_order)
    .map(({ is_active: _a, sort_order: _s, created_at: _c, updated_at: _u, ...rest }) => rest)
}
