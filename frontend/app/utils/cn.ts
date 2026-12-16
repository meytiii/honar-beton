export type ClassValue =
  | string
  | number
  | boolean
  | null
  | undefined
  | Record<string, boolean | null | undefined>
  | ClassValue[]

function flattenClassValue(input: ClassValue, out: string[]): void {
  if (!input) return
  if (typeof input === 'string' || typeof input === 'number') {
    const str = String(input).trim()
    if (str) out.push(str)
    return
  }
  if (Array.isArray(input)) {
    for (const item of input) flattenClassValue(item, out)
    return
  }
  if (typeof input === 'object') {
    for (const [key, enabled] of Object.entries(input)) {
      if (enabled) out.push(key)
    }
  }
}

/** Joins conditional class names without external runtime dependencies. */
export function cn(...inputs: ClassValue[]): string {
  const out: string[] = []
  for (const input of inputs) flattenClassValue(input, out)
  return out.join(' ')
}
