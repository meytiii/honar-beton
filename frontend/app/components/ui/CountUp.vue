<script setup lang="ts">
// Odometer number: the page formatter stays the source of truth (Persian digits, Toman suffix, …).
// Its output is split into prefix / numeric run / suffix; each digit becomes a rolling column of ۰–۹.
const props = withDefaults(
  defineProps<{
    value: number
    format: (n: number) => string
    duration?: number
  }>(),
  { duration: 0.5 },
)

const DIGITS = '۰۱۲۳۴۵۶۷۸۹'
const NUMERIC = /[0-9۰-۹٠-٩]+(?:[٬,٫.][0-9۰-۹٠-٩]+)*/

interface Parsed {
  text: string
  prefix?: string
  suffix?: string
  cells?: { char: string; place: number }[]
}

const parsed = computed<Parsed>(() => {
  const text = props.format(props.value)
  const match = text.match(NUMERIC)
  if (!match || match.index === undefined) return { text }
  const raw = match[0]
  // Keyed from the right so the units column keeps its identity while the value changes.
  const cells = Array.from(raw).map((char, i) => ({ char, place: raw.length - 1 - i }))
  return { text, prefix: text.slice(0, match.index), suffix: text.slice(match.index + raw.length), cells }
})

const digitIndex = (ch: string) => DIGITS.indexOf(ch)
const durationMs = computed(() => Math.max(120, Math.round(props.duration * 1000)))
</script>

<template>
  <span class="tabular">
    <span class="sr-only">{{ parsed.text }}</span>
    <span v-if="parsed.cells" class="cu-visual" aria-hidden="true">
      <template v-if="parsed.prefix">{{ parsed.prefix }}</template>
      <span class="inline-flex" dir="ltr">
        <template v-for="cell in parsed.cells" :key="cell.place">
          <span v-if="digitIndex(cell.char) >= 0" class="cu-cell">
            <span
              class="cu-strip"
              :style="{ transform: `translateY(-${digitIndex(cell.char) * 10}%)`, transitionDuration: `${durationMs}ms` }"
            >
              <span v-for="d in DIGITS" :key="d">{{ d }}</span>
            </span>
          </span>
          <span v-else>{{ cell.char }}</span>
        </template>
      </span>
      <template v-if="parsed.suffix">{{ parsed.suffix }}</template>
    </span>
  </span>
</template>

<style scoped>
.cu-visual {
  user-select: none;
  -webkit-user-select: none;
}
.cu-cell {
  display: inline-block;
  height: 1em;
  height: 1lh;
  overflow: hidden;
  vertical-align: bottom;
}
.cu-strip {
  display: flex;
  flex-direction: column;
  transition-property: transform;
  transition-timing-function: var(--ease-brand);
}
.cu-strip > span {
  display: block;
  line-height: inherit;
}
</style>
