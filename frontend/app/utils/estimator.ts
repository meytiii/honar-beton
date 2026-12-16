import { ESTIMATOR, type EstimatorInput } from '~/config/estimator'

export interface MaterialEstimate {
  key: string
  label: string
  unit: string
  min: number
  max: number
}

export interface EstimatorResult {
  tierLabel: string
  baseRate: number
  structureFactor: number
  qualityFactor: number
  perSqm: number
  total: number
  totalMin: number
  totalMax: number
  phases: { key: string; label: string; share: number; amount: number }[]
  materials: MaterialEstimate[]
}

export function estimateConstruction(input: EstimatorInput): EstimatorResult {
  const area = Math.max(0, input.area || 0)
  const floors = Math.min(Math.max(1, Math.round(input.floors || 1)), 30)

  const tier = ESTIMATOR.basePerSqm.find((t) => floors <= t.maxFloors) ?? ESTIMATOR.basePerSqm[ESTIMATOR.basePerSqm.length - 1]!
  const structure = ESTIMATOR.structure.find((s) => s.value === input.structure) ?? ESTIMATOR.structure[0]!
  const quality = ESTIMATOR.quality.find((q) => q.value === input.quality) ?? ESTIMATOR.quality[0]!

  const perSqm = tier.rate * structure.factor * quality.factor
  const total = Math.round(perSqm * area)
  const band = total * ESTIMATOR.rangePercent

  const phases = ESTIMATOR.phases.map((p) => ({
    key: p.key,
    label: p.label,
    share: p.share,
    amount: Math.round(total * p.share),
  }))

  // Material brackets are only sourced for a concrete frame.
  const materials: MaterialEstimate[] =
    input.structure === 'concrete'
      ? [
          { ...ESTIMATOR.materials.concrete, min: ESTIMATOR.materials.concrete.min * area, max: ESTIMATOR.materials.concrete.max * area },
          { ...ESTIMATOR.materials.rebar, min: ESTIMATOR.materials.rebar.min * area, max: ESTIMATOR.materials.rebar.max * area },
        ]
      : []

  return {
    tierLabel: tier.label,
    baseRate: tier.rate,
    structureFactor: structure.factor,
    qualityFactor: quality.factor,
    perSqm: Math.round(perSqm),
    total,
    totalMin: Math.round(total - band),
    totalMax: Math.round(total + band),
    phases,
    materials,
  }
}
