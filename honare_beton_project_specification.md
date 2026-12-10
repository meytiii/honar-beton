# Honare Beton (هنربتن) — Master Project Specification

## 1. Executive Summary & Business Model

**Honare Beton (هنربتن)**, led by **Eng. Mehdi Sabouri (مهندس مهدی صبوری)**, is a focused, high-trust Persian (RTL) construction materials storefront, cost estimator ("متره و برآورد"), and project/contractor matching platform.

### Strategic Pivot (Budget-Friendly & Single-Owner Controlled)
Unlike a massive open multi-vendor marketplace (which introduces heavy escrow, vendor self-onboarding, and commission-splitting complexity), **Honare Beton operates as a centralized, admin-curated platform** with **three core business pillars**:

1. **First-Party Construction Materials E-Commerce Store:**
   - Honare Beton exclusively sells its own construction materials catalog (featuring specialized categories from the visual design: **نانو و پوشش‌ها / KTM Nano**, **افزودنی‌های بتن**, **پودر سنگ**, **سنگ‌های رنگی**, **مصالح پایه**, and **سایر محصولات**).
   - Supports custom construction selling units (Ton, Kg, Bag, $m^2$, $m^3$, Pallet), Minimum Order Quantities (MOQ), dynamic technical attributes, and **WhatsApp-coordinated checkout** (no payment gateway in Phase 1) with **Pay on Delivery / Freight Coordination (پس‌کرایه / هماهنگی باربری)**.

2. **Interactive Cost & Material Estimator ("متره و برآورد" — inspired by `sivanland.com`):**
   - Users select building parameters (Project Type e.g., Villa/Apartment/Facade, Area in $m^2$, Number of Floors, Structure Type, Material Quality Tier) and receive an instant **Estimated Cost & Duration Breakdown**.
   - **Dual Comparison Output:** Shows standard market estimated cost vs. **Execution with Eng. Sabouri & Honare Beton** (highlighting material quality, experience, and cost savings), with direct CTAs to request execution or order the estimated materials.

3. **Employer Project Requests & Admin-Curated Contractor Directory:**
   - **No public contractor self-registration or complex KYC:** Eng. Sabouri manually adds and manages trusted contractors/master craftsmen (مجریان و استادکاران) and their portfolios from the Admin Panel.
   - **Lead-Routing Monetization:** Employers (کارفرمایان) register/log in and submit a **Project Execution / Quote Request** (نوع پروژه، متراژ، محل اجرا، توضیحات، نقشه/تصاویر). All project requests go **exclusively to the Main Admin (Eng. Sabouri)**, who reviews the lead and assigns/brokers it offline to himself or one of his vetted contractors.

4. **No-Code CMS, Portfolio, Blog & FAQ:**
   - Full no-code management for homepage sections, hero banners, **KTM Nano** promotional showcase, **Honare Beton Executed Projects (نمونه‌کارها)**, **SEO Blog/Articles**, and **FAQ Manager**.

---

## 2. Visual Blueprint & Homepage Architecture (From Approved UI Mockup)

The frontend layout directly implements the visual structure of the approved UI mockup (branded strictly as **هنربتن — Honare Beton**):

1. **Top Navigation Bar (Sticky, RTL):**
   - **Right:** Honare Beton Logo & Brand Tagline (`همراه مطمئن پروژه‌های ساختمانی`).
   - **Center Navigation Links:**
     - `خانه` (Home)
     - `محصولات` (Products — with category dropdown)
     - `متره و برآورد` (Cost & Material Estimator)
     - `نانو` (KTM Nano Showcase)
     - `پیمانکاران` (Vetted Contractors Directory)
     - `نمونه‌کارها` (Executed Projects Portfolio)
     - `مقالات` (Blog)
     - `درباره ما` / `تماس` (About & Contact)
   - **Left:** Live Global Search Bar (`جستجوی محصولات، خدمات و...`), Cart Icon (with badge), and Login / User Panel button.

2. **Hero Section:**
   - **Headline:** `نیاز پروژه‌ات را ثبت کن؛ تأمین و اجرا را پیگیری کن`
   - **Subheadline:** `مسیر روشن از ثبت نیاز تا برآورد هزینه، تأمین مصالح و اجرای تخصصی`
   - **Primary CTAs:**
     - `ثبت درخواست پروژه` (Opens Employer Project Request form)
     - `محاسبه هزینه ساخت (متره)` / `استعلام محصول`
   - **Trust Badges Column:** `کیفیت در ساخت و ساز`, `راهکارهای نوآورانه با فناوری نانو`, `اجرای تخصصی با تیم مهندس صبوری`.

