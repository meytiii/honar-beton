// Central registry of TanStack Query keys so reads, prefetches and invalidations stay in sync.
export const queryKeys = {
  products: {
    root: () => ['products'] as const,
    list: (query: Record<string, unknown>) => ['products', 'list', query] as const,
    detail: (slug: string) => ['products', 'detail', slug] as const,
    related: (slug: string) => ['products', 'related', slug] as const,
  },
  categories: {
    root: () => ['categories'] as const,
    tree: () => ['categories', 'tree'] as const,
    filters: (slug: string) => ['categories', 'filters', slug] as const,
  },
  specialists: {
    root: () => ['specialists'] as const,
    categories: () => ['specialists', 'categories'] as const,
    list: (query: Record<string, unknown>) => ['specialists', 'list', query] as const,
    detail: (slug: string) => ['specialists', 'detail', slug] as const,
  },
  portfolio: {
    root: () => ['portfolio'] as const,
    list: (query: Record<string, unknown>) => ['portfolio', 'list', query] as const,
    detail: (slug: string) => ['portfolio', 'detail', slug] as const,
  },
  cart: {
    root: () => ['cart'] as const,
    current: () => ['cart', 'current'] as const,
  },
  account: {
    root: () => ['account'] as const,
    me: () => ['account', 'me'] as const,
    orders: () => ['account', 'orders'] as const,
    order: (orderNumber: string) => ['account', 'orders', orderNumber] as const,
    quotes: () => ['account', 'quotes'] as const,
    quote: (id: string) => ['account', 'quotes', id] as const,
    requests: () => ['account', 'requests'] as const,
    request: (id: string) => ['account', 'requests', id] as const,
    notifications: () => ['account', 'notifications'] as const,
  },
  admin: {
    root: () => ['admin'] as const,
    resource: (name: string) => ['admin', name] as const,
    list: (name: string, query: Record<string, unknown> = {}) => ['admin', name, 'list', query] as const,
    detail: (name: string, id: string) => ['admin', name, 'detail', id] as const,
  },
} as const
