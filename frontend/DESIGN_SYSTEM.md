# هنربتن (Honar Beton) — UI/UX Design System & Frontend Decisions

> **Version 2.0** — Updated after the kickoff interview (2026-12). This file lives in `frontend/DESIGN_SYSTEM.md` and is the design reference for the frontend team. It supersedes the v1 Next.js draft.
>
> **Source priority when documents conflict:** Anti-slop rules + the skills referenced at kickoff (unslop, emilkowalski/skills, anti-slop) → this design system → the client's visual reference (the «ساختیار» mockup) → backend handoff.

---

## 1. Visual Philosophy & RTL Architecture

* **Aesthetic Direction:** **Industrial Minimalism meets B2B Construction Trust.** Structural grids, high-contrast petrol-slate typography and blueprint/concrete motifs convey engineering authority without clutter. The provided art assets (header illustration, product and project placeholder illustrations) are line-art blueprints in petrol-teal; every visual in the product must live in that same world.
* **Directional Layout (`RTL` First):** Every layout container, flex row, grid flow, icon mirror (arrows/chevrons), drawer and breadcrumb operates natively in `dir="rtl"` (`lang="fa"`).
* **Logical CSS Properties:** Use Tailwind logical utilities (`ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`, `text-start`, `border-s`) rather than physical `left`/`right`. Note: in RTL `start` = right and `end` = left. The cart opens from the **left** (`end-0`: Dialog sheet below 1340px, persistent rail from 1340px), the mobile navigation drawer from the **right** (`start-0`).
* **Anti-slop is the first priority.** From the kickoff brief, these are forbidden: arrows on every button, little dots between words, overused eyebrows, cream backgrounds, one italic word in the headline, sparkle icons, everything in a card, the word "quiet", numbered sections, pulsing green dots, blurry glows behind the hero, Instrument Serif, colored left borders, three icon cards in a row, pills above the headline, the word "real", made-up stats, two-word sentences, scroll-fade sections, dithering.
* **Polish checklist:** fewer alignment lines, complete meta tags + preview image, smooth motion (≤ 200–260ms, one easing curve), one hue family for every shade, buttons on one line (`whitespace-nowrap`), no thin/small text (min 13px), visible focus ring, nothing scrolls sideways, full-height screens use `svh`, tinted cool shadows, proper Persian «» quotes.
* **Design direction (five lines):**
  * **Product:** A construction materials, contractor-brokerage and facade-execution platform for project owners and builders in Zanjan/Qeydar and nearby provinces.
  * **Character:** structural, exact, calm, dependable.
  * **World:** architectural concrete, petrol-navy ink, blueprint grids, dimension lines.
  * **Moments:** the light hero scene with the blueprint building illustration (`header.webp`) and the dark petrol banner panels with blueprint grid.
  * **Signature:** hairline blueprint grid on dark petrol panels + technical illustration assets; one accent (mint) reserved for highlights and verified/success moments.

---

## 2. Brand & Content Decisions (from interview)

| Item | Decision |
| :--- | :--- |
| Brand name | **هنربتن** (written without a space in Persian UI). Latin: Honar Beton |
| Founder | **مهندس مهدی صبوری** — بنیان‌گذار هنربتن |
| Location | زنجان، قیدار |
| Tagline | از مصالح تا اجرا، همراه پروژه‌های ساختمانی |
| Logo | `/images/logo.png` (HB circular mark) + text wordmark «هنربتن» in header and footer; favicons generated from the same logo |
| Contact details | Placeholders until the client provides real data: phones `۰۲۱-۱۲۳۴۵۶۷۸` / `۰۹۱۲-۱۲۳۴۵۶۷`, email `info@honarbeton.ir`, Instagram link `#` |
| Hero copy | Headline: «نیاز پروژه‌ات را ثبت کن؛ تأمین و اجرا را پیگیری کن» — Sub: «مسیر روشن از ثبت نیاز تا پیشنهاد و همکاری» (taken from the reference, kept because it is clear and not corny) |
| Visual assets | Only the provided files: `public/images/header.webp`, `product_placeholder.webp`, `project_placeholder.webp`. Do not hotlink remote images. Real photos replace placeholders later |
| WhatsApp | **Removed from the flow.** Draft-only. All quotes, orders, contracts and payments go through the in-site flows (backend-defined). No WhatsApp buttons |
| Nano & Articles | No `/nano` or `/articles` pages in V1 (no backend endpoints). The KTM Nano spotlight exists only as a static homepage section linking to the nano category in the catalog |
| Static pages | `/about`, `/contact`, `/terms`, `/privacy` are static frontend pages. Legal texts are clearly marked Persian drafts (`پیش‌نویس`) until the client supplies final text |
| Admin panel | Same app under `/admin` (implemented in phase 2): staff-only, RBAC-driven navigation from the user's role permissions; `noindex`, excluded from the sitemap and disallowed in `robots.txt` |

---

## 3. Tech Stack & Project Setup (contract-mandated)

* **Framework:** Nuxt 4 + Vue 3 + TypeScript (SSR in production for SEO)
* **Styling:** Tailwind CSS 4 via `@tailwindcss/vite`, tokens live in `app/assets/css/main.css` (`@theme`)
* **State:** Pinia (`@pinia/nuxt`) — `auth`, `cart`, `ui`
* **Utilities & feedback:** `@vueuse/nuxt` (e.g. `useClipboard` in `ui/CopyButton.vue`, `useMediaQuery` in `ToastHost.vue`), `vue-sonner` for toasts (styled with the tokens below in `main.css`), Nuxt's built-in loading indicator for route changes and long mutations, and `app/spa-loading-template.html` as the branded SPA shell shown before hydration in mock mode.
* **Server state & caching:** `@tanstack/vue-query` (see `plugins/vue-query.ts`) caches public catalog reads — product/portfolio/specialist lists and details — with typed keys from `services/queryKeys.ts`, hydrated from the SSR payload, 60s stale time and no retry on 4xx. List pages keep previous results visible (dimmed `opacity-60` + `aria-busy`) while a filter or page change loads instead of flashing the skeleton; hovering or focusing a card prefetches its detail so opening it is instant. Writes invalidate the affected caches (quotes, requests, orders, admin CRUD, sign-in/out). Cart quantity and removal update optimistically and roll back with an error toast if the API rejects.
* **Icons:** `lucide-vue-next` only (no emoji), stroke 1.5–1.75, sizes 16–20; directional icons (`ArrowLeft`, `ChevronLeft` in "back/next" contexts) are mirrored via `.icon-directional` where needed
* **Fonts:** locally hosted IRANYekan in `public/fonts/*.woff2` (400, 500, 700, 800). Only these four weights are loaded
* **Commands:** `npm run dev` (real API mode), **`npm run dev:mock`** (SPA + localStorage mock API — the current development mode), `npm run build`, `npm run preview`, `npm run typecheck`
* **Mock → real switch:** `NUXT_PUBLIC_USE_MOCK=false` + `NUXT_PUBLIC_API_BASE` + `NUXT_PUBLIC_MEDIA_BASE` in `.env` (see `.env.example`). All API access goes through `app/services/http.ts` + `app/services/api.ts`; mock shapes mirror `backend/docs/openapi.yaml`
* **Paths:** Nuxt 4 `app/` directory: `app/pages`, `app/layouts`, `app/components`, `app/composables`, `app/stores`, `app/services`, `app/mocks`, `app/config`, `app/utils`, `app/types`; static files in `public/`; `server/routes/sitemap.xml.ts`

