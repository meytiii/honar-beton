import { toEnDigits, toFaDigits } from '~/utils/format'

/** Exposes Persian/English digit conversion helpers for UI components. */
export function usePersian() {
  return {
    toPersianDigits: toFaDigits,
    toEnglishDigits: toEnDigits,
  }
}
