# Software Requirements Specification (SRS)
## Project: Honar-e-Beton (هنر بتن) — Integrated Construction Materials & Services Platform
**Version:** 1.0 (Phase 1 Finalized)  
**Architecture Style:** API-First Modular Monolith  
**Target Consumers:** Frontend Engineering Team & Autonomous AI Coding Agents (Claude/Codex)

---

## 1. System Overview & Architectural Principles

### 1.1. Purpose
**Honar-e-Beton** is an integrated B2B/B2C e-commerce and construction service brokerage platform. Unlike standard retail e-commerce platforms, it operates on a **Quote-to-Contract & Brokered Bidding** model comprising three user-facing pillars backed by a single unified backend core and a custom Administrative Control Panel:
1. **Construction Materials Store:** Multi-level catalog, dynamic technical attributes, SKU variants, Excel bulk import/export, hybrid shopping cart (`FIXED` + `QUOTE` items), independent freight inquiry, standardized online contract generation, 5% online deposit payment, and manual ledger tracking for remaining offline payments (cash, checks, installments).
2. **Engineers & Contractors Brokerage:** Multi-level specialist directory with city coverage filtering, employer project request submission, and administrator-mediated bid management (no specialist portal in Phase 1).
3. **Honar-e-Beton Execution Team (Phase 1 Scope):** Portfolio and service showcase with a lead-generation inquiry form for turnkey execution requests.

### 1.2. Technical Stack & Infrastructure
* **Backend Framework:** Python 3.12+ / Django 5.x + Django REST Framework (DRF)
* **Database:** PostgreSQL 16+ (leveraging `JSONB` for dynamic specs, snapshots, and audit logs)
* **Cache & Message Broker:** Redis
* **Asynchronous Task Queue:** Celery (SMS notifications, Excel processing, quote expiration checks)
* **API Specification:** OpenAPI 3.1 (`drf-spectacular`)
* **File Storage:** S3-Compatible Object Storage (MinIO / ArvanCloud) with strict Public vs. Private (`Signed URL`) bucket separation
* **Deployment:** Docker, Docker Compose, Nginx, Gunicorn

### 1.3. Modular Monolith App Boundaries
The Django project must be structured into isolated domain apps under `/apps/`:
* `core`: Base models (UUID primary keys, timestamps, soft-delete), custom exceptions, permissions, audit logging, and dynamic system settings.
* `accounts`: OTP authentication, User profiles, Role-Based Access Control (RBAC) for admin staff.
* `catalog`: Multi-level categories, dynamic attribute schemas, products, SKU variants, and Excel import/export pipelines.
* `cart`: Hybrid shopping cart management, quantity rounding rules, and price drift validation.
* `quotes`: Product price inquiry workflow and independent shipping/freight cost inquiry workflow.
* `orders`: Order lifecycle, automated contract generation, 5% deposit gateway integration, manual payment ledger, and post-deposit order revision logs.
* `specialists`: Specialist categories, public profiles, city coverage, project requests, and admin-entered contractor bids.
* `cms`: Honar-e-Beton team portfolio, static pages, banners, and turnkey project lead requests.
* `notifications`: Unified notification engine (SMS provider abstraction + in-app notification center).

---

## 2. Global Business Rules & Cross-Cutting Concerns

1. **Currency & Taxation:**
   * All monetary values are stored and transmitted as `BIGINT` in **Iranian Toman** (no decimals).
   * VAT and taxes are pre-calculated by the administrator and included in the product/quote price. The system performs zero automatic tax calculations in Phase 1.
2. **Authentication & User Identity:**
   * Guests may browse public catalog, specialist profiles, and portfolio pages.
   * **Mandatory OTP Gate:** Any transactional action (adding to cart, requesting a quote, submitting a project request, checkout) requires phone number authentication via SMS OTP. Consequently, all transactional actors exist as verified `User` records.
3. **File Storage Security Policy:**
   * **Public Bucket:** Product images, category icons, specialist avatars, specialist portfolio media, Honar-e-Beton portfolio media.
   * **Private Bucket (15-minute Pre-Signed URLs):** Payment receipts, check scans, signed contract PDFs/snapshots, and employer project site photos/blueprints.
4. **Idempotency & Concurrency:**
   * Critical mutation endpoints (Order creation, Payment initiation, Quote submission, Contract acceptance) must enforce `Idempotency-Key` headers (cached in Redis for 24 hours) and database-level row locking (`select_for_update()`) during state transitions.
5. **Audit Logging:**
   * Every write operation performed via Admin APIs (price overrides, quote responses, manual payment entries, post-deposit order edits, status transitions) must write an immutable record to `AuditLog` capturing `actor_id`, `action`, `target_model`, `target_id`, `before_state`, `after_state`, and `ip_address`.

