import type { SpecialistType } from '~/types/api'
import { SPECIALIST_TYPE_LABEL } from './status'

/** Text normalization for Persian/Arabic-tolerant client-side search. */
export function normalizeSearchText(input: string): string {
  return input
    .toLowerCase()
    .replace(/[\u200c\u200d\u200e\u200f\u202a-\u202e\ufeff]/g, '')
    .replace(/[يىئ]/g, 'ی')
    .replace(/ك/g, 'ک')
    .replace(/[أإآٱ]/g, 'ا')
    .replace(/ؤ/g, 'و')
    .replace(/[ةۀ]/g, 'ه')
    .replace(/[\u064b-\u065f\u0670]/g, '')
    .replace(/[۰-۹]/g, (d) => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim()
}

export function editDistance(a: string, b: string): number {
  if (a === b) return 0
  if (!a.length) return b.length
  if (!b.length) return a.length
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i)
  for (let i = 1; i <= a.length; i += 1) {
    const cur = [i]
    for (let j = 1; j <= b.length; j += 1) {
      cur[j] = Math.min(prev[j]! + 1, cur[j - 1]! + 1, prev[j - 1]! + (a[i - 1] === b[j - 1] ? 0 : 1))
    }
    prev = cur
  }
  return prev[b.length]!
}

/** 0–100 similarity of one normalized query token against normalized text. */
export function tokenMatchScore(token: string, text: string): number {
  if (!token || !text) return 0
  if (text === token) return 100
  const words = text.split(' ')
  if (words.includes(token)) return 100
  if (words.some((w) => w.startsWith(token))) return 92
  if (text.includes(token)) return 85

  const maxDist = token.length <= 2 ? 0 : token.length <= 5 ? 1 : 2
  if (maxDist === 0) return 0

  let best = Infinity
  for (const word of words) {
    best = Math.min(best, editDistance(token, word))
    if (word.length > token.length && token.length >= 4) best = Math.min(best, editDistance(token, word.slice(0, token.length)))
    if (best <= 1) break
  }
  if (best > maxDist && token.length >= 4) {
    for (const len of [token.length - 1, token.length, token.length + 1]) {
      if (len < 2) continue
      for (let i = 0; i + len <= text.length; i += 1) {
        const window = text.slice(i, i + len)
        if (window.includes(' ')) continue
        best = Math.min(best, editDistance(token, window))
        if (best <= 1) break
      }
      if (best <= 1) break
    }
  }
  if (best > maxDist) return 0
  if (best <= 0) return 80
  if (best === 1) return 68
  return 52
}

export interface FuzzyFields {
  primary: string
  secondary?: string
  body?: string
}

/** One row of a live-suggestion dropdown (navbar and listing-page searches). */
export interface SearchSuggestion {
  id: string
  to: string
  title: string
  subtitle?: string
  image?: string
  initials?: string
}

/** Searchable fields for a catalog product. */
export function productSearchFields(product: {
  name: string
  description: string
  category?: { name?: string }
  variants?: { sku: string }[]
}): FuzzyFields {
  return {
    primary: product.name,
    secondary: `${product.category?.name ?? ''} ${(product.variants ?? []).map((v) => v.sku).join(' ')}`,
    body: product.description,
  }
}

/** Searchable fields for a specialist directory entry. */
export function specialistSearchFields(s: {
  full_name: string
  specialist_type: SpecialistType
  categories?: { name: string }[]
  specialty_tags?: string[]
  operating_cities?: string[]
  bio?: string
}): FuzzyFields {
  return {
    primary: s.full_name,
    secondary: [SPECIALIST_TYPE_LABEL[s.specialist_type], ...(s.categories ?? []).map((c) => c.name), ...(s.specialty_tags ?? [])].join(' '),
    body: `${(s.operating_cities ?? []).join(' ')} ${s.bio ?? ''}`,
  }
}

/** Searchable fields for a portfolio project. */
export function portfolioSearchFields(p: {
  title: string
  category_label?: string
  location?: string
  description?: string
}): FuzzyFields {
  return {
    primary: p.title,
    secondary: `${p.category_label ?? ''} ${p.location ?? ''}`,
    body: p.description ?? '',
  }
}

/** Ranks items by fuzzy match over primary/secondary/body text and returns the closest `limit`. */
export function fuzzySearch<T>(
  items: T[],
  query: string,
  getFields: (item: T) => FuzzyFields,
  limit = 5,
): T[] {
  const normalizedQuery = normalizeSearchText(query)
  if (!normalizedQuery) return []
  const tokens = normalizedQuery.split(' ').filter(Boolean)

  const scored = items
    .map((item) => {
      const fields = getFields(item)
      const primary = normalizeSearchText(fields.primary)
      const secondary = normalizeSearchText(fields.secondary ?? '')
      const body = normalizeSearchText(fields.body ?? '')
      let score = 0
      for (const token of tokens) {
        const tokenScore = Math.max(
          tokenMatchScore(token, primary) * 1.25,
          tokenMatchScore(token, secondary) * 0.9,
          tokenMatchScore(token, body) * 0.55,
        )
        if (tokenScore <= 0) return { item, score: 0 }
        score += tokenScore
      }
      if (primary === normalizedQuery) score += 120
      else if (primary.includes(normalizedQuery)) score += 60
      return { item, score }
    })
    .filter((entry) => entry.score > 0)

  scored.sort((a, b) => b.score - a.score)
  return scored.slice(0, limit).map((entry) => entry.item)
}