3. **Three Core Pathways ("مسیرهای اصلی"):**
   - **Card 1 — کارفرما: ثبت پروژه:** Submit project specifications (area, facade/concrete/renovation type) and request execution/pricing (`ثبت پروژه`).
   - **Card 2 — مجریان و استادکاران:** Browse vetted contractors & master craftsmen curated by Honare Beton (`مشاهده پیمانکاران`).
   - **Card 3 — فروشگاه مصالح و استعلام:** Browse construction materials, check daily specs, and order via WhatsApp (`مشاهده محصولات`).

4. **Specialized Promotional Banner — `نانو KTM` (Nano Technology Showcase):**
   - Dark architectural highlight card showcasing KTM Nano products (`مقاومت بیشتر`, `دوام بالاتر`, `راهکارهای نوین برای سازه‌های ماندگار`) with CTA button `استعلام و محصولات نانو`.

5. **Product Catalog Grid ("کاتالوگ محصولات"):**
   - Clean 6-card visual category grid matching the mockup:
     1. `نانو و پوشش‌ها` (Nano & Coatings)
     2. `افزودنی‌های بتن` (Concrete Additives)
     3. `پودر سنگ` (Stone Powder)
     4. `سنگ‌های رنگی` (Colored Stones)
     5. `مصالح پایه` (Base Materials — Cement, Sand, Gravel)
     6. `سایر محصولات قابل عرضه` (Other Construction Materials)

6. **Honare Beton Portfolio Showcase ("هنر بتن — نمونه‌کارها"):**
   - Split layout featuring architectural concrete & facade execution gallery cards + `مشاهده نمونه‌کارها` and `درخواست اجرای نما` buttons.

7. **5-Step Collaboration Workflow ("فرآیند همکاری در هنربتن"):**
   - Horizontal 5-step visual stepper:
     `۱. ثبت نیاز` $\rightarrow$ `۲. بررسی تخصصی` $\rightarrow$ `۳. ارائه پیشنهاد و برآورد` $\rightarrow$ `۴. توافق` $\rightarrow$ `۵. تأمین، اجرا و پشتیبانی`

8. **About Eng. Mehdi Sabouri & Footer:**
   - Dedicated dark slate banner introducing **مهدی صبوری (بنیان‌گذار هنربتن)**, his executive background in concrete/facade projects, quality guarantee, direct phone numbers, and clean legal/navigation footer.

---

## 3. Monorepo Structure & Deployment (ArvanCloud)

```text
honare-beton/
├── backend/                 # Django 5 + Django REST Framework
│   ├── config/              # settings (base, dev, prod), urls, wsgi
│   ├── apps/
│   │   ├── accounts/        # Custom User (Email + Username + Password), Employer profiles
│   │   ├── catalog/         # Categories, Units, Dynamic Attributes, Products, KTM Nano
│   │   ├── orders/          # Cart, WhatsApp Checkout Orders, Platform Settings
│   │   ├── contractors/     # Admin-curated Contractors & Contractor Portfolios
│   │   ├── projects/        # Employer Project Requests & Admin Lead Workflow
│   │   ├── estimator/       # Metre & Cost Estimation Formulas & Configs
│   │   ├── cms/             # SiteConfig, Hero, Sections, Portfolio, FAQs
│   │   └── blog/            # SEO Blog Categories & Articles
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # Next.js 15 (App Router) + TypeScript + Tailwind CSS
│   ├── public/
│   │   └── fonts/iranyekan/ # Locally hosted IRANYekan (.woff2) font files
│   ├── src/
│   │   ├── app/             # Public pages, Estimator, User Dashboard, Admin Panel
│   │   ├── components/      # Header, Hero, Pathways, Catalog, Estimator, Modals
│   │   ├── lib/             # API client, JWT auth, Persian formatters, WhatsApp link builder
│   │   └── types/           # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml       # PostgreSQL, Redis, Django, Next.js
├── nginx/                   # Reverse proxy (/api & /admin -> Django, / -> Next.js)
└── HONARE_BETON_SPEC.md     # This specification
```

