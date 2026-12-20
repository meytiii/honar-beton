# CLAUDE.md — هنربتن Frontend Engineering Guide

> Scope: everything inside `frontend/` only. Do not edit the backend or repository root files from here.
> Design source of truth: [`DESIGN_SYSTEM.md`](./DESIGN_SYSTEM.md) (kept in this folder). Read it before touching UI.

## 1. Stack & Commands

- **Nuxt 4** (`app/` directory) + **Vue 3** + **TypeScript**, **Tailwind CSS 4** (`@tailwindcss/vite`, tokens in `app/assets/css/main.css`), **Pinia**, **lucide-vue-next** (the only icon set — never emoji).
- **Motion:** GSAP (+ Flip, DrawSVG, ScrollTrigger, SplitText), Lenis smooth scroll (`plugins/motion.client.ts`, `useSmoothScroll()`), motion-v for overlay enter/exit; listing grids use `v-batch` (`plugins/batch.ts`), live lists use `v-auto-animate` (`plugins/auto-animate.ts`), `components/ui/CountUp.vue` rolls real numbers as Persian odometer columns (estimator, cart/checkout totals, `CountdownTimer`, OTP resend); `@number-flow/vue` is not used (it breaks on `fa-IR` digits). Titles split by lines only (never chars for Persian); everything is skipped under `prefers-reduced-motion`. Page changes use native View Transitions (`experimental.viewTransition`), not `pageTransition`.
- **Utilities & feedback:** `@vueuse/nuxt` (auto-imported composables, e.g. `useClipboard`, `useMediaQuery`), `vue-sonner` for toasts (`ToastHost.vue` is client-only via `<ClientOnly>`; its body teleport would otherwise hydrate against SSR teleport anchors) — always call `useUiStore().toast()` / `toastPromise()` (never hand-roll toast markup or import `vue-sonner` in pages); `components/ui/CopyButton.vue` for copy-to-clipboard next to tracking/order/payment codes; `<NuxtLoadingIndicator>` in `app.vue` doubles as the progress bar for `toastPromise` flows via `ui.pending`; `app/spa-loading-template.html` is the branded SPA shell for mock mode.
- **Overlays, gallery & media:** `reka-ui` headless primitives — `app.vue` wraps the app in `<ConfigProvider dir="rtl" locale="fa" :scroll-body="false">`; `BaseModal.vue` and `CartDrawer.vue` are Reka `Dialog` (focus trap, focus return, nested Escape, `aria-modal`, background `aria-hidden`, body scroll lock that `motion.client.ts` picks up to pause Lenis); `ui/Hint.vue` is Reka `Tooltip` (own `TooltipProvider` + RTL-aware collision detection; kept out of `app.vue` to keep the entry chunk under Vite’s 500 kB warning limit). Keep the external props/emits of these components unchanged. `ui/MediaGallery.vue` is `embla-carousel-vue` (`direction: 'rtl'`, thumbnail sync, ArrowLeft/ArrowRight, prev/next) plus a PhotoSwipe lightbox loaded with dynamic `import()` (its stylesheet is imported with the same lazy chunk, so it is never render-blocking), used on product/portfolio detail and multi-image specialist portfolio items. `ui/AnimatedDropdown.vue` stays custom: Reka `Select`/`Popover` were evaluated but can't express href options, `null`/free-form values, `modelModifiers.number` and non-teleported panels inside native `<dialog>` without losing behaviour. `@nuxt/image` is not used (runtime `mediaBase` domain is not known at build time and the mock SPA build has no image transformer); `ui/SmartImage.vue` handles fallback, shimmer fade, eager/`fetchpriority` and `draggable="false"` natively.
- **Forms & admin tables:** `vee-validate` + `zod` via `app/utils/validation.ts` — reusable Persian schemas (`iranMobileSchema`, `postalCodeSchema`, `requiredTextSchema`, `positiveNumberSchema`, `quantityStringSchema`, `checkoutAddressSchema`, `projectRequestSchema`, `specialistRequestSchema`), `apiFieldErrors(err)` to project DRF `ApiError.details` (`{field: ['msg']}`, nested `shipping_address.PostalCode` → `postal_code`) onto form fields, and `focusFirstInvalid(scrollTo, root)` for smooth scroll/focus to the first invalid control. Customer forms (checkout, project-request, product quote/quantity, specialist request) use `useForm` + `toTypedSchema`; keep messages in Persian and keep `aria-invalid`/`aria-describedby` wired. `AdminCrud.vue` is built on `@tanstack/vue-table` (client sorting with custom fa/numeric comparator, sticky header inside a `max-h-[70vh]` scroller, RTL horizontal scroll shadow cues, column-visibility `<details>` menu, empty/loading/error states, `v-auto-animate` rows) while keeping its `AdminColumn`/`AdminField` props and `cell-*`/`actions` slots unchanged for all admin pages.
- **Mock-first development:** `npm run dev:mock` (loads `.env.mock`, sets `NUXT_PUBLIC_USE_MOCK=true`, runs SPA so the localStorage mock API never hits SSR). Use this until the backend is complete.
- `npm run dev` → real API mode (SSR) using `.env` (`NUXT_PUBLIC_USE_MOCK=false`, `NUXT_PUBLIC_API_BASE`, `NUXT_PUBLIC_MEDIA_BASE`).
- `npm run build`, `npm run preview`, `npm run typecheck`.