---

## 4. Color System & Design Tokens

### Core tokens (`app/assets/css/main.css` → `@theme`)

| Token | CSS Variable | Hex | Usage |
| :--- | :--- | :--- | :--- |
| Primary Dark (Petrol) | `--color-brand-dark` | `#0F293A` | Header, footer, KTM/showcase dark banners, footer backgrounds |
| Primary Dark Hover | `--color-brand-dark-2` | `#163A52` | Dark button hover |
| Primary Brand (Teal) | `--color-brand` | `#1B4965` | Primary buttons, links, active states, price highlights |
| Primary Hover | `--color-brand-hover` | `#266185` | Hover for primary buttons/links |
| Primary Tint | `--color-brand-tint` | `#E8F1F5` | Icon boxes, selected pills/rows, estimator highlight |
| Accent Mint | `--color-mint` | `#38B2AC` | Active nav underline, small checks, badges, highlights on dark |
| Mint Ink | `--color-mint-ink` | `#0E6F6A` | Mint-family text on light surfaces (contrast-safe) |
| Accent Amber | `--color-amber` / warning | `#D97706` | Quote-required badges, MOQ/expiry notices |
| Canvas | `--color-canvas` | `#F3F6F8` | Page background |
| Surface | `--color-surface` | `#FFFFFF` | Cards, modals, inputs background |
| Muted | `--color-muted` | `#E9EEF2` | Inactive pills, subtle fills, skeletons |
| Line | `--color-line` | `#DCE3E8` | Hairlines and card borders |
| Line Strong | `--color-line-strong` | `#C5D1DA` | Input borders, segmented controls |
| Text Primary | `--color-ink` | `#102A43` | Headings, titles, numbers |
| Text Secondary | `--color-ink-2` | `#486581` | Body copy, descriptions |
| Text Muted | `--color-ink-3` | `#627D98` | Meta, captions, labels (accessible on white) |
| Text Faint | `--color-ink-faint` | `#829AB1` | Placeholders and decorative only |

### Semantic status colors

* **Success:** text `#15803D`, bg `#DCFCE7`, line `#86EFAC` — in stock, verified, accepted
* **Warning:** text `#B45309`, bg `#FEF3C7`, line `#FCD34D` — quote required, awaiting action, expiry
* **Danger:** text `#B91C1C`, bg `#FEE2E2`, line `#FCA5A5` — out of stock, errors, expired/rejected
* **Info:** text `#1D4ED8`, bg `#DBEAFE`, line `#93C5FD` — freight notice, informational callouts
* Tone classes are centralized in `app/utils/status.ts` (`TONE_CLASS`, `ORDER_STATUS`, `QUOTE_STATUS`, `PROJECT_STATUS`, `PAYMENT_STATUS`, …).

### Color rules

* One hue family (petrol/ink) for every neutral; no hue gradients, no gradient text, no glows, no blobs, no colored shadows. Dark panels may use the blueprint grid pattern at 5–6% white.
* Mint is an accent (few percent of the screen). Mint button text is dark `#052E2B` for contrast; mint icons on dark panels are fine.
* No colored left borders on cards/alerts. Use full borders and tinted backgrounds.

---

## 5. Typography & Persian Localization

* **Family:** IRANYekan (`400`, `500`, `700`, `800`) — the brand font provided by the client. Letter spacing is always 0 for Persian text.
* **Line-height:** body copy `1.75`–`1.8`, headings `1.4`–`1.5`. Minimum UI text size **13px** (no thin small text); body 15–16px.
* **Digits:** **Persian digits (۰–۹) everywhere in the UI** via `formatNumber`, `formatTooman`, `formatQty`, `formatDate` (`Intl.NumberFormat('fa-IR')`). Inputs accept both Persian and Latin digits (`toEnDigits` / `parseNumberInput` normalize them). Phone/code/url inputs stay `dir="ltr"` with `text-align: right` (`.input-ltr`).
* **Punctuation:** Persian comma `،`, semicolon `؛`, question mark `؟`, quotes `«»`. No exclamation marks in interface copy. No trailing periods on buttons/labels/titles; paragraphs keep periods.
* **Copy tone:** plain, specific, no hype words, no unverifiable claims, no invented statistics or discounts. Buttons are short and on one line. Copy is written in Persian (fa-IR).

### Type scale (Tailwind classes used in the app)

| Role | Classes | Notes |
| :--- | :--- | :--- |
| Hero headline (H1) | `text-[28px] sm:text-[34px] lg:text-[36px] xl:text-[40px] font-extrabold leading-[1.5]` | Two-line headline, balanced with `<br>` |
| Page title (H1) | `text-2xl sm:text-3xl font-bold` | One per page |
| Section title (H2) | `text-xl sm:text-2xl font-bold` | |
| Card / sub-heading (H3) | `text-[15px]–text-base font-bold leading-6/7` | |
| Body | `text-sm md:text-[15px] leading-7/8` | |
| UI label / nav | `text-sm font-medium` | |
| Price / metric figure | `text-lg–text-3xl font-extrabold tabular-nums` (`.tabular`) | |
| Micro / badge | `text-xs font-medium` (12px, line 1.5) | |

---

## 6. Layout, Spacing, Radius & Elevation

* **Container:** `.container-page` → `max-w-[1320px] mx-auto`, padding `16px / 24px / 32px`.
* **Spacing:** 4px grid; sections `mt-8`–`mt-16`; card padding 20–24px; between groups 12–24px.
* **Radius:** controls/inputs/buttons `10px` (`.btn`, `.input`, `rounded-lg`), small buttons 8px (`.btn-sm`), cards `14px` (`.card` / `rounded-xl`), hero panels and banners `rounded-2xl` (16px), category pills `rounded-full`, badges `6px`.
* **Shadows (cool petrol tint):**
  * Card rest: `0 2px 10px -2px rgba(15,41,58,.06)` (`--shadow-card`)
  * Card hover: `0 12px 24px -6px rgba(15,41,58,.12)` (`--shadow-card-hover`)
  * Drawer: `-12px 0 40px rgba(15,41,58,.18)` (`--shadow-sheet`)