### Deployment on ArvanCloud (ابر آروان)
- **Server:** ArvanCloud Linux VPS running Docker & Docker Compose behind Nginx + ArvanCloud CDN/SSL.
- **Database:** PostgreSQL 16 (persistent Docker volume).
- **Object Storage:** ArvanCloud S3 (`django-storages` + `boto3`) for product photos, project galleries, contractor portfolios, and CMS banners.

---

# PART 1: BACKEND SPECIFICATION (`./backend`)

## 1.1 Tech Stack
- **Language & Framework:** Python 3.12+, Django 5.x, Django REST Framework (DRF)
- **Database:** PostgreSQL 16 (`psycopg[binary]`)
- **Authentication:** `djangorestframework-simplejwt` (JWT Access + Refresh tokens)
- **API Docs:** `drf-spectacular` (OpenAPI 3 / Swagger UI at `/api/docs/`)
- **Filtering & Search:** `django-filter`, PostgreSQL `SearchVector`
- **Storage & Media:** `Pillow`, `django-storages`, `boto3` (ArvanCloud S3)

## 1.2 Authentication & User Roles
- **Registration:** `email` + `username` + `password` (+ `full_name`).
- **Login:** `username` OR `email` + `password`.
- **Future-Proofing:** Nullable `phone_number` and `is_phone_verified` fields included on `User` model for Phase 2 SMS OTP.
- **Roles (Simple & Clean):**
  1. `USER` (Default — can shop via WhatsApp, use the Cost Estimator, and submit Project Requests as an Employer).
  2. `ADMIN` (Eng. Sabouri / Staff — full access to Admin Panel, Products, Contractors, Project Leads, Estimator Rates, and CMS).

## 1.3 Database Models by App

### 1. `accounts`
- **`User` (extends `AbstractUser`):**
  - `email` (Unique, required)
  - `username` (Unique, required)
  - `full_name` (CharField)
  - `phone_number` (CharField, nullable — for contact/future OTP)
  - `company_name` (CharField, nullable — for corporate employers)
  - `role` (Choices: `USER`, `ADMIN`)

### 2. `catalog` (First-Party Storefront & KTM Nano)
- **`Category`:**
  - `name`, `slug`, `parent` (Self-FK, nullable), `icon`, `image`, `description`, `is_nano_category` (Boolean — highlights KTM Nano products), `display_order`, `is_active`.
- **`Unit`:**
  - `name` (e.g., `تن`, `کیلوگرم`, `کیسه ۵۰ کیلویی`, `متر مکعب`, `متر مربع`, `گالن / لیتر`, `عدد`), `symbol`.
- **`CategoryAttribute`:**
  - Defines dynamic technical specs per category (e.g., for Cement: `تیپ`, `مقاومت فشاری`; for Nano Coatings: `میزان پوشش‌دهی`, `نوع سطح`).
- **`Product`:**
  - `category` (FK -> `Category`)
  - `title`, `slug` (unique), `sku` (unique)
  - `short_description`, `full_description` (Rich HTML)
  - `specifications` (JSONField — key-value technical attributes)
  - `unit` (FK -> `Unit`)
  - `min_order_quantity` (DecimalField, default=1 — MOQ)
  - `price` (BigIntegerField — Toman, nullable if inquiry-only)
  - `discount_price` (BigIntegerField, nullable)
  - `is_call_for_price` (Boolean, default=False)
  - `is_nano_product` (Boolean, default=False — links to KTM Nano section)
  - `datasheet_pdf` (FileField, nullable — technical catalog/datasheet)
  - `stock_status` (Choices: `IN_STOCK`, `LOW_STOCK`, `OUT_OF_STOCK`, `CUSTOM_ORDER`)
  - `is_featured`, `is_active`, `created_at`, `updated_at`.
- **`ProductImage`:**
  - `product` (FK), `image`, `alt_text`, `is_primary`, `order`.

### 3. `orders` (Cart & WhatsApp Inquiry Checkout)
- **`PlatformSettings` (Singleton):**
  - `admin_whatsapp_number` (CharField — e.g., `989124820414`)
  - `admin_phone_number` (CharField — e.g., `02128423272`)
  - `whatsapp_order_template` (TextField)
  - `freight_disclaimer` (TextField — default: `"ارسال بار به صورت پس‌کرایه و با هماهنگی باربری انجام می‌شود. قیمت نهایی در واتساپ تایید می‌گردد."`)