## 2. Folder Map

```
frontend/
  app/
    app.vue                 # NuxtLayout + ToastHost + AuthOtpModal + CartDrawer; fetches /me + cart on mount
    error.vue               # custom 404 / error page
    assets/css/main.css     # Tailwind 4 @theme tokens, fonts, base + component classes (.btn, .input, .card, .badge…)
    components/             # auto-imported: AppHeader (desktop navbar + mobile menu, both use HeaderSearch), HeaderSearch (product suggestions), SearchPill (shared expanding «جستجو» pill; also used by /products, /specialists, /portfolio), SearchBox (drop-in in-page search: SearchPill light + v-model query, no suggestions; used by every admin list search), SearchSuggestions (shared live-suggestion dropdown), AppFooter, AppLogo, BaseModal, AuthOtpModal, CartDrawer,
                            # ToastHost, ProductCard, ProductFilters, SpecialistCard, PortfolioCard, CategoryTile,
                            # ProcessSteps, Breadcrumbs, CountdownTimer,
                            # AdminCrud (admin table + create/edit modal), AdminFormFields (shared admin form fields), AdminModalCrud (nested-collection list/form modal), MediaUploader (drag-and-drop image uploader for admin media fields), RefreshButton (refresh pill: spins while the page reloads, then shows a check; used on admin data pages), SliderCtaButton (glossy slider pill CTA, brand-dark + mint palette, for call and quote-request actions),
                            # ui/Hint (tooltip component for hover/focus hints; replaces native title), ui/CopyButton (copy a code with toast feedback), ui/HoldConfirmButton (press-and-hold confirm button; `ghost` variant is the admin tables' delete button, `pill` variant is used in cart/account)
    composables/useSeo.ts   # usePageSeo({ title, description, path?, image?, type?, noindex? })
    composables/useListingSearch.ts # live suggestions + combobox keyboard state for the listing-page searches
    composables/useAdmin.ts # admin RBAC helper: can(code) mirrors backend HasAdminPermission (active staff + "*" or permission code)
    config/site.ts          # brand, nav, pathways, process, contact placeholders, cities, form option lists
    config/estimator.ts     # 1405 construction rates, factors, phases, material brackets, sources
    layouts/default.vue     # Header + main#main + Footer
    layouts/account.vue     # account shell with sidebar / login gate (adds a «پنل مدیریت» link for active staff)
    layouts/admin.vue       # admin shell: staff-only gate + RBAC-filtered sidebar groups
    mocks/data.ts           # mock catalog, category attributes, specialists, portfolio, services (seed data)
    mocks/admin.ts          # admin-managed mock state (seeded from data.ts) + projections back to public shapes + demo staff accounts
    mocks/handlers.ts       # mock API router + state machine (localStorage key: hb.mock.db.v1), including every /admin/** route
    pages/                  # file-based routes (see below)
    spa-loading-template.html # branded splash shown before hydration in SPA mock mode (inline CSS, tokens as hex)
    services/api.ts         # typed API functions (catalog, cart, quotes, orders, specialists, team, auth)
    services/admin.ts       # typed admin API functions mirroring /api/v1/admin/** (roles, staff, catalog, quotes, orders, specialists, CMS, settings)
    services/http.ts        # apiRequest(): mock vs real switch, bearer token, refresh, Idempotency-Key, error envelope
    services/errors.ts      # ApiError, isApiError, errorMessage
    stores/auth.ts|cart.ts|ui.ts
    types/api.ts            # API interfaces mirroring backend/docs/openapi.yaml
    utils/                  # format.ts (Persian digits, Toman, dates, phone), quantity.ts, estimator.ts, media.ts, status.ts, admin.ts (permission labels, admin status labels, AdminColumn/AdminField types, downloadBlob)
  public/                   # fonts, favicons, images (header/placeholders/logo/og), robots.txt, llms.txt, site.webmanifest
  server/routes/sitemap.xml.ts
  DESIGN_SYSTEM.md          # canonical design & product decisions
  .env.example / .env.mock
```