* **Motion:** one easing `cubic-bezier(0.22, 1, 0.36, 1)`; hover/press 150ms; menus/sheets 160–260ms; no looping animations (the skeleton shimmer is the only exception), no hover scale on cards bigger than ~2%, respect `prefers-reduced-motion`. Transitions target colors/opacity/transform only (never `transition-all`).
* **Motion stack:** Lenis smooth wheel scroll (`plugins/motion.client.ts`, auto-paused while dialogs lock body overflow); GSAP + ScrollTrigger for scroll-linked moments (`v-parallax` on media boxes, process connectors filling in as the row scrolls); `RevealText.vue` (GSAP SplitText, **lines only** — splitting Persian into characters breaks joined letterforms) for hero, page and section titles; motion-v (`AnimatePresence` + `Motion`) for overlay enter/exit such as the mobile menu. GSAP Flip reflows product cards on filter/sort changes (`pages/products/index.vue`); the cart sheet slides in from the end, dismisses on horizontal drag, and animates item removal with `layout` + `AnimatePresence` (the ≥1340px cart rail animates its width 60px ↔ 24rem); the header tucks away on scroll down and returns on scroll up (`AppHeader.vue`). Listing grids use `v-batch` (ScrollTrigger.batch per row) instead of per-card `v-reveal`; `RevealText` with `split="words"` is reserved for at most one or two sentences per page; the estimator tweens its real computed figures with `CountUp` and draws its dimension rule via DrawSVG; its area slider (`components/ui/ConstructionSlider.vue`, Canvas 2D, colors from the `--color-brick|block|cement` tokens) pours intact bricks, blocks and cement dust onto the thumb as the value grows and bursts broken brick and concrete chunks as it shrinks; form errors focus the first invalid field and `useSmoothScroll()` (backed by `$lenis`) glides it clear of the header; anchor links (`#main`) use Lenis anchors; page changes use native View Transitions (`experimental.viewTransition` + `::view-transition-*`, replacing the old CSS page transition). Every effect is skipped under `prefers-reduced-motion`, and titles/content render as plain visible text without JS. Keep scroll scenes as nudges to existing layouts — no full-page pinning or generic scroll-fade wrappers around sections. Live lists use `v-auto-animate` (`plugins/auto-animate.ts`, `@formkit/auto-animate`, 220ms + brand curve, auto-disabled under reduced motion) — cart line items (remaining rows only; motion-v still owns enter/exit), search suggestions, filter sections/chips and admin table rows; it is never placed on `v-batch` grids. `CountUp.vue` and the counts/timers (cart totals/count, checkout totals, `CountdownTimer` mm:ss, OTP resend) roll Persian digits as odometer columns (each digit is a column of ۰–۹ moved by a transform transition on the brand curve, `tabular-nums`, with an sr-only formatted text for assistive tech) while the page formatter stays the source of truth for prefix/suffix; reduced motion comes from the global transition-duration rule. (`@number-flow/vue` was evaluated and rejected: number-flow 0.6.2 parses Intl digits with `parseInt`, so `fa-IR` digits become `NaN` and render invisible.)
* **Loading skeletons:** data-driven pages render layout-matched placeholders while loading — shared `<Skeleton>` primitive (`components/ui/Skeleton.vue`, `.skeleton-shimmer`) plus composite `SkeletonCards` and `SkeletonDetail` for account lists/detail pages. Client-side navigation uses `lazy: import.meta.client` so skeletons show during route changes while SSR still awaits data for SEO. No centered spinner for page-level loading.

---

## 7. Pages & Component Specifications (implemented)

### Global shell
* **Header (`AppHeader.vue`):** sticky `h-[72px]`, `bg-brand-dark`. Start: `AppLogo` (logo + «هنربتن»). Center: nav links `خانه، محصولات، متره و برآورد، پیمانکاران، نمونه‌کارها، درباره ما، تماس` with a `2px` mint underline on the active route. End: compact search `HeaderSearch` at every width (built on `SearchPill`: collapsed shows the magnifier with a «جستجو» label, expands into the input with live product suggestions when clicked and returns to the label when closed; below `xl` the open pill overlays the whole header row with an opaque `bg-brand-dark-2` fill, and below 360px the collapsed pill is icon-only so the row fits), cart button with mint count badge (opens the cart drawer/rail, or the OTP modal if guest), account button (`ورود / حساب کاربری` or user name → `/account`), mobile menu button (< lg). Mobile menu: full-screen (`inset-0`) panel sliding in from the right (`start-0`) with the same `HeaderSearch` (light variant), nav and login/logout; the header row, search, nav links and footer stagger in on open (motion-v, skipped under reduced motion). A skip link jumps to `#main`. The listing-page searches (`/products`, `/specialists`, `/portfolio`) use the same `SearchPill` (light) with the shared `SearchSuggestions` dropdown (`useListingSearch`: the full pool is loaded lazily on first open and fuzzy-ranked; suggestions are products, specialists or portfolio projects respectively; Arrow keys + Enter pick one; a prefilled `?search=` stays quiet until the input is focused): collapsed «جستجو» pill that expands on click; Enter applies the page filter and dismisses the dropdown, Escape or an outside click collapses it and restores the applied query; it starts open when the URL carries `?search=`. `SearchPill` animates the `form`'s own width (380ms `--ease-brand`, 6.5rem ↔ 16rem) so siblings reflow with it instead of jumping; the label collapses/fades out while the input fades in (staggered ~100ms) and the reverse on close. Below `xl` the header instance swaps between inline and absolute boxes, so its open/close is a Web Animations morph of width + translate from the old pill rect to the new one (skipped under reduced motion).
* **Footer (`AppFooter.vue`):** dark petrol; brand + description + Instagram icon (placeholder link), quick links, contact details (placeholders), main pathways, bottom bar with copyright (Persian year), legal links and a subtle «حالت نمایشی با داده آزمایشی» note only in mock mode.
* **Toasts (`ToastHost.vue`):** `vue-sonner` `<Toaster>` (client-only via `<ClientOnly>`, so its body teleport never collides with SSR teleport anchors) styled with the theme tokens — bottom-left on desktop, bottom-center on mobile, auto-dismiss 5s, success/error/info tones, `aria-live="polite"`, swipe-to-dismiss and a close button; icons stay lucide (`CheckCircle2/AlertCircle/Info/Loader2/X`). `useUiStore().toast(message, type)` is a facade over it; long async flows (uploads, checkout, quote/lead/request submissions, admin create/update saves) go through `useUiStore().toastPromise(promise, { loading, success, error })`, which shows a loading→success/error toast and drives the mint top progress bar (`NuxtLoadingIndicator` in `app.vue`, 150ms throttle). Pass `error: false` when the view already renders the error inline. Tracking codes, order numbers and payment reference numbers show a `ui/CopyButton` (copy + toast feedback).
* **Forms & validation:** customer forms (checkout, project request, product quote/quantity, specialist request) are schema-driven with `vee-validate` + `zod` (`app/utils/validation.ts`): Persian inline errors under each field with `aria-invalid`/`aria-describedby`, invalid submits focus and smooth-scroll to the first invalid field, and DRF field errors from `ApiError.details` are mapped onto the matching fields instead of a generic banner. Admin tables (`AdminCrud.vue`) use `@tanstack/vue-table` with sortable column headers (lucide `ArrowUp`/`ArrowDown`/`ChevronsUpDown`, `aria-sort`), a sticky header inside a `70vh` scroller, end-edge shadow cues when horizontally scrollable in RTL, and a «ستون‌ها» menu to toggle column visibility.
* **Modals (`BaseModal.vue`):** built on `reka-ui` `Dialog` (`DialogRoot/Portal/Overlay/Content/Title/Description`) inside the app-wide `<ConfigProvider dir="rtl">`; same styling as before — centered on desktop, bottom sheet on mobile, Escape/backdrop close, focus trap with focus returned to the trigger, nested-dialog Escape handling, background `aria-hidden`, body scroll lock (Lenis pauses via its body-style observer), focus first field on open. `ui/Hint.vue` is Reka `Tooltip` (with its own `TooltipProvider`) with viewport collision detection (brand-dark bubble, 6px offset, `z-80`); `AnimatedDropdown.vue` remains custom (evaluated Reka Select/Popover — loses href options, null/free-form values, number modifier and in-dialog panels). `ui/MediaGallery.vue` (product hero, portfolio hero, multi-image specialist portfolio items) is an Embla RTL carousel (drag, thumbnails, ArrowLeft/ArrowRight, prev/next buttons, zoom button) with a lazily imported PhotoSwipe lightbox for pinch-zoom/full-res inspection. `@nuxt/image` was evaluated and skipped: no stable image domain at build time and no transformer in the SPA mock build; `SmartImage.vue` keeps aspect-boxed, zero-CLS images with shimmer fade, eager/`fetchpriority="high"` above the fold, and `draggable="false"`.

