import { unref, type MaybeRefOrGetter } from 'vue'

type SeoText = MaybeRefOrGetter<string | undefined>

/** Builds canonical + social meta for a page. Titles get "هنر بتن | Honare Beton | " prefix from app titleTemplate. */
export function usePageSeo(opts: {
  title: MaybeRefOrGetter<string>
  description: MaybeRefOrGetter<string>
  path?: SeoText
  image?: SeoText
  type?: 'website' | 'article'
  noindex?: boolean
}) {
  const config = useRuntimeConfig()
  const route = useRoute()
  const base = String(config.public.siteUrl || '').replace(/\/$/, '')
  const resolveText = (v: SeoText) => (typeof v === 'function' ? (v as () => string | undefined)() : unref(v))
  const url = () => `${base}${resolveText(opts.path) ?? route.path}`
  const image = () => publicAsset(resolveText(opts.image) ?? '/images/og-cover.jpg')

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
