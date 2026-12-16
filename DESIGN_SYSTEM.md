# Honare Beton (هنربتن) — UI/UX Design System

## 1. Visual Philosophy & RTL Architecture

* **Aesthetic Direction:** **Industrial Minimalism meets B2B Construction Trust.** Clean structural grids, high-contrast slate typography, and exposed-concrete visual motifs convey engineering authority without visual clutter.
* **Directional Layout (`RTL` First):** Every layout container, flex row, grid flow, icon mirror (arrows/chevrons), and drawer must operate natively in `dir="rtl"` (`lang="fa"`).
* **Logical CSS Properties:** Use Tailwind logical utilities (`ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`, `text-start`, `border-s`) rather than physical `left`/`right` properties so directional spacing remains consistent across viewports.

---

## 2. Color System & Design Tokens

The palette draws directly from the **Honare Beton** visual blueprint—anchoring navigation and technical showcases in deep petrol-teal while keeping product catalogs and comparison tables on bright, legible concrete neutrals.

### Core Brand & Surface Tokens

| Token Name | CSS Variable | Hex | Usage & Component Mapping |
| :--- | :--- | :--- | :--- |
| **Primary Dark (Petrol)** | `--color-primary-dark` | `#0F293A` | Top sticky navbar, KTM Nano showcase card, Founder bio banner, Footer |
| **Primary Brand (Teal)** | `--color-primary` | `#1B4965` | Primary CTA buttons (`ثبت درخواست پروژه`), active tabs, price highlights |
| **Primary Hover** | `--color-primary-hover` | `#266185` | Hover states for primary buttons and interactive links |
| **Primary Tint** | `--color-primary-tint` | `#E8F1F5` | Selected category pills, active table rows, Eng. Sabouri estimator highlight |
| **Accent Mint (Tech/Nano)** | `--color-accent-mint` | `#38B2AC` | KTM Nano checkmarks, savings badges in Metre estimator, verified icons |
| **Accent Amber (Inquiry)** | `--color-accent-amber` | `#D97706` | `نیازمند استعلام قیمت` badges, discount tags, MOQ alerts |
| **WhatsApp Action** | `--color-whatsapp` | `#1E8E5A` | Primary checkout/order trigger (`ارسال سفارش در واتساپ`) |
| **Canvas Background** | `--color-bg-canvas` | `#F3F6F8` | Main page background (cool architectural off-white) |
| **Surface Elevated** | `--color-bg-surface` | `#FFFFFF` | Product cards, category tiles, contractor cards, modals |
| **Surface Muted** | `--color-bg-muted` | `#E9EEF2` | Form inputs, table headers, inactive step tracks |
| **Border Subtle** | `--color-border` | `#DCE3E8` | `1px` card outlines, structural dividers, input borders |
| **Text Primary** | `--color-text-primary` | `#102A43` | Headings, product titles, primary numerical figures |
| **Text Secondary** | `--color-text-secondary` | `#486581` | Descriptions, technical specs, article excerpts |
| **Text Muted** | `--color-text-muted` | `#829AB1` | Placeholders, timestamps, breadcrumbs |

### Semantic Status Colors

* **Success:** Text `#15803D` | Background `#DCFCE7` | Border `#86EFAC` (Available in stock / `موجود در انبار`)
* **Warning:** Text `#B45309` | Background `#FEF3C7` | Border `#FCD34D` (Price requires inquiry / `استعلام روز`)
* **Danger:** Text `#B91C1C` | Background `#FEE2E2` | Border `#FCA5A5` (Out of stock / Validation error)
* **Info:** Text `#1D4ED8` | Background `#DBEAFE` | Border `#93C5FD` (Freight pay-on-delivery note / `ارسال به صورت پس‌کرایه`)

---

## 3. Typography & Persian Localization (`IRANYekan`)

* **Primary Font:** Locally hosted `IRANYekan` (`.woff2`) mapped to `--font-iranyekan`.
* **Persian Numerals & Tabular Alignment:** Enable `font-feature-settings: "ss01"` (and format digits to Persian `۰-۹` at the utility layer) alongside `font-variant-numeric: tabular-nums` so Toman prices, unit weights, and Metre estimator tables align vertically without jitter.
* **Line-Height Tuning:** Persian script requires generous vertical rhythm to accommodate ascenders and tooth marks; body copy uses `1.75` line-height and headings use `1.35`–`1.45`.