### Home (`/`)
1. **Hero (light, reference layout):** rounded panel with `header.webp`; on `lg+` the illustration fills the panel and the text block overlays the empty right area (width ~47%); on mobile text comes first, image below. Contains: logo mark + wordmark + tagline, reference headline and subheadline, primary CTA «ثبت درخواست پروژه» (`/project-request`) and secondary «استعلام محصول» (`/products`), and three inline feature items with lucide icons (no cards). Over the dark lower-left of the image: «ساخت بهتر، آینده روشن‌تر» / «از مصالح نوآورانه تا اجرای حرفه‌ای».
2. **مسیرهای اصلی + KTM Nano (50/50 grid):** Pathways are a **vertical list of three rows inside one surface** (not three icon cards): کارفرما: ثبت پروژه → `/project-request` / مجری و استادکار: شبکه پیمانکاران → `/specialists` / خریدار مصالح: استعلام قیمت → `/products`. KTM spotlight is a dark petrol card with blueprint grid, «نانو KTM», «مشخصات، کاربرد و استعلام», three mint-check bullets (`مقاومت بیشتر`, `دوام بالاتر`, `راهکارهای نوین برای سازه‌های ماندگار`), CTA «استعلام نانو» → `/products?category=nano-coatings`, secondary link «مشاوره انتخاب پوشش» → `/contact`.
3. **اجرای نما با هنربتن:** text column (title, lead «ترکیب خلاقیت و دوام در معماری», copy, buttons «مشاهده نمونه‌کارها» → `/portfolio` and «درخواست اجرای نما» → `/project-request?service_type=اجرای نما`) + three featured portfolio images with bottom gradient captions + link «مشاهده همه نمونه‌کارها».
4. **کاتالوگ محصولات:** six category tiles (`grid-cols-2 sm:grid-cols-3 lg:grid-cols-6`), each a card with a 56px lucide icon box, real product count from data, and a pill «مشاهده محصولات» → `/products?category=…`. Categories: نانو و پوشش‌ها، افزودنی‌های بتن، پودر سنگ، سنگ‌های رنگی، مصالح پایه، سایر محصولات.
5. **فرآیند همکاری در هنربتن:** 5 steps (ثبت نیاز، بررسی، پیشنهاد، توافق، وصول و پیگیری) with icons and dashed connectors/chevrons pointing RTL; vertical list on mobile.
6. **Founder banner:** dark petrol with blueprint grid: «درباره مهندس مهدی صبوری», bio paragraph, CTA «آشنایی بیشتر با هنربتن» → `/about`, three value rows (not cards), bottom strip: «با ما، ساختن ساده‌تر است» + CTA «ثبت درخواست پروژه».

### Catalog & Product
* **`/products`:** breadcrumbs, title «محصولات و مصالح ساختمانی», sidebar filters (desktop sticky) / `<details>` (mobile): category tree, pricing type (همه / قیمت ثابت / استعلام قیمت), dynamic attributes from `GET /catalog/categories/{slug}/filters/`. URL query is the single source of truth (`category`, `pricing_type`, `search`, `attr_{code}`); active filter chips; search; client-side sort (جدیدترین/ارزان‌ترین/گران‌ترین/نام). Cards: 4:3 image (placeholder when no media), quote/in-stock badge, category, title, MOQ/unit, price or «قیمت پس از استعلام», CTA «مشاهده و خرید» / «استعلام قیمت» to detail. Loading skeletons mirror the card grid (`.skeleton-shimmer`). Empty state with clear filters.
* **`/products/{slug}`:** breadcrumbs, gallery (`MediaGallery`: 4:3 RTL carousel with zoom/PhotoSwipe; single placeholder slide when media is empty, with note), category link, title, description, price card (fixed: price per unit; quote: amber «قیمت این محصول نیازمند استعلام است»), variant selector when >1 variant, quantity stepper (step = `package_step`, initialized to MOQ or step) with live rounding notice («مقدار شما بر اساس حداقل سفارش و ضریب بسته‌بندی به X گرد می‌شود»), fixed: stock status, estimated total, «افزودن به سبد خرید» (guests → OTP modal then action continues); quote: inline quote form (qty is the stepper value, optional note; guests → OTP modal on submit, then submission continues) → success panel with tracking code and «مشاهده استعلام». Specs table (labels from category filter definitions), related products (3). Product JSON-LD.