Nuxt auto-imports `components/`, `composables/`, `utils/`, `stores/`. **Not auto-imported:** `config/*` and `services/*` — import them explicitly (`import { site } from '~/config/site'`, `import * as api from '~/services/api'`).

## 3. Routes

| Route | Purpose |
| :--- | :--- |
| `/` | Home: hero (`header.webp`), pathways + KTM nano, execution showcase, category strip, process, founder |
| `/products`, `/products/{slug}` | Catalog with URL-synced filters; product detail (FIXED add-to-cart or QUOTE request form) |
| `/checkout` | Shipping method/address, order creation, PRICE_CHANGED confirmation |
| `/estimator` | Frontend construction cost estimator (1405 rates) |
| `/specialists`, `/specialists/{slug}` | Directory + profile + project request form (OTP required on submit/upload) |
| `/portfolio`, `/portfolio/{slug}` | Team portfolio + detail |
| `/project-request` | Lead form for execution/facade/consulting (`POST /team/leads/`; OTP required on submit) |
| `/about`, `/contact`, `/terms`, `/privacy` | Static pages (legal texts are marked drafts) |
| `/account` and children: `orders`, `orders/{orderNumber}`, `quotes`, `quotes/{id}`, `requests`, `requests/{id}`, `notifications` | Account area (layout: `account`, nested under `pages/account.vue`); OTP gate |
| `/mock-gateway` | Mock-only payment simulator (redirects home in real mode) |
| `/admin` + children: `quotes`, `quotes/{id}`, `orders`, `orders/{order_number}`, `catalog/products`, `catalog/categories`, `catalog/imports`, `specialists`, `specialists/requests`, `specialists/requests/{id}`, `specialists/categories`, `cms/portfolio`, `cms/services`, `cms/leads`, `access/roles`, `access/staff`, `audit-logs`, `settings` | Staff-only admin panel (layout `admin`, RBAC from `useAdmin().can(code)`); `noindex` + disallowed in `robots.txt`; every page matches the backend `/api/v1/admin/**` endpoints |

**Out of scope for V1:** `/nano` and `/articles` (no backend endpoints). The admin panel (`/admin`) is implemented as phase 2 in the same app.

## 4. API & Data Conventions

