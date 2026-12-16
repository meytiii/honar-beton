/** Resolves a backend media key to a public URL; falls back to a local placeholder illustration. */
export function mediaUrl(fileKey: string | null | undefined, fallback = '/images/product_placeholder.webp'): string {
  if (!fileKey) return fallback
  if (/^https?:\/\//.test(fileKey) || fileKey.startsWith('/') || fileKey.startsWith('data:')) return fileKey
  const config = useRuntimeConfig()
  const base = String(config.public.mediaBase || '').replace(/\/$/, '')
  return base ? `${base}/${fileKey}` : fallback
}

export function portfolioImage(fileKey: string | null | undefined): string {
  return mediaUrl(fileKey, '/images/project_placeholder.webp')
}