### Cart & Checkout
* **Cart (`CartDrawer.vue` shell + shared `CartPanel.vue` content; not shown on `/admin`):** below 1340px it is a Reka `Dialog` sheet from the inline-end/left edge on top of motion-v drag-to-dismiss; from 1340px the cart is a persistent 60px rail pinned to the left (`end-0`) with the cart icon + mint count badge, expanding to `24rem` on hover, focus or pin (header cart button, add-to-cart) and collapsing when hover/focus leaves; Escape or an outside press releases the pin. `default.vue`/`account.vue` reserve the strip with `min-[1340px]:pe-[60px]` (the desktop header only fits beside it from that width), and `ToastHost` offsets desktop toasts by 76px. Panel content: items with inline quantity stepper (fixed items; the API/ mock rounds and returns `was_rounded`, shown as a toast notice), quote items are quantity-locked and show quote status badge + countdown + link «پیگیری استعلام»; price-update notice (old → new); blockers panel listing every `checkout_blockers` string; blue info callout about پس‌کرایه freight; subtotal; CTA «ادامه و ثبت سفارش» (disabled while `can_checkout` is false) → `/checkout`.
* **`/checkout`:** requires auth (inline OTP prompt). Blockers → panel with links back to cart/quotes. Shipping method cards: «تحویل حضوری» (`CUSTOMER_PICKUP`, free, pickup at زنجان، قیدار) vs «ارسال با باربری» (`COMPANY_DELIVERY`, freight announced later, address form with province/city/street/postal code/receiver name/mobile validation). Customer info card; amber notice + link to `/account` when name is incomplete (required for contract; national ID optional). Summary sidebar with items, subtotal, shipping («پس از اعلام هنربتن»), 5% deposit note. `PRICE_CHANGED` → modal listing old → new prices; confirming refetches cart and resubmits with a fresh idempotency key.

### Account (`/account/*`, `layouts/account.vue`)
* Sidebar card: initial avatar, name, phone (Persian digits), nav (پروفایل، سفارش‌ها، استعلام‌ها، درخواست‌های پروژه، اعلان‌ها), logout. Unauthenticated users see a login gate with the OTP modal button.
* **`/account`:** edit full name, national ID (10 digits), company name; phone read-only.
* **`/account/orders` & `/account/orders/{order_number}`:** status badge, progress steps (ثبت سفارش → [اعلام هزینه حمل] → تأیید قرارداد → پرداخت بیعانه → در حال انجام → تکمیل), status-specific action panels:
  * `AWAITING_SHIPPING_QUOTE`: explanatory panel (+ mock-only simulation form to set freight).
  * `AWAITING_CONTRACT_ACCEPTANCE`: «مشاهده و تأیید قرارداد» opens contract preview modal rendered from `contract-preview` HTML (`.contract-content`), checkbox «متن قرارداد را مطالعه کردم…», «تأیید قرارداد». Disabled/blocked if expired quote items exist or profile is incomplete.
  * `AWAITING_DEPOSIT_PAYMENT`: deposit amount + «پرداخت آنلاین بیعانه» → `POST pay-deposit` → redirect to `redirect_url` (mock gateway page in mock mode; Zarinpal URL in production).
  * `DEPOSIT_PAID_IN_PROGRESS`: offline balance note + payments ledger; `COMPLETED`/`CANCELLED` banners.
  * Items list with expired quote badge + «حذف قلم منقضی‌شده» (allowed before contract acceptance), quote countdowns, payments ledger, immutable contract summary («مشاهده متن قرارداد»، «دریافت نسخه قرارداد»), revisions list when present, totals sidebar, delivery card.
  * `/mock-gateway`: mock-only payment page with «پرداخت موفق» / «انصراف از پرداخت» that call the mock callback and return to the order with `?payment=success|failed` (the order page shows a toast and strips the query). Hidden/redirects in real mode.
* **`/account/quotes` & `/account/quotes/{id}`:** list with status badges; detail with per-item status, quoted unit price, line total, admin note, countdown (`CountdownTimer`, refreshes on expiry), «پذیرش قیمت و افزودن به سبد» → `decide ACCEPT` (adds to cart, refreshes cart) or «رد کردن»; accepted → link to cart; expired/rejected → «ثبت استعلام جدید». Mock-only `<details>` panel «شبیه‌سازی پاسخ کارشناس» (price + validity hours per pending item).
* **`/account/requests` & `/account/requests/{id}`:** request info, specialist card (verified badge, tags, cities, profile link, privacy note), proposal card (price, duration, terms, admin notes) with explicit final decision confirmation (انتخاب/رد) when `PROPOSAL_RECEIVED`; selected/rejected states; mock-only panel to simulate an admin proposal.
* **`/account/notifications`:** unread list, mark one/all read.

* **Call & quote CTAs:** `SliderCtaButton` — a `brand-dark` pill with a `mint` slider that expands on hover/focus, swapping a dotted arrow for a ringing phone while the label fades — replaces the quote and call buttons: home hero «استعلام محصول», every product card whose price is quote-based («استعلام قیمت»), the «ثبت درخواست استعلام» submit on quote products, the tel: call buttons on `/contact` and the «تماس مستقیم» card on `/project-request`, and the «تماس با هنربتن» link in the empty product listing. The quote card on `/contact` uses it decoratively (a span inside the card link).