- **`Cart` & `CartItem`:**
  - `Cart`: `user` (OneToOne -> `User`, nullable) or `session_key` (for guest carts before login/checkout).
  - `CartItem`: `cart` (FK), `product` (FK), `quantity` (validated `>= product.min_order_quantity`).
- **`Order`:**
  - `order_code` (Unique, e.g., `HB-1405-1024`)
  - `customer` (FK -> `User`, nullable if guest submits name + phone)
  - `customer_name`, `customer_phone`, `delivery_city`, `customer_note`
  - `status` (Choices: `PENDING_WHATSAPP`, `NEGOTIATING`, `CONFIRMED`, `DISPATCHED`, `COMPLETED`, `CANCELLED`)
  - `estimated_subtotal` (BigIntegerField)
  - `final_agreed_amount` (BigIntegerField, nullable)
  - `shipping_method` (Default: `PAY_ON_DELIVERY_FREIGHT` — پس‌کرایه)
  - `admin_note` (TextField)
  - `payment_gateway_ref` (CharField, nullable — reserved for future Zarinpal integration)
  - `created_at`, `updated_at`.
- **`OrderItem`:**
  - `order` (FK), `product` (FK), `product_title_snapshot`, `unit_snapshot`, `quantity`, `unit_price_snapshot`.

### 4. `contractors` (Admin-Curated Directory — No Self-Registration)
- **`ContractorSpecialty`:**
  - `name` (e.g., `اجرای نمای بتنی و اکسپوز`, `اجرای پوشش‌های نانو`, `اسکلت بتنی و قالب‌بندی`, `کف‌سازی صنعتی`, `بازسازی و مقاوم‌سازی`), `slug`, `icon`.
