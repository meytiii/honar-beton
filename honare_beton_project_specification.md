# Honare Beton (هنربتن) — Master Project Specification

## 1. Project Overview & Business Model

**Honare Beton (هنربتن)** is a Persian (RTL) B2B/B2C e-commerce and multi-vendor marketplace platform for construction materials in Iran.

### Core Business Pillars
1. **First-Party Storefront (Main Admin):** Honare Beton sells its own catalog of construction materials directly to customers, with full control over products, categories, pricing, discounts, custom selling units, and Minimum Order Quantities (MOQ).
2. **Multi-Vendor Marketplace (Paid Vendor Profiles):** Third-party construction material suppliers/factories contact the Main Admin offline (via WhatsApp or phone), negotiate, and pay a **one-time onboarding fee** based on **tiered plans** (e.g., Basic, Pro, Featured). Once paid, the Main Admin creates and activates the vendor's profile. Vendors receive their own **Vendor Dashboard** to customize their storefront page, manage their products, and track orders/commissions.
3. **WhatsApp-Coordinated Checkout (Phase 1) & Commission Model:**
   - Because there is **no online payment gateway (درگاه پرداخت)** in Phase 1, customers add items to a cart and generate a **WhatsApp Order Inquiry**.
   - **Single-Vendor Cart Rule:** A shopping cart can only contain products from **one seller at a time** (either exclusively Honare Beton or exclusively a single third-party vendor).
   - **WhatsApp Handoff:** Clicking "Finalize Order via WhatsApp" creates an `Order` record in the database (with status `PENDING_WHATSAPP`) and redirects the customer to the Main Admin's WhatsApp with a pre-filled message containing the Order ID, product links, quantities, units, and estimated total.
   - **Commission Tracking:** A **fixed global commission percentage** (configurable by the Main Admin) is calculated and logged on every vendor order so the Main Admin can track and settle commissions offline.
4. **Construction Domain Rules:**
   - **Custom Units & MOQ:** Products support construction-specific units (Ton, Kg, Bag/کیسه, Cubic Meter/متر مکعب, Square Meter/متر مربع, Pallet/پالت, Piece/عدد) and Minimum Order Quantities.
   - **Dynamic Price Disclaimer:** Since construction prices fluctuate, the cart and checkout clearly note that final pricing is confirmed by the Main Admin on WhatsApp.
   - **Heavy Freight (پس‌کرایه / هماهنگی باربری):** Shipping is not auto-calculated; checkout explicitly specifies "Pay on Delivery / Freight Coordination" (پس‌کرایه و هماهنگی باربری).
5. **No-Code CMS & Content Modules:** The Main Admin can edit homepage hero sections, banners, headings, About Us, Contact info, **Blog/Articles** (for SEO), **FAQ Manager**, and **Project Gallery / Portfolio** without writing code.

---

## 2. Monorepo Structure & Deployment (ArvanCloud)

The entire project lives in a single Git monorepo:

```text
honare-beton/
├── backend/                 # Django + DRF Backend
│   ├── config/              # Settings (base, dev, prod), urls, wsgi, asgi
│   ├── apps/                # Modular Django apps (accounts, catalog, vendors, orders, cms, blog)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # Next.js (App Router) + TypeScript + Tailwind CSS
│   ├── public/
│   │   └── fonts/           # Locally hosted IRANYekan (.woff2) files
│   ├── src/
│   │   ├── app/             # Next.js App Router pages
│   │   ├── components/      # Reusable UI, layout, storefront, dashboard components
│   │   ├── lib/             # API client, auth helpers, WhatsApp link builder
│   │   └── types/           # TypeScript interfaces
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml       # Local development & production orchestration
├── nginx/                   # Reverse proxy config (routes /api & /admin to Django, / to Next.js)
└── HONARE_BETON_SPEC.md     # This specification file
```

### Deployment Target: ArvanCloud (ابر آروان)
- **Compute:** ArvanCloud Cloud Server (Ubuntu 22.04/24.04) running Docker & Docker Compose, behind Nginx + ArvanCloud CDN/SSL.
- **Database:** PostgreSQL 16 (containerized with persistent volume or managed DB).
- **Media Storage:** **ArvanCloud Object Storage (S3-compatible)** using `django-storages` + `boto3` for all product images, vendor logos, CMS banners, and portfolio photos.
- **Cache:** Redis (for API caching, rate limiting, and future OTP/Celery queues).