### Admin panel (`/admin/*`, `layouts/admin.vue`)
* **Media:** every image field in admin forms (product images, specialist avatar and portfolio images, portfolio/service images) uses `MediaUploader` — a drag-and-drop / click dropzone with thumbnails and remove buttons; the first product image is the primary one. There is no manual key/URL input. Mock mode stores a downscaled (≤1280px, WebP) data URL as the key; real mode has no backend public-media upload endpoint yet and shows an error.
* **Refresh:** admin data pages (every `AdminCrud` table, the manual list pages, dashboard, import jobs, and detail pages) carry `RefreshButton` — a pill that calls the page's `load()` and spins until it settles, then swaps to a brief check before returning to «به‌روزرسانی»; skipped under `prefers-reduced-motion` except the label/check change.
* **Delete:** row delete buttons in every admin table (`AdminCrud` labeled and icon-only rows, `AdminModalCrud` nested tables) are `HoldConfirmButton` in the `ghost` variant — same `Trash2` icon and label as before, no confirmation modal or two-step confirm: the action runs only after a ~1.2s press-and-hold (mouse, touch or Space/Enter) with a fill rising from the inline-start edge; releasing early resets it and shows «برای تأیید نگه دارید» on labeled buttons.
* **Search:** every admin list search uses `SearchBox` — the same light `SearchPill` as the listing pages (collapsed «جستجو» pill expanding to the input with clear button, no suggestions), bound to the live filter query.
* **Access:** login gate (OTP modal) → staff check (`user.is_staff && is_active`); non-staff users see a «دسترسی به پنل مدیریت ندارید» card. Sidebar groups are filtered by permission codes (`useAdmin().can(code)` mirrors backend `HasAdminPermission`), and every page also re-checks its permission and shows the backend `PERMISSION_DENIED` message if called directly. Staff also get a «پنل مدیریت» link in the account sidebar. All admin pages are `noindex`.
* **Dashboard (`/admin`):** billing overview cards (active orders, contract totals, verified/pending/bounced/failed payments, by-type table — `orders.view`) plus queue counters for pending quotes, orders awaiting shipping, project requests awaiting review and new service leads, each linking to its list.
* **Quotes (`/admin/quotes`, `/admin/quotes/{id}`):** list with status filter + search; detail shows customer note and items; each `PENDING` item has «اعلام قیمت» modal (unit price in Toman required, validity hours optional → system default, admin note) → `PATCH /admin/quotes/{id}/items/{item_id}/`. Other statuses show quoted price, expiry countdown and admin note read-only.
* **Orders (`/admin/orders`, `/admin/orders/{order_number}`):** list with status filter + search. Detail shows status badge, quote-expiry warnings, items, contract totals, delivery address, payment ledger and revision history. Permission-gated actions: «اعلام هزینه حمل» form when `AWAITING_SHIPPING_QUOTE` (`orders.set_shipping`); «تکمیل سفارش» (enabled only when `DEPOSIT_PAID_IN_PROGRESS` and `remaining_balance <= 0`) / «لغو سفارش» with confirmation (`orders.change_status`); manual payment form — type, amount, initial status (auto/PENDING/VERIFIED), paid-at, reference, check due date (required for `MANUAL_CHECK`), notes, optional attachment ≤ 5 MB — only in `DEPOSIT_PAID_IN_PROGRESS` (`payments.record_manual`); per-row status select for manual payments (`payments.update_status`); post-deposit «ویرایش اقلام» (change quantities, remove items, add active FIXED variants, required reason) with revision history (`orders.edit_post_deposit`). Receipt link for payments with attachments is shown in real mode only.
* **Catalog (`/admin/catalog/products`, `/categories`, `/imports`):** generic `AdminCrud` tables (`AdminCrud.vue` + `AdminFormFields.vue` + `AdminModalCrud.vue`): products (category, name, slug, description, JSON specifications, media keys, active) with a nested variants modal (SKU, pricing type, fixed price, sales unit, package step, MOQ, stock, active/default); categories (parent, name, slug, order, active) with nested attributes modal, CSV/XLSX template and export downloads; bulk import page (pick category → download template → upload CSV/XLSX → preview counts, row errors, valid rows → commit). In mock mode downloads are CSV and only CSV uploads are parsed.
* **Specialists (`/admin/specialists`, `/specialists/requests`, `/specialists/categories`):** specialists CRUD with multi-select categories, cities/tags as lines, internal phone (never public), active flag, and a nested portfolio-items modal; specialist categories CRUD; project requests list (status filter + search) and detail with employer/specialist info, signed attachment links, «شروع بررسی»/«لغو درخواست» for `SUBMITTED`, and a proposal form (price, duration, terms, admin notes) that stays editable until the customer decides.
* **CMS (`/admin/cms/portfolio`, `/services`, `/leads`):** portfolio and service CRUD (title, slug, labels, lines for features/media keys, sort order, active); service leads list with status filter and per-row status select (جدید / پیگیری‌شده / بایگانی‌شده).
* **Access (`/admin/access/roles`, `/staff`):** role CRUD with permission checkboxes (including `*`); staff list with role/active editing, add by phone, and «غیرفعال‌سازی» (DELETE deactivates).
* **Audit logs (`/admin/audit-logs`):** client-filtered table (time, actor, action, entity) with a details modal showing the change payload JSON.
* **Settings (`/admin/settings`):** default quote validity hours, deposit percentage, max active specialist requests per user and contract HTML template.

### Specialists (`/specialists`, `/specialists/{slug}`)
* Directory: filters (search, category tree select, city, type segmented: همه/مهندس/پیمانکار) synced to URL; cards with initials avatar, name, type, years of experience, verified badge, bio excerpt, specialty tags, operating cities, CTA «درخواست همکاری» → detail with `?request=1`.
* Detail: profile card (avatar initials, verified, categories, tags, bio, cities, resume summary, privacy note that phone is never shown), specialist portfolio grid (placeholder images), sticky request form: project city, property type, operation type, area (sqm), description, attachments (up to 10 files, max 5MB each, uploaded via `upload-attachment`; guests → OTP modal on file pick or submit, then the action continues), validation, 409 duplicate / 429 cap messages shown from API, success card with tracking code, «پیگیری درخواست», «ثبت درخواست جدید». If the logged-in user already has an active request for this specialist, the form is replaced by a notice + link to the request.

### Portfolio (`/portfolio`, `/portfolio/{slug}`)
* Index: filters (search, category, location, year) synced to URL via API query; cards with `project_placeholder.webp` (16:10), category badge, title, location, year (Persian digits), excerpt; empty state; bottom CTA band «پروژه مشابهی در پیش دارید؟».
* Detail: breadcrumbs, title, meta (location, year, category), large image + placeholder note, description, sticky spec card + «درخواست اجرای مشابه» (prefills `/project-request` service + description), related projects (3), CreativeWork JSON-LD.

### Estimator (`/estimator`) — frontend-side, rates 1405
* Inputs: زیربنا area (numeric input + slider), floors (1–16+), structure segmented (بتنی 1.00 / فلزی 1.10 / ترکیبی-سبک 0.95), quality segmented (اقتصادی 1.00 / متوسط 1.15 / لوکس 1.35).
* Results (live): **Card 1 «برآورد بازار آزاد»** — range (±10%) and midpoint in Toman, per-m², phase split bars (سفت‌کاری 55٪، نازک‌کاری 30٪، تأسیسات 10٪، نما و محوطه 5٪). **Card 2 «اجرای پروژه با تیم هنربتن»** — highlighted brand-tint card; **no invented discount/price**: states that the final package price is announced after site visit by Eng. Sabouri; CTAs «درخواست اجرا با مهندس صبوری» (prefills `/project-request`) and «استعلام مصالح برآوردی» → `/products`.
* Materials (تقریبی): only sourced brackets for a concrete frame — بتن آماده ۰٫۳ تا ۰٫۵ مترمکعب/مترمربع and میلگرد آجدار ۴۰ تا ۵۵ کیلوگرم/مترمربع. For steel/mixed frames a text note explains that material brackets depend on the roof/connections and are not estimated. Cement/powder-stone brackets are intentionally omitted until business coefficients are provided (add them in `app/config/estimator.ts`).
* Base rates (1405, million Toman per m²): 1–2 floors 13.4 / 3–5 16.6 / 6–7 17.8 / 8–10 19.5 / 11–12 21.3 / 13–15 25.8 / 16+ 26.4. Disclaimer + `updatedLabel: ۱۴۰۵` + source links (پیمانو، صدرا، آکادمی عمران). All numbers/config in `app/config/estimator.ts`, formula in `app/utils/estimator.ts`. If rates later need admin editing, move the config behind a backend endpoint.

