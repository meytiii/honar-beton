<script setup lang="ts">
// Range input with a canvas overlay: growing the value pours intact bricks, blocks and cement
// onto the thumb; shrinking it bursts broken bricks and concrete chunks outward.
const props = withDefaults(
  defineProps<{
    modelValue: number
    min?: number
    max?: number
    step?: number
    ariaLabel?: string
  }>(),
  { min: 0, max: 100, step: 1 },
)

const emit = defineEmits<{ 'update:modelValue': [value: number] }>()

const THUMB = 22 // matches the thumb size in <style>
const MAX_PARTICLES = 150

type ParticleKind = 'brick' | 'block' | 'cement' | 'dust' | 'rubbleBrick' | 'rubbleBlock'

interface Particle {
  kind: ParticleKind
  x: number
  y: number
  vx: number
  vy: number
  g: number
  drag: number
  rot: number
  vr: number
  w: number
  h: number
  size: number
  color: string
  colorTop: string
  colorDark: string
  shape: number[]
  age: number
  ttl: number
  alpha: number
  land: number | null
  landed: boolean
}

const palette = {
  brick: '#C4613E',
  brickLight: '#DA8A69',
  brickDark: '#9A472B',
  block: '#A9B4BE',
  blockLight: '#C6CFD7',
  blockDark: '#7E8B97',
  cement: '#E0D6C6',
  cementDark: '#C9BAA4',
}

const input = ref<HTMLInputElement | null>(null)
const canvas = ref<HTMLCanvasElement | null>(null)

const percent = computed(() => {
  const span = props.max - props.min || 1
  return Math.min(100, Math.max(0, ((props.modelValue - props.min) / span) * 100))
})

let ctx: CanvasRenderingContext2D | null = null
let cw = 0
let ch = 0
let raf = 0
let last = 0
let acc = 0
let lastValue = props.modelValue
let particles: Particle[] = []
let observer: ResizeObserver | null = null
let ready = false

watch(
  () => props.modelValue,
  (v) => (lastValue = v),
)

const rand = (a: number, b: number) => a + Math.random() * (b - a)

function readToken(name: string, fallback: string) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return value || fallback
}

function resize() {
  const el = canvas.value
  if (!el || !ctx) return
  const dpr = Math.min(2, window.devicePixelRatio || 1)
  cw = el.clientWidth
  ch = el.clientHeight
  el.width = Math.max(1, Math.round(cw * dpr))
  el.height = Math.max(1, Math.round(ch * dpr))
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  particles = []
}

