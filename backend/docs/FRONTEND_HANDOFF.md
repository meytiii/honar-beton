# Honar-e-Beton Backend — Frontend Handoff

All API routes live under `/api/v1/`. The OpenAPI 3.1 schema is checked in at [`docs/openapi.yaml`](openapi.yaml) and served live at `/api/schema/`.

## 1. Local Development & Demo Data

### Option A — Full stack with Docker Compose

1. Copy the environment template and set a secret key:
   ```powershell
   Copy-Item .env.example .env
   ```
   `docker-compose.yml` runs the `web` and `celery` services with `config.settings.production`, so `.env` must define `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` (the example already does). Production settings redirect HTTP to HTTPS by default; for plain local HTTP add this line to `.env`:
   ```
   DJANGO_SECURE_SSL_REDIRECT=false
   ```
2. Start the stack:
   ```powershell
   docker compose up --build
   ```
   Services: `web` on `http://localhost:8000` (runs `migrate` then gunicorn), `celery` worker, PostgreSQL 16 on `localhost:5433`, Redis 7 on `localhost:6380`.
3. Populate demo data. `DEBUG` is `False` under production settings, so pass `--force`:
   ```powershell
   docker compose exec web python manage.py seed_demo_data --force
   ```
4. Open the API docs:
   - Swagger UI: `http://localhost:8000/api/schema/swagger-ui/`
   - ReDoc: `http://localhost:8000/api/schema/redoc/`
   - Raw schema: `http://localhost:8000/api/schema/`
   - Checked-in file: `docs/openapi.yaml` (regenerate with `python manage.py spectacular --file docs/openapi.yaml --validate`)

> Docker Compose does not include an S3/MinIO service. Public media keys will not resolve unless you run an S3-compatible endpoint (`.env.example` points at `http://localhost:9000`) or configure a hosted bucket. Contract export, private attachment upload and signed URLs need working S3 settings.

### Option B — Local virtualenv + containerized dependencies

Use this when you want Django's `config.settings.local` (`DEBUG=True`) on the host:

```powershell
docker compose up -d db redis
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

`manage.py` defaults to `config.settings.local`, so `seed_demo_data` runs without `--force`. Start a Celery worker in a second terminal to process async notifications (`dispatch_user_notification` creates in-app notifications and sends SMS through Celery):

```powershell
celery -A config worker -l info
```

OTP delivery happens synchronously during the request. `.env.example` uses `ConsoleSMSProvider`, so OTP codes are written to the server/worker log (`Mock OTP for +98912...: 12345`) instead of being sent by SMS.

For local payment testing, `.env.example` leaves `ZARINPAL_MERCHANT_ID` empty. Setting `PAYMENT_GATEWAY=mock` enables the in-memory sandbox gateway; it returns a non-resolvable redirect URL and should be exercised on a single-process dev server (request payment, then call the callback endpoint manually with the returned `authority` and `Status=OK`).

### Demo accounts (`seed_demo_data`)

The command is idempotent: it creates only missing records and leaves existing ones (and their audit logs) untouched. All accounts authenticate with OTP only (no passwords).

| Phone | Role | Notes |
| --- | --- | --- |
| `09120000000` | `SuperAdmin` | `is_superuser=True`, full access (`["*"]`) |
| `09120000001` | `SalesManager` | sales, orders, payments, specialists, CMS |
| `09120000002` | `OrderOperator` | order/shipping/payment operations |
| `09120000003` | `ContentManager` | catalog, specialists, CMS |

Seeded content:
- Recursive product categories (`مصالح ساختمانی → بتن → بتن آماده`, `مصالح ساختمانی → میلگرد و فولاد → میلگرد آجدار`) with `CategoryAttribute` definitions.
- Three products / variants: `بتن آماده C30` (`FIXED`, `package_step=0.500`, MOQ `5.000`), `میلگرد آجدار A3 سایز 16` (`FIXED`, `package_step=12.000`, MOQ `60.000`), and `بتن آماده پمپی C35` (`QUOTE`, MOQ `10.000`).
- Specialist categories (engineers/contractors), three active multi-category specialists with covered cities and portfolio items, two `TeamPortfolio` projects, and two `TeamService` offerings.

## 2. Authentication, Errors & Permissions

### OTP → JWT flow

1. `POST /api/v1/auth/otp/request/` — body `{"phone_number": "09120000000"}` (Iranian mobile formats are normalized to `+98912...`). Response `{message, expires_in, resend_after}`. Code is 5 digits, valid for 120 seconds; requesting again within 120 seconds is rate-limited (`429 RATE_LIMITED`).
2. In local dev, read the code from the server log (`ConsoleSMSProvider`).
3. `POST /api/v1/auth/otp/verify/` — body `{"phone_number": "...", "code": "12345"}`. Response:
   ```json
   {
     "access": "<jwt>",
     "refresh": "<jwt>",
     "user": {
       "id": "uuid",
       "phone_number": "+989120000000",
       "full_name": "...",
       "national_id": null,
       "company_name": null,
       "is_active": true,
       "is_staff": true,
       "role": {"id": "uuid", "name": "SuperAdmin"},
       "permissions": ["*"],
       "date_joined": "..."
     }
   }
   ```
   After 5 wrong attempts the code is invalidated (`INVALID_OTP`, `details.remaining_attempts`).
4. Send the access token on every protected call:
   ```
   Authorization: Bearer <access>
   ```
5. Refresh with `POST /api/v1/auth/token/refresh/` — body `{"refresh": "<refresh>"}` → `{"access": "<jwt>"}`. Access lifetime defaults to 30 minutes, refresh to 7 days.
6. Current profile: `GET /api/v1/me/`; update `full_name`, `national_id`, `company_name` with `PATCH /api/v1/me/`.

Guests are read-only (`AllowAny` works only on public catalog, specialist, CMS showcase endpoints and the OTP endpoints). Every cart, quote, order, project request, lead form and notification endpoint requires authentication.

### Error envelope

All errors share one shape:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "داده‌های ارسالی نامعتبر است.",
    "details": {"field": ["..."]}
  }
}
```

