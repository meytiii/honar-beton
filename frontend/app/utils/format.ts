const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'

/** Convert Latin digits in a string/number to Persian digits (whole UI uses Persian digits). */
export function toFaDigits(value: string | number): string {
  return String(value).replace(/\d/g, (d) => FA_DIGITS[Number(d)] ?? d)
}

/** Convert Persian/Arabic digits to Latin digits (for inputs, phone numbers, codes). */
export function toEnDigits(value: string): string {
  return value
    .replace(/[۰-۹]/g, (d) => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d) >= 0 ? '۰۱۲۳۴۵۶۷۸۹'.indexOf(d) : d))
    .replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d) >= 0 ? '٠١٢٣٤٥٦٧٨٩'.indexOf(d) : d))
}

export function formatNumber(value: number, maxFractionDigits = 0): string {
  if (!Number.isFinite(value)) return '—'
  return new Intl.NumberFormat('fa-IR', { maximumFractionDigits: maxFractionDigits }).format(value)
}

export function formatToman(value: number): string {
  return `${formatNumber(Math.round(value))} تومان`
}

/** Compact Toman for large estimator numbers: میلیون / میلیارد تومان */
export function formatTomanCompact(value: number): string {
  const n = Math.round(value)
  if (n >= 1_000_000_000) {
    const b = n / 1_000_000_000
    return `${formatNumber(b, b >= 10 ? 0 : 1)} میلیارد تومان`
  }
  if (n >= 1_000_000) {
    const m = n / 1_000_000
    return `${formatNumber(m, m >= 100 ? 0 : 1)} میلیون تومان`
  }
  return formatToman(n)
}

/** Format a quantity stored as number/string with up to 3 decimals, no trailing zeros. */
export function formatQty(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—'
  const n = typeof value === 'string' ? Number(value) : value
  if (!Number.isFinite(n)) return '—'
  return Number.isInteger(n) ? formatNumber(n) : formatNumber(Number(n.toFixed(3)), 3)
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '—'
  return new Intl.DateTimeFormat('fa-IR-u-ca-persian', { day: 'numeric', month: 'long', year: 'numeric' }).format(d)
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return '—'
  const date = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { day: 'numeric', month: 'long', year: 'numeric' }).format(d)
  const time = new Intl.DateTimeFormat('fa-IR', { hour: '2-digit', minute: '2-digit' }).format(d)
  return `${date}، ساعت ${time}`
}

/** Remaining time as Persian "۲ روز و ۳ ساعت" / "۰۱:۲۳:۴۵" style countdown. */
export function formatRemaining(ms: number): string {
  if (ms <= 0) return 'منقضی شده'
  const totalSeconds = Math.floor(ms / 1000)
  const days = Math.floor(totalSeconds / 86400)
  const hours = Math.floor((totalSeconds % 86400) / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  if (days > 0) return `${toFaDigits(days)} روز و ${toFaDigits(hours)} ساعت`
  if (hours > 0) return `${toFaDigits(hours)} ساعت و ${toFaDigits(minutes)} دقیقه`
  return `${toFaDigits(String(minutes).padStart(2, '0'))}:${toFaDigits(String(seconds).padStart(2, '0'))}`
}

export function isValidIranMobile(value: string): boolean {
  const v = normalizePhoneInput(value)
  return /^09\d{9}$/.test(v)
}

/** Normalizes Iranian mobile formats to 09xxxxxxxxx (Latin digits). */
export function normalizePhoneInput(value: string): string {
  let v = toEnDigits(value || '').replace(/[\s\-()]/g, '')
  if (v.startsWith('+98')) v = '0' + v.slice(3)
  else if (v.startsWith('0098')) v = '0' + v.slice(4)
  else if (v.startsWith('98') && v.length === 12) v = '0' + v.slice(2)
  else if (v.startsWith('9') && v.length === 10) v = '0' + v
  return v
}

/** Converts 09xxxxxxxxx to E.164 (+989xxxxxxxxx) for API payloads. */
export function toE164(value: string): string {
  const v = normalizePhoneInput(value)
  return v.startsWith('09') ? `+98${v.slice(1)}` : v
}

export function displayPhone(value: string | null | undefined): string {
  if (!value) return '—'
  return toFaDigits(normalizePhoneInput(value) || value)
}

/** Parses a number typed with Persian or Latin digits. Returns NaN when empty/invalid. */
export function parseNumberInput(value: string | number | null | undefined): number {
  if (value === null || value === undefined) return Number.NaN
  if (typeof value === 'number') return value
  const raw = toEnDigits(value).replace(/[,٬\s]/g, '').trim()
  if (raw === '') return Number.NaN
  return Number(raw)
}

export function isValidNationalId(value: string): boolean {
  return /^\d{10}$/.test(toEnDigits(value || '').trim())
}
