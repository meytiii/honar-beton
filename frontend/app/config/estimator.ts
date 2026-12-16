/**
 * Construction cost estimator data — frontend-side, approximate (1405 / 2026).
 *
 * Sources:
 *  - Base rates per floor band + structure/quality/location factors + phase split (1405):
 *    https://peymanu.com/building-cost-per-m2-1404
 *  - 1404 market check: https://onsadra.ir/iran-building-cost
 *  - Official "فهرست بهای ابنیه ۱۴۰۵" is not published yet; 1404 is the official base:
 *    https://academyofcivil.com/blog/building-prices/
 *  - Rough material coefficients (concrete 0.30–0.50 m³/m², rebar 40–55 kg/m² for a
 *    concrete moment frame): https://academyofcivil.com/blog/rough-estimation/
 *
 * All numbers live here so they can be updated without touching the UI. If rates ever
 * need to be edited from the admin panel, move this object behind a backend endpoint.
 */
export const ESTIMATOR = {
  updatedLabel: '۱۴۰۵',
  updatedIso: '2026-12',
  /** Approximate band around the point estimate (±). */
  rangePercent: 0.1,

  basePerSqm: [
    { maxFloors: 2, label: '۱ تا ۲ طبقه', rate: 13_400_000 },
    { maxFloors: 5, label: '۳ تا ۵ طبقه', rate: 16_600_000 },
    { maxFloors: 7, label: '۶ تا ۷ طبقه', rate: 17_800_000 },
    { maxFloors: 10, label: '۸ تا ۱۰ طبقه', rate: 19_500_000 },
    { maxFloors: 12, label: '۱۱ تا ۱۲ طبقه', rate: 21_300_000 },
    { maxFloors: 15, label: '۱۳ تا ۱۵ طبقه', rate: 25_800_000 },
    { maxFloors: Infinity, label: '۱۶ طبقه و بیشتر', rate: 26_400_000 },
  ],

  structure: [
    { value: 'concrete', label: 'اسکلت بتنی', factor: 1 },
    { value: 'steel', label: 'اسکلت فلزی', factor: 1.1 },
    { value: 'mixed', label: 'ترکیبی / سبک', factor: 0.95 },
  ],

  quality: [
    { value: 'economy', label: 'اقتصادی', factor: 1 },
    { value: 'standard', label: 'متوسط', factor: 1.15 },
    { value: 'luxury', label: 'لوکس', factor: 1.35 },
  ],

  phases: [
    { key: 'structure', label: 'سفت‌کاری', share: 0.55 },
    { key: 'finishing', label: 'نازک‌کاری', share: 0.3 },
    { key: 'mep', label: 'تأسیسات', share: 0.1 },
    { key: 'facade', label: 'نما و محوطه‌سازی', share: 0.05 },
  ],

  /** Rough per-sqm material coefficients, only for the concrete frame (source above). */
  materials: {
    concrete: { key: 'concrete', label: 'بتن آماده', unit: 'مترمکعب', min: 0.3, max: 0.5, step: 0.001 },
    rebar: { key: 'rebar', label: 'میلگرد آجدار', unit: 'کیلوگرم', min: 40, max: 55, step: 1 },
  },

  /** Location multiplier for cities outside the reference market (sources: 20–30% below Tehran). */
  cityFactor: {
    national: 1,
  } as Record<string, number>,

  sources: [
    { label: 'پیمانو — نرخ پایه ۱۴۰۵', url: 'https://peymanu.com/building-cost-per-m2-1404' },
    { label: 'صدرا — تعرفه و بازار ۱۴۰۴', url: 'https://onsadra.ir/iran-building-cost' },
    { label: 'آکادمی عمران — فهرست بهای ابنیه ۱۴۰۴/۱۴۰۵', url: 'https://academyofcivil.com/blog/building-prices/' },
    { label: 'آکادمی عمران — محاسبات سرانگشتی مصالح', url: 'https://academyofcivil.com/blog/rough-estimation/' },
  ],
} as const

export type StructureType = (typeof ESTIMATOR.structure)[number]['value']
export type QualityType = (typeof ESTIMATOR.quality)[number]['value']

export interface EstimatorInput {
  area: number
  floors: number
  structure: StructureType
  quality: QualityType
}