### Type Scale

| Role | Tailwind Class | Size / Line-Height | Weight | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Hero Display (H1)** | `text-3xl md:text-4xl font-extrabold` | `36px / 48px` | `800` | Main hero headline (`نیاز پروژه‌ات را ثبت کن...`) |
| **Section Title (H2)** | `text-2xl font-bold` | `24px / 36px` | `700` | Section headers (`کاتالوگ محصولات`, `مسیرهای اصلی`) |
| **Card / Sub-Heading (H3)** | `text-lg font-bold` | `18px / 28px` | `700` | Product titles, Contractor names, Estimator cards |
| **Body Default** | `text-sm md:text-base font-normal` | `15px / 26px` | `400` | Descriptions, blog articles, project details |
| **UI Label / Nav** | `text-sm font-medium` | `14px / 22px` | `500` | Top navigation links, form labels, spec keys |
| **Price / Metric Figure** | `text-lg font-extrabold tabular-nums` | `18px / 24px` | `800` | Product price in Toman, Metre total cost |
| **Micro / Badge** | `text-xs font-medium` | `12px / 18px` | `500` | Unit tags (`هر کیسه ۵۰ کیلویی`), MOQ badges, status pills |

---

## 4. Layout Grid, Spacing & Elevation

* **Container Width:** `max-w-[1320px] mx-auto px-4 sm:px-6 lg:px-8` (provides room for dense B2B material catalogs and 6-column category strips).
* **Spacing Scale:** Built on an `8px` base increment (`gap-2` = 8px, `gap-4` = 16px, `gap-6` = 24px, `py-12` = 48px section spacing).
* **Corner Radius (Architectural Geometry):**
  * **Inputs, Checkboxes, Small Tags:** `rounded-md` (`6px`)
  * **Standard Cards (Products, Contractors, Projects):** `rounded-xl` (`12px`)
  * **Feature Banners (Hero, KTM Nano, Founder Bio):** `rounded-2xl` (`16px`)
  * **Action Pills & Category Buttons:** `rounded-full` (`9999px`)
* **Shadows (Cool Petrol Tint):**
  * **Card Rest:** `shadow-[0_2px_10px_-2px_rgba(15,41,58,0.06)]`
  * **Card Hover:** `shadow-[0_12px_24px_-6px_rgba(15,41,58,0.12)]` with `-translate-y-0.5 transition-all duration-200`
  * **Sticky Header / Drawers:** `shadow-[0_4px_20px_rgba(15,41,58,0.15)]`

---

## 5. Component Specifications

### A. Sticky Top Navigation Bar
* **Structure:** Full-width `#0F293A` bar, `h-[72px]`, sticky top (`z-50`).
* **Right Side (Start):** Honare Beton geometric logo + primary navigation links (`خانه`, `محصولات`, `نانو`, `هنر بتن`, `متره و برآورد`, `پیمانکاران`, `نمونه‌کارها`, `مقالات`, `تماس`). Active link displays a `2px` bottom indicator in `#38B2AC`.
* **Left Side (End):** Compact search bar (`bg-white/10 text-white placeholder:text-slate-300 rounded-lg`), Cart icon button with item counter pill (`#38B2AC`), and Login/Account pill (`ورود / پنل کاربری`).
* **Mobile (`< 1024px`):** Collapses nav links into a right-side slide-over drawer (`Sheet`), keeping Logo, Search trigger, and Cart badge visible.

### B. Hero Banner & Dual-Path CTAs
* **Visual Composition:** Full-bleed architectural concrete facade/villa visual inside a `rounded-2xl` container with a directional RTL dark gradient overlay (`linear-gradient(270deg, rgba(15,41,58,0.92) 0%, rgba(15,41,58,0.55) 55%, rgba(15,41,58,0.15) 100%)`) so right-aligned white typography maintains high contrast.
* **Action Buttons:**
  * **Primary CTA:** Solid `#1B4965` (or `#38B2AC` high-contrast variant) `px-6 py-3 rounded-lg font-bold` — `ثبت درخواست پروژه`
  * **Secondary CTA:** White/glass outline `bg-white/10 backdrop-blur-sm border border-white/30 text-white px-6 py-3 rounded-lg font-medium` — `استعلام محصول`

