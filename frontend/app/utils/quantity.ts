export interface EffectiveQuantityResult {
  requested: number
  effective: number
  wasRounded: boolean
}

/**
 * Mirrors backend quantity rule (SRS 4.1):
 * effective = ceil(max(requested, moq) / step) * step.
 */
export function calcEffectiveQuantity(requested: number, moq: number | null | undefined, step: number): EffectiveQuantityResult {
  const safeStep = step > 0 ? step : 1
  const base = Math.max(requested, moq || 0)
  const effective = Math.ceil((base - 1e-9) / safeStep) * safeStep
  const rounded = Math.round(effective * 1000) / 1000
  return { requested, effective: rounded, wasRounded: Math.abs(rounded - requested) > 1e-9 }
}

export function stepDecimals(step: number): number {
  if (Number.isInteger(step)) return 0
  const s = String(step)
  return s.includes('.') ? (s.split('.')[1]?.length ?? 0) : 0
}

/** Clamp + round a value to the step's decimals to avoid float noise (0.1 + 0.2). */
export function roundToStepDecimals(value: number, step: number): number {
  const d = stepDecimals(step)
  return Number(value.toFixed(Math.min(3, Math.max(d, 0))))
}
