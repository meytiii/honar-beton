import type {
  OrderStatus,
  PaymentStatus,
  PaymentType,
  ProjectRequestStatus,
  QuoteItemStatus,
  QuoteRequestStatus,
  ShippingMethod,
  SpecialistType,
} from '~/types/api'

export type Tone = 'neutral' | 'info' | 'warning' | 'success' | 'danger' | 'brand'

export const TONE_CLASS: Record<Tone, string> = {
  neutral: 'bg-muted text-ink-2 border border-line',
  info: 'bg-info-bg text-info border border-info-line',
  warning: 'bg-warning-bg text-warning border border-warning-line',
  success: 'bg-success-bg text-success border border-success-line',
  danger: 'bg-danger-bg text-danger border border-danger-line',
  brand: 'bg-brand-tint text-brand border border-[#C9DDE8]',
}

export const ORDER_STATUS: Record<OrderStatus, { label: string; tone: Tone }> = {
  AWAITING_SHIPPING_QUOTE: { label: 'در انتظار اعلام هزینه حمل', tone: 'info' },
  AWAITING_CONTRACT_ACCEPTANCE: { label: 'در انتظار تأیید قرارداد', tone: 'warning' },
  AWAITING_DEPOSIT_PAYMENT: { label: 'در انتظار پرداخت بیعانه', tone: 'warning' },
  DEPOSIT_PAID_IN_PROGRESS: { label: 'در حال انجام', tone: 'brand' },
  COMPLETED: { label: 'تکمیل‌شده', tone: 'success' },
  CANCELLED: { label: 'لغوشده', tone: 'danger' },
}

export const QUOTE_STATUS: Record<QuoteRequestStatus, { label: string; tone: Tone }> = {
  PENDING: { label: 'در انتظار پاسخ', tone: 'warning' },
  PARTIALLY_ANSWERED: { label: 'پاسخ جزئی', tone: 'info' },
  ANSWERED: { label: 'قیمت اعلام شد', tone: 'info' },
  CLOSED: { label: 'بسته‌شده', tone: 'neutral' },
  EXPIRED: { label: 'منقضی‌شده', tone: 'danger' },
}

export const QUOTE_ITEM_STATUS: Record<QuoteItemStatus, { label: string; tone: Tone }> = {
  PENDING: { label: 'در انتظار قیمت', tone: 'warning' },
  QUOTED: { label: 'قیمت اعلام شد', tone: 'info' },
  ACCEPTED: { label: 'پذیرفته شد', tone: 'success' },
  REJECTED: { label: 'رد شد', tone: 'danger' },
  EXPIRED: { label: 'منقضی', tone: 'danger' },
}

export const PROJECT_STATUS: Record<ProjectRequestStatus, { label: string; tone: Tone }> = {
  SUBMITTED: { label: 'ثبت‌شده', tone: 'info' },
  UNDER_REVIEW: { label: 'در حال بررسی', tone: 'warning' },
  PROPOSAL_RECEIVED: { label: 'پیشنهاد دریافت شد', tone: 'brand' },
  SELECTED: { label: 'پذیرفته شد', tone: 'success' },
  REJECTED_BY_EMPLOYER: { label: 'رد شد', tone: 'danger' },
  CANCELLED: { label: 'لغوشده', tone: 'neutral' },
}

export const PAYMENT_TYPE_LABEL: Record<PaymentType, string> = {
  ONLINE_DEPOSIT: 'پرداخت آنلاین بیعانه',
  MANUAL_CASH: 'پرداخت نقدی',
  MANUAL_BANK_TRANSFER: 'کارت به کارت / حواله',
  MANUAL_CHECK: 'چک',
  MANUAL_INSTALLMENT: 'اقساط',
}

export const PAYMENT_STATUS: Record<PaymentStatus, { label: string; tone: Tone }> = {
  PENDING: { label: 'در انتظار پرداخت', tone: 'warning' },
  VERIFIED: { label: 'تأییدشده', tone: 'success' },
  FAILED: { label: 'ناموفق', tone: 'danger' },
  BOUNCED: { label: 'برگشتی', tone: 'danger' },
}

export const SHIPPING_METHOD_LABEL: Record<ShippingMethod, string> = {
  CUSTOMER_PICKUP: 'تحویل حضوری',
  COMPANY_DELIVERY: 'ارسال با باربری',
}

export const SPECIALIST_TYPE_LABEL: Record<SpecialistType, string> = {
  ENGINEER: 'مهندس',
  CONTRACTOR: 'پیمانکار',
}

export const CART_QUOTE_STATUS_LABEL: Record<string, string> = {
  PENDING: 'در انتظار قیمت',
  QUOTED: 'نیازمند تأیید قیمت',
  ACCEPTED: 'پذیرفته‌شده',
  REJECTED: 'ردشده',
  EXPIRED: 'منقضی',
}

export function specialistInitials(name: string): string {
  const cleaned = name.replace(/^(مهندس|استادکار|گروه اجرایی)\s+/, '').trim()
  const parts = cleaned.split(/\s+/).filter(Boolean)
  const first = parts[0] ?? ''
  const second = parts[1] ?? ''
  if (!first) return 'هـ'
  if (parts.length === 1) return first.slice(0, 1)
  return `${first.slice(0, 1)}${second.slice(0, 1)}`
}