Codes the UI should branch on: `VALIDATION_ERROR` (400), `AUTHENTICATION_FAILED` (401), `PERMISSION_DENIED` (403), `NOT_FOUND` (404), `INVALID_OTP` (400), `CONFLICT` (409), `INVALID_STATE_TRANSITION` (409), `CHECKOUT_LOCKED` (409, `details.blockers`), `PRICE_CHANGED` (409, `details.updated_items`), `PAYMENT_GATEWAY_ERROR` (502), `STORAGE_UNAVAILABLE` (502), `IDEMPOTENCY_KEY_REQUIRED` (400), `IDEMPOTENCY_CONFLICT` (409), `IDEMPOTENCY_IN_PROGRESS` (409), `RATE_LIMITED` (429, may include `Retry-After` header).

### RBAC

Admin endpoints check `HasAdminPermission`: the user must be authenticated, active, `is_staff=True`, and either `is_superuser` or holding a role whose `permissions` contains `"*"` or the endpoint's permission code. The UI should derive menu/button visibility from `user.is_staff && (user.permissions.includes("*") || user.permissions.includes(code))`.

| Role | Built-in permissions |
| --- | --- |
| `SuperAdmin` | `["*"]` — everything, including `roles.manage`, `staff.manage`, `audit_logs.view` |
| `SalesManager` | `catalog.manage`, `quotes.respond`, `orders.view`, `orders.set_shipping`, `orders.edit_post_deposit`, `orders.change_status`, `payments.record_manual`, `payments.update_status`, `specialists.manage`, `cms.manage`, `reports.view` |
| `OrderOperator` | `orders.view`, `orders.set_shipping`, `orders.change_status`, `payments.record_manual`, `payments.update_status` |
| `ContentManager` | `catalog.manage`, `specialists.manage`, `cms.manage` |

