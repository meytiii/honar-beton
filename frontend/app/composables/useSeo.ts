/** Builds canonical + social meta for a page. Titles get "| هنربتن" from app titleTemplate. */
export function usePageSeo(opts: {
  title: string
  description: string
  path?: string
  image?: string
  type?: 'website' | 'article'
  noindex?: boolean
}) {
  const config = useRuntimeConfig()
  const route = useRoute()
  const base = String(config.public.siteUrl || '').replace(/\/$/, '')
  const url = `${base}${opts.path ?? route.path}`
  const image = opts.image ?? '/images/og-cover.jpg'

  useSeoMeta({
    title: opts.title,
    description: opts.description,
    ogTitle: opts.title,
    ogDescription: opts.description,
    ogUrl: url,
    ogImage: image,
    ogType: opts.type ?? 'website',
    twitterTitle: opts.title,
    twitterDescription: opts.description,
    twitterImage: image,
    robots: opts.noindex ? 'noindex,nofollow' : undefined,
  })

  useHead({
    link: [{ rel: 'canonical', href: url }],
  })
}