onMounted(() => {
  const el = canvas.value
  if (!el || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  ctx = el.getContext('2d')
  if (!ctx) return
  palette.brick = readToken('--color-brick', palette.brick)
  palette.brickLight = readToken('--color-brick-light', palette.brickLight)
  palette.brickDark = readToken('--color-brick-dark', palette.brickDark)
  palette.block = readToken('--color-block', palette.block)
  palette.blockLight = readToken('--color-block-light', palette.blockLight)
  palette.blockDark = readToken('--color-block-dark', palette.blockDark)
  palette.cement = readToken('--color-cement', palette.cement)
  palette.cementDark = readToken('--color-cement-dark', palette.cementDark)
  resize()
  observer = new ResizeObserver(resize)
  observer.observe(el)
  ready = true
})

onBeforeUnmount(() => {
  if (raf) cancelAnimationFrame(raf)
  observer?.disconnect()
  particles = []
})

function thumbCenter(value: number) {
  const el = input.value
  const cv = canvas.value
  if (!el || !cv) return null
  const ir = el.getBoundingClientRect()
  const cr = cv.getBoundingClientRect()
  const span = props.max - props.min || 1
  const pct = Math.min(1, Math.max(0, (value - props.min) / span))
  const r = THUMB / 2
  const travel = Math.max(0, el.clientWidth - THUMB)
  const rtl = getComputedStyle(el).direction === 'rtl'
  const localX = rtl ? el.clientWidth - r - pct * travel : r + pct * travel
  return { x: ir.left - cr.left + localX, y: ir.top - cr.top + ir.height / 2 }
}

function base(p: Pick<Particle, 'kind' | 'x' | 'y' | 'color' | 'ttl'> & Partial<Particle>): Particle {
  return {
    vx: 0,
    vy: 0,
    g: 1400,
    drag: 0.3,
    rot: 0,
    vr: 0,
    w: 0,
    h: 0,
    size: 0,
    colorTop: p.color,
    colorDark: p.color,
    shape: [],
    age: 0,
    alpha: 1,
    land: null,
    landed: false,
    ...p,
  }
}

function spawnDust(x: number, y: number, size: number, vx: number, vy: number, ttl: number, alpha: number) {
  particles.push(
    base({
      kind: 'dust',
      x,
      y,
      vx,
      vy,
      g: 90,
      drag: 2.4,
      size,
      color: Math.random() < 0.5 ? palette.cement : palette.blockLight,
      ttl,
      alpha,
    }),
  )
}

function spawnBuild(x: number, y: number) {
  const roll = Math.random()
  if (roll < 0.42) {
    particles.push(
      base({
        kind: 'brick',
        x: x + rand(-15, 15),
        y: y - rand(34, 78),
        vx: rand(-16, 16),
        vy: rand(40, 120),
        g: 1500,
        drag: 0.35,
        rot: rand(-0.5, 0.5),
        vr: rand(-3, 3),
        w: rand(13, 20),
        h: rand(6.5, 9.5),
        color: Math.random() < 0.3 ? palette.brickLight : palette.brick,
        colorTop: palette.brickLight,
        colorDark: palette.brickDark,
        ttl: rand(0.6, 0.95),
        land: y + rand(-4, 5),
      }),
    )
  } else if (roll < 0.72) {
    particles.push(
      base({
        kind: 'block',
        x: x + rand(-15, 15),
        y: y - rand(36, 80),
        vx: rand(-16, 16),
        vy: rand(45, 125),
        g: 1450,
        drag: 0.35,
        rot: rand(-0.45, 0.45),
        vr: rand(-2.4, 2.4),
        w: rand(16, 24),
        h: rand(10, 13.5),
        color: Math.random() < 0.35 ? palette.blockLight : palette.block,
        colorTop: palette.blockLight,
        colorDark: palette.blockDark,
        ttl: rand(0.65, 1),
        land: y + rand(-4, 5),
      }),
    )
  } else {
    const grains = 2 + Math.floor(Math.random() * 2)
    for (let i = 0; i < grains; i++) {
      particles.push(
        base({
          kind: 'cement',
          x: x + rand(-14, 14),
          y: y - rand(26, 72),
          vx: rand(-10, 10),
          vy: rand(26, 70),
          g: 220,
          drag: 1.1,
          size: rand(1.2, 2.6),
          color: Math.random() < 0.4 ? palette.cementDark : palette.cement,
          ttl: rand(0.65, 1),
          alpha: 0.9,
          land: y + rand(-2, 8),
        }),
      )
    }
  }
}

function spawnDemolish(x: number, y: number) {
  if (Math.random() < 0.26) {
    spawnDust(x + rand(-8, 8), y + rand(-6, 2), rand(3, 6.5), rand(-70, 70), rand(-80, -15), rand(0.4, 0.65), 0.4)
    return
  }
  const isBrick = Math.random() < 0.5
  const sides = 5 + Math.floor(Math.random() * 2)
  const shape: number[] = []
  for (let i = 0; i < sides; i++) shape.push(rand(0.6, 1.15))
  particles.push(
    base({
      kind: isBrick ? 'rubbleBrick' : 'rubbleBlock',
      x: x + rand(-8, 8),
      y: y + rand(-7, 4),
      vx: rand(-150, 150),
      vy: rand(-240, -50),
      g: 1500,
      drag: 0.55,
      rot: rand(0, Math.PI * 2),
      vr: rand(-14, 14),
      size: rand(3.4, 6.6),
      shape,
      color: isBrick
        ? Math.random() < 0.4
          ? palette.brickDark
          : palette.brick
        : Math.random() < 0.4
          ? palette.blockDark
          : palette.block,
      colorTop: isBrick ? palette.brickLight : palette.blockLight,
      colorDark: isBrick ? palette.brickDark : palette.blockDark,
      ttl: rand(0.55, 0.9),
    }),
  )
}

function onInput(e: Event) {
  const el = e.target as HTMLInputElement
  const next = Number(el.value)
  if (!Number.isFinite(next)) return
  emit('update:modelValue', next)
  const prev = lastValue
  lastValue = next
  if (!ready || next === prev) return

  const build = next > prev
  const unit = build ? 9 : 11
  acc += Math.abs(next - prev)
  let count = Math.floor(acc / unit)
  if (count <= 0) return
  acc -= count * unit
  count = Math.min(count, build ? 12 : 9)

  const spot = thumbCenter(next)
  if (!spot) return
  for (let i = 0; i < count && particles.length < MAX_PARTICLES; i++) {
    if (build) spawnBuild(spot.x, spot.y)
    else spawnDemolish(spot.x, spot.y)
  }
  start()
}

function polygon(shape: number[], scale: number, ox: number, oy: number) {
  if (!ctx) return
  const n = shape.length
  ctx.beginPath()
  for (let i = 0; i < n; i++) {
    const ang = (i / n) * Math.PI * 2
    const r = (shape[i] ?? 0.8) * scale
    const px = Math.cos(ang) * r + ox
    const py = Math.sin(ang) * r + oy
    if (i === 0) ctx.moveTo(px, py)
    else ctx.lineTo(px, py)
  }
  ctx.closePath()
}

function draw(p: Particle) {
  if (!ctx) return
  const fadeIn = Math.min(1, p.age / 0.05)
  const fadeOut = Math.min(1, (p.ttl - p.age) / Math.min(0.28, p.ttl * 0.45))
  ctx.globalAlpha = Math.max(0, p.alpha * fadeIn * fadeOut)
  ctx.save()
  ctx.translate(p.x, p.y)
  ctx.rotate(p.rot)

  if (p.kind === 'brick') {
    ctx.fillStyle = p.color
    ctx.beginPath()
    ctx.roundRect(-p.w / 2, -p.h / 2, p.w, p.h, 1.6)
    ctx.fill()
    ctx.fillStyle = p.colorTop
    ctx.fillRect(-p.w / 2 + 1.2, -p.h / 2 + 1.1, p.w - 2.4, Math.max(1.1, p.h * 0.2))
    ctx.fillStyle = p.colorDark
    ctx.fillRect(-p.w / 2 + 1.2, p.h / 2 - 1.1 - Math.max(1, p.h * 0.18), p.w - 2.4, Math.max(1, p.h * 0.18))
  } else if (p.kind === 'block') {
    ctx.fillStyle = p.color
    ctx.beginPath()
    ctx.roundRect(-p.w / 2, -p.h / 2, p.w, p.h, 2)
    ctx.fill()
    ctx.fillStyle = p.colorTop
    ctx.fillRect(-p.w / 2 + 1.4, -p.h / 2 + 1.1, p.w - 2.8, Math.max(1.2, p.h * 0.16))
    const hw = p.w * 0.2
    const hh = p.h * 0.42
    ctx.fillStyle = p.colorDark
    ctx.fillRect(-p.w * 0.3, -hh / 2 + 0.6, hw, hh)
    ctx.fillRect(p.w * 0.1, -hh / 2 + 0.6, hw, hh)
  } else if (p.kind === 'rubbleBrick' || p.kind === 'rubbleBlock') {
    polygon(p.shape, p.size, 0, 0)
    ctx.fillStyle = p.color
    ctx.fill()
    ctx.lineWidth = 1
    ctx.strokeStyle = p.colorDark
    ctx.stroke()
    ctx.fillStyle = p.colorTop
    ctx.globalAlpha *= 0.55
    polygon(p.shape, p.size * 0.5, -p.size * 0.18, -p.size * 0.18)
    ctx.fill()
  } else {
    ctx.fillStyle = p.color
    ctx.beginPath()
    ctx.arc(0, 0, p.size, 0, Math.PI * 2)
    ctx.fill()
  }

  ctx.restore()
}

function tick(now: number) {
  if (!ctx) return
  const dt = Math.min(0.032, Math.max(0.001, (now - last) / 1000))
  last = now
  ctx.clearRect(0, 0, cw, ch)

  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i]
    if (!p) continue
    p.age += dt
    if (p.age >= p.ttl) {
      particles.splice(i, 1)
      continue
    }
    p.vy += p.g * dt
    const k = Math.max(0, 1 - p.drag * dt)
    p.vx *= k
    if (p.kind === 'dust' || p.kind === 'cement') p.vy *= k
    p.x += p.vx * dt
    if (p.x < 2 && p.vx < 0) {
      p.x = 2
      p.vx *= -0.45
    } else if (p.x > cw - 2 && p.vx > 0) {
      p.x = cw - 2
      p.vx *= -0.45
    }
    p.y += p.vy * dt
    p.rot += p.vr * dt

    if (p.land !== null && p.y >= p.land && p.vy > 0) {
      p.y = p.land
      if (!p.landed) {
        p.landed = true
        if (p.kind === 'brick' || p.kind === 'block') {
          p.vy = -p.vy * rand(0.18, 0.32)
          p.vx *= 0.35
          p.vr *= 0.3
          p.ttl = Math.min(p.ttl, p.age + 0.3)
          for (let d = 0; d < 2 && particles.length < MAX_PARTICLES; d++) {
            spawnDust(p.x + rand(-4, 4), p.land - 1, rand(1.6, 3.2), rand(-26, 26), rand(-36, -8), rand(0.32, 0.55), 0.55)
          }
        } else {
          p.vy = 0
          p.vx = 0
          p.ttl = Math.min(p.ttl, p.age + 0.14)
        }
      } else {
        p.vy = 0
        p.vx = 0
        p.vr = 0
      }
    }

    draw(p)
  }
  ctx.globalAlpha = 1
}