Endpoint → permission mapping: `/api/v1/admin/catalog/**` → `catalog.manage`; `/api/v1/admin/quotes/**` → `quotes.respond`; `/api/v1/admin/orders/**` → `orders.view` (list/retrieve), `orders.set_shipping`, `orders.change_status`, `orders.edit_post_deposit`; `/api/v1/admin/orders/{order_number}/payments/manual/` → `payments.record_manual`; `/api/v1/admin/payments/{id}/status/` → `payments.update_status`; `/api/v1/admin/billing/overview/` → `orders.view`; `/api/v1/admin/specialists/**` and `/api/v1/admin/system-settings/` → `specialists.manage`; `/api/v1/admin/cms/**` → `cms.manage`; `/api/v1/admin/roles/**` → `roles.manage`; `/api/v1/admin/staff/**` → `staff.manage`; `/api/v1/admin/audit-logs/**` → `audit_logs.view`.

### Idempotency-Key

`POST /api/v1/quotes/`, `POST /api/v1/orders/`, and `POST /api/v1/orders/{order_number}/pay-deposit/` require an `Idempotency-Key` header (generate a UUID per user action; reuse it only for automatic retries of the same request). A successful response is cached for 24 hours and replayed with header `Idempotent-Replayed: true`. Reusing a key with a different request body returns `409 IDEMPOTENCY_CONFLICT`; a concurrent duplicate returns `409 IDEMPOTENCY_IN_PROGRESS`.

### Conventions

- Currency is always **Toman** as integers. Never divide by 10 in the frontend.
- Decimal quantities/areas are serialized as strings (e.g. `"14.300"`, `"120.50"`).
- List endpoints using pagination accept `?page=` and `?page_size=` (default 20, max 100) and return `{count, next, previous, results}`.

## 3. Screen Rules & State Machines

### 3.1 Catalog, fixed vs. quote items, and the mixed cart

- Public catalog: `GET /api/v1/catalog/categories/` (tree), `GET /api/v1/catalog/categories/{slug}/filters/`, `GET /api/v1/catalog/products/?category=&search=&pricing_type=FIXED|QUOTE`, `GET /api/v1/catalog/products/{slug}/`. Each product returns `variants[]` with `pricing_type` (`FIXED` | `QUOTE`), `fixed_price` (Toman, `null` for quote), `sales_unit`, `package_step`, `min_order_quantity`, `stock_quantity`, and `media[]` keys.
- **FIXED variants**: add directly to cart with `POST /api/v1/cart/items/` `{variant_id, quantity}`. Response `{item, was_rounded, effective_quantity}`. Quantity is rounded up to `ceil(requested / package_step) * package_step` and enforced `>= min_order_quantity`; show `was_rounded` and the effective quantity to the user. Update with `PATCH /api/v1/cart/items/{item_id}/` `{quantity}`, remove with `DELETE /api/v1/cart/items/{item_id}/`. Adding a `QUOTE` variant directly returns `400 VALIDATION_ERROR` — quote items must start as a quote request.
- **QUOTE variants**: submit `POST /api/v1/quotes/` with `Idempotency-Key`, body `{items: [{variant_id, quantity}], customer_note?}` → quote request `PENDING`. Admin answers each item with a Toman unit price and validity window (`PATCH /api/v1/admin/quotes/{quote_id}/items/{item_id}/`). Item states: `PENDING → QUOTED → ACCEPTED | REJECTED`, or `EXPIRED` when `expires_at` passes. Quote request states: `PENDING`, `PARTIALLY_ANSWERED`, `ANSWERED`, `CLOSED`, `EXPIRED`.
- Customer decision: `POST /api/v1/quotes/{quote_id}/items/{item_id}/decide/` `{decision: "ACCEPT" | "REJECT"}`. `ACCEPT` locks the quoted price until `expires_at` and **automatically adds the item to the cart**; `REJECT` removes it from the cart if present. Quote items in the cart cannot have their quantity edited (`400`). Show a countdown from `expires_at`.
- **Mixed cart lock**: `GET /api/v1/cart/` returns `{items, price_updated, updated_items, can_checkout, checkout_blockers, items_subtotal}`. The cart may hold both `FIXED` and `QUOTE` items, but checkout is blocked while the cart is empty, any quote item is unaccepted/unpriced/expired, or any product/variant is inactive. The UI should show every entry in `checkout_blockers` and disable the order button while `can_checkout` is `false`. To buy fixed items immediately, the user must explicitly remove pending/expired quote items (`DELETE /api/v1/cart/items/{item_id}/`). Expired accepted quotes are converted to `EXPIRED` when the cart/order is read; the user must remove them or submit a new quote request.