- **`Contractor`:**
  - Managed **exclusively by Main Admin (Eng. Sabouri)**:
  - `full_name` (or Team/Company Name), `slug` (unique)
  - `avatar`, `cover_image`
  - `specialties` (M2M -> `ContractorSpecialty`)
  - `experience_years` (IntegerField)
  - `completed_projects_count` (IntegerField)
  - `province`, `city`
  - `bio` (TextField — resume & background)
  - `internal_phone` (CharField — **hidden from public API**; only visible to Main Admin so leads route through Eng. Sabouri!)
  - `is_sabouri_team` (Boolean — highlights Eng. Sabouri's own execution team)
  - `is_featured`, `is_active`, `display_order`.
- **`ContractorPortfolio`:**
  - `contractor` (FK -> `Contractor`), `title`, `location`, `area_sqm`, `year`, `description`, `cover_image`.
- **`ContractorPortfolioImage`:**
  - `portfolio` (FK), `image`, `caption`.

### 5. `projects` (Employer Project Requests -> Admin Lead Inbox)
- **`ProjectRequest`:**
  - Submitted by Employers (`USER`) via form:
  - `request_code` (Unique, e.g., `PRJ-1405-088`)
  - `employer` (FK -> `User`, nullable for guest quick-inquiry with phone)
  - `contact_name`, `contact_phone`
  - `title` (e.g., `اجرای نمای بتنی ساختمان ۴ طبقه`)
  - `specialty` (FK -> `ContractorSpecialty`)
  - `preferred_contractor` (FK -> `Contractor`, nullable — if the employer clicked "درخواست اجرا" on a specific contractor's page or selected Eng. Sabouri)
  - `province`, `city`, `address`
  - `area_sqm` (DecimalField — متراژ بنا/کار)
  - `estimated_budget` (BigIntegerField, nullable)
  - `expected_start_date` (CharField / DateField, nullable)
  - `description` (TextField)
  - `status` (Choices: `NEW`, `REVIEWING`, `CONTACTED_EMPLOYER`, `ASSIGNED_TO_CONTRACTOR`, `IN_PROGRESS`, `COMPLETED`, `REJECTED`)
  - `assigned_contractor` (FK -> `Contractor`, nullable — set internally by Admin)
  - `admin_notes` (TextField — internal brokering notes)
  - `created_at`, `updated_at`.
- **`ProjectRequestAttachment`:**
  - `project_request` (FK), `file` (Images, PDFs, AutoCAD/ZIP plans), `uploaded_at`.

### 6. `estimator` (Cost & Material Calculator — "متره و برآورد")
- **`EstimatorConfig` (Admin-Configurable Rates):**
  - Allows Eng. Sabouri to update base construction rates per $m^2$ without touching code when market prices change:
  - `project_type` (Choices: `VILLA`, `APARTMENT`, `FACADE_CONCRETE`, `NANO_INSULATION`, `RENOVATION`)
  - `structure_type` (Choices: `CONCRETE`, `STEEL`, `MASONRY`, `NOT_APPLICABLE`)
  - `quality_tier` (Choices: `ECONOMIC`, `STANDARD`, `LUXURY`)
  - `market_base_cost_per_sqm` (BigIntegerField — Toman per $m^2$ in general market)
  - `honare_beton_cost_per_sqm` (BigIntegerField — Toman per $m^2$ when executed with Eng. Sabouri & Honare Beton)
  - `base_duration_days_per_100sqm` (IntegerField)
  - `material_ratios` (JSONField — e.g., estimated bags of cement, kg of nano coating, or stone powder per $m^2$, linked to `Product` IDs).

### 7. `cms` & `blog` (No-Code Site Management)
- **`SiteConfig` (Singleton):** Site name, logo, favicon, founder section (`درباره مهدی صبوری` text, photo, highlights), phone, WhatsApp, address, social links, footer text.
- **`HeroSection` (Singleton/List):** Main headline, subheadline, background image, primary/secondary CTA labels & links, 3 trust badges.
- **`PromoBanner`:** Dedicated banners such as the **KTM Nano** banner (`title`, `subtitle`, `bullet_points`, `cta_text`, `cta_link`, `image`, `is_active`).
- **`PortfolioProject` (Honare Beton's Own Executed Works):** `title`, `slug`, `client_name`, `location`, `area_sqm`, `execution_type`, `description`, `cover_image`, `materials_used` (M2M -> `Product`), `is_featured`.
- **`PortfolioProjectImage`:** Gallery images for Honare Beton's portfolio.
- **`FAQ`:** `question`, `answer`, `category`, `order`, `is_active`.
- **`BlogCategory` & `BlogPost`:** `title`, `slug`, `category`, `cover_image`, `excerpt`, `content` (Rich HTML), `meta_title`, `meta_description`, `is_published`, `published_at`.

## 1.4 Key REST API Endpoints

| Module | Endpoints | Access |
| :--- | :--- | :--- |
| **Auth** | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/refresh/`, `GET/PATCH /api/auth/me/` | Public / Auth |
| **Catalog** | `GET /api/products/`, `GET /api/products/{slug}/`, `GET /api/categories/`, `GET /api/nano-products/` | Public |
| **Cart & Orders** | `GET /api/cart/`, `POST /api/cart/items/`, `PATCH/DELETE /api/cart/items/{id}/`, `POST /api/orders/whatsapp-checkout/`, `GET /api/orders/my/` | Public (Session) / Auth |
| **Estimator** | `GET /api/estimator/options/`, `POST /api/estimator/calculate/` | Public |
| **Contractors** | `GET /api/contractors/`, `GET /api/contractors/{slug}/`, `GET /api/specialties/` | Public (Phone hidden) |
| **Projects** | `POST /api/projects/requests/`, `GET /api/projects/my-requests/` | Auth (or Guest w/ Phone) |
| **CMS & Blog** | `GET /api/cms/home/`, `GET /api/cms/portfolio/`, `GET /api/cms/faqs/`, `GET /api/blog/posts/`, `GET /api/blog/posts/{slug}/` | Public |
| **Admin Panel** | `CRUD /api/admin/products/`, `CRUD /api/admin/orders/`, `CRUD /api/admin/contractors/`, `CRUD /api/admin/project-requests/`, `CRUD /api/admin/estimator-configs/`, `CRUD /api/admin/cms/*`, `CRUD /api/admin/blog/*` | `ADMIN` only |

---

# PART 2: FRONTEND SPECIFICATION (`./frontend`)

## 2.1 Tech Stack
- **Framework:** **Next.js 15+ (App Router)** with **TypeScript**
- **Styling:** **Tailwind CSS v4** (`dir="rtl"` native layout)
- **UI Components:** **shadcn/ui** + **Lucide React** icons
- **Data Fetching:** **TanStack Query (React Query)**
- **State Management:** **Zustand** (Cart drawer & Estimator state)
- **Forms & Validation:** **React Hook Form** + **Zod**
- **Rich Text Editor (Admin CMS & Blog):** **Tiptap** (RTL enabled)

## 2.2 Typography & Localization (Strictly Persian RTL)
- **HTML Root:** `<html lang="fa" dir="rtl">`
- **Local Font:** **IRANYekan** (`.woff2` files located in `./frontend/public/fonts/iranyekan/`) loaded via `next/font/local` (`300`, `400`, `500`, `700`, `800`).
- **Formatting:** Persian numerals (`۰-۹`), Toman currency (`تومان`), and Jalali/Shamsi dates (`۱۴۰۵/۰۹/۱۹`).

## 2.3 Design System & Color Palette (Extracted from Approved Mockup)

The UI mockup uses a sophisticated **Architectural Petrol-Teal & Slate** palette paired with warm concrete surfaces and crisp white cards:

| Role | Name | Hex Code | Usage |
| :--- | :--- | :--- | :--- |
| **Primary Brand** | Deep Architectural Teal | `#1B4965` | Primary buttons (`ثبت درخواست پروژه`), active badges, section accents |
| **Primary Dark** | Midnight Petrol Slate | `#0F293A` | Top Navigation Bar, KTM Nano banner, Founder/Footer dark section |
| **Secondary Accent** | Construction Gold / Amber | `#D97706` / `#F59E0B` | Highlights, Eng. Sabouri recommended badge, discount tags |
| **WhatsApp Action** | WhatsApp Green | `#16A34A` | `تکمیل و ارسال سفارش به واتساپ` checkout CTA |
| **Page Background** | Warm Architectural Gray | `#F4F6F8` | Main canvas background |
| **Surface / Cards** | Pure White | `#FFFFFF` | Pathway cards, Product category cards, Estimator box |
| **Subtle Surface** | Soft Concrete Tint | `#E2E8F0` | Card borders, step connectors, table headers |
| **Text Primary** | Charcoal Slate | `#1E293B` | Headings and primary body copy |
| **Text Muted** | Cool Concrete Gray | `#64748B` | Subtitles, unit labels, metadata |

## 2.4 Frontend Pages & Interactive Modules

### 1. Homepage (`/`)
- Renders all 8 visual sections from the mockup dynamically via `/api/cms/home/`:
  - Hero with dual CTAs (`ثبت درخواست پروژه` & `استعلام محصول / متره`)
  - 3 Core Pathway Cards (`کارفرما: ثبت پروژه`, `مجریان و استادکاران`, `تأمین مصالح و فروشگاه`)
  - `نانو KTM` dark promotional card
  - 6-item `کاتالوگ محصولات` category grid
  - `هنر بتن` executed projects showcase
  - 5-step horizontal collaboration timeline (`فرآیند همکاری در هنربتن`)
  - `درباره مهدی صبوری` founder & trust banner + footer.

### 2. Cost & Material Estimator (`/metre` — "متره و برآورد هزینه ساخت")
- Inspired by `sivanland.com/metre`:
  - **Step 1 (Inputs):** Project Type (ویلایی / آپارتمان / اجرای نما / پوشش نانو / بازسازی), Area ($m^2$ slider + numeric input), Floors, Structure Type, Quality Tier.
  - **Step 2 (Instant Results Dashboard):**
    - **Comparison Card 1:** Estimated General Market Cost (`برآورد هزینه در بازار آزاد`) + Estimated Timeline.
    - **Comparison Card 2 (Highlighted):** **Execution with Eng. Mehdi Sabouri & Honare Beton (`اجرا با مهندس صبوری و تیم هنربتن`)** — shows optimized cost, material guarantee, and 1-click button: **"درخواست اجرا با مهندس صبوری"** (pre-fills the Employer Project Request form with all estimator specs!).
    - **Estimated Materials List:** Auto-calculated quantities of Honare Beton products needed (e.g., bags of cement, gallons of KTM Nano) with 1-click **"افزودن مصالح برآورد شده به سبد خرید"**.

### 3. Storefront & Product Pages (`/products`, `/products/[slug]`, `/nano`)
- **Catalog (`/products`):** Filter by Category (including the 6 main categories), KTM Nano toggle, Price Range, Stock Status.
- **Product Detail (`/products/[slug]`):**
  - Gallery, technical specs table, downloadable PDF datasheet, MOQ-enforced quantity selector (`حداقل سفارش: X تن/کیسه`), freight notice (`ارسال به صورت پس‌کرایه و هماهنگی باربری`), and **Add to Cart**.
- **Dedicated KTM Nano Page (`/nano`):** Technical overview of nano construction coatings/additives + filtered Nano catalog + direct WhatsApp consultation button.

### 4. Cart & WhatsApp Checkout (`/cart`)
- Reviews selected Honare Beton items, quantities, and estimated subtotal.
- Displays freight & price-fluctuation notice (`قیمت نهایی و کرایه حمل در واتساپ توسط کارشناسان هنربتن تایید می‌شود`).
- **Checkout Action:** Submits `POST /api/orders/whatsapp-checkout/`, generates `order_code`, and redirects to `https://wa.me/989124820414?text=...` with a clean Persian summary of the order and product links.

### 5. Vetted Contractors Directory (`/contractors` & `/contractors/[slug]`)
- **Directory (`/contractors`):** Filter by Specialty (`نما`, `بتن اکسپوز`, `نانو`, `سفت‌کاری`, etc.) and City. Highlights **تیم اجرایی مهندس صبوری** at the top.
- **Contractor Profile (`/contractors/[slug]`):** Displays bio, years of experience, completed projects count, specialties, and portfolio photo gallery. **No direct contractor phone number is exposed**—instead, a prominent **"درخواست اجرای پروژه با این مجری"** button submits a Project Request directly to Eng. Sabouri's Admin Inbox with `preferred_contractor` pre-selected.

### 6. Employer Project Request Form (`/projects/new`) & User Dashboard (`/dashboard`)
- **Project Request Form:** Clean multi-step or structured form (Project Title, Specialty, Area $m^2$, City/Location, Budget, Description, File Upload for plans/photos).
- **User Dashboard (`/dashboard`):**
  - `پروژه‌های من` (Track submitted project requests & status updates from Admin)
  - `سفارش‌های من` (View past WhatsApp product orders)
  - `اطلاعات حساب` (Edit profile & password).

### 7. Honare Beton Portfolio (`/portfolio` & `/portfolio/[slug]`), Blog (`/blog`), FAQ (`/faq`), About & Contact (`/about`, `/contact`)
- Full SEO metadata (`generateMetadata`), JSON-LD structured data, and responsive RTL layouts.

### 8. Super Admin & CMS Panel (`/admin-panel/*`)
Accessible only to `ADMIN` (Eng. Sabouri):
- **Dashboard:** KPIs (New Project Requests, WhatsApp Orders, Active Products, Curated Contractors).
- **Project Leads Inbox (`درخواست‌های پروژه کارفرمایان`):** View all incoming employer requests, download attached plans, update status, and assign internally to a contractor.
- **Contractors Manager (`مدیریت پیمانکاران`):** Manually add/edit contractors, store their private phone numbers internally, and upload their portfolios.
- **Storefront Manager:** Manage Categories, Products, KTM Nano items, Units, MOQ, Discounts, and WhatsApp Orders.
- **Estimator Manager (`تنظیمات متره و برآورد`):** Update per-$m^2$ market rates, Honare Beton rates, and material consumption formulas anytime.
- **No-Code CMS & Blog:** Edit Hero text/images, KTM Nano banner, Founder bio, Honare Beton Portfolio, FAQs, and SEO Blog articles.

---

## 4. Development Phases (Budget-Optimized)

1. **Phase 1 — Core Infrastructure & Storefront:** Monorepo setup, Django models + DRF APIs, Next.js RTL + local `IRANYekan` theme matching the mockup, Product Catalog, KTM Nano page, and WhatsApp Cart Checkout.
2. **Phase 2 — Cost Estimator & Project/Contractor System:** Interactive `متره و برآورد` calculator, Employer Project Request workflow, and Admin-curated Contractors directory & portfolios.
3. **Phase 3 — Admin Panel, CMS & Blog:** Full custom Admin Dashboard, No-Code CMS editors, Portfolio manager, FAQ, and SEO Blog.
4. **Phase 4 — ArvanCloud Deployment:** Docker Compose production build, ArvanCloud S3 media storage, Nginx + SSL configuration, and SEO sitemap submission.