function frame(now: number) {
  raf = 0
  tick(now)
  if (particles.length > 0) {
    raf = requestAnimationFrame(frame)
  } else if (ctx) {
    ctx.clearRect(0, 0, cw, ch)
  }
}

function start() {
  if (raf) return
  last = performance.now()
  raf = requestAnimationFrame(frame)
}
</script>

<template>
  <div class="relative min-w-0">
    <div class="flex h-11 items-center">
      <input
        ref="input"
        type="range"
        class="cs-range"
        :min="min"
        :max="max"
        :step="step"
        :value="modelValue"
        :aria-label="ariaLabel"
        :style="{ '--fill': `${percent}%` }"
        @input="onInput"
      />
    </div>
    <canvas ref="canvas" class="pointer-events-none absolute inset-x-0 -top-20 z-10 h-[180px] w-full" aria-hidden="true" />
  </div>
</template>

<style scoped>
/* Track is filled from the right (RTL start) up to the current value. */
.cs-range {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  min-width: 0;
  height: 22px;
  margin: 0;
  background: transparent;
  cursor: pointer;
}

.cs-range:focus-visible {
  outline: none;
}

.cs-range::-webkit-slider-runnable-track {
  height: 8px;
  border-radius: 999px;
  background: linear-gradient(
    to left,
    var(--color-brand) 0%,
    var(--color-brand) var(--fill, 0%),
    var(--color-muted) var(--fill, 0%),
    var(--color-muted) 100%
  );
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--color-line-strong) 55%, transparent);
}

