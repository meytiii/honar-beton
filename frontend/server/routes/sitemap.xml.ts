// Static routes + any public API entries that can be reached at request time.
// When the real backend is connected, product/specialist/portfolio URLs are added automatically.
export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig()
  const site = String(config.public.siteUrl || '').replace(/\/$/, '')
  const apiBase = String(config.public.apiBase || '').replace(/\/$/, '')

  const paths = new Set<string>(['/', '/products', '/estimator', '/specialists', '/portfolio', '/project-request', '/about', '/contact', '/terms', '/privacy'])

  async function collect(url: string, add: (items: any[]) => void) {
    try {
      const separator = url.includes('?') ? '&' : '?'
      let nextUrl: string | null = `${apiBase}${url}${separator}page_size=100`
      let pages = 0
      while (nextUrl && pages < 50) {
        pages += 1
        const res = await $fetch<unknown>(nextUrl)
        if (Array.isArray(res)) {
          add(res)
          break
        }
        const page = res as { results?: any[]; next?: string | null }
        add(Array.isArray(page?.results) ? page.results : [])
        nextUrl = typeof page?.next === 'string' && page.next ? page.next : null
      }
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