### 3.2 `PRICE_CHANGED` re-confirmation

Prices on fixed items are snapshotted when added to the cart. If an admin changes a fixed price afterwards:

- `GET /api/v1/cart/` refreshes snapshots automatically and returns `price_updated: true` with `updated_items: [{item_id, sku, variant_name, old_price, new_price}]`. Show a notice with old/new prices.
- `POST /api/v1/orders/` refuses to create the order and returns `409 PRICE_CHANGED` with `details: {price_updated: true, updated_items: [...], message}`.

UI flow: catch `PRICE_CHANGED`, display a confirmation dialog listing old → new prices, and on confirmation re-fetch the cart (`GET /api/v1/cart/`) and resubmit `POST /api/v1/orders/` with a fresh `Idempotency-Key`. The order is created only after the user has seen and confirmed the new prices.

### 3.3 Checkout, shipping pause & order state machine

`POST /api/v1/orders/` (with `Idempotency-Key`) body: `{shipping_method: "CUSTOMER_PICKUP" | "COMPANY_DELIVERY", shipping_address?: {...}}`. `SELF_PICKUP` is accepted as an alias for `CUSTOMER_PICKUP`. For `COMPANY_DELIVERY`, a non-empty `shipping_address` object is required.

| Order status | Meaning | Allowed next |
| --- | --- | --- |
| `AWAITING_SHIPPING_QUOTE` | `COMPANY_DELIVERY` order waiting for admin shipping cost. Checkout is paused. | Admin `POST /api/v1/admin/orders/{order_number}/set-shipping/` `{shipping_cost, shipping_note?}` → `AWAITING_CONTRACT_ACCEPTANCE` |
| `AWAITING_CONTRACT_ACCEPTANCE` | Totals final (items + shipping; 5% deposit computed). | Customer accepts contract → `AWAITING_DEPOSIT_PAYMENT` |
| `AWAITING_DEPOSIT_PAYMENT` | Waiting for 5% online deposit. | Successful gateway callback → `DEPOSIT_PAID_IN_PROGRESS` |
| `DEPOSIT_PAID_IN_PROGRESS` | Deposit verified; balance due 95%. | Admin status update → `COMPLETED` (only when `remaining_balance <= 0`) |
| `COMPLETED` / `CANCELLED` | Final. | — |

`CUSTOMER_PICKUP` orders start directly in `AWAITING_CONTRACT_ACCEPTANCE`. Admins can move any non-final order to `CANCELLED` via `PATCH /api/v1/admin/orders/{order_number}/status/`. Order detail exposes `quote_expiration_warnings` and `quote_locked_for_deposit`; when quote items expire before the deposit is paid, the deposit endpoint returns `409 CHECKOUT_LOCKED` with `details.blockers`. The user must remove the expired item (`POST /api/v1/orders/{order_number}/items/{item_id}/remove-expired/`, only allowed before contract acceptance) or cancel the order and submit a new quote. After contract acceptance, items cannot be removed; admin edits go through `POST /api/v1/admin/orders/{order_number}/revise-items/` (`orders.edit_post_deposit`), which writes `OrderRevisionLog` (visible as `revisions` on order detail) and recalculates `total_amount`/`remaining_balance` without mutating the accepted `ContractSnapshot`.

### 3.4 Contract preview/acceptance & 5% deposit flow