.cs-range::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  box-sizing: border-box;
  width: 22px;
  height: 22px;
  margin-top: -7px;
  border-radius: 999px;
  background: var(--color-brand);
  border: 3px solid var(--color-surface);
  box-shadow:
    0 0 0 1px var(--color-brand),
    0 1px 4px rgba(15, 41, 58, 0.28);
  transition:
    transform 160ms var(--ease-brand),
    box-shadow 160ms var(--ease-brand);
}

.cs-range:hover::-webkit-slider-thumb {
  transform: scale(1.06);
}

.cs-range:active::-webkit-slider-thumb,
.cs-range:focus-visible::-webkit-slider-thumb {
  transform: scale(1.12);
  box-shadow:
    0 0 0 1px var(--color-brand),
    0 0 0 6px color-mix(in srgb, var(--color-brand) 16%, transparent),
    0 2px 8px rgba(15, 41, 58, 0.3);
}

.cs-range::-moz-range-track {
  height: 8px;
  border-radius: 999px;
  background: var(--color-muted);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--color-line-strong) 55%, transparent);
}

.cs-range::-moz-range-progress {
  height: 8px;
  border-radius: 999px;
  background: var(--color-brand);
}

.cs-range::-moz-range-thumb {
  box-sizing: border-box;
  width: 22px;
  height: 22px;
  border-radius: 999px;
  background: var(--color-brand);
  border: 3px solid var(--color-surface);
  box-shadow:
    0 0 0 1px var(--color-brand),
    0 1px 4px rgba(15, 41, 58, 0.28);
  transition:
    transform 160ms var(--ease-brand),
    box-shadow 160ms var(--ease-brand);
}

.cs-range:hover::-moz-range-thumb {
  transform: scale(1.06);
}

.cs-range:active::-moz-range-thumb,
.cs-range:focus-visible::-moz-range-thumb {
  transform: scale(1.12);
  box-shadow:
    0 0 0 1px var(--color-brand),
    0 0 0 6px color-mix(in srgb, var(--color-brand) 16%, transparent),
    0 2px 8px rgba(15, 41, 58, 0.3);
}

@media (prefers-reduced-motion: reduce) {
  .cs-range::-webkit-slider-thumb,
  .cs-range::-moz-range-thumb {
    transition: none;
  }

  .cs-range:hover::-webkit-slider-thumb,
  .cs-range:active::-webkit-slider-thumb,
  .cs-range:focus-visible::-webkit-slider-thumb,
  .cs-range:hover::-moz-range-thumb,
  .cs-range:active::-moz-range-thumb,
  .cs-range:focus-visible::-moz-range-thumb {
    transform: none;
  }
}
</style>