---

## 3. Database Schema & Entity-Relationship Design (ERD)

### 3.1. `accounts` & `core`
* **`User`**
  * `id`: UUID (PK)
  * `phone_number`: VARCHAR(15) (Unique, Indexed, E.164 format e.g. `+98912...`)
  * `full_name`: VARCHAR(150) (Nullable until profile completion)
  * `national_id`: VARCHAR(10) (Nullable, required before contract generation)
  * `company_name`: VARCHAR(150) (Nullable)
  * `is_active`: BOOLEAN (Default: True)
  * `is_staff`: BOOLEAN (Default: False)
  * `role`: FK to `AdminRole` (Nullable; null for regular customers)
  * `date_joined`: TIMESTAMP
* **`AdminRole`**
  * `id`: UUID (PK)
  * `name`: VARCHAR(100) (Unique, e.g., `SuperAdmin`, `SalesManager`, `OrderOperator`, `ContentManager`)
  * `permissions`: JSONB (List of granular permission codenames, e.g., `["quotes.respond", "orders.edit_post_deposit", "payments.record_manual"]`)
* **`SystemSetting`** (Singleton / Key-Value Config)
  * `default_quote_validity_hours`: INT (Default: 48)
  * `deposit_percentage`: DECIMAL(5,2) (Default: 5.00)
  * `max_active_specialist_requests_per_user`: INT (Default: 10)
  * `contract_template_html`: TEXT (Standard legal template with placeholders `{{customer_name}}`, `{{national_id}}`, `{{items_table}}`, `{{total_amount}}`, `{{deposit_amount}}`, `{{date}}`)
* **`AuditLog`**
  * `id`: UUID (PK), `actor`: FK(`User`), `action`: VARCHAR(100), `entity_type`: VARCHAR(100), `entity_id`: UUID, `changes`: JSONB, `created_at`: TIMESTAMP

### 3.2. `catalog` (Dynamic Specs & Variants)
* **`Category`** (Adjacency List / Materialized Path)
  * `id`: UUID (PK)
  * `parent`: FK(`self`, Nullable, `ON_DELETE=PROTECT`)
  * `name`: VARCHAR(150)
  * `slug`: VARCHAR(180) (Unique)
  * `path`: VARCHAR(500) (Indexed materialized path for fast subtree queries)
  * `sort_order`: INT
  * `is_active`: BOOLEAN
* **`CategoryAttribute`** (Dynamic Technical Specifications Schema)
  * `id`: UUID (PK)
  * `category`: FK(`Category`, `ON_DELETE=CASCADE`)
  * `name`: VARCHAR(100) (e.g., "مقاومت فشاری", "ابعاد", "جنس بدنه")
  * `code`: VARCHAR(100) (Slugified key used in JSONB & Excel headers)
  * `data_type`: ENUM(`TEXT`, `INTEGER`, `DECIMAL`, `SELECT`, `BOOLEAN`)
  * `options`: JSONB (Array of allowed strings if `data_type == SELECT`, else `null`)
  * `unit_label`: VARCHAR(30) (Nullable, e.g., "cm", "kg/m2")
  * `is_required`: BOOLEAN (Default: False)
  * `is_filterable`: BOOLEAN (Default: True)
  * *Constraint:* Unique `(category, code)`.
* **`Product`** (Parent Entity)
  * `id`: UUID (PK)
  * `category`: FK(`Category`, `ON_DELETE=PROTECT`)
  * `name`: VARCHAR(255)
  * `slug`: VARCHAR(280) (Unique)
  * `description`: TEXT
  * `specifications`: JSONB (Key-value map validated against `CategoryAttribute` rules of `category` and its ancestors)
  * `is_active`: BOOLEAN
  * `created_at`, `updated_at`: TIMESTAMP
* **`ProductMedia`**
  * `id`: UUID (PK), `product`: FK(`Product`), `file_key`: VARCHAR(500) (Public bucket), `is_primary`: BOOLEAN, `sort_order`: INT
* **`ProductVariant`** (Sellable SKU Unit)
  * *Rule:* Every product has at least one `ProductVariant`. If a product has no variants, a default variant (`is_default=True`) is created automatically.
  * `id`: UUID (PK)
  * `product`: FK(`Product`, `ON_DELETE=CASCADE`)
  * `sku`: VARCHAR(100) (Unique, Indexed — primary key for Excel upserts)
  * `variant_name`: VARCHAR(150) (e.g., "رنگ کروم", "ابعاد 60x60", or "پیش‌فرض")
  * `pricing_type`: ENUM(`FIXED`, `QUOTE`)
  * `fixed_price`: BIGINT (Nullable; required if `pricing_type == FIXED`, in Toman)
  * `sales_unit`: VARCHAR(50) (e.g., "کیسه", "کیلوگرم", "مترمربع", "عدد", "پالت")
  * `allow_decimal_quantity`: BOOLEAN (Default: False)
  * `package_step`: DECIMAL(10,3) (Default: `1.000`. E.g., `1.200` means quantities round up to multiples of `1.2`)
  * `min_order_quantity`: DECIMAL(10,3) (Nullable; optional MOQ)
  * `stock_quantity`: DECIMAL(12,3) (Nullable; `null` means unlimited/made-to-order)
  * `is_active`: BOOLEAN