1. **Preview** — `GET /api/v1/orders/{order_number}/contract-preview/` returns `{order_number, html, contract_data}`. Render `html` inside the contract screen; nothing is persisted yet.
2. **Accept** — `POST /api/v1/orders/{order_number}/accept-contract/` (no body) → `201` with the immutable contract snapshot (`contract_total_snapshot`, `deposit_amount_snapshot`, acceptor metadata). Order moves to `AWAITING_DEPOSIT_PAYMENT`. Previously accepted contracts are rejected (`INVALID_STATE_TRANSITION`).
3. **View/export** — `GET /api/v1/orders/{order_number}/contract/` returns `{contract, export_url, export_expires_in}`. Add `?export=true` to store the HTML in private storage and receive a 15-minute signed `export_url`.
4. **Pay deposit** — `POST /api/v1/orders/{order_number}/pay-deposit/` with `Idempotency-Key` and no body. Returns `201` for a new payment or `200` when an existing pending payment is reused:
   ```json
   { "payment_id": "...", "order_number": "...", "amount": 142500,
     "status": "PENDING", "gateway_name": "zarinpal", "authority": "A000...",
     "redirect_url": "https://payment.zarinpal.com/pg/StartPay/A000...", "created": true }
   ```
   `amount` is exactly 5% of the contract total (Toman). Redirect the browser (full page navigation) to `redirect_url`.
5. **Callback** — Zarinpal redirects the browser to the backend callback `GET|POST /api/v1/payments/gateway/callback/?Authority=...&Status=OK|NOK`. The backend verifies the payment, marks it `VERIFIED`/`FAILED`, moves the order to `DEPOSIT_PAID_IN_PROGRESS` on success, and dispatches an in-app + SMS notification. The SPA must **not** call this endpoint itself; give the gateway a frontend return URL/page that re-fetches `GET /api/v1/orders/{order_number}/` and `GET /api/v1/orders/{order_number}/payments/` to show the result. Callbacks are idempotent; a failed payment leaves the order in `AWAITING_DEPOSIT_PAYMENT` so the customer can retry `pay-deposit`.
6. **Payments** — `GET /api/v1/orders/{order_number}/payments/` returns the ledger (`payments[]`) plus totals (`items_subtotal`, `shipping_cost`, `total_amount`, `deposit_amount`, `paid_amount`, `remaining_balance`). Remaining balance is 95% after the deposit and reflects verified manual payments recorded by admins.

### 3.5 Private S3 signed URLs

- **Public media** (catalog product `media[].file_key`, specialist `avatar_key` and portfolio/team `media_keys`) are object keys in the public bucket (`S3_PUBLIC_BUCKET`). The API returns keys only; build URLs with the public base/CDN configured for the environment (e.g. `${S3_ENDPOINT_URL}/${S3_PUBLIC_BUCKET}/${key}`).
- **Private files** live in `S3_PRIVATE_BUCKET` and are never public. Access is only through short-lived signed URLs (default and maximum 900 seconds / 15 minutes, from `S3_PRIVATE_URL_EXPIRY_SECONDS`):
  - `GET /api/v1/payments/{payment_id}/receipt-url/` → `{payment_id, url, expires_in}` (owner or staff with `orders.view`).
  - `GET /api/v1/orders/{order_number}/contract/?export=true` → `export_url`, `export_expires_in` (customer owner).
  - `ProjectRequest` list/detail responses include `attachment_urls: [{file_key, url, expires_in}]` re-signed on each fetch (owner for customer endpoints, `specialists.manage` for admin endpoints).
- **Uploads** go through the backend, never direct-to-bucket:
  - Specialist project attachments: `POST /api/v1/specialists/requests/upload-attachment/` (multipart field `file`, max 5 MB by default) → `201 {file_key}`. Then submit `POST /api/v1/specialists/requests/` with `attachments: ["<file_key>", ...]` (up to 10). Keys must belong to the authenticated user's prefix.
  - Admin manual payment attachment: optional multipart field `attachment` on `POST /api/v1/admin/orders/{order_number}/payments/manual/` (max 5 MB by default).
- **UI rules**: treat signed URLs as ephemeral — do not persist them in local storage/query caches, and re-fetch the parent resource when a link is opened or when `expires_in` has elapsed. If S3 returns 403/expired, request a fresh signed URL. A `502 STORAGE_UNAVAILABLE` means signing/upload failed; show a retry state. Never expect private keys to be fetched directly.

### 3.6 Specialists directory & brokerage