### C. Three-Pathway Action Cards (`مسیرهای اصلی`)
* **Grid:** `grid-cols-1 md:grid-cols-3 gap-6` overlapping the lower hero edge or directly below.
* **Card Anatomy:** White surface (`#FFFFFF`), `1px solid #DCE3E8`, `p-6 rounded-xl text-center`, top `48x48px` soft teal icon box (`bg-[#E8F1F5] text-[#1B4965] rounded-xl`), bold title, 2-line muted description, and full-width bottom button (`border border-[#1B4965] text-[#1B4965] hover:bg-[#1B4965] hover:text-white rounded-lg py-2.5`):
  1. `کارفرما: ثبت پروژه`
  2. `مجری و استادکار: شبکه پیمانکاران`
  3. `متره و برآورد: محاسبه هزینه ساخت`

### D. KTM Nano Spotlight Banner (`نانو KTM`)
* **Container:** Dark petrol card (`bg-[#0F293A] text-white rounded-2xl p-6 md:p-8`) featuring subtle technical blueprint line-art in the background.
* **Content:** Bold heading (`نانو KTM — مشخصات، کاربرد و استعلام`), 3-row bullet list with `#38B2AC` circular checkmarks (`مقاومت بیشتر`, `دوام بالاتر`, `راهکارهای نوین برای سازه‌های ماندگار`), and a high-contrast mint/teal CTA (`استعلام نانو`).

### E. Product Category Strip & Material SKU Cards
* **Category Strip (`کاتالوگ محصولات`):** `grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4`. Each card displays a `64x64px` technical line icon (Nano coatings, Concrete additives, Stone powder, Colored stone, Base materials, Other products), bold title, and pill button (`مشاهده محصولات` in `bg-[#E8F1F5] text-[#1B4965] text-xs rounded-full px-4 py-1.5`).
* **Material Product Card:**
  * **Top:** `4:3` image container (`bg-[#F8FAFC] rounded-t-xl`) + top-right discount badge (`#D97706`) and top-left unit badge (`واحد فروش: کیسه / تن / مترمربع`).
  * **Middle:** Category breadcrumb (`text-xs text-[#829AB1]`), Product title (`line-clamp-2 font-bold text-[#102A43]`), and MOQ indicator (`حداقل سفارش: ۲۰ کیسه`).
  * **Bottom (Pricing & Action):**
    * *Fixed Price Mode:* Strikethrough old price (if discounted) + bold Toman price (`۳٬۸۴۰٬۰۰۰ تومان`) + MOQ-aware quantity stepper (`-` / `+` incrementing by `step_qty`) + `افزودن به سبد`.
    * *Inquiry Mode (`is_call_for_price`):* Amber pill (`نیازمند استعلام قیمت روز`) + direct green WhatsApp inquiry button (`استعلام در واتساپ`).

### F. Metre Cost Estimator (`متره و برآورد`) UI
* **Input Panel:** Clean 2-column form (`نوع پروژه`, `متراژ زیربنا/نما`, `تعداد طبقات`, `سطح کیفیت مصالح`) with a live slider + numeric input.
* **Comparison Result Cards (`grid-cols-1 md:grid-cols-2 gap-6`):**
  1. **Standard Market Estimate (Card 1):** Neutral white card (`border-[#DCE3E8]`) showing estimated market cost range and itemized material quantities (cement, stone powder, nano coating, rebar/mesh).
  2. **Execution with Eng. Sabouri (Card 2):** Highlighted card (`border-2 border-[#1B4965] bg-[#E8F1F5]/50`) with a top ribbon (`پیشنهاد ویژه هنربتن — اجرا با مهندس صبوری`), estimated package cost, quality guarantee bullets, and two CTAs: `درخواست اجرا با مهندس صبوری` (primary) and `افزودن مصالح برآورد شده به سبد` (secondary).

### G. Contractor & Portfolio Cards
* **Contractor Card:** White card (`rounded-xl p-5 border-[#DCE3E8]`), header with avatar/logo + verified checkmark badge (`تأیید شده`), city & experience metadata (`۱۲ سال سابقه • تهران`), specialty chips (`bg-[#F3F6F8] text-[#486581] text-xs px-2.5 py-1 rounded-md`), 2-thumbnail mini-portfolio preview, and bottom CTA (`درخواست همکاری` — opens lead form routed to Admin; never exposes contractor phone numbers).
* **Portfolio Card (`نمونه‌کارها`):** `16:10` architectural photo with bottom gradient caption showing project title, area (`۴۵۰ مترمربع`), location, and material tags used.