* **`ImportJob`** (Excel Bulk Import Tracking)
  * `id`: UUID (PK), `uploaded_by`: FK(`User`), `category`: FK(`Category`), `file_key`: VARCHAR(500), `status`: ENUM(`PENDING`, `VALIDATING`, `PREVIEW_READY`, `PROCESSING`, `COMPLETED`, `FAILED`), `summary`: JSONB (`total_rows`, `valid_rows`, `error_rows`, `row_errors`), `created_at`: TIMESTAMP

### 3.3. `cart` & `quotes`
* **`Cart`**
  * `id`: UUID (PK), `user`: OneToOne(`User`), `updated_at`: TIMESTAMP
* **`CartItem`**
  * `id`: UUID (PK)
  * `cart`: FK(`Cart`, `ON_DELETE=CASCADE`)
  * `variant`: FK(`ProductVariant`)
  * `requested_quantity`: DECIMAL(10,3)
  * `effective_quantity`: DECIMAL(10,3) (Calculated via MOQ & `package_step` ceiling rounding)
  * `unit_price_snapshot`: BIGINT (Nullable; stores `fixed_price` at time of add/update to detect price drift)
  * `quote_item`: FK(`QuoteRequestItem`, Nullable; links an approved quote item into the cart)
  * *Constraint:* Unique `(cart, variant)` for `FIXED` items.
* **`QuoteRequest`**
  * `id`: UUID (PK)
  * `tracking_code`: VARCHAR(20) (Unique human-readable ID, e.g., `QR-10402`)
  * `user`: FK(`User`)
  * `status`: ENUM(`PENDING`, `PARTIALLY_ANSWERED`, `ANSWERED`, `CLOSED`, `EXPIRED`)
  * `customer_note`: TEXT (Nullable)
  * `created_at`: TIMESTAMP
* **`QuoteRequestItem`**
  * `id`: UUID (PK)
  * `quote_request`: FK(`QuoteRequest`, `ON_DELETE=CASCADE`)
  * `variant`: FK(`ProductVariant`)
  * `quantity`: DECIMAL(10,3)
  * `status`: ENUM(`PENDING`, `QUOTED`, `ACCEPTED`, `REJECTED`, `EXPIRED`)
  * `quoted_unit_price`: BIGINT (Nullable, Toman)
  * `admin_note`: TEXT (Nullable)
  * `quoted_by`: FK(`User`, Nullable)
  * `quoted_at`: TIMESTAMP (Nullable)
  * `expires_at`: TIMESTAMP (Nullable; set upon admin response using `validity_hours`)

### 3.4. `orders` (Orders, Shipping Inquiry, Contracts, Payments, Revisions)
* **`Order`**
  * `id`: UUID (PK)
  * `order_number`: VARCHAR(20) (Unique, e.g., `HB-2026-8812`)
  * `user`: FK(`User`)
  * `status`: ENUM(
      `AWAITING_SHIPPING_QUOTE`,
      `AWAITING_CONTRACT_ACCEPTANCE`,
      `AWAITING_DEPOSIT_PAYMENT`,
      `DEPOSIT_PAID_IN_PROGRESS`,
      `COMPLETED`,
      `CANCELLED`
    )
  * `shipping_method`: ENUM(`CUSTOMER_PICKUP`, `COMPANY_DELIVERY`)
  * `shipping_address`: JSONB (Province, City, Street, PostalCode, Coordinates, ReceiverName, ReceiverPhone)
  * `shipping_cost`: BIGINT (Default: 0; `0` for `CUSTOMER_PICKUP`, set by admin for `COMPANY_DELIVERY`)
  * `shipping_note`: TEXT (Nullable; truck type, delivery terms)
  * `items_subtotal`: BIGINT (Sum of `line_total` of all active `OrderItem`s)
  * `total_amount`: BIGINT (`items_subtotal + shipping_cost`)
  * `deposit_amount`: BIGINT (`ROUND(total_amount * deposit_percentage / 100)`)
  * `paid_amount`: BIGINT (Default: 0; sum of verified online + manual payments)
  * `remaining_balance`: BIGINT (`total_amount - paid_amount`)
  * `created_at`, `updated_at`: TIMESTAMP