- Public: `GET /api/v1/specialists/categories/` (recursive tree), `GET /api/v1/specialists/?type=ENGINEER|CONTRACTOR&category=<slug|uuid>&city=<city>&search=&page=&page_size=` (paginated), `GET /api/v1/specialists/{slug}/` (includes `resume_summary` and `portfolio_items`). Public/customer serializers never include the specialist's phone number; specialists do not have accounts or login.
- Customer project request flow (authenticated):
  1. Upload optional private photos/files via `POST /api/v1/specialists/requests/upload-attachment/`, collect `file_key`s.
  2. Submit `POST /api/v1/specialists/requests/` with `specialist_id` (one) or `specialist_ids`/`specialists` (many), `project_city`, `property_type`, `area_sqm`, `operation_type`, `description?`, `attachments?`. One request is created per selected specialist; the response is a single object for one specialist or an array for several (`201`).
  3. **Duplicate guard**: if the client already has an active (`SUBMITTED`, `UNDER_REVIEW`, `PROPOSAL_RECEIVED`) request with the same specialist, the API returns `409 CONFLICT` (`شما در حال حاضر یک درخواست باز برای این متخصص دارید`, `details.specialist_id`). Disable/mark those specialists in the picker based on `GET /api/v1/specialists/requests/`.
  4. **Global cap**: total active requests per client is 10 by default (configurable in Django settings or via admin `SystemSetting`). Exceeding it returns `429 RATE_LIMITED` with `details.limit` and `details.active_count`; show the cap and ask the user to cancel/resolve open requests.
- Request states: `SUBMITTED → UNDER_REVIEW` (admin) or `CANCELLED` (admin) before a proposal; admin logs a proposal → `PROPOSAL_RECEIVED`; client decides on a proposal:
  - `POST /api/v1/specialists/requests/{id}/decide/` `{decision: "SELECT"}` → `SELECTED`
  - `POST /api/v1/specialists/requests/{id}/decide/` `{decision: "REJECT"}` → `REJECTED_BY_EMPLOYER`
  - Decisions are only allowed in `PROPOSAL_RECEIVED` and are final (repeated calls return `409 INVALID_STATE_TRANSITION`). History is preserved; requests are never deleted. The nested `proposal` contains `proposed_price` (Toman), `estimated_duration`, `execution_terms`, `admin_notes`.
- Admin (`specialists.manage`): `/api/v1/admin/specialists/categories/` CRUD, `/api/v1/admin/specialists/` CRUD (plus nested `/portfolio/` CRUD), `/api/v1/admin/specialists/requests/` list/detail with `?status=&search=`, `POST /api/v1/admin/specialists/requests/{request_id}/proposal/` (`201` create / `200` update), `PATCH /api/v1/admin/specialists/requests/{request_id}/status/` (`UNDER_REVIEW` or `CANCELLED`), and `/api/v1/admin/system-settings/` GET/PATCH (`max_active_specialist_requests_per_user`, etc.).
- Proposals are single per request; admin resubmission updates the existing proposal and re-notifies the client.

### 3.7 Honar Beton Team showcase & lead form

- Public showcase: `GET /api/v1/team/portfolio/?category=&location=&year=&search=`, `GET /api/v1/team/portfolio/{slug}/`, `GET /api/v1/team/services/`, `GET /api/v1/team/services/{slug}/` (plain arrays, active items only).
- Lead form (authenticated): `POST /api/v1/team/leads/` `{service_type, project_city, area_sqm, description?}` → `201` with the lead (status `NEW`).
- Admin (`cms.manage`): `/api/v1/admin/cms/portfolio/` and `/api/v1/admin/cms/services/` CRUD (audited), `/api/v1/admin/cms/leads/` list/retrieve and `PATCH /api/v1/admin/cms/leads/{id}/` `{status: "NEW" | "CONTACTED" | "ARCHIVED"}`.

### 3.8 Notifications

- `GET /api/v1/me/notifications/` → `{unread_count, results: [{id, title, message, payload, is_read, created_at}]}` (latest 50).
- `POST /api/v1/me/notifications/mark-read/` → `{notification_ids?: [...], mark_all?: true}`.
- Useful `payload.type` values: `deposit_verified`, `specialist_proposal_submitted`, `specialist_selected`, `specialist_rejected`, plus quote/order notification types. Poll or refresh after actions that trigger notifications (profile/deposit/proposal events).