### Forms & Auth Rules
* **Guest browsing only:** guests can browse all public pages, but quote requests (`POST /quotes/`), specialist project requests (`POST /specialists/requests/` + `upload-attachment`), team leads (`POST /team/leads/`) and cart mutations require sign-in. Forms ask «برای ثبت ...، ورود با کد پیامکی انجام می‌شود» and open `ui.openAuth()` on submit (or file pick for attachments); the pending action runs automatically after login. Payloads send no `full_name`/`phone_number`; identity comes from the JWT.
* **OTP required:** cart mutations, checkout/orders, payments, account pages, notifications, and the submissions above. `AuthOtpModal` handles request → 5-digit code → verify (auto-submits at 5 digits), resend timer, mock hint code `۱۲۳۴۵`, and runs the pending action after login.

### Static & Error pages
* `/project-request`: lead form (service from `GET /team/services/`, city, area, description; guests → OTP modal on submit), success card with tracking code; sidebar «بعد از ثبت درخواست چه می‌شود؟», specialists link, contact card.
* `/about`: intro, founder banner, services from API with features, process steps, CTA band.
* `/contact`: contact cards (address, phones, email, hours, Instagram placeholder), quick-action cards linking to the three pathways, location block.
* `/terms`, `/privacy`: breadcrumbs, title, amber draft notice, card with numbered placeholder sections clearly marked «متن نمونه».
* `error.vue`: custom 404 / error page with logo, code in Persian digits, «بازگشت به صفحه اصلی» and products link; `noindex` meta.

---

## 8. SEO & Metadata (implemented)

* `usePageSeo()` sets unique title, description, canonical, Open Graph and Twitter tags per page; default OG image `/images/og-cover.jpg`; `titleTemplate` appends «| هنربتن».
* Global `LocalBusiness` JSON-LD in `nuxt.config.ts`; `Product` JSON-LD on product pages; `CreativeWork` on portfolio detail.
* `robots.txt` (disallows `/account`, `/checkout`, `/mock-gateway`; sitemap URL), `llms.txt`, dynamic `server/routes/sitemap.xml.ts` (static routes + real API slugs when backend is connected), `site.webmanifest`, favicon set generated from the logo, apple-touch icon, 16/32 PNG favicons.
* Alt text on all images: informational illustrations get descriptive Persian alt; decorative/duplicated ones `alt=""`; product/project images use the item title.

---

## 9. Asset Map

| Asset | Location | Notes |
| :--- | :--- | :--- |
| Fonts | `public/fonts/IRANYekan-{Regular,Medium,Bold,ExtraBold}.woff2` | Converted from the provided TTFs; Regular + Bold preloaded |
| Logo & favicons | `public/images/logo.png`, `public/favicon.ico`, `public/favicon-16x16.png`, `public/favicon-32x32.png`, `public/apple-touch-icon.png`, `public/icon-192.png`, `public/icon-512.png` | Generated from the provided `logo.png` |
| Header illustration | `public/images/header.webp` (1920×1080) | Used in the hero; right side has empty space for the overlay text |
| Placeholders | `public/images/product_placeholder.webp`, `public/images/project_placeholder.webp` (900×1200) | Used everywhere real media is missing (products, categories-free areas, portfolio, specialist portfolio, project requests) |
| OG image | `public/images/og-cover.jpg` (1200×630) | Generated from the header illustration |

Rules: never reference `frontend/` root assets directly; never add remote stock images; replace placeholders through the backend media keys (`NUXT_PUBLIC_MEDIA_BASE`) when real photos are available.

### Image production specs (slots ready for custom artwork)

| # | Where it is used | Aspect ratio | Recommended size | Notes |
| :--- | :--- | :--- | :--- | :--- |
| 1 | KTM Nano spotlight card (home) | 1:1 | 1200×1200 | Spot illustration placed in the empty left part of the dark card (concrete surface + water droplets); WebP/PNG, transparent or dark petrol background |
| 2 | Founder banner (home) & `/about` | 3:4 | 1200×1600 | Portrait of Eng. Mehdi Sabouri (real photo or line-art portrait); subject centered, dark/plain background |
| 3 | Category tiles — 6 categories (home) | 1:1 | 800×800 | Small isometric spot illustrations replacing/augmenting the lucide icons; transparent PNG/WebP |
| 4 | Product cards & product page main image | 4:3 | 1600×1200 | Packshot per product on the light blueprint grid; subject centered with ~12% margin |
| 5 | Product gallery extra images | 4:3 | 1600×1200 | Extra angles / usage details, same framing as the main packshot |
| 6 | Portfolio covers (`/portfolio`, home showcase, detail) | 4:3 or 16:9 | ~1150×864 (4:3) | Real facade photo or blueprint-style illustration; keep the subject in the central area (auto-cropped to 16:10 in cards/detail and 4:3 in the home showcase) |
| 7 | Specialist avatars (`/specialists`, profile) | 1:1 | 800×800 | Portrait photo or specialty illustration; face centered, circle-crop safe |
| 8 | Specialist portfolio items (profile) | 16:10 | 1600×1000 | Real project photos for that specialist |
| 9 | Process steps — 5 items (home, `/about`) | 1:1 | 600×600 | Five small spot illustrations: request form, review, proposal, agreement, delivery; transparent |
| 10 | Estimator — phase cutaway | 4:3 | 1200×900 | Isometric building cutaway showing structure / finishing / MEP / facade next to the phase shares |
| 11 | Estimator — execution card spot | 1:1 | 800×800 | Hard hat + blueprint spot for the «اجرای با مهندس صبوری» card |
| 12 | Service cards — 3 services (`/about`) | 1:1 | 800×800 | Spot illustrations: full execution, facade execution, consulting & supervision |
| 13 | Empty states (cart, orders, quotes, requests, notifications) & 404 | 1:1 | 800×800 | Simple line-art spots; transparent background |
| 14 | Contact page location block | 4:3 | 1600×1200 | Map/sketch of Zanjan–Qeydar or office/facade photo |
| 15 | OTP / login modal illustration | 1:1 | 800×800 | Optional small phone + SMS blueprint spot |
| 16 | Dark banner background texture (footer, founder, CTA bands) | 16:9 | 1920×1080 | Very low-contrast concrete/blueprint texture; must sit under white text |
| 17 | Social share image (OG) — brand + per product/portfolio | 1.91:1 | 1200×630 | Branded cover; each product/portfolio can have its own 1200×630 crop |
| — | Existing hero illustration (`header.webp`) | 16:9 | 1920×1080 | Reference for style; right ~45% must stay calm/empty for the hero text overlay |

**Delivered local artwork (supplied by client, optimized in `public/images/`):**

