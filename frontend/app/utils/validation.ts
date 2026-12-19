import { nextTick } from 'vue'
import { z } from 'zod'
import { isApiError } from '~/services/errors'
import { normalizePhoneInput, parseNumberInput, toEnDigits } from './format'

/** Iranian mobile number; accepts Persian digits and +98/0098/9xxxxxxxxx forms. */
export const iranMobileSchema = z
  .string()
  .trim()
  .min(1, 'شماره موبایل را وارد کنید.')
  .refine((v) => /^09\d{9}$/.test(normalizePhoneInput(v)), 'شماره موبایل معتبر نیست.')

/** 10-digit Iranian postal code (Persian or Latin digits). */
export const postalCodeSchema = z
  .string()
  .trim()
  .min(1, 'کد پستی را وارد کنید.')
  .refine((v) => /^\d{10}$/.test(toEnDigits(v).trim()), 'کد پستی باید ۱۰ رقم باشد.')

/** Required text field with Persian messages (optional minimum length, e.g. street or receiver name). */
export function requiredTextSchema(
  label: string,
  opts: { min?: number; emptyMessage?: string; minMessage?: string } = {},
) {
  const { min = 1, emptyMessage = `${label} را وارد کنید.`, minMessage = `${label} را کامل‌تر وارد کنید.` } = opts
  const base = z.string().trim().min(1, emptyMessage)
  return min > 1 ? base.min(min, minMessage) : base
}

/** Positive number typed as a string (Persian digits and thousand separators allowed). */
export function positiveNumberSchema(message: string) {
  return z
    .string()
    .trim()
    .min(1, message)
    .refine((v) => {
      const n = parseNumberInput(v)
      return Number.isFinite(n) && n > 0
    }, message)
}

/** Quantity field for a product variant: positive, and integer unless the variant allows decimals. */
export function quantityStringSchema(opts: { allowDecimal: boolean; unit: string }) {
  return z
    .string()
    .trim()
    .min(1, 'مقدار مورد نیاز را وارد کنید.')
    .superRefine((v, ctx) => {
      const n = parseNumberInput(v)
      if (!Number.isFinite(n) || n <= 0) {
        ctx.addIssue({ code: z.ZodIssueCode.custom, message: 'مقدار مورد نیاز را وارد کنید.' })
        return
      }
      if (!opts.allowDecimal && !Number.isInteger(n)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: `سفارش این محصول فقط به‌صورت عدد صحیح (${opts.unit}) امکان‌پذیر است.`,
        })
      }
    })
}

export const checkoutAddressSchema = z.object({
  province: requiredTextSchema('استان'),
  city: requiredTextSchema('شهر'),
  street: requiredTextSchema('نشانی کامل', {
    min: 5,
    emptyMessage: 'نشانی کامل (خیابان، کوچه، پلاک) را وارد کنید.',
    minMessage: 'نشانی کامل (خیابان، کوچه، پلاک) را وارد کنید.',
  }),
  postal_code: postalCodeSchema,
  receiver_name: requiredTextSchema('نام گیرنده', { min: 3, minMessage: 'نام گیرنده را وارد کنید.' }),
  receiver_phone: iranMobileSchema,
})

export const projectRequestSchema = z.object({
  service_type: requiredTextSchema('نوع خدمت', { emptyMessage: 'نوع خدمت را انتخاب کنید.' }),
  project_city: requiredTextSchema('شهر پروژه', { emptyMessage: 'شهر پروژه را انتخاب کنید.' }),
  area_sqm: positiveNumberSchema('متراژ پروژه را به مترمربع وارد کنید.'),
  description: z.string().trim().max(1500, 'توضیحات حداکثر ۱۵۰۰ نویسه باشد.'),
})

export const specialistRequestSchema = z.object({
  project_city: requiredTextSchema('شهر پروژه', { emptyMessage: 'شهر پروژه را انتخاب کنید.' }),
  property_type: requiredTextSchema('نوع ملک', { emptyMessage: 'نوع ملک را انتخاب کنید.' }),
  operation_type: requiredTextSchema('نوع عملیات', { emptyMessage: 'نوع عملیات را انتخاب کنید.' }),
  area_sqm: positiveNumberSchema('متراژ پروژه را به مترمربع وارد کنید.'),
  description: z.string().trim(),
})

function normalizeFieldKey(key: string): string {
  return key
    .split('.')
    .pop()!
    .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
    .toLowerCase()
}

/**
 * Projects DRF-style `ApiError.details` (`{ field: ['message'] }`, optionally nested)
 * onto form field names (`shipping_address.PostalCode` → `postal_code`).
 */
export function apiFieldErrors(err: unknown): Record<string, string> {
  if (!isApiError(err)) return {}
  const out: Record<string, string> = {}
  const add = (key: string, value: unknown) => {
    const message = Array.isArray(value)
      ? value.find((v): v is string => typeof v === 'string')
      : typeof value === 'string'
        ? value
        : undefined
    const field = normalizeFieldKey(key)
    if (!message || !field || field === 'non_field_errors' || field === 'detail') return
    out[field] = message
  }
  const walk = (obj: Record<string, unknown>, prefix: string) => {
    for (const [key, value] of Object.entries(obj)) {
      const path = prefix ? `${prefix}.${key}` : key
      if (value && typeof value === 'object' && !Array.isArray(value)) walk(value as Record<string, unknown>, path)
      else add(path, value)
    }
  }
  walk(err.details, '')
  return out
}

/** Focuses (and optionally smooth-scrolls to) the first `[aria-invalid="true"]` control after Vue patches the DOM. */
export async function focusFirstInvalid(scrollTo?: (el: HTMLElement) => void, root?: ParentNode | null) {
  await nextTick()
  const scope = root ?? (typeof document !== 'undefined' ? document : null)
  const first = scope?.querySelector<HTMLElement>('[aria-invalid="true"]')
  if (!first) return
  first.focus({ preventScroll: true })
  scrollTo?.(first)
}
