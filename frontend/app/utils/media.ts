/** Prefixes a root-relative `public/` path with Nuxt's `app.baseURL` (no-op at `/`). */
export function publicAsset(path: string): string {
  if (!path || /^https?:\/\//.test(path) || path.startsWith('data:') || path.startsWith('//') || !path.startsWith('/')) {
    return path
  }
  const base = (useRuntimeConfig().app.baseURL || '/').replace(/\/$/, '')
  if (!base || path === base || path.startsWith(`${base}/`)) return path
  return `${base}${path}`
}

/** Resolves a backend media key to a public URL; falls back to a local placeholder illustration. */
export function mediaUrl(fileKey: string | null | undefined, fallback = '/images/product_placeholder.webp'): string {
  if (!fileKey) return publicAsset(fallback)
  if (/^https?:\/\//.test(fileKey) || fileKey.startsWith('data:')) return fileKey
  if (fileKey.startsWith('/')) return publicAsset(fileKey)
  const config = useRuntimeConfig()
  const base = String(config.public.mediaBase || '').replace(/\/$/, '')
  return base ? `${base}/${fileKey}` : publicAsset(fallback)
}

export function portfolioImage(fileKey: string | null | undefined): string {
  return mediaUrl(fileKey, '/images/project_placeholder.webp')
}