- All requests go through `apiRequest()` in `app/services/http.ts`, exposed as typed functions in `app/services/api.ts`. Never call `$fetch` directly from components.
- **Perf / loading rules:** nothing that is only needed on interaction is render-blocking — `photoswipe/style.css` loads with the lazy lightbox (`MediaGallery.vue`) and `vue-sonner/style.css` with the lazy `ToastHost.vue` (so `main.css`'s `[data-sonner-toaster]` overrides are prefixed with `html` to out-rank the later-loaded vendor sheet); `nuxt.config.ts` `css` only lists `main.css`. Responsive images use `SmartImage`'s optional `srcset`/`sizes` props: hero illustration `header-{768,1280,1920}.webp`, backdrop plates `left_bg/right_bg-{512,768,1024,1530}.webp` (`PageBackdrop.vue`), portfolio cards via `portfolioCardSrcset(fileKey)` in `utils/media.ts` (`-480`/`-960` variants, only for the bundled `portfolio_*` mock photos). Small or purely decorative assets ship pre-sized: `category_*` 256px, `Step_*` 128px, `navbar_left/right` 800×200, `logo-128.webp` for logo marks (`logo.png` stays for JSON-LD). `v-reveal` never reads layout in `mounted`; the rAF sweep does all measuring. Lighthouse should be run against a production build (`NUXT_PUBLIC_USE_MOCK=true npm run build` + `npm run preview`), never `npm run dev:mock` (dev serves unminified modules).
- **Server-state cache:** `@tanstack/vue-query` (`plugins/vue-query.ts`: one `QueryClient` per SSR request / SPA session, dehydrated into `nuxtApp.payload.vueQuery`; 60s staleTime, no retry on 4xx `ApiError`). Public listing/detail pages (`/products*`, `/specialists*`, `/portfolio*`) read through `useQuery` with keys from `services/queryKeys.ts` — add new cached reads there, never ad-hoc key arrays. SSR prefetches with `queryClient.prefetchQuery` / `fetchQuery` (404 → `notFoundError`), filtered/paginated lists use `placeholderData: keepPreviousData` with `opacity-60` + `aria-busy` while dimming, cards prefetch their detail query on `mouseenter`/`focusin`. Mutations invalidate via `useQueryClient()` / `useNuxtApp().$queryClient`: quote submit (`account.quotes`), specialist request (`account.requests`), checkout (`account.orders`), admin CRUD (`invalidateQueries()`), auth login/logout (`account`, `admin`). Cart quantity/removal is optimistic in `stores/cart.ts` with snapshot rollback + rethrow on API error.
- **Mock mode:** `mockHandle()` in `app/mocks/handlers.ts` matches backend routes (with trailing slashes) and mirrors `backend/docs/openapi.yaml` shapes and rules: MOQ + `package_step` ceiling rounding, hybrid cart checkout blockers, FIXED price drift (`PRICE_CHANGED`), quote expiry (`EXPIRED` lazily on read), order state machine, contract snapshot HTML, 5% deposit, payments, specialist duplicate guard (409) + global active cap (10 → 429).
- The admin panel is backed in mock mode by `/admin/**` routes in `mocks/handlers.ts` (state in `mocks/admin.ts`) that mirror the backend rules and projections, so admin edits also show up on the public pages. Demo staff phones mirror `seed_demo_data`: `09120000000` SuperAdmin, `09120000001` SalesManager, `09120000002` OrderOperator, `09120000003` ContentManager (OTP code `12345`); any other phone signs in as a regular customer. Mock import preview only parses CSV (XLSX jobs fail with a message) and template/export downloads return CSV.
- Older mock-only admin-simulation routes (prefixed `/mock/…`: quote pricing response, order freight, payment callback, project-request proposal) are still present and rendered in the account pages only when `isMockMode()` is true (inside `<details>` or dashed panels marked «فقط حالت نمایشی»), kept as a shortcut for customer-flow testing alongside the real admin panel.
- **Reset mock data:** clear localStorage key `hb.mock.db.v1` (or call `resetMockDb()` from `app/mocks/handlers.ts`). Mock OTP code is always `12345`; any valid Iranian mobile works.
- **Real API:** error envelope `{ error: { code, message, details } }` → `ApiError`. Branch on `code` (`CHECKOUT_LOCKED`, `PRICE_CHANGED`, `CONFLICT`, `RATE_LIMITED`, `INVALID_STATE_TRANSITION`, `VALIDATION_ERROR`, `INVALID_OTP`). `POST /orders/`, `POST /quotes/`, `POST /orders/{n}/pay-deposit/`, `POST /orders/{n}/accept-contract/` are sent with a fresh `Idempotency-Key` (handled in `apiRequest` via `idempotency: true`).
- Money is **Toman integers** (never divide by 10). Decimals (quantities, areas) are strings in API payloads. Display digits are always Persian via `app/utils/format.ts`; inputs stay `dir="ltr"`.
- Auth tokens live in localStorage (`hb.access`, `hb.refresh`); `realRequest()` refreshes once on 401. Account pages load client-side after `auth.fetchMe()`.
- Public media keys resolve through `mediaUrl(fileKey, fallback)` (`NUXT_PUBLIC_MEDIA_BASE` + key). Empty media keys fall back to `product_placeholder.webp` / `project_placeholder.webp`. Never hotlink remote images.

### Auth-gated submissions
Guests can browse only. Quote requests (`POST /quotes/`), specialist project requests (`POST /specialists/requests/` + `upload-attachment/`) and team leads (`POST /team/leads/`) require sign-in: the UI calls `ui.openAuth()` on submit (and on file pick for attachments), then runs the pending action after OTP verification. Payloads send no `full_name`/`phone_number`; identity comes from the JWT.

## 5. UI Rules (short version — full detail in DESIGN_SYSTEM.md)

- **Anti-slop first.** No arrows on every button, no mid-dots, no eyebrows/pills above headlines, no three icon cards in a row, no colored left borders, no glows/gradient text, no sparkles, no pulsing dots, no fake stats, no discount numbers invented by us, no emoji. Use lucide icons at one size/stroke.
- **RTL logical utilities only** (`ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`). In RTL `start` = right, `end` = left.
- **Tokens only:** use theme classes (`bg-brand-dark`, `text-ink`, `text-ink-2`, `border-line`, `bg-mint`, `bg-brand-tint`, tone classes from `app/utils/status.ts`). Don't introduce new hex colors outside `main.css`.
- **Persian UI:** digits ۰–۹ everywhere via utils, Persian punctuation `، ؛ ؟ «»`, no exclamation marks, no trailing periods on short labels/buttons. Buttons are `white-space: nowrap` (`.btn`).
- **Typography:** IRANYekan weights 400/500/700/800 only; body line-height 1.75+; minimum text 13px; no letter-spacing on Persian.
- **Accessibility:** visible `:focus-visible` outline, labels + `aria-invalid` + `.field-error` for every field, `aria-label` on icon-only buttons, `alt` on images, `Escape` closes modals/drawers, skip link in header. Whenever a tooltip/hint is needed, always use `<Hint>` (`app/components/ui/Hint.vue`) instead of the native `title` attribute.
- **Motion:** one curve `--ease-brand`; transitions on colors/opacity/transform only; no looping/shimmer animations; respect `prefers-reduced-motion`. GSAP/Lenis/motion-v usage is limited to the entries listed under §1 Stack (see DESIGN_SYSTEM.md §Motion stack).
- **SEO:** every page calls `usePageSeo` with a unique title + description + canonical. Keep JSON-LD on product/portfolio pages. Update `server/routes/sitemap.xml.ts` if routes change.

## 6. Assets & Placeholders

- Fonts: `public/fonts/IRANYekan-{Regular,Medium,Bold,ExtraBold}.woff2`.
- Images: `public/images/{logo,header,product_placeholder,project_placeholder,og-cover}` — the provided assets were moved here and optimized; never reference the old `frontend/` root paths.
- Custom artwork supplied by the client (see DESIGN_SYSTEM.md §9 "Delivered local artwork"):
  - `category_{base_materials,colored_stone,concrete_additives,nano_coatings,other,stone_powder}.webp` (800×800 transparent) — mapped by category slug in `components/CategoryTile.vue`; unknown slugs fall back to the lucide icon.
  - `product_{ready_mix,rebar_bundle,cement_bag,additive_jerrycan,nano_bucket}.webp` (1600×1200) — mapped per product slug in `app/mocks/data.ts` (`localProductImages`, mock-only stand-ins for backend media keys); unmapped products fall back to `product_placeholder.webp`.
  - `navbar_right.webp` / `navbar_left.webp` (1600×400, bg `#0F293A`) — decorative end-caps at the right/left edges of `AppHeader.vue` on `lg+`, shown whole at bar height (`h-full w-auto`); gradient scrims keep the overlapping nav content legible below 1728px.
  - `ktm_nano_card.webp` — KTM Nano spotlight card on the home page (desktop: left side with a `mask-image` fade toward the copy; below lg: a 16:9 band under the CTA).
  - `portfolio_{residential_villa,roof_nano_waterproofing,hybrid_modern,renovation_split}.webp` (4:3 / 16:9) — team portfolio covers, set in `mockTeamPortfolio[].media_keys` in `app/mocks/data.ts`; unmapped projects fall back to `project_placeholder.webp`.
  - `avatar_{civil_structural,facade_exposed_concrete,nano_waterproofing}.webp` (800×800) — specialist avatars, set in `avatar_key`; `SpecialistCard.vue` and `specialists/[slug].vue` fall back to initials when missing. `avatar_nano_waterproofing.webp` is not assigned yet.
  - `specialist_{concrete_building,commercial_building}.webp` (1600×1000) — specialist portfolio items via `portfolio_items[].media_keys`.
  - `Step_{1_—_Request_Form,2_—_Review,3_—_Proposal,4_—_Agreement,5_—_Delivery}.webp` (600×600 transparent) — the five process steps, set in `site.processSteps[].image`; rendered by `ProcessSteps.vue` (icon fallback if absent).
  - `Metre_&_Cost_Estimator_—_Cutaway_Building.webp` (4:3) and `Metre_&_Cost_Estimator_—_Eng._Sabouri_Card.webp` (1:1 transparent) — `/estimator` result card and execution card spot.
  - `{Turnkey_Zero-to-Hundred_Execution,Facade_Execution,Consulting_&_Supervision}.webp` — service cards on `/about`, set in `mockTeamServices[].media_keys`.
  - `Empty_{Shopping_Cart,Orders,Inquiries,Project_Requests,Notifications}.webp` and `404.webp` (white-bg spots, `mix-blend-multiply`) — empty states in cart/checkout, account orders/quotes/requests/notifications, and `error.vue`.
  - `Contact_Page_—_Zanjan–Qeydar_Location_Map.webp` (4:3) — location map block on `/contact`.
  - `Product_OG_Cover_Template.webp` / `Portfolio_Project_OG_Cover_Template.webp` — `usePageSeo({ image })` on product and portfolio pages; homepage still uses `og-cover.jpg` (`Brand_Homepage_OG_Cover.webp`, 1200×630, is optimized but unused).
- Favicons generated from `logo.png`: `public/favicon.ico`, `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png`, `site.webmanifest`.
- Contact details in `app/config/site.ts` and `nuxt.config.ts` (LocalBusiness JSON-LD) are placeholders (phones, email, Instagram `#`, address «زنجان، قیدار»). Replace them when the client provides real data; also update the phones/links in `AppFooter.vue` / `contact.vue` if they stop being static.

## 7. Current Known Gaps / Next Steps

- **Admin panel** (`/admin`) is implemented and tested in mock mode only; it has not been exercised against a running real backend yet. Media fields use `MediaUploader` (drag-and-drop image upload), but the backend has no public-media upload endpoint yet: mock mode stores a downscaled data URL as the key, and real mode stops with an error until such an endpoint exists. CSV/XLSX import preview in mock mode only parses CSV.
- **Legal pages** are drafts with placeholder Persian text; **real product/project images** and **real contact details** are pending from the client.
- **Estimator:** base rates/factors/sources are 1405 approximations in `app/config/estimator.ts`. Missing business inputs: cement/stone-powder/nano coefficients, a possible facade rate table, and whether the Eng. Sabouri package shows a price/discount (currently it intentionally shows none). If rates become admin-editable, move the config behind a backend endpoint.
- **Real API mode** has not been exercised against a running backend yet; verify auth refresh, multipart upload (`upload-attachment`, admin manual-payment attachment, import preview), admin list shapes (the UI tolerates both plain arrays and paginated results) and `quote_expiration_warnings` string handling when connecting.
- Keep `DESIGN_SYSTEM.md` and this file in sync whenever decisions change.

## 8. Git Workflow (mandatory)

- After every completed task, commit the related changes and push to `main` (see DESIGN_SYSTEM.md §11). Conventional Commit message in English with `frontend` scope.
- Never add a `Co-Authored-By` trailer or any Claude/AI/assistant attribution to commits, PRs or code; the only author/committer must be the project owner's git identity.
- Stage only `frontend/` files (plus the intentional move of `DESIGN_SYSTEM.md`). Never commit `.env`, secrets, `node_modules/`, `.nuxt/`, `.output/`, `dist/`.
- Run `npm run typecheck` before committing; for larger changes also `npm run build`.
- If push is rejected, rebase on `origin/main`, resolve, re-check, and push; never force-push or rewrite history.

## 9. Codebase Graph (graphify) — mandatory first reference

The whole repo (frontend + backend + docs) is indexed as a knowledge graph at the **repo root**: `graphify-out/graph.json` (report: `graphify-out/GRAPH_REPORT.md`, interactive: `graphify-out/graph.html`). Use it as the primary reference to save tokens: **query the graph before reading files or running broad text searches**, and open a source file only when the graph is not enough (to edit or verify exact lines).

Run from the repo root:

- `graphify query "how cart checkout blockers work" --budget 1500` — broad context (BFS)
- `graphify explain "apiRequest"` — one node + its neighbors
- `graphify path "ProductCard" "addItem"` — shortest path between two symbols
- `graphify affected "estimateConstruction"` — what a change impacts
- `graphify god-nodes --top 15` — most-connected hubs (good reading order)

Maintenance:

- After structural changes (new/moved/renamed files, changed exports/imports), run `graphify update .` from the repo root (AST-only, no API cost) and include the refreshed `graphify-out/` with the commit. For doc/content changes run `/graphify --update` in Claude.
- Never hand-edit `graphify-out/` files. Use the root graph as the source of truth; `backend/graphify-out/` is a legacy backend-only snapshot.
