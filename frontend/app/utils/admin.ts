import type { DataType, ImportJobStatus, TeamLeadStatus } from '~/types/api'
import type { Tone } from './status'

/** Permission codes understood by the backend (see backend/docs/FRONTEND_HANDOFF.md §RBAC). */
export const ADMIN_PERMISSIONS: { code: string; label: string }[] = [
  { code: 'catalog.manage', label: 'مدیریت کاتالوگ و محصولات' },
  { code: 'quotes.respond', label: 'پاسخ به استعلام‌های قیمت' },
  { code: 'orders.view', label: 'مشاهده سفارش‌ها و گزارش مالی' },
  { code: 'orders.set_shipping', label: 'اعلام هزینه حمل' },
  { code: 'orders.change_status', label: 'تغییر وضعیت سفارش' },
  { code: 'orders.edit_post_deposit', label: 'ویرایش اقلام سفارش پس از بیعانه' },
  { code: 'payments.record_manual', label: 'ثبت پرداخت دستی' },
  { code: 'payments.update_status', label: 'تغییر وضعیت پرداخت' },
  { code: 'specialists.manage', label: 'مدیریت متخصصان، درخواست‌ها و تنظیمات' },
  { code: 'cms.manage', label: 'مدیریت محتوای نمونه‌کارها و خدمات' },
  { code: 'reports.view', label: 'مشاهده گزارش‌ها' },
  { code: 'roles.manage', label: 'مدیریت نقش‌ها' },
  { code: 'staff.manage', label: 'مدیریت کارکنان' },
  { code: 'audit_logs.view', label: 'مشاهده گزارش رخدادها' },
]

export const IMPORT_JOB_STATUS: Record<ImportJobStatus, { label: string; tone: Tone }> = {
  PENDING: { label: 'در انتظار', tone: 'neutral' },
  VALIDATING: { label: 'در حال اعتبارسنجی', tone: 'info' },
  PREVIEW_READY: { label: 'آماده پیش‌نمایش', tone: 'warning' },
  PROCESSING: { label: 'در حال پردازش', tone: 'info' },
  COMPLETED: { label: 'تکمیل‌شده', tone: 'success' },
  FAILED: { label: 'ناموفق', tone: 'danger' },
}

export const LEAD_STATUS: Record<TeamLeadStatus, { label: string; tone: Tone }> = {
  NEW: { label: 'جدید', tone: 'info' },
  CONTACTED: { label: 'پیگیری‌شده', tone: 'warning' },
  ARCHIVED: { label: 'بایگانی‌شده', tone: 'neutral' },
}

export const DATA_TYPE_LABEL: Record<DataType, string> = {
  TEXT: 'متنی',
  INTEGER: 'عدد صحیح',
  DECIMAL: 'عدد اعشاری',
  SELECT: 'انتخابی',
  BOOLEAN: 'بله / خیر',
}

export const MANUAL_PAYMENT_TYPE_OPTIONS = [
  { value: 'MANUAL_CASH', label: 'نقدی' },
  { value: 'MANUAL_BANK_TRANSFER', label: 'کارت به کارت / انتقال بانکی' },
  { value: 'MANUAL_CHECK', label: 'چک' },
  { value: 'MANUAL_INSTALLMENT', label: 'اقساط' },
]

/** Triggers a browser download for a Blob returned by an admin export/template endpoint. */
export function downloadBlob(blob: Blob, filename: string) {
  if (typeof document === 'undefined') return
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

/** Pretty JSON for audit-log change payloads. */
export function prettyJson(value: unknown): string {
  try {
    return JSON.stringify(value ?? {}, null, 2)
  } catch {
    return String(value)
  }
}

/** Column / field config consumed by AdminCrud.vue. */
export interface AdminColumn {
  key: string
  label: string
  class?: string
}

export interface AdminFieldOption {
  value: string
  label: string
}

export interface AdminField {
  key: string
  label: string
  type?: 'text' | 'textarea' | 'number' | 'checkbox' | 'select' | 'multiselect' | 'lines' | 'json' | 'media'
  /** For `media` fields: allow several images (form value becomes string[]). */
  multiple?: boolean
  options?: AdminFieldOption[]
  required?: boolean
  placeholder?: string
  help?: string
  ltr?: boolean
  rows?: number
  full?: boolean
  default?: unknown
  /** Read-only when the form is editing an existing record (e.g. phone number). */
  disabledWhenEditing?: boolean
}