---

# PART 1: BACKEND SPECIFICATION (`./backend`)

## 1.1 Tech Stack & Libraries
- **Framework:** Python 3.12+, Django 5.x, Django REST Framework (DRF)
- **Database:** PostgreSQL 16 (`psycopg[binary]`)
- **Authentication:** `djangorestframework-simplejwt` (JWT Access & Refresh tokens via HTTP-only cookies or Authorization header)
- **API Documentation:** `drf-spectacular` (Auto-generated OpenAPI 3 / Swagger UI at `/api/docs/`)
- **Filtering & Search:** `django-filter`, PostgreSQL Full-Text Search
- **Media & Images:** `Pillow`, `django-storages`, `boto3` (ArvanCloud S3)
- **CORS:** `django-cors-headers`
- **Admin Enhancement (Optional):** `django-unfold` (modern RTL-friendly Django Admin fallback alongside the custom frontend Admin Panel)

## 1.2 Authentication & Role-Based Access Control (RBAC)

### Phase 1 Auth Flow
- **Registration:** `email` + `username` + `password` (+ `full_name`).
- **Login:** `username` OR `email` + `password`.
- **Future-Proofing (Phase 2):** Include nullable `phone_number` (unique when set) and `is_phone_verified` fields on the Custom User model so SMS OTP (e.g., Kavenegar/Melipayamak) can be added later without breaking migrations.

### User Roles
1. `CUSTOMER`: Default role. Can browse, manage cart, place WhatsApp orders, view order history, and post reviews/comments.
2. `VENDOR`: Assigned by the Main Admin when onboarding a paid supplier. Can access `/api/vendor/*` endpoints to edit their own `VendorProfile` and manage their own `Product` catalog.
3. `ADMIN` (Superuser / Staff): Full access to `/api/admin/*`, CMS management, vendor onboarding/plan assignment, global commission settings, and order status/commission reconciliation.

## 1.3 Database Schema & Django Apps

### App 1: `accounts`
- **`User` (extends `AbstractUser`):**
  - `email` (Unique, required)
  - `username` (Unique, required)
  - `full_name` (CharField)
  - `phone_number` (CharField, nullable, unique, for future OTP)
  - `is_phone_verified` (Boolean, default=False)
  - `role` (Choices: `CUSTOMER`, `VENDOR`, `ADMIN`)
  - `avatar` (ImageField, nullable)

### App 2: `vendors`
- **`VendorPlan`:**
  - `name` (e.g., "برنزی", "نقره‌ای", "طلایی / ویژه")
  - `slug`, `description`, `features` (JSONField list of strings)
  - `one_time_price` (BigIntegerField — Toman)
  - `max_products` (IntegerField, nullable for unlimited)
  - `is_featured_on_home` (Boolean)
  - `priority_order` (IntegerField)