* **`OrderItem`**
  * `id`: UUID (PK)
  * `order`: FK(`Order`, `ON_DELETE=CASCADE`)
  * `variant`: FK(`ProductVariant`)
  * `product_name_snapshot`: VARCHAR(255)
  * `variant_name_snapshot`: VARCHAR(150)
  * `sku_snapshot`: VARCHAR(100)
  * `sales_unit_snapshot`: VARCHAR(50)
  * `pricing_source`: ENUM(`FIXED`, `QUOTE`)
  * `source_quote_item`: FK(`QuoteRequestItem`, Nullable)
  * `quote_expires_at`: TIMESTAMP (Nullable; enforced before deposit payment)
  * `quantity`: DECIMAL(10,3)
  * `unit_price`: BIGINT
  * `line_total`: BIGINT (`ROUND(quantity * unit_price)`)
* **`OrderContract`**
  * `id`: UUID (PK)
  * `order`: OneToOne(`Order`)
  * `rendered_content_html`: TEXT (Immutable snapshot of the contract text accepted by the user)
  * `contract_total_snapshot`: BIGINT
  * `deposit_amount_snapshot`: BIGINT
  * `accepted_by`: FK(`User`)
  * `accepted_at`: TIMESTAMP
  * `acceptor_ip`: INET
  * `acceptor_user_agent`: TEXT
* **`OrderRevisionLog`** (Tracks Post-Deposit Admin Modifications)
  * `id`: UUID (PK)
  * `order`: FK(`Order`)
  * `edited_by`: FK(`User`)
  * `reason`: TEXT (Mandatory explanation of phone negotiation changes)
  * `previous_snapshot`: JSONB (Items, quantities, subtotal, total_amount before edit)
  * `new_snapshot`: JSONB (Items, quantities, subtotal, total_amount after edit)
  * `created_at`: TIMESTAMP
* **`Payment`**
  * `id`: UUID (PK)
  * `order`: FK(`Order`)
  * `payment_type`: ENUM(`ONLINE_DEPOSIT`, `MANUAL_CASH`, `MANUAL_BANK_TRANSFER`, `MANUAL_CHECK`, `MANUAL_INSTALLMENT`)
  * `status`: ENUM(`PENDING`, `VERIFIED`, `FAILED`, `BOUNCED`)
  * `amount`: BIGINT (Toman)
  * `gateway_name`: VARCHAR(50) (Nullable)
  * `gateway_authority`: VARCHAR(150) (Nullable, Unique)
  * `reference_number`: VARCHAR(150) (Nullable; gateway ref_id, bank trace code, or check serial)
  * `check_due_date`: DATE (Nullable; applicable when `payment_type == MANUAL_CHECK`)
  * `attachment_key`: VARCHAR(500) (Nullable; Private bucket key for receipt/check image)
  * `recorded_by`: FK(`User`, Nullable; set for manual admin entries)
  * `notes`: TEXT (Nullable)
  * `paid_at`: TIMESTAMP (Nullable)
  * `created_at`: TIMESTAMP

### 3.5. `specialists` & `cms`
* **`SpecialistCategory`**
  * `id`: UUID (PK), `parent`: FK(`self`, Nullable), `name`: VARCHAR(150), `slug`: VARCHAR(180), `path`: VARCHAR(500), `sort_order`: INT
* **`Specialist`**
  * `id`: UUID (PK)
  * `full_name`: VARCHAR(150)
  * `slug`: VARCHAR(180) (Unique)
  * `specialist_type`: ENUM(`ENGINEER`, `CONTRACTOR`)
  * `categories`: M2M(`SpecialistCategory`)
  * `operating_cities`: JSONB (Array of standardized Province/City IDs/names, e.g., `["تهران", "کرج"]`)
  * `bio`: TEXT
  * `experience_years`: INT
  * `resume_summary`: TEXT
  * `avatar_key`: VARCHAR(500) (Public bucket)
  * `internal_phone`: VARCHAR(15) (**Never exposed in Public/Customer APIs**; visible only to Admin staff)
  * `is_active`: BOOLEAN
* **`SpecialistPortfolioItem`**
  * `id`: UUID (PK), `specialist`: FK(`Specialist`), `title`: VARCHAR(200), `description`: TEXT, `city`: VARCHAR(100), `media_keys`: JSONB (Public bucket keys)
