import tailwindcss from '@tailwindcss/vite'

// Mock mode runs as an SPA so the localStorage-backed mock API never touches SSR.
const useMock = process.env.NUXT_PUBLIC_USE_MOCK === 'true'
const rawBaseUrl = (process.env.NUXT_APP_BASE_URL || '/').trim()
const baseURL = !rawBaseUrl || rawBaseUrl === '/' ? '/' : `/${rawBaseUrl.replace(/^\/+|\/+$/g, '')}/`
const withBase = (path: string) => (baseURL === '/' || !path.startsWith('/') ? path : `${baseURL.slice(0, -1)}${path}`)

export default defineNuxtConfig({
  compatibilityDate: '2026-01-01',
  ssr: !useMock,
  devtools: { enabled: false },
  // Native cross-page view transitions replace the CSS page transition.
  experimental: { viewTransition: true },
  modules: ['@pinia/nuxt', '@vueuse/nuxt'],
  components: [{ path: '~/components', pathPrefix: false }],
  // Component CSS (photoswipe, vue-sonner) is imported by its lazy component so it is not render-blocking.
  css: ['~/assets/css/main.css'],
  vite: {
    plugins: [tailwindcss()],
  },
  runtimeConfig: {
    public: {
      useMock: false,
      apiBase: 'http://localhost:8000/api/v1',
      // Public media base for real API mode: `${mediaBase}/${file_key}`. Empty = use placeholders.
      mediaBase: '',
      siteUrl: 'https://honarbeton.ir',
    },
  },
  app: {
    baseURL,
    head: {
      htmlAttrs: { lang: 'fa', dir: 'rtl' },
      titleTemplate: 'هنر بتن | Honare Beton | %s',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#0F293A' },
        { name: 'format-detection', content: 'telephone=no' },
        {
          name: 'description',
          content:
            'هنربتن؛ تأمین مصالح ساختمانی، معرفی پیمانکاران و مجریان تأییدشده و اجرای تخصصی نمای بتنی. نیاز پروژه‌ات را ثبت کن و مسیر تأمین تا اجرا را پیگیری کن.',
        },
        { property: 'og:type', content: 'website' },
        { property: 'og:site_name', content: 'هنربتن' },
        { property: 'og:locale', content: 'fa_IR' },
        { property: 'og:image', content: withBase('/images/og-cover.jpg') },
        { name: 'twitter:card', content: 'summary_large_image' },
      ],
      link: [
        { rel: 'icon', href: withBase('/favicon.ico'), sizes: 'any' },
        { rel: 'icon', type: 'image/png', sizes: '32x32', href: withBase('/favicon-32x32.png') },
        { rel: 'icon', type: 'image/png', sizes: '16x16', href: withBase('/favicon-16x16.png') },
        { rel: 'apple-touch-icon', sizes: '180x180', href: withBase('/apple-touch-icon.png') },
        { rel: 'manifest', href: withBase('/site.webmanifest') },
      ],
      script: [
        {
          type: 'application/ld+json',
          innerHTML: JSON.stringify({
            '@context': 'https://schema.org',
            '@type': 'LocalBusiness',
            name: 'هنربتن',
            alternateName: 'Honar Beton',
            description: 'تأمین مصالح ساختمانی، شبکه پیمانکاران و اجرای تخصصی نمای بتنی',
            logo: withBase('/images/logo.png'),
            image: withBase('/images/og-cover.jpg'),
            telephone: '+98-21-12345678',
            address: {
              '@type': 'PostalAddress',
              addressLocality: 'قیدار',
              addressRegion: 'زنجان',
              addressCountry: 'IR',
            },
            founder: { '@type': 'Person', name: 'مهدی صبوری' },
            areaServed: ['زنجان', 'قیدار', 'تهران', 'قزوین'],
            sameAs: ['https://instagram.com/'],
          }),
        },
      ],
    },
  },
})
