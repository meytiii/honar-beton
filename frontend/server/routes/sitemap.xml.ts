// Static routes + any public API entries that can be reached at request time.
// When the real backend is connected, product/specialist/portfolio URLs are added automatically.
export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig()
  const site = String(config.public.siteUrl || '').replace(/\/$/, '')
  const apiBase = String(config.public.apiBase || '').replace(/\/$/, '')

  const paths = new Set<string>(['/', '/products', '/estimator', '/specialists', '/portfolio', '/project-request', '/about', '/contact', '/terms', '/privacy'])

  async function collect(url: string, add: (items: any[]) => void) {
    try {
      const res = await $fetch<unknown>(`${apiBase}${url}`)
      const items = Array.isArray(res) ? res : Array.isArray((res as any)?.results) ? (res as any).results : []
      add(items)
    } catch {
      // Backend not reachable (mock mode) — keep the static routes only.
    }
  }

  if (!config.public.useMock) {
    await Promise.all([
      collect('/catalog/products/', (items) => items.forEach((p) => p?.slug && paths.add(`/products/${p.slug}`))),
      collect('/specialists/', (items) => items.forEach((s) => s?.slug && paths.add(`/specialists/${s.slug}`))),
      collect('/team/portfolio/', (items) => items.forEach((p) => p?.slug && paths.add(`/portfolio/${p.slug}`))),
    ])
  }

  setHeader(event, 'content-type', 'application/xml; charset=utf-8')
  const today = new Date().toISOString().slice(0, 10)
  const urls = [...paths]
    .map((p) => `  <url><loc>${site}${p}</loc><lastmod>${today}</lastmod></url>`)
    .join('\n')

  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
})