* **`ProjectRequest`**
  * `id`: UUID (PK)
  * `tracking_code`: VARCHAR(20) (Unique, e.g., `PR-5019`)
  * `employer`: FK(`User`)
  * `specialist`: FK(`Specialist`) (One request targets one specific specialist so limits & bids are tracked cleanly per specialist)
  * `project_city`: VARCHAR(100)
  * `property_type`: VARCHAR(100) (e.g., زمین، ساختمان مسکونی، تجاری)
  * `area_sqm`: DECIMAL(10,2)
  * `operation_type`: VARCHAR(200)
  * `description`: TEXT
  * `attachments`: JSONB (Array of Private bucket keys)
  * `status`: ENUM(`SUBMITTED`, `UNDER_REVIEW`, `PROPOSAL_RECEIVED`, `SELECTED`, `REJECTED_BY_EMPLOYER`, `CANCELLED`)
  * `created_at`, `updated_at`: TIMESTAMP
* **`SpecialistProposal`** (Entered by Admin on behalf of Specialist)
  * `id`: UUID (PK)
  * `project_request`: OneToOne(`ProjectRequest`)
  * `proposed_price`: BIGINT (Toman)
  * `estimated_duration`: VARCHAR(100)
  * `execution_terms`: TEXT
  * `admin_notes`: TEXT
  * `submitted_by`: FK(`User`)
  * `created_at`: TIMESTAMP
* **`TeamPortfolio` & `TeamServiceLead`** (Module 4: Honar-e-Beton Execution Team)
  * `TeamPortfolio`: `id`, `title`, `slug`, `category_label`, `description`, `location`, `completion_year`, `media_keys` (Public bucket).
  * `TeamServiceLead`: `id`, `user` (FK), `service_type` (e.g., اجرای صفر تا صد، اجرای نما), `project_city`, `area_sqm`, `description`, `status` (`NEW`, `CONTACTED`, `ARCHIVED`), `created_at`.

---

## 4. Core Business Logic & State Machines

### 4.1. Quantity Calculation Rule (MOQ & Step Rounding)
Whenever a user adds or updates a `ProductVariant` with `requested_quantity` ($Q_{req}$):
1. Check `allow_decimal_quantity`: If `False` and $Q_{req} \pmod 1 \neq 0$, return HTTP `400` validation error.
2. Apply Minimum Order Quantity:
   $$Q_{base} = \max(Q_{req}, \text{min\_order\_quantity} \text{ or } 0)$$
3. Apply Packaging Step Ceiling Rounding (`package_step` = $S$):
   $$Q_{eff} = \lceil Q_{base} / S \rceil \times S$$
4. Store both `requested_quantity` and `effective_quantity`. If $Q_{eff} \neq Q_{req}$, return a flag `was_rounded: true` in the API response so the frontend displays a clear notice (e.g., *"مقدار شما بر اساس ضریب بسته‌بندی به ۱۴.۴ مترمربع گرد شد"*).

### 4.2. Hybrid Cart & Checkout Validation Rules
1. **Mixed Cart Lock:**
   * A `Cart` may hold both `FIXED` items and `QUOTE` items (either pending quote or accepted quote).
   * If the cart contains **any** `QUOTE` item whose `QuoteRequestItem.status != ACCEPTED`, checkout is **blocked** (`can_checkout = false`).
   * To immediately purchase `FIXED` items, the user must explicitly remove the unquoted/pending `QUOTE` items from the cart (`DELETE /api/v1/cart/items/{id}/`).
2. **Fixed Price Drift Detection:**
   * When viewing the cart (`GET /api/v1/cart/`) or initiating checkout (`POST /api/v1/orders/`), the backend compares `CartItem.unit_price_snapshot` against the current `ProductVariant.fixed_price` for all `FIXED` items.
   * If any price has changed:
     * Backend automatically updates `CartItem.unit_price_snapshot = variant.fixed_price`.
     * Backend returns `price_updated: true` along with `updated_items: [...]`.
     * Frontend displays a toast/banner alerting the user that prices were automatically updated before allowing order submission.
3. **Quote Item Price Lock & Expiration:**
   * No online bargaining exists. Once an admin quotes a `QuoteRequestItem`, its `quoted_unit_price` is locked until `expires_at`.
   * If `now() > expires_at`, a Celery periodic task (and lazy check on read) transitions the item to `EXPIRED`.
   * If an `Order` has already been created (e.g., awaiting shipping quote or contract acceptance) and contains a `QUOTE` item whose `quote_expires_at < now()`:
     * The order is **locked** from moving to `AWAITING_DEPOSIT_PAYMENT`.
     * The customer is prompted to either **remove the expired item** from the order (recalculating totals) or **cancel and submit a new quote request**.