- **`VendorProfile`:**
  - `user` (OneToOneField -> `User`)
  - `store_name` (CharField, unique)
  - `slug` (SlugField, unique — used for `/vendors/{slug}`)
  - `logo`, `banner` (ImageField)
  - `description` (TextField)
  - `province`, `city`, `address` (CharField)
  - `contact_phone`, `whatsapp_number` (CharField)
  - `plan` (ForeignKey -> `VendorPlan`)
  - `is_verified` (Boolean — shows verified badge)
  - `is_active` (Boolean — controlled by Main Admin)
  - `onboarded_at` (DateTimeField)
  - `payment_notes` (TextField — Admin's offline payment/negotiation notes)

### App 3: `catalog`
- **`Category`:**
  - `name`, `slug`, `parent` (Self-referential FK for nested categories), `icon`/`image`, `description`, `is_active`, `display_order`
- **`Unit`:**
  - `name` (e.g., "تن", "کیلوگرم", "کیسه ۵۰ کیلویی", "متر مکعب", "متر مربع", "پالت", "عدد")
  - `symbol` (e.g., "ton", "kg", "m³")
- **`Product`:**
  - `vendor` (ForeignKey -> `VendorProfile`, **nullable**: `NULL` means the product belongs directly to **Honare Beton / Main Admin**)
  - `category` (ForeignKey -> `Category`)
  - `title`, `slug` (unique)
  - `sku` (CharField, unique)
  - `short_description`, `full_description` (Rich text / HTML)
  - `specifications` (JSONField — e.g., `{"عیار": "400", "وزن": "50 کیلوگرم", "استاندارد": "ISIRI"}`)
  - `unit` (ForeignKey -> `Unit`)
  - `min_order_quantity` (DecimalField, default=1 — MOQ)
  - `price` (BigIntegerField — Toman; nullable if "Call for Price" only)
  - `discount_price` (BigIntegerField, nullable)
  - `is_call_for_price` (Boolean, default=False)
  - `stock_status` (Choices: `IN_STOCK`, `LOW_STOCK`, `OUT_OF_STOCK`, `PRE_ORDER`)
  - `is_active` (Boolean), `is_featured` (Boolean)
  - `created_at`, `updated_at`
- **`ProductImage`:**
  - `product` (FK -> `Product`), `image` (ImageField), `alt_text`, `is_primary` (Boolean), `order` (Integer)

### App 4: `orders`
- **`PlatformSettings` (Singleton Model):**
  - `global_commission_rate` (DecimalField, e.g., `5.00` for 5%)
  - `admin_whatsapp_number` (CharField — e.g., `989123456789`)
  - `whatsapp_message_template` (TextField)
  - `freight_disclaimer_text` (TextField — e.g., "هزینه حمل و نقل به صورت پس‌کرایه و با هماهنگی باربری محاسبه می‌گردد.")
- **`Cart` & `CartItem`:**
  - `Cart`: `user` (OneToOneField -> `User`, or `session_key` for guests), `vendor` (FK -> `VendorProfile`, nullable — tracks the active seller of the cart).
  - **Strict Validation Rule:** When adding a `Product` to `Cart`:
    - If cart is empty, set `cart.vendor = product.vendor` (which is `None` for Honare Beton).
    - If cart is non-empty and `product.vendor != cart.vendor`, return `400 Bad Request` with a clear error code (`MIXED_VENDOR_CART`) prompting the frontend to ask the user if they want to clear the current cart to switch sellers.
  - `CartItem`: `cart`, `product`, `quantity` (must be `>= product.min_order_quantity`).
- **`Order`:**
  - `order_code` (Unique short code, e.g., `HB-1405-0042`)
  - `customer` (FK -> `User`, nullable for guest inquiries if allowed, or required)
  - `vendor` (FK -> `VendorProfile`, nullable — `None` = Honare Beton direct sale)
  - `status` (Choices: `PENDING_WHATSAPP`, `NEGOTIATING`, `CONFIRMED`, `DISPATCHED`, `COMPLETED`, `CANCELLED`)
  - `estimated_subtotal` (BigIntegerField)
  - `final_agreed_amount` (BigIntegerField, nullable — entered by Admin after WhatsApp negotiation)
  - `commission_rate_snapshot` (DecimalField — copied from `PlatformSettings` at order creation)
  - `commission_amount` (BigIntegerField — auto-calculated on `final_agreed_amount` for vendor orders)
  - `commission_settled` (Boolean, default=False)
  - `shipping_method` (Default: `FREIGHT_PAY_ON_DELIVERY` — پس‌کرایه / هماهنگی باربری)
  - `customer_note`, `admin_internal_note` (TextField)
  - `payment_gateway_ref` (CharField, nullable — reserved for Phase 2 Zarinpal/Zibal integration)
  - `created_at`, `updated_at`
- **`OrderItem`:**
  - `order` (FK -> `Order`), `product` (FK -> `Product`), `product_title_snapshot`, `unit_name_snapshot`, `quantity`, `unit_price_snapshot`

### App 5: `cms` (No-Code Content Management)
- **`SiteConfig` (Singleton):** Site title, meta description, logo, favicon, footer text, phone, email, address, working hours, social links (WhatsApp, Instagram, Telegram, LinkedIn), eNamad/trust badge HTML snippets.
- **`PageSection`:** Key-value / structured blocks for homepage & static pages (`hero_section`, `about_us`, `why_honare_beton`, `vendor_cta_banner`, `contact_page`). Contains `key`, `title`, `subtitle`, `body_html`, `image`, `cta_text`, `cta_link`, `extra_data` (JSONField), `is_active`.
- **`HeroBanner`:** Slider/banner items (`title`, `subtitle`, `desktop_image`, `mobile_image`, `link_url`, `order`, `is_active`).
- **`FAQ`:** `question`, `answer`, `category` (e.g., "خرید و سفارش", "فروشندگان", "ارسال و باربری"), `order`, `is_active`.
- **`ProjectPortfolio`:** `title`, `slug`, `client_name`, `location`, `completion_date`, `summary`, `description`, `cover_image`, `materials_used` (M2M -> `Product`), `is_featured`.
- **`ProjectImage`:** Gallery images for each `ProjectPortfolio`.

### App 6: `blog`
- **`BlogCategory`:** `name`, `slug`
- **`BlogPost`:** `title`, `slug`, `author` (FK -> `User`), `category`, `cover_image`, `excerpt`, `content` (Rich HTML/Markdown), `meta_title`, `meta_description`, `tags`, `is_published`, `published_at`, `views_count`.

## 1.4 Core REST API Endpoints

| Domain | Endpoints | Access |
| :--- | :--- | :--- |
| **Auth** | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/refresh/`, `GET/PATCH /api/auth/me/` | Public / Auth |
| **Catalog** | `GET /api/products/`, `GET /api/products/{slug}/`, `GET /api/categories/`, `GET /api/units/` | Public |
| **Vendors** | `GET /api/vendors/`, `GET /api/vendors/{slug}/`, `GET /api/vendor-plans/` | Public |
| **Cart & Orders** | `GET /api/cart/`, `POST /api/cart/items/`, `PATCH/DELETE /api/cart/items/{id}/`, `POST /api/cart/clear/`, `POST /api/orders/whatsapp-checkout/`, `GET /api/orders/my/` | Auth |
| **CMS & Blog** | `GET /api/cms/config/`, `GET /api/cms/sections/`, `GET /api/cms/banners/`, `GET /api/cms/faqs/`, `GET /api/cms/projects/`, `GET /api/blog/posts/`, `GET /api/blog/posts/{slug}/` | Public |
| **Vendor Panel** | `GET/PATCH /api/vendor/profile/`, `CRUD /api/vendor/products/`, `GET /api/vendor/orders/`, `GET /api/vendor/stats/` | `VENDOR` only |
| **Admin & CMS Panel** | `CRUD /api/admin/products/`, `CRUD /api/admin/vendors/`, `CRUD /api/admin/vendor-plans/`, `CRUD /api/admin/orders/`, `PATCH /api/admin/settings/`, `CRUD /api/admin/cms/*`, `CRUD /api/admin/blog/*` | `ADMIN` only |

---

# PART 2: FRONTEND SPECIFICATION (`./frontend`)

## 2.1 Recommended Tech Stack
- **Framework:** **Next.js 15+ (App Router)** with **TypeScript**
  - *Why Next.js?* Essential for **SEO** (SSR/ISR for product pages, vendor pages, and Persian blog articles), fast initial loads on Iranian networks, and clean separation of public storefront vs. authenticated dashboards.
- **Styling:** **Tailwind CSS v4** with full **RTL (`dir="rtl"`)** support.
- **UI Components:** **shadcn/ui** (built on Radix UI primitives — accessible, customizable, RTL-compatible) + **Lucide React** icons.
- **State & Data Fetching:** **TanStack Query (React Query)** for server state + **Zustand** for lightweight UI/Cart state.
- **Forms & Validation:** **React Hook Form** + **Zod**.
- **Rich Text Editor (for Admin CMS & Blog):** **Tiptap** (with RTL direction support).

## 2.2 Typography & Localization (Strictly Persian RTL)
- **Direction:** `<html lang="fa" dir="rtl">` globally.
- **Font:** Local **IRANYekan** (`.woff2` files stored in `./frontend/public/fonts/iranyekan/` and loaded via `next/font/local` for zero layout shift and zero external CDN dependency).
  - Weights: Light (`300`), Regular (`400`), Medium (`500`), Bold (`700`), ExtraBold (`800`).
- **Numbers & Currency:** Format all prices with Persian digits and thousand separators (e.g., `۱۲,۵۰۰,۰۰۰ تومان`). Use `fa-IR` locale and Jalali (Shamsi) dates (via `dayjs` + `jalaliday` or `Intl.DateTimeFormat('fa-IR')`).

## 2.3 Design System, Theme & Color Palette
Inspired by modern B2B Iranian construction platforms (`toseesakhteman.com`) and industrial concrete aesthetics: clean, high-trust, structured card grids, generous whitespace, and clear visual hierarchy.

### Color Palette (Light Mode Primary)
| Role | Name | Hex Code | Usage |
| :--- | :--- | :--- | :--- |
| **Primary Brand** | Industrial Slate Navy | `#1E293B` | Headers, primary buttons, footer, strong headings |
| **Secondary / Concrete** | Architectural Concrete | `#475569` | Secondary text, borders, subheadings, icons |
| **Accent / CTA** | Construction Amber | `#F59E0B` | Primary CTAs, "Verified Vendor" badges, highlights, discounts |
| **Accent Hover** | Deep Amber | `#D97706` | Hover state for primary CTAs |
| **WhatsApp Action** | WhatsApp Green | `#16A34A` | "ثبت سفارش در واتساپ" (WhatsApp Checkout) button |
| **Background (Page)** | Crisp Off-White | `#F8FAFC` | Main page background |
| **Surface (Cards)** | Pure White | `#FFFFFF` | Product cards, vendor cards, dashboard widgets |
| **Border / Divider** | Concrete Mist | `#E2E8F0` | Card borders, table dividers, input outlines |
| **Text Primary** | Charcoal Ink | `#0F172A` | Body copy and titles |
| **Text Muted** | Cool Gray | `#64748B` | Captions, metadata, placeholders |
| **Semantic** | Success / Warning / Error | `#10B981` / `#F59E0B` / `#EF4444` | Stock status, MOQ alerts, form validation |

### UI/UX Principles
- **Structured B2B Cards:** Clean white cards with `1px solid #E2E8F0`, `rounded-xl`, subtle hover elevation, clear unit & MOQ badges (e.g., `حداقل سفارش: ۵ تن`).
- **Mobile-First Responsive:** Sticky bottom bar on mobile product pages showing price + "افزودن به سبد خرید" (Add to Cart).

## 2.4 Page-by-Page Architecture

### A. Public Storefront & Content Pages
1. **Homepage (`/`):** (All text/banners powered by CMS API)
   - Sticky Header: Logo, Mega-menu of Material Categories, Search Bar, Cart Icon (with item count), Login/Dashboard button.
   - Hero Section: Value proposition, CTA buttons ("مشاهده محصولات", "ثبت‌نام فروشندگان").
   - Category Grid: Quick-access cards for Cement, Concrete, Steel, Blocks, Insulation, etc.
   - Featured Honare Beton Products Carousel.
   - **Active Verified Vendors / Factories Grid** (inspired by `toseesakhteman.com` — logo, city/province, verified badge, link to vendor page).
   - **Vendor Onboarding & Plans Section:** Displays the tiered one-time plans + direct WhatsApp button to negotiate with Main Admin.
   - **Project Gallery / Portfolio Showcase:** Highlighted construction projects supplied by Honare Beton.
   - **Latest Blog Articles** (3–4 cards for SEO & industry authority).
   - **FAQ Accordion** (collapsible common questions).
   - **Rich Footer:** About snippet, quick links, contact info, working hours, social links, trust badges.
2. **Product Catalog (`/products` & `/categories/[slug]`):**
   - Sidebar filters: Category, Seller (Honare Beton vs. Specific Vendor), Price Range, Unit Type, Stock Status.
   - Sort by: Newest, Lowest Price, Highest Price, Featured.
3. **Product Detail Page (`/products/[slug]`):**
   - Image gallery with zoom.
   - Seller badge (Honare Beton Official OR Vendor Name + Link to Vendor Storefront).
   - Price per unit (or "استعلام قیمت") + Discount badge.
   - Quantity selector enforcing `min_order_quantity` (MOQ) with unit label.
   - Freight notice badge: *"ارسال به صورت پس‌کرایه و با هماهنگی باربری"*.
   - Technical specifications table, full description, related products.
4. **Vendors Directory (`/vendors`) & Vendor Storefront (`/vendors/[slug]`):**
   - Vendor banner, logo, verified badge, province/city, description, and a filtered grid of that vendor's products.
5. **Cart & WhatsApp Checkout (`/cart`):**
   - Displays active seller name (Honare Beton or specific Vendor).
   - List of items with MOQ-validated quantity controls.
   - Clear notice: *"قیمت نهایی و هزینه باربری (پس‌کرایه) پس از ارسال سفارش در واتساپ توسط کارشناسان هنربتن تایید می‌گردد."*
   - Primary green button: **"تکمیل و ارسال سفارش به واتساپ ادمین"**.
   - On click: calls `POST /api/orders/whatsapp-checkout/`, receives `order_code` and formatted WhatsApp URL (`https://wa.me/{admin_whatsapp}?text=...`), clears cart, shows Order Confirmation screen, and opens WhatsApp.
6. **Blog (`/blog` & `/blog/[slug]`):** SEO-optimized articles with `generateMetadata`, OpenGraph tags, and structured JSON-LD (`Article` schema).
7. **Project Gallery (`/projects` & `/projects/[slug]`):** Portfolio showcase with photo galleries and linked materials used.
8. **Static CMS Pages:** `/about`, `/contact`, `/faq`, `/become-a-vendor` (explains plans + WhatsApp contact).
9. **Auth Pages:** `/login`, `/register`.

### B. Vendor Panel (`/vendor-panel/*`)
Accessible only to authenticated users with role `VENDOR`:
- **Dashboard Overview:** Total products, total WhatsApp orders received, plan status & product limit usage.
- **My Store Profile:** Edit store name, logo, banner, description, address, contact info.
- **My Products:** Create, edit, delete products (with custom units, MOQ, specs, images). Enforces `max_products` limit from their assigned plan.
- **My Orders & Commissions:** Read-only table of orders placed for their products, showing order status, final agreed amount, and Honare Beton's commission.

### C. Super Admin & CMS Panel (`/admin-panel/*`)
Accessible only to authenticated users with role `ADMIN`:
- **Dashboard Overview:** Platform KPIs (total orders, Honare Beton sales vs. Vendor sales, pending commissions, active vendors).
- **Honare Beton Products & Categories:** Full CRUD for first-party products, categories, discounts, and selling units.
- **Vendor Management:**
  - Create/activate vendor accounts after offline payment, assign `VendorPlan`, toggle `is_verified` / `is_active`, log offline payment notes.
  - Manage Vendor Plans (tiers, prices, features).
- **Order & Commission Manager:**
  - View all WhatsApp orders (filter by Honare Beton vs. Vendor).
  - Update order status (`NEGOTIATING`, `CONFIRMED`, `COMPLETED`, etc.), enter `final_agreed_amount`, and mark vendor commissions as settled.
- **No-Code CMS Manager:**
  - **Site Settings:** Logo, contact info, Admin WhatsApp number, global commission percentage, freight disclaimer.
  - **Homepage & Page Sections:** Visual form to edit hero text, banners, About Us, and section headings.
  - **Blog Manager:** Create/edit/publish SEO articles with Tiptap rich text editor.
  - **FAQ Manager:** Add/edit/reorder FAQs.
  - **Project Gallery Manager:** Upload portfolio projects and galleries.

---

## 3. Implementation Roadmap (Recommended Phases)

1. **Phase 1 (Foundation):** Monorepo setup, Docker Compose (PostgreSQL + Redis), Django project & Custom User Auth, Next.js + Tailwind RTL + local `IRANYekan` font setup.
2. **Phase 2 (Core Marketplace):** Catalog (Categories, Units, MOQ, Products), Vendor Profiles & Plans, Single-Vendor Cart, and WhatsApp Checkout flow.
3. **Phase 3 (Panels & CMS):** Vendor Panel, Super Admin Panel, No-Code CMS, Blog, FAQ, and Project Gallery.
4. **Phase 4 (Deployment & SEO):** ArvanCloud S3 media integration, Nginx reverse proxy, SSR/SEO metadata & sitemaps, production launch.
5. **Phase 5 (Future Enhancements — Post-Launch):**
   - Iranian Payment Gateway integration (Zarinpal / Zibal).
   - Mobile Number + SMS OTP authentication (Kavenegar / Melipayamak).
   - Automated recurring vendor subscriptions.