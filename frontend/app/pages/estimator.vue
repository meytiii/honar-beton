<script setup lang="ts">
import { Info, Ruler, Building2, Layers, SlidersHorizontal, HardHat, CheckCircle2, ExternalLink } from 'lucide-vue-next'
import { ESTIMATOR, type QualityType, type StructureType } from '~/config/estimator'
import { site } from '~/config/site'

usePageSeo({
  title: 'متره و برآورد هزینه ساخت',
  description:
    'برآورد آنلاین و تقریبی هزینه ساخت ساختمان بر اساس نرخ‌های پایه ۱۴۰۵، متراژ زیربنا، تعداد طبقات، نوع اسکلت و سطح کیفیت مصالح.',
  path: '/estimator',
})

const area = ref(200)
const floors = ref(4)
const structure = ref<StructureType>('concrete')
const quality = ref<QualityType>('standard')

const result = computed(() =>
  estimateConstruction({
    area: area.value,
    floors: floors.value,
    structure: structure.value,
    quality: quality.value,
  }),
)

function onAreaChange(e: Event) {
  const input = e.target as HTMLInputElement
  const parsed = parseNumberInput(input.value)
  if (Number.isFinite(parsed)) area.value = Math.min(10000, Math.max(10, Math.round(parsed)))
  input.value = String(area.value)
}

const floorOptions = Array.from({ length: 16 }, (_, i) => {
  const count = i + 1
  return {
    value: count,
    label: count === 16 ? '۱۶ طبقه و بیشتر' : `${toFaDigits(count)} طبقه`,
  }
})

const requestLink = computed(() => ({
  path: '/project-request',
  query: {
    service_type: 'اجرای صفر تا صد',
    area: String(area.value),
    description: `برآورد اولیه از متره و برآورد سایت: ${toFaDigits(area.value)} مترمربع، ${toFaDigits(floors.value)} طبقه، ${
      ESTIMATOR.structure.find((s) => s.value === structure.value)?.label
    }، کیفیت ${ESTIMATOR.quality.find((q) => q.value === quality.value)?.label}`,
  },
}))

const hasMaterials = computed(() => result.value.materials.length > 0)

// Dimension rule above the estimate: an own-SVG blueprint line drawn once when scrolled into view.
const rule = ref<SVGSVGElement | null>(null)
let ruleTrigger: { kill: () => void } | null = null
onMounted(async () => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !rule.value) return
  const [{ gsap }, { DrawSVGPlugin }, { ScrollTrigger }] = await Promise.all([
    import('gsap'),
    import('gsap/DrawSVGPlugin'),
    import('gsap/ScrollTrigger'),
  ])
  gsap.registerPlugin(DrawSVGPlugin, ScrollTrigger)
  if (!rule.value) return
  const tween = gsap.fromTo(
    rule.value.querySelectorAll('path'),
    { drawSVG: '0% 0%' },
    { drawSVG: '0% 100%', duration: 0.9, ease: 'power3.out', stagger: 0.08, scrollTrigger: { trigger: rule.value, start: 'top 88%', once: true } },
  )
  ruleTrigger = tween.scrollTrigger ?? { kill: () => tween.kill() }
})
onBeforeUnmount(() => ruleTrigger?.kill())

const qualityNote = 'نرخ‌ها میانگین کشوری است و بر اساس شرایط پروژه، فصل اجرا و نرخ روز مصالح تغییر می‌کند.'
</script>

<template>
  <div class="container-page py-6 lg:py-8">
    <Breadcrumbs :items="[{ label: 'خانه', to: '/' }, { label: 'متره و برآورد' }]" />

    <header class="mt-4">
      <h1 class="text-2xl font-bold text-ink sm:text-3xl">متره و برآورد هزینه ساخت</h1>
      <p class="mt-2 max-w-2xl text-sm leading-7 text-ink-2">
        متراژ، تعداد طبقات، نوع اسکلت و سطح کیفیت را وارد کنید تا برآورد اولیه هزینه ساخت را ببینید. این ابزار برای تخمین بودجه اولیه است و جای متره دقیق نقشه‌ها را نمی‌گیرد.
      </p>
    </header>

    <div class="mt-6 grid gap-6 lg:grid-cols-12">
      <!-- Inputs -->
      <section class="card p-5 sm:p-6 lg:col-span-5 lg:sticky lg:top-24 lg:self-start" aria-labelledby="est-input-title">
        <h2 id="est-input-title" class="flex items-center gap-2 text-base font-bold text-ink">
          <SlidersHorizontal :size="19" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
          مشخصات پروژه
        </h2>

        <div class="mt-5 space-y-5">
          <!-- Area -->
          <div>
            <div class="flex items-end justify-between gap-3">
              <label for="est-area" class="label mb-0">متراژ زیربنا (مترمربع)</label>
              <span class="text-xs text-ink-3">ورود دستی تا ۱۰٬۰۰۰ مترمربع</span>
            </div>
            <div class="mt-2 flex items-start gap-3">
              <input
                id="est-area"
                :value="area"
                type="text"
                inputmode="numeric"
                dir="ltr"
                class="input input-ltr tabular w-28 shrink-0 text-center text-base font-bold"
                @change="onAreaChange"
              />
              <div class="min-w-0 flex-1">
                <div class="flex h-11 items-center">
                  <input
                    v-model.number="area"
                    type="range"
                    min="20"
                    max="2000"
                    step="10"
                    aria-label="متراژ زیربنا با اسلایدر"
                    class="h-2 w-full cursor-pointer accent-[#1B4965]"
                  />
                </div>
                <div class="flex justify-between text-xs text-ink-3" aria-hidden="true">
                  <span class="tabular">۲۰</span>
                  <span class="tabular">۲٬۰۰۰</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Floors -->
          <div>
            <label for="est-floors" class="label">تعداد طبقات</label>
            <AnimatedDropdown
              id="est-floors"
              v-model.number="floors"
              :options="floorOptions"
              label="تعداد طبقات"
              block
            >
              <template #leading>
                <Building2 :size="17" :stroke-width="1.75" class="shrink-0 text-ink-3" aria-hidden="true" />
              </template>
            </AnimatedDropdown>
          </div>

          <!-- Structure -->
          <fieldset>
            <legend class="label">نوع اسکلت</legend>
            <div class="grid grid-cols-3 gap-2" role="presentation">
              <button
                v-for="s in ESTIMATOR.structure"
                :key="s.value"
                type="button"
                class="rounded-lg border px-2 py-2.5 text-[13px] transition-colors"
                :class="structure === s.value ? 'border-brand bg-brand-tint font-medium text-brand' : 'border-line-strong bg-surface text-ink-2 hover:border-brand hover:text-ink'"
                :aria-pressed="structure === s.value"
                @click="structure = s.value"
              >
                {{ s.label }}
              </button>
            </div>
          </fieldset>

          <!-- Quality -->
          <fieldset>
            <legend class="label">سطح کیفیت مصالح و اجرا</legend>
            <div class="grid grid-cols-3 gap-2" role="presentation">
              <button
                v-for="q in ESTIMATOR.quality"
                :key="q.value"
                type="button"
                class="rounded-lg border px-2 py-2.5 text-[13px] transition-colors"
                :class="quality === q.value ? 'border-brand bg-brand-tint font-medium text-brand' : 'border-line-strong bg-surface text-ink-2 hover:border-brand hover:text-ink'"
                :aria-pressed="quality === q.value"
                @click="quality = q.value"
              >
                {{ q.label }}
                <span class="tabular mt-0.5 block text-xs text-ink-3">×{{ toFaDigits(q.factor) }}</span>
              </button>
            </div>
          </fieldset>
        </div>

        <div class="mt-5 flex items-start gap-2 rounded-lg border border-line bg-canvas px-3.5 py-3 text-[13px] leading-6 text-ink-2">
          <Info :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0 text-ink-3" aria-hidden="true" />
          <p>
            نرخ پایه برای <span class="font-medium text-ink">{{ result.tierLabel }}</span>، اسکلت
            <span class="font-medium text-ink">{{ ESTIMATOR.structure.find((s) => s.value === structure)?.label }}</span> و کیفیت
            <span class="font-medium text-ink">{{ ESTIMATOR.quality.find((q) => q.value === quality)?.label }}</span> محاسبه شده است.
          </p>
        </div>
      </section>

      <!-- Results -->
      <div class="space-y-6 lg:col-span-7">
        <div class="grid gap-6 md:grid-cols-2">
          <!-- Market estimate -->
          <section v-reveal="{ variant: 'panel' }" class="card p-5" aria-labelledby="est-market-title">
            <h2 id="est-market-title" class="text-base font-bold text-ink">برآورد بازار آزاد</h2>
            <p class="mt-1 text-xs text-ink-3">بازه تقریبی هزینه ساخت (بدون قیمت زمین)</p>
            <svg
              ref="rule"
              viewBox="0 0 240 12"
              class="mt-4 h-3 w-full max-w-[260px] text-line-strong"
              fill="none"
              stroke="currentColor"
              stroke-width="1.25"
              stroke-linecap="round"
              aria-hidden="true"
            >
              <path d="M3 6 H237" />
              <path d="M3 1 V11 M237 1 V11" />
            </svg>
            <p class="tabular mt-3 text-[13px] text-ink-2">بازه برآوردی</p>
            <p class="tabular mt-1 text-xl font-extrabold leading-9 text-ink xl:text-[22px]">
              <CountUp :value="result.totalMin" :format="formatTomanCompact" /> تا <CountUp :value="result.totalMax" :format="formatTomanCompact" />
            </p>
            <p class="tabular mt-3 text-[15px] text-ink-2">
              برآورد میانی: <CountUp :value="result.total" :format="formatToman" class="font-bold text-ink" />
            </p>
            <p class="tabular mt-1 text-[13px] text-ink-2">
              هزینه هر مترمربع: <CountUp :value="result.perSqm" :format="formatToman" class="font-medium text-ink" />
            </p>

            <div class="mt-5 overflow-hidden rounded-xl border border-line bg-canvas">
              <div class="aspect-[4/3] w-full">
                <SmartImage
                  src="/images/Metre_&_Cost_Estimator_—_Cutaway_Building.webp"
                  alt="برش ایزومتریک ساختمان دوطبقه: فونداسیون، تأسیسات، دیوارها و نمای بتنی"
                  :width="1200"
                  :height="900"
                  loading="lazy"
                  fallback-src="/images/Metre_&_Cost_Estimator_—_Cutaway_Building.webp"
                  img-class="h-full w-full object-cover"
                />
              </div>
            </div>

            <div class="mt-5 border-t border-line pt-4">
              <h3 class="text-sm font-bold text-ink">سهم مراحل اجرا</h3>
              <ul class="mt-3 space-y-3">
                <li v-for="(phase, i) in result.phases" :key="phase.key">
                  <div class="flex items-center justify-between gap-3 text-[13px]">
                    <span class="text-ink-2">
                      {{ phase.label }}
                      <span class="tabular text-ink-3">({{ toFaDigits(Math.round(phase.share * 100)) }}٪)</span>
                    </span>
                    <span class="tabular font-medium text-ink"><CountUp :value="phase.amount" :format="formatTomanCompact" /></span>
                  </div>
                  <div class="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted" aria-hidden="true">
                    <div
                      class="h-full rounded-full bg-brand"
                      :style="{ width: `${phase.share * 100}%`, opacity: 1 - i * 0.18 }"
                    />
                  </div>
                </li>
              </ul>
            </div>
          </section>

          <!-- Execution with Eng. Sabouri -->
          <section v-reveal="{ variant: 'panel', delay: 90 }" class="relative overflow-hidden rounded-2xl border-2 border-brand bg-brand-tint/50 p-5" aria-labelledby="est-exec-title">
            <div class="flex items-start justify-between gap-3">
              <p class="inline-flex items-center gap-1.5 rounded-md bg-brand px-2.5 py-1 text-xs font-medium text-white">
                <HardHat :size="14" :stroke-width="1.75" aria-hidden="true" />
                پیشنهاد هنربتن — اجرا با {{ site.founder.shortName }}
              </p>
              <div class="h-16 w-16 shrink-0 sm:h-20 sm:w-20">
                <SmartImage
                  src="/images/Metre_&_Cost_Estimator_—_Eng._Sabouri_Card.webp"
                  alt="کلاه ایمنی مهندسی روی نقشه ساختمان و خط‌کش"
                  :width="800"
                  :height="800"
                  loading="lazy"
                  fallback-src="/images/Metre_&_Cost_Estimator_—_Eng._Sabouri_Card.webp"
                  img-class="h-full w-full object-contain"
                />
              </div>
            </div>
            <h2 id="est-exec-title" class="mt-3 text-base font-bold text-ink">اجرای پروژه با تیم هنربتن</h2>
            <p class="mt-2 text-[13px] leading-7 text-ink-2">
              قیمت بسته اجرا پس از بازدید پروژه و انتخاب دقیق متریال توسط {{ site.founder.name }} اعلام می‌شود؛ برای دریافت پیشنهاد، درخواست اجرا را ثبت کنید.
            </p>
            <ul class="mt-4 space-y-2.5">
              <li v-for="item in ['تأمین هماهنگ مصالح متناسب با برآورد', 'نظارت مستقیم بر مراحل اجرا', 'همراهی از انتخاب متریال تا تحویل']" :key="item" class="flex items-start gap-2 text-[13px] leading-6 text-ink">
                <CheckCircle2 :size="16" :stroke-width="1.75" class="mt-0.5 shrink-0 text-mint-ink" aria-hidden="true" />
                {{ item }}
              </li>
            </ul>
            <div class="mt-5 space-y-2.5">
              <NuxtLink :to="requestLink" class="btn btn-primary btn-block">درخواست اجرا با {{ site.founder.shortName }}</NuxtLink>
              <NuxtLink to="/products" class="btn btn-outline btn-block">استعلام مصالح برآوردی</NuxtLink>
            </div>
          </section>
        </div>

        <!-- Materials -->
        <section v-reveal="{ variant: 'panel' }" class="card p-5" aria-labelledby="est-materials-title">
          <h2 id="est-materials-title" class="text-base font-bold text-ink">برآورد تقریبی مصالح</h2>
          <template v-if="hasMaterials">
            <p class="mt-1 text-xs text-ink-3">مقادیر با ضرایب سرانگشتی محاسبه شده‌اند و جای متره دقیق را نمی‌گیرند.</p>
            <dl class="mt-4 divide-y divide-line">
              <div v-for="m in result.materials" :key="m.key" class="flex flex-wrap items-center justify-between gap-2 py-3">
                <dt class="flex items-center gap-2 text-sm text-ink-2">
                  <Ruler :size="16" :stroke-width="1.75" class="text-ink-3" aria-hidden="true" />
                  {{ m.label }}
                </dt>
                <dd class="tabular text-sm font-bold text-ink">
                  <CountUp :value="m.min" :format="(n) => formatNumber(n, m.key === 'concrete' ? 1 : 0)" /> تا
                  <CountUp :value="m.max" :format="(n) => formatNumber(n, m.key === 'concrete' ? 1 : 0)" /> {{ m.unit }}
                </dd>
              </div>
            </dl>
            <p class="mt-2 text-[13px] leading-6 text-ink-2">
              مصرف سیمان و پودر سنگ به طرح اختلاط و نوع ملات وابسته است؛ برای برآورد دقیق‌تر این اقلام با هنربتن تماس بگیرید.
            </p>
          </template>
          <p v-else class="mt-2 text-sm leading-7 text-ink-2">
            برای اسکلت فلزی یا ترکیبی، مقدار مصالح مصرفی به نوع سقف، اتصالات و پوشش وابسته است و برآورد سرانگشتی آن در این نسخه ارائه نمی‌شود. برای استعلام با هنربتن تماس بگیرید.
          </p>
        </section>

        <!-- Disclaimer -->
        <section v-reveal="{ variant: 'panel' }" class="rounded-2xl border border-line bg-surface p-5">
          <h2 class="flex items-center gap-2 text-sm font-bold text-ink">
            <Layers :size="17" :stroke-width="1.75" class="text-brand" aria-hidden="true" />
            مبنای محاسبه
          </h2>
          <p class="mt-2 text-[13px] leading-7 text-ink-2">
            نرخ‌های پایه {{ ESTIMATOR.updatedLabel }} (میانگین کشوری) با ضرایب نوع اسکلت و کیفیت مصالح و بازه تقریبی ±{{ toFaDigits(Math.round(ESTIMATOR.rangePercent * 100)) }}٪ محاسبه شده‌اند. {{ qualityNote }} مبنای قطعی، بازدید پروژه و قرارداد است.
          </p>
          <ul class="mt-3 space-y-1.5">
            <li v-for="src in ESTIMATOR.sources" :key="src.url">
              <a :href="src.url" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-[13px] text-brand transition-colors hover:text-brand-hover">
                {{ src.label }}
                <ExternalLink :size="13" :stroke-width="1.75" aria-hidden="true" />
              </a>
            </li>
          </ul>
        </section>
      </div>
    </div>
  </div>
</template>