### 4.3. Order & Payment State Machine
```text
[Cart Checkout]
   ├── If shipping_method == CUSTOMER_PICKUP ──► AWAITING_CONTRACT_ACCEPTANCE (shipping_cost = 0)
   └── If shipping_method == COMPANY_DELIVERY ─► AWAITING_SHIPPING_QUOTE
                                                      │ (Admin sets shipping_cost)
                                                      ▼
                                               AWAITING_CONTRACT_ACCEPTANCE
                                                      │ (Customer accepts HTML contract)
                                                      ▼
                                               AWAITING_DEPOSIT_PAYMENT
                                                      │ (Customer pays 5% via Gateway)
                                                      ▼
                                               DEPOSIT_PAID_IN_PROGRESS ◄──┐
                                                      │                    │ (Admin edits items/qty
                                                      │                    │  & logs OrderRevisionLog;
                                                      │                    │  Admin records Manual Payments)
                                                      ▼                    │
                                                  COMPLETED ───────────────┘ (When remaining_balance <= 0)
```
* **Post-Deposit Order Editing:**
  * Only allowed when `Order.status == DEPOSIT_PAID_IN_PROGRESS` and by an admin with `orders.edit_post_deposit` permission.
  * `OrderContract` remains immutable as historical proof of the original agreement.
  * Editing items/quantities recalculates `items_subtotal`, `total_amount`, and `remaining_balance` (`total_amount - paid_amount`), and writes an `OrderRevisionLog` record.

### 4.4. Specialist Request Constraints
When a user submits `POST /api/v1/specialists/requests/`:
1. **Per-Specialist Active Lock:** Query `ProjectRequest` where `employer == user`, `specialist == target_specialist`, and `status IN ('SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED')`. If count $\ge 1$, reject with HTTP `409 Conflict` (*"شما در حال حاضر یک درخواست باز برای این متخصص دارید"*).
2. **Global Active Cap:** Query `ProjectRequest` where `employer == user` and `status IN ('SUBMITTED', 'UNDER_REVIEW', 'PROPOSAL_RECEIVED')`. If count $\ge$ `SystemSetting.max_active_specialist_requests_per_user` (default `10`), reject with HTTP `429/400`.
3. **Privacy Enforcement:** Public and customer serializers for `Specialist` must **explicitly exclude** `internal_phone`.

### 4.5. Category-Specific Excel Bulk Import Pipeline
1. **Template Generation (`GET /api/v1/admin/catalog/categories/{id}/import-template/`):**
   * Generates an `.xlsx` file dynamically for the selected `Category`.
   * **Fixed Columns:** `sku` (Required), `product_name` (Required), `variant_name` (Optional), `description` (Optional), `pricing_type` (`FIXED` or `QUOTE`, Required), `fixed_price_toman` (Required if `FIXED`), `sales_unit` (Required), `allow_decimal` (`TRUE`/`FALSE`), `package_step` (Decimal, default `1`), `min_order_qty` (Optional Decimal), `stock_qty` (Optional Decimal).
   * **Dynamic Attribute Columns:** Appends one column per `CategoryAttribute` belonging to the category and its parent chain, formatted as `attr:{code}` (with `*` suffix in header label if `is_required=True`).
2. **Validation & Preview (`POST /api/v1/admin/catalog/categories/{id}/import-preview/`):**
   * Parses file in memory/Celery. Does **not** create new categories.
   * Validates data types, `SELECT` option membership, required attributes, and positive prices.
   * Returns a JSON preview containing valid rows (tagged `CREATE` vs `UPDATE` based on `sku` lookup) and exact Persian error messages per row/column.
3. **Commit (`POST /api/v1/admin/catalog/import-jobs/{job_id}/commit/`):**
   * Executes atomic database upsert (`update_or_create` on `ProductVariant.sku`) for valid rows and logs an `AuditLog` entry.

---

## 5. REST API Endpoint Specification

**Base URL:** `/api/v1/`  
**Authentication:** `Authorization: Bearer <JWT_Access_Token>`  
**Standard Error Envelope:**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "پیام خطای فارسی قابل نمایش به کاربر",
    "details": {}
  }
}
```

### 5.1. Authentication & User Profile (`/auth/`, `/me/`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/otp/request/` | Public | Send 5-digit OTP SMS to `phone_number` (rate-limited: 1 req / 2 min). |
| `POST` | `/auth/otp/verify/` | Public | Verify OTP, create `User` if new, return `access` & `refresh` JWT tokens. |
| `POST` | `/auth/token/refresh/` | Public | Refresh expired JWT access token. |
| `GET` | `/me/` | Authenticated | Get current user profile, role permissions, and active counts. |
| `PATCH` | `/me/` | Authenticated | Update `full_name`, `national_id`, `company_name`. |
| `GET` | `/me/notifications/` | Authenticated | List in-app notifications with unread count. |
| `POST` | `/me/notifications/mark-read/` | Authenticated | Mark specific or all notifications as read. |