- Slot 1 → `/images/ktm_nano_card.webp` (1200×1200, dark petrol bg; rendered with a `mask-image` fade into the card on desktop and a 16:9 band below lg).
- Slot 3 → `/images/category_{base_materials,colored_stone,concrete_additives,nano_coatings,other,stone_powder}.webp` (800×800 transparent WebP, content normalized to a 700px inner box). `CategoryTile.vue` maps them by category slug; unknown slugs fall back to the lucide icon.
- Slot 4 → `/images/product_{ready_mix,rebar_bundle,cement_bag,additive_jerrycan,nano_bucket}.webp` (1600×1200). Mapped per product slug in `app/mocks/data.ts` (`localProductImages`, mock-only — the real API returns backend media keys instead). Pending 4:3 packshots for: white stone powder, colored facade stone, dry mortar adhesive (still on `product_placeholder.webp`).
- Slot 6 → `/images/portfolio_{residential_villa,roof_nano_waterproofing,hybrid_modern,renovation_split}.webp` (1152×864 4:3; roof_nano is 1376×768 16:9), mapped in `mockTeamPortfolio.media_keys`: villa-beton-kuhistan, majtame-aftab, office-headquarters-facade, office-facade-renovation. Pending: arghavan-villas (and any other team project) still on `project_placeholder.webp`.
- Slot 7 → `/images/avatar_{civil_structural,facade_exposed_concrete}.webp` (800×800), mapped via `avatar_key` to specialists reza-farhadi and samaneh-rezaei; specialists without an avatar fall back to initials. `avatar_nano_waterproofing.webp` is uploaded and optimized but not assigned yet (no nano/waterproofing specialist in the mock data).
- Slot 8 → `/images/specialist_{concrete_building,commercial_building}.webp` (1600×1000 16:10), mapped in specialist `portfolio_items.media_keys`: reza-farhadi / spi-1-1 (اسکلت بتنی مجتمع ۶ طبقه) and jafar-mohammadi / spi-4-1 (نمای بتنی ساختمان تجاری).
- Navbar end-caps → `/images/navbar_right.webp` (right/start edge, next to the logo) and `/images/navbar_left.webp` (left/end edge, next to the cart/account). Both are 1600×400 (4:1) with a `#0F293A` background that matches the bar. `AppHeader.vue` shows each whole and uncropped at the bar height (`h-full w-auto`, 288×72) anchored to its outer edge on `lg+`; below 1728px dark gradient scrims sit over the art so the logo and account labels stay legible where they overlap. Hidden on smaller screens.
- Slot 9 → `/images/Step_{1_—_Request_Form,2_—_Review,3_—_Proposal,4_—_Agreement,5_—_Delivery}.webp` (600×600 transparent WebP), set in `site.processSteps[].image` (`app/config/site.ts`); `ProcessSteps.vue` renders them on home and `/about`, falling back to the lucide icon when no image is set.
- Slot 10 → `/images/Metre_&_Cost_Estimator_—_Cutaway_Building.webp` (1200×900 4:3), shown in the market-estimate card above «سهم مراحل اجرا» on `/estimator`.
- Slot 11 → `/images/Metre_&_Cost_Estimator_—_Eng._Sabouri_Card.webp` (800×800 transparent WebP), spot in the «اجرای پروژه با تیم هنربتن» card on `/estimator`.
- Slot 12 → `/images/{Turnkey_Zero-to-Hundred_Execution,Facade_Execution,Consulting_&_Supervision}.webp` (800×800), set in `mockTeamServices[].media_keys` (`app/mocks/data.ts`, by slug full-execution / facade-execution / consulting-supervision); `about.vue` renders them with the lucide icon as fallback when `media_keys` is empty.
- Slot 13 → `/images/Empty_{Shopping_Cart,Orders,Inquiries,Project_Requests,Notifications}.webp` and `/images/404.webp` (800×800, white background — rendered with `mix-blend-multiply` on light surfaces): `CartPanel.vue` and `checkout.vue` (cart), `account/orders`, `account/quotes`, `account/requests`, `account/notifications`, and `error.vue` (404 only).
- Slot 14 → `/images/Contact_Page_—_Zanjan–Qeydar_Location_Map.webp` (1600×1200 4:3), location block on `/contact`.
- Slot 17 → `/images/Product_OG_Cover_Template.webp` (1200×630; used as `image` in `usePageSeo` on `/products` and `/products/[slug]`) and `/images/Portfolio_Project_OG_Cover_Template.webp` (1200×630; used on `/portfolio` and `/portfolio/[slug]`). The brand homepage keeps the existing `/images/og-cover.jpg`; `Brand_Homepage_OG_Cover.webp` (1200×630) is optimized but not wired.
- Slots 2, 5, 15, 16: still open.

**General rules:** export photos/scenes as WebP (quality ~80, ideally under 250 KB) and spots as transparent PNG/WebP; use sRGB; do not bake Persian text into images (text stays in HTML for SEO, accessibility and RTL); keep the focal subject centered with a ~10% safe margin; stay in the blueprint line-art palette (petrol `#0F293A` / `#1B4965`, mint `#38B2AC`, light grid `#F5F8FA`).

---

## 10. Open Items for the Client / Next Phases

1. Real contact details (phones, email, Instagram URL, exact address/map link) — replace placeholders in `app/config/site.ts` and the `LocalBusiness` JSON-LD in `nuxt.config.ts`.
2. Final legal texts for `/terms` and `/privacy`.
3. Real product/project photos via the backend media bucket (S3/MinIO) and `NUXT_PUBLIC_MEDIA_BASE`.
4. Estimator coefficients for cement/stone powder/nano (and a facade-execution rate table, if facade estimation is wanted) + whether the «اجرا با مهندس صبوری» package should show a discount/price (waiting for business input).
5. Admin panel (`/admin`) is implemented against the backend admin API and the mock admin endpoints; it has not been exercised against a running real backend yet. Media fields take object keys/URLs because the backend exposes no media-upload endpoint yet.
6. Real API integration switch (`npm run dev` with `.env`).

---

## 11. Git Workflow (mandatory)

* **After every completed task:** stage the related changes, commit them, and **push to the project's main branch (`main`)**. A task is not considered finished until the commit is pushed.
* **Scope:** commit only files under `frontend/` (plus the intentional move of `DESIGN_SYSTEM.md` into `frontend/`). Never stage backend files, secrets or `.env`; `.env.example` and `.env.mock` contain no secrets and are tracked on purpose.
* **Commit message:** Conventional Commits in English with a frontend scope, e.g. `feat(frontend): …`, `fix(frontend): …`, `docs(frontend): …`, `style(frontend): …`.
* **No co-author or tool attribution:** never add `Co-Authored-By` or any Claude/AI/assistant mention to commit messages, PR descriptions or code. The only author and committer must be the project owner (Mahdi Khoramabadi, the configured git identity).
* **Never** rewrite history, force-push, or commit generated folders (`node_modules/`, `.nuxt/`, `.output/`, `dist/` — they are gitignored).
* If pushing to `main` is rejected (remote moved ahead or branch protection), rebase the commit on `origin/main`, resolve, re-run `npm run typecheck`, push again, and report the result to the user; do not leave work uncommitted.
* Before committing: `npm run typecheck` (and `npm run build` for larger changes) must pass.
