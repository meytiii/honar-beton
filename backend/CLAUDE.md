# CLAUDE.md — Honar Beton Backend Engineering Guide

## 1. Source of Truth & Architectural Paradigm
- **Primary Specification:** `honar_e_beton_software_requirements_specification_srs.md` is the canonical source of truth for all database models, state machines, business rules, and API contracts. Never invent business logic that contradicts the SRS.
- **Architecture:** Modular Monolith using **Django** + **Django REST Framework (DRF)**, **PostgreSQL**, **Redis**, **Celery**, **S3-compatible Object Storage**, and **drf-spectacular** (OpenAPI 3).
- **API-First:** Both the public storefront and the dedicated Admin Panel consume REST APIs exclusively. Do not rely on Django Admin for operational workflows.
- **Code Organization:** Separate business logic into `services.py` (writes/mutations/state transitions) and `selectors.py` (complex queries). Keep DRF Views/ViewSets thin (validation, permission checks, serialization, and delegating to services).

## 2. Domain Boundaries (Django Apps)
Maintain strict module isolation across these apps:
1. `core` — Base models (UUIDs, timestamps), custom exceptions, pagination, idempotency middleware/helpers, and Object Storage URL signing.
2. `accounts` — Custom User (phone-number primary identifier), OTP authentication, RBAC roles/permissions, and `AuditLog`.
3. `catalog` — Multi-level recursive categories, dynamic category-scoped attributes (`JSONB`/EAV), `Product`, `ProductVariant` (SKUs), and Excel/CSV bulk import-export pipeline.
4. `quotes` — Product price inquiry requests (`QUOTE` items), admin pricing responses, expiration (`expires_at`), and item-level accept/reject workflows.
5. `orders` — Mixed cart (`FIXED` + `QUOTE`), packaging rounding rules, MOQ enforcement, shipping quote requests, `Order` state machine, and `OrderRevisionLog`.
6. `billing` — Immutable `ContractSnapshot`, Zarinpal 5% deposit gateway integration, manual payment ledger (`PaymentRecord` for cash/checks/installments), and remaining balance calculation.
7. `specialists` — Multi-level engineer/contractor categories, specialist profiles with covered cities, client project requests, rate-limiting rules, and admin-mediated bid comparisons.
8. `cms` — Honar Beton team portfolio, completed projects, and service lead forms.

## 3. Non-Negotiable Business Invariants
- **Currency:** Store and calculate all monetary values in **Toman** (`BigIntegerField`). Only convert to Rial inside the Zarinpal gateway adapter if required by the gateway API. VAT/taxes are pre-included by the admin in product prices.
- **Product vs. Variant Split:**
  - `Product` holds shared metadata, category, images, and category-specific dynamic technical specs (filterable).
  - `ProductVariant` holds `sku`, `pricing_type` (`FIXED` | `QUOTE`), `price`, `stock`, `sales_unit`, `moq` (optional), and `package_step` (optional). Every product must have at least one variant (auto-create a default variant if single-variant).
- **Quantity Rounding:** If `package_step` is set (e.g., `1.2` sqm per box) and the user enters `14.3`, round up via `ceil(requested_qty / package_step) * package_step` and enforce `qty >= moq`.
- **Mixed Cart & Checkout Lock:**
  - A cart can hold both `FIXED` and `QUOTE` items.
  - Checkout is strictly blocked while any `QUOTE` item in the cart is unpriced, unaccepted, or expired. To buy `FIXED` items immediately, the user must explicitly remove pending `QUOTE` items.
  - Before order creation, verify all `FIXED` item prices against current DB prices; if changed, update cart prices and return a price-change warning requiring user confirmation.
  - Accepted `QUOTE` prices remain locked until `expires_at`. If `expires_at` passes before the 5% deposit is paid, lock checkout and prompt the user to remove or re-inquire the expired item.
- **Shipping Lock:** When `shipping_type == COMPANY_DELIVERY`, checkout is paused until an admin enters the shipping fee, even if all items are `FIXED`.
- **Contracts & 5% Deposit:**
  - Generate an immutable `ContractSnapshot` upon customer agreement acceptance.
  - Online payment collects **exactly 5%** of the contract total.
  - Post-deposit edits by admins must log before/after diffs in `OrderRevisionLog` and recalculate the remaining 95% balance without mutating the original `ContractSnapshot`.
- **Authentication & Privacy:**
  - Guests are read-only. All carts, quotes, orders, and project requests require OTP-verified authentication.
  - Specialist phone numbers are hidden from clients. Clients cannot send a new request to a specialist while an active request with that specialist is open, and are capped at a configurable global limit (default: 10 active requests).
- **File Storage Security:** Public access for catalog/portfolio media; Private access with short-lived Signed URLs (15 min) for bank receipts, check scans, contracts, and client property photos.

## 4. Concurrency, Reliability & Testing
- Wrap all stock mutations, cart-to-order conversions, quote acceptances, payment callbacks, and state transitions in `transaction.atomic()` with `select_for_update()`.
- Require `Idempotency-Key` headers on order creation, payment initiation, and manual payment logging.
- Offload SMS notifications (sms.ir) and heavy Excel import/validation jobs to Celery tasks.
- Every module must include `pytest` unit and API tests covering state transitions, permission boundaries (RBAC & object ownership), edge cases (quote expiration, rounding), and idempotency.

## 5. Tooling & Workflow Rules (Plugins)
- **Codebase Navigation (`graphify`) — mandatory first reference:** The whole repo (frontend + backend + docs) is indexed at the repo root: `graphify-out/graph.json` (report `graphify-out/GRAPH_REPORT.md`, viz `graphify-out/graph.html`). Before any multi-file read or broad text search to trace models, serializers, views, or dependencies, query the graph first to minimize token consumption, and open source files only to edit or verify exact lines. From the repo root: `graphify query "<question>" --budget 1500`, `graphify explain "<node>"`, `graphify path "A" "B"`, `graphify affected "<symbol>"`, `graphify god-nodes --top 15`. After structural changes (new/moved/renamed files, changed imports/exports) run `graphify update .` from the repo root (AST-only, no API cost) and include the refreshed `graphify-out/` with the commit. Never hand-edit `graphify-out/`; `backend/graphify-out/` is a legacy backend-only snapshot.
- **Task Execution (`ponytail`):** Break down features from `honar_e_beton_software_requirements_specification_srs.md` into discrete, verifiable subtasks using the `ponytail` workflow. Complete and test one vertical slice before starting the next.
- **Context & Memory Hygiene (Elephant/Goldfish Discipline):** Keep working context lean. Offload completed architectural decisions, migration notes, and verified module statuses to persistent project memory/notes, and prune transient debugging noise between tasks.