### 5.2. Public Catalog (`/catalog/`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/catalog/categories/` | Public | Retrieve full nested category tree. |
| `GET` | `/catalog/categories/{slug}/filters/` | Public | Retrieve filterable `CategoryAttribute` definitions (and distinct values) for sidebar filters. |
| `GET` | `/catalog/products/` | Public | Paginated product list. Supports `?category=`, `?search=`, `?pricing_type=`, and dynamic attribute filters `?attr_{code}=val`. |
| `GET` | `/catalog/products/{slug}/` | Public | Product details, dynamic specs, media gallery, and active `ProductVariant` list. |

### 5.3. Shopping Cart & Quotes (`/cart/`, `/quotes/`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/cart/` | Authenticated | Get cart items, auto-sync `FIXED` prices (returning `price_updated` alert if changed), and return `can_checkout` status. |
| `POST` | `/cart/items/` | Authenticated | Add `FIXED` variant (`variant_id`, `quantity`). Applies MOQ & `package_step` rounding. |
| `PATCH` | `/cart/items/{id}/` | Authenticated | Update quantity of a `FIXED` cart item (re-applies rounding). |
| `DELETE` | `/cart/items/{id}/` | Authenticated | Remove any item (`FIXED` or `QUOTE`) from cart. |
| `POST` | `/quotes/` | Authenticated | Submit a new `QuoteRequest` with array of `{variant_id, quantity}` and `customer_note`. |
| `GET` | `/quotes/` | Authenticated | List user's quote requests and statuses. |
| `GET` | `/quotes/{id}/` | Authenticated | View quote request items, admin prices, `expires_at` countdowns, and notes. |
| `POST` | `/quotes/{id}/items/{item_id}/decide/` | Authenticated | Payload: `{"decision": "ACCEPT" | "REJECT"}`. If `ACCEPT` and not expired, automatically adds item to user's `Cart`. |

### 5.4. Orders, Contracts & Online Deposit (`/orders/`, `/payments/`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/orders/` | Authenticated | Convert valid `Cart` into `Order`. Payload: `shipping_method`, `shipping_address`. Clears cart on success. |
| `GET` | `/orders/` | Authenticated | List user's orders with summary financials (`total_amount`, `paid_amount`, `remaining_balance`). |
| `GET` | `/orders/{order_number}/` | Authenticated | Full order details, items, quote expiration warnings, revision history, and payment ledger. |
| `POST` | `/orders/{order_number}/items/{item_id}/remove-expired/` | Authenticated | Remove an expired `QUOTE` item from an order prior to payment and recalculate totals. |
| `GET` | `/orders/{order_number}/contract-preview/` | Authenticated | Render standard HTML contract populated with order & user details. |
| `POST` | `/orders/{order_number}/accept-contract/` | Authenticated | Accept contract terms; creates immutable `OrderContract` snapshot and moves order to `AWAITING_DEPOSIT_PAYMENT`. |
| `POST` | `/orders/{order_number}/pay-deposit/` | Authenticated | Initiate 5% deposit payment; returns Payment Gateway redirect URL. |
| `GET/POST` | `/payments/gateway/callback/` | Public (Gateway) | Verify gateway transaction, mark `Payment` as `VERIFIED`, update `paid_amount` & `remaining_balance`, move order to `DEPOSIT_PAID_IN_PROGRESS`. |
| `GET` | `/payments/{id}/receipt-url/` | Authenticated | Generate 15-minute Pre-Signed URL for manual payment attachment. |

### 5.5. Specialists Brokerage & Execution Team (`/specialists/`, `/team/`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/specialists/categories/` | Public | Nested specialist categories (Engineers & Contractors). |
| `GET` | `/specialists/` | Public | List specialists. Filterable by `?type=`, `?category=`, `?city=`. Excludes `internal_phone`. |
| `GET` | `/specialists/{slug}/` | Public | Specialist full profile, resume, operating cities, and portfolio items. |
| `POST` | `/specialists/requests/` | Authenticated | Submit `ProjectRequest` to a specialist (enforces per-specialist & global active limits). |
| `POST` | `/specialists/requests/upload-attachment/` | Authenticated | Upload project blueprint/photo to Private bucket; returns file key. |
| `GET` | `/specialists/requests/` | Authenticated | List employer's project requests and statuses. |
| `GET` | `/specialists/requests/{id}/` | Authenticated | View request details, Pre-Signed attachment URLs, and `SpecialistProposal` (if received). |
| `POST` | `/specialists/requests/{id}/decide/` | Authenticated | Payload: `{"decision": "SELECT" | "REJECT"}` on the received proposal. |
| `GET` | `/team/portfolio/` | Public | List Honar-e-Beton execution team portfolio projects. |
| `POST` | `/team/leads/` | Authenticated | Submit turnkey project execution lead request (`service_type`, `project_city`, `area_sqm`, `description`). |