### H. 5-Step Collaboration Stepper (`فرآیند همکاری در هنربتن`)
* Horizontal RTL flex container (`hidden md:flex items-center justify-between`) with connecting dashed arrows (`←`) pointing right-to-left:
  1. **ثبت نیاز** (`ثبت درخواست پروژه یا محصول`)
  2. **بررسی** (`بررسی توسط تیم متخصص`)
  3. **پیشنهاد** (`ارائه راهکار و پیشنهاد مناسب`)
  4. **توافق** (`توافق و عقد همکاری`)
  5. **وصول و پیگیری** (`تأمین، اجرا و پشتیبانی تا نتیجه`)

### I. WhatsApp Cart Drawer & Freight Notice
* Slide-over drawer from the **left (`side="left"`)** (standard RTL drawer behavior).
* Displays selected items, unit & MOQ subtotals, an explicit info callout box (`bg-[#DBEAFE] text-[#1D4ED8] text-xs p-3 rounded-lg`: `هزینه حمل مصالح سنگین به صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌شود`), optional delivery city/notes field, and a full-width `bg-[#1E8E5A] hover:bg-[#177348] text-white font-bold py-3.5 rounded-xl` button (`تکمیل سفارش و ارسال در واتساپ`).

---

## 6. Copy-Pasteable Frontend Configuration

### `./frontend/src/app/globals.css`

```css
@import "tailwindcss";

@font-face {
  font-family: "IRANYekan";
  src: url("/fonts/IRANYekanLight.woff2") format("woff2");
  font-weight: 300;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: "IRANYekan";
  src: url("/fonts/IRANYekanRegular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: "IRANYekan";
  src: url("/fonts/IRANYekanMedium.woff2") format("woff2");
  font-weight: 500;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: "IRANYekan";
  src: url("/fonts/IRANYekanBold.woff2") format("woff2");
  font-weight: 700;
  font-style: normal;
  font-display: swap;
}

@font-face {
  font-family: "IRANYekan";
  src: url("/fonts/IRANYekanExtraBold.woff2") format("woff2");
  font-weight: 800;
  font-style: normal;
  font-display: swap;
}

:root {
  --color-primary-dark: #0F293A;
  --color-primary: #1B4965;
  --color-primary-hover: #266185;
  --color-primary-tint: #E8F1F5;
  --color-accent-mint: #38B2AC;
  --color-accent-amber: #D97706;
  --color-whatsapp: #1E8E5A;

  --color-bg-canvas: #F3F6F8;
  --color-bg-surface: #FFFFFF;
  --color-bg-muted: #E9EEF2;
  --color-border: #DCE3E8;

  --color-text-primary: #102A43;
  --color-text-secondary: #486581;
  --color-text-muted: #829AB1;
}

html {
  direction: rtl;
  font-family: "IRANYekan", system-ui, -apple-system, sans-serif;
  background-color: var(--color-bg-canvas);
  color: var(--color-text-primary);
  font-feature-settings: "ss01";
}

.tabular-nums {
  font-variant-numeric: tabular-nums;
}
```

### `./frontend/tailwind.config.ts`

```ts
import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["IRANYekan", "system-ui", "sans-serif"],
      },
      colors: {
        brand: {
          dark: "#0F293A",
          DEFAULT: "#1B4965",
          hover: "#266185",
          tint: "#E8F1F5",
        },
        accent: {
          mint: "#38B2AC",
          amber: "#D97706",
          whatsapp: "#1E8E5A",
        },
        concrete: {
          canvas: "#F3F6F8",
          surface: "#FFFFFF",
          muted: "#E9EEF2",
          border: "#DCE3E8",
        },
        ink: {
          primary: "#102A43",
          secondary: "#486581",
          muted: "#829AB1",
        },
      },
      boxShadow: {
        card: "0 2px 10px -2px rgba(15, 41, 58, 0.06)",
        "card-hover": "0 12px 24px -6px rgba(15, 41, 58, 0.12)",
        nav: "0 4px 20px rgba(15, 41, 58, 0.15)",
      },
    },
  },
  plugins: [],
};

export default config;
```