### 5.6. Dedicated Administrative Panel APIs (`/admin/`)
*All `/admin/` endpoints require `is_staff=True` plus granular `AdminRole` permission checks.*

| Module | Method & Endpoint | Description |
| :--- | :--- | :--- |
| **Catalog** | `CRUD /admin/catalog/categories/` | Create, reorder, move, and delete categories. |
| **Attributes** | `CRUD /admin/catalog/categories/{id}/attributes/` | Define dynamic technical attributes (`TEXT`, `INTEGER`, `DECIMAL`, `SELECT`, `BOOLEAN`). |
| **Products** | `CRUD /admin/catalog/products/` | Manage parent products, specs JSONB, and media. |
| **Variants** | `CRUD /admin/catalog/products/{id}/variants/` | Manage SKUs, `FIXED`/`QUOTE` pricing, `sales_unit`, `package_step`, `min_order_quantity`, and stock. |
| **Excel** | `GET /admin/catalog/categories/{id}/import-template/` | Download category-specific `.xlsx` template. |
| **Excel** | `POST /admin/catalog/categories/{id}/import-preview/` | Upload `.xlsx`/`.csv` and receive row-by-row validation preview. |
| **Excel** | `POST /admin/catalog/import-jobs/{id}/commit/` | Commit validated Excel rows to database. |
| **Excel** | `GET /admin/catalog/categories/{id}/export/` | Export existing category products & variants to `.xlsx`. |
| **Quotes** | `GET /admin/quotes/` & `PATCH /admin/quotes/{id}/items/{item_id}/` | View customer quote requests; set `quoted_unit_price`, `validity_hours`, and `admin_note`. |
| **Orders** | `GET /admin/orders/` & `GET /admin/orders/{order_number}/` | Filter and inspect all orders, contracts, and revision logs. |
| **Shipping** | `POST /admin/orders/{order_number}/set-shipping/` | Set `shipping_cost` and `shipping_note`; transitions order to `AWAITING_CONTRACT_ACCEPTANCE`. |
| **Revisions** | `POST /admin/orders/{order_number}/revise-items/` | Post-deposit edit of item quantities/items with mandatory `reason` (writes `OrderRevisionLog`). |
| **Orders** | `PATCH /admin/orders/{order_number}/status/` | Transition order to `COMPLETED` or `CANCELLED`. |
| **Payments** | `POST /admin/orders/{order_number}/payments/manual/` | Record cash, bank transfer, check (with `check_due_date` & scan upload), or installment; updates `remaining_balance`. |
| **Payments** | `PATCH /admin/payments/{id}/status/` | Update manual check status (e.g., `VERIFIED` or `BOUNCED` which re-increases `remaining_balance`). |
| **Specialists** | `CRUD /admin/specialists/categories/` & `CRUD /admin/specialists/` | Manage specialist profiles (including `internal_phone`), operating cities, and portfolios. |
| **Bids** | `GET /admin/specialists/requests/` & `POST /admin/specialists/requests/{id}/proposal/` | Review employer requests and submit contractor bid (`proposed_price`, `estimated_duration`, `execution_terms`). |
| **CMS & Leads** | `CRUD /admin/cms/portfolio/` & `GET/PATCH /admin/cms/leads/` | Manage Honar-e-Beton portfolio and turnkey service leads. |
| **RBAC & Logs** | `CRUD /admin/roles/`, `CRUD /admin/staff/`, `GET /admin/audit-logs/`, `GET /admin/reports/summary/` | Manage admin roles, staff assignments, audit logs, and financial/debt reports. |

---

## 6. Non-Functional Requirements & Acceptance Criteria

1. **Automated Test Coverage:**
   * Unit and integration tests (`pytest` + `pytest-django`) must cover:
     * Ceiling rounding logic (`package_step` + `min_order_quantity`).
     * Hybrid cart checkout lock and automatic `FIXED` price drift update.
     * Quote expiration enforcement both in cart and mid-order before deposit payment.
     * Order state transitions, contract immutability, post-deposit revision calculations, and bounced check balance recalculation.
     * Specialist per-contractor active request lock and global active request limit.
     * RBAC permission enforcement across `/admin/` endpoints.
2. **Performance & Indexing:**
   * Composite B-Tree indexes on `(category_id, is_active)`, `ProductVariant.sku`, `Order.order_number`, `QuoteRequest.tracking_code`, and `ProjectRequest.tracking_code`.
   * GIN index on `Product.specifications` (`JSONB`) and `Specialist.operating_cities` (`JSONB`) to ensure sub-100ms filtered queries.
3. **API Documentation:**
   * All endpoints must include complete OpenAPI 3.1 schema annotations (request/response serializers, error codes, query parameters) accessible at `/api/schema/swagger-ui/` for seamless frontend integration.