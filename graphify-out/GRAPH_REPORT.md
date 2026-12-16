# Graph Report - honar-beton  (2026-12-16)

## Corpus Check
- 245 files · ~145,761 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 2252 nodes · 5228 edges · 153 communities (121 shown, 32 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 493 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6b29cbfd`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- make_variant
- cms/services.py
- JalaliDatePicker.vue
- orders/views.py
- billing/views.py
- handlers.ts
- types/api.ts
- services/api.ts
- catalog/views.py
- catalog/services.py
- QuoteRequestItem
- orders/services.py
- products/[slug].vue
- AnimatedDropdown.vue
- هنربتن (Honar Beton) — UI/UX Design System & Frontend Decisions
- ZarinpalGateway
- accounts/views.py
- [orderNumber].vue
- dependencies
- billing/services.py
- ProductVariant
- errorMessage
- client_for
- ValidationError
- Software Requirements Specification (SRS)
- Software Requirements Specification (SRS)
- exceptions.py
- accounts/models.py
- accounts/services.py
- test_bulk_import_export.py
- SpecialistCategory
- http.ts
- specialists/[slug].vue
- specialists/tests/test_postgres.py
- ProductFilters.vue
- 3. Screen Rules & State Machines
- AdminSpecialistPortfolioViewSet
- quotes/[id].vue
- AuditLog
- billing/tests/conftest.py
- ProjectRequestSerializer
- format.ts
- estimator.vue
- products/index.vue
- HasAdminPermission
- test_requests.py
- AdminRole
- core/models.py
- AuthOtpModal.vue
- portfolio/index.vue
- User
- Notification
- specialists/views.py
- notifications/views.py
- orders/tests/conftest.py
- quotes/tests/conftest.py
- site.ts
- data.ts
- requests/[id].vue
- checkout.vue
- specialists/index.vue
- CartDrawer.vue
- project-request.vue
- generate_private_url
- validate_import_job
- make_staff
- Specialist
- AppHeader.vue
- UserProfileSerializer
- SMSDeliveryError
- test_otp_auth.py
- ProductCard.vue
- sms.py
- AdminProjectRequestSerializer
- mock-gateway.vue
- test_variants_quantities.py
- Command
- portfolio/[slug].vue
- SmartImage.vue
- account/index.vue
- orders/selectors.py
- CLAUDE.md — Honar Beton Backend Engineering Guide
- BaseModal.vue
- CountdownTimer.vue
- CapturingSMSProvider
- quantity.ts
- FakeResponse
- error.vue
- 0002_seed_roles.py
- 0002_product_specs_gin.py
- 0002_specialist_cities_gin.py
- AccountsConfig
- BillingConfig
- CatalogConfig
- isolated_import_dir
- CmsConfig
- CoreConfig
- NotificationsConfig
- OrdersConfig
- QuotesConfig
- SpecialistsConfig
- clear_cache
- app.vue
- media.ts
- tsconfig.json
- billing/migrations/0001_initial.py
- catalog/migrations/0001_initial.py
- cms/migrations/0001_initial.py
- core/migrations/0001_initial.py
- notifications/migrations/0001_initial.py
- orders/migrations/0001_initial.py
- 0002_initial.py
- quotes/migrations/0001_initial.py
- specialists/migrations/0001_initial.py
- ToastHost.vue
- privacy.vue
- terms.vue
- README.md

## God Nodes (most connected - your core abstractions)
1. `ValidationError` - 95 edges
2. `client_for()` - 66 edges
3. `make_variant()` - 61 edges
4. `AuditLog` - 51 edges
5. `errorMessage()` - 48 edges
6. `User` - 47 edges
7. `apiRequest()` - 43 edges
8. `make_staff()` - 42 edges
9. `NotFoundError` - 42 edges
10. `HasAdminPermission` - 41 edges

## Surprising Connections (you probably didn't know these)
- `test_patch_me_updates_profile_and_validates_national_id()` --uses--> `User`  [INFERRED]
  backend/apps/accounts/tests/test_otp_auth.py → backend/apps/accounts/models.py
- `test_variant_nested_crud_default_promotion_and_audit()` --uses--> `AuditLog`  [INFERRED]
  backend/apps/catalog/tests/test_variants_quantities.py → backend/apps/accounts/models.py
- `test_admin_system_settings_endpoint_and_rbac()` --uses--> `AuditLog`  [INFERRED]
  backend/apps/specialists/tests/test_requests.py → backend/apps/accounts/models.py
- `list_user_orders()` --uses--> `Order`  [INFERRED]
  backend/apps/orders/selectors.py → backend/apps/orders/models.py
- `RoleBriefSerializer` --uses--> `AdminRole`  [INFERRED]
  backend/apps/accounts/serializers.py → backend/apps/accounts/models.py

## Import Cycles
- None detected.

## Communities (153 total, 32 thin omitted)

### Community 0 - "make_variant"
Cohesion: 0.07
Nodes (78): ContractSnapshotManager, ContractSnapshotQuerySet, accept_contract(), deposit_paid_order(), gateway_callback(), key(), make_order(), pay_deposit() (+70 more)

### Community 1 - "cms/services.py"
Cohesion: 0.06
Nodes (55): Meta, Status, TeamPortfolio, TeamService, TeamServiceLead, get_admin_lead(), get_admin_portfolio(), get_admin_service() (+47 more)

### Community 2 - "JalaliDatePicker.vue"
Cohesion: 0.06
Nodes (55): activeView, CalendarCell, clearDate(), closePopup(), commitManualInput(), contentRef, controlRef, emit (+47 more)

### Community 3 - "orders/views.py"
Cohesion: 0.08
Nodes (32): AdminOrderSetShippingSerializer, AdminOrderStatusSerializer, CartItemAddSerializer, CartItemMutationResponseSerializer, CartItemQuantityUpdateSerializer, CartItemSerializer, CartResponseSerializer, Meta (+24 more)

### Community 4 - "billing/views.py"
Cohesion: 0.08
Nodes (35): build_contract_data(), _format_address(), render_contract(), render_contract_html(), AdminManualPaymentCreateSerializer, AdminPaymentStatusUpdateSerializer, ContractBriefSerializer, ContractExportSerializer (+27 more)

### Community 5 - "handlers.ts"
Cohesion: 0.06
Nodes (42): attributesFor(), buildCart(), buildCartItem(), buildContractData(), buildContractPreview(), CartRow, categoryFilters(), descendantSlugs() (+34 more)

### Community 6 - "types/api.ts"
Cohesion: 0.04
Nodes (50): MockOrder, ApiErrorEnvelope, CartItem, CategoryBrief, ContractBrief, ContractPreview, ContractResponse, ContractSnapshot (+42 more)

### Community 7 - "services/api.ts"
Cohesion: 0.07
Nodes (44): acceptContract(), addCartItem(), createOrder(), decideProjectRequest(), decideQuoteItem(), getCart(), getCategories(), getCategoryFilters() (+36 more)

### Community 8 - "catalog/views.py"
Cohesion: 0.10
Nodes (30): AdminCategoryAttributeSerializer, AdminCategorySerializer, AdminProductCreateSerializer, AdminProductSerializer, AdminProductVariantSerializer, AdminProductWriteSerializer, AdminVariantWriteSerializer, CategoryBriefSerializer (+22 more)

### Community 9 - "catalog/services.py"
Cohesion: 0.12
Nodes (45): Product, _apply_commit(), _attribute_snapshot(), _audit(), _blank_to_none(), category_chain(), _category_snapshot(), _cell_empty() (+37 more)

### Community 10 - "QuoteRequestItem"
Cohesion: 0.11
Nodes (27): Meta, QuoteRequest, QuoteRequestItem, Status, get_admin_quote_request(), get_user_quote_request(), list_admin_quote_requests(), list_user_quote_requests() (+19 more)

### Community 11 - "orders/services.py"
Cohesion: 0.12
Nodes (37): calculate_effective_quantity(), _coerce_positive_quantity(), Apply allow_decimal, MOQ and package-step ceiling rules. Returns…, test_quantity_rounding_moq_and_decimal_rules(), CheckoutLocked, PriceChanged, Cart, CartItem (+29 more)

### Community 12 - "products/[slug].vue"
Cohesion: 0.06
Nodes (35): adding, auth, breadcrumbItems, cart, doAddToCart(), effectiveInfo, effectiveQty, errors (+27 more)

### Community 13 - "AnimatedDropdown.vue"
Cohesion: 0.07
Nodes (36): activeIndex, attrs, choose(), close(), DropdownOption, emit, firstEnabled(), isInvalid (+28 more)

### Community 14 - "هنربتن (Honar Beton) — UI/UX Design System & Frontend Decisions"
Cohesion: 0.05
Nodes (37): 1. Stack & Commands, 2. Folder Map, 3. Routes, 4. API & Data Conventions, 5. UI Rules (short version — full detail in DESIGN_SYSTEM.md), 6. Assets & Placeholders, 7. Current Known Gaps / Next Steps, 8. Git Workflow (mandatory) (+29 more)

### Community 15 - "ZarinpalGateway"
Cohesion: 0.12
Nodes (17): get_payment_gateway(), MockZarinpalGateway, PaymentGateway, PaymentInitiation, PaymentVerification, ABC, In-memory sandbox adapter used by tests and local development., Zarinpal v4 REST adapter. Toman is converted to Rial only here. (+9 more)

### Community 16 - "accounts/views.py"
Cohesion: 0.11
Nodes (19): AuditLogSerializer, Meta, OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, RoleBriefSerializer, StaffCreateSerializer (+11 more)

### Community 17 - "[orderNumber].vue"
Cohesion: 0.07
Nodes (34): acceptContract(), accepted, accepting, actionLoading, addressText, auth, canRemoveExpired, cart (+26 more)

### Community 18 - "dependencies"
Cohesion: 0.06
Nodes (34): dependencies, lucide-vue-next, nuxt, pinia, @pinia/nuxt, vue, vue-router, devDependencies (+26 more)

### Community 19 - "billing/services.py"
Cohesion: 0.13
Nodes (28): ContractSnapshot, Meta, PaymentRecord, PaymentType, Status, accept_contract(), _audit(), build_financial_overview() (+20 more)

### Community 20 - "ProductVariant"
Cohesion: 0.11
Nodes (16): Category, CategoryAttribute, DataType, ImportJob, Meta, PricingType, ProductMedia, ProductVariant (+8 more)

### Community 21 - "errorMessage"
Cohesion: 0.08
Nodes (27): error, load(), loading, markAll(), marking, markOne(), notifications, ui (+19 more)

### Community 22 - "client_for"
Cohesion: 0.16
Nodes (24): client_for(), make_category(), make_customer(), _export_url(), _preview_url(), _template_url(), test_admin_catalog_rbac_matrix(), test_admin_crud_writes_audit_logs_with_before_after_and_ip() (+16 more)

### Community 23 - "ValidationError"
Cohesion: 0.20
Nodes (28): ValidationError, get_effective_max_active_requests(), admin_update_request_status(), _apply_portfolio_fields(), _apply_specialist_fields(), _audit(), _category_snapshot(), _clean_text() (+20 more)

### Community 24 - "Software Requirements Specification (SRS)"
Cohesion: 0.07
Nodes (27): 1.1. Purpose, 1.2. Technical Stack & Infrastructure, 1.3. Modular Monolith App Boundaries, 1. System Overview & Architectural Principles, 2. Global Business Rules & Cross-Cutting Concerns, 3.1. `accounts` & `core`, 3.2. `catalog` (Dynamic Specs & Variants), 3.3. `cart` & `quotes` (+19 more)

### Community 25 - "Software Requirements Specification (SRS)"
Cohesion: 0.07
Nodes (27): 1.1. Purpose, 1.2. Technical Stack & Infrastructure, 1.3. Modular Monolith App Boundaries, 1. System Overview & Architectural Principles, 2. Global Business Rules & Cross-Cutting Concerns, 3.1. `accounts` & `core`, 3.2. `catalog` (Dynamic Specs & Variants), 3.3. `cart` & `quotes` (+19 more)

### Community 26 - "exceptions.py"
Cohesion: 0.15
Nodes (22): APIException, _otp_hash(), request_otp(), verify_otp(), api_exception_handler(), _error_response(), _plain_details(), APIError (+14 more)

### Community 27 - "accounts/models.py"
Cohesion: 0.13
Nodes (16): Migration, AuditLogManager, AuditLogQuerySet, UserManager, normalize_phone(), PhoneNumberField, parametrize, test_normalize_phone_accepts_iranian_mobile_formats() (+8 more)

### Community 28 - "accounts/services.py"
Cohesion: 0.20
Nodes (23): create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), atomic, record_audit_log(), _role_snapshot() (+15 more)

### Community 29 - "test_bulk_import_export.py"
Cohesion: 0.18
Nodes (25): make_product(), admin_client(), admin_user(), _commit_url(), _export_url(), make_csv(), make_xlsx(), _preview_url() (+17 more)

### Community 30 - "SpecialistCategory"
Cohesion: 0.14
Nodes (19): Meta, ProjectRequest, SpecialistCategory, SpecialistPortfolioItem, SpecialistProposal, Status, admin_specialist_queryset(), get_admin_category() (+11 more)

### Community 31 - "http.ts"
Cohesion: 0.13
Nodes (20): auth, logout(), nav, route, ui, mockHandle(), cleanQuery(), clearTokens() (+12 more)

### Community 32 - "specialists/[slug].vue"
Cohesion: 0.08
Nodes (21): AttachmentItem, attachments, auth, breadcrumbItems, checkExisting(), cityDropdownOptions, errors, existingActive (+13 more)

### Community 33 - "specialists/tests/test_postgres.py"
Cohesion: 0.19
Nodes (18): admin_client(), CapturingMessageProvider, content_manager(), customer(), customer_client(), manager_client(), operator_client(), order_operator() (+10 more)

### Community 34 - "ProductFilters.vue"
Cohesion: 0.11
Nodes (17): icon, icons, props, emit, hasActiveFilters, props, selectCategory(), selectPricing() (+9 more)

### Community 35 - "3. Screen Rules & State Machines"
Cohesion: 0.10
Nodes (20): 1. Local Development & Demo Data, 2. Authentication, Errors & Permissions, 3.1 Catalog, fixed vs. quote items, and the mixed cart, 3.2 `PRICE_CHANGED` re-confirmation, 3.3 Checkout, shipping pause & order state machine, 3.4 Contract preview/acceptance & 5% deposit flow, 3.5 Private S3 signed URLs, 3.6 Specialists directory & brokerage (+12 more)

### Community 36 - "AdminSpecialistPortfolioViewSet"
Cohesion: 0.13
Nodes (7): AdminSpecialistCategoryViewSet, AdminSpecialistPortfolioViewSet, AdminSpecialistRequestViewSet, AdminSpecialistViewSet, extend_schema_view, ModelViewSet, ReadOnlyModelViewSet

### Community 37 - "quotes/[id].vue"
Cohesion: 0.11
Nodes (18): acceptedCount, busyItem, cart, decide(), error, load(), loading, mockError (+10 more)

### Community 38 - "AuditLog"
Cohesion: 0.17
Nodes (12): AuditLog, admin_client(), fixture, schema_category(), test_attribute_crud_validation_and_audit(), test_deleting_attribute_removes_stale_specs_from_products(), _make_job_via_preview(), django_db (+4 more)

### Community 39 - "billing/tests/conftest.py"
Cohesion: 0.18
Nodes (14): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+6 more)

### Community 40 - "ProjectRequestSerializer"
Cohesion: 0.18
Nodes (10): ProjectDecisionSerializer, ProjectRequestCreateSerializer, ProjectRequestSerializer, ProjectRequestDecideView, ProjectRequestDetailView, ProjectRequestListCreateView, PublicSpecialistDetailView, APIView (+2 more)

### Community 41 - "format.ts"
Cohesion: 0.20
Nodes (15): usePersian(), guestFromBody(), displayPhone(), formatNumber(), formatQty(), formatRemaining(), formatToman(), formatTomanCompact() (+7 more)

### Community 42 - "estimator.vue"
Cohesion: 0.13
Nodes (14): ESTIMATOR, EstimatorInput, QualityType, StructureType, area, floorOptions, floors, hasMaterials (+6 more)

### Community 43 - "products/index.vue"
Cohesion: 0.15
Nodes (17): activeChips, applySearch(), attrLabel(), categoryName(), clearFilters(), defaultVariant(), flatQuery, hasAnyFilter (+9 more)

### Community 44 - "HasAdminPermission"
Cohesion: 0.14
Nodes (8): HasAdminPermission, AdminCategoryAttributeViewSet, AdminCategoryViewSet, AdminImportJobViewSet, extend_schema_view, ModelViewSet, ReadOnlyModelViewSet, BasePermission

### Community 45 - "test_requests.py"
Cohesion: 0.33
Nodes (15): add_portfolio(), all_key_names(), create_request_via_api(), make_specialist(), make_specialist_category(), project_payload(), test_admin_specialist_crud_portfolio_audit_and_rbac(), test_public_specialist_list_filters_multi_category_city_and_hides_phone() (+7 more)

### Community 46 - "AdminRole"
Cohesion: 0.23
Nodes (12): AdminRole, Meta, AdminRoleSerializer, IdempotentCreateMixin, Apply Idempotency-Key protection to a DRF CreateAPIView., _client_for(), IdempotentRoleCreateView, test_failed_validation_does_not_cache_response_or_keep_lock() (+4 more)

### Community 47 - "core/models.py"
Cohesion: 0.20
Nodes (10): Meta, Singleton settings row holding platform-level defaults., SystemSetting, TimestampedModel, UUIDModel, Meta, SystemSettingSerializer, _snapshot() (+2 more)

### Community 48 - "AuthOtpModal.vue"
Cohesion: 0.13
Nodes (15): auth, code, codeInput, error, loading, onCodeInput(), phone, phoneInput (+7 more)

### Community 49 - "portfolio/index.vue"
Cohesion: 0.12
Nodes (14): applySearch(), categoryDropdownOptions, categoryOptions, flatQuery, hasFilters, locationDropdownOptions, locationOptions, query (+6 more)

### Community 50 - "User"
Cohesion: 0.30
Nodes (13): AbstractBaseUser, User, _client_for(), _make_user(), _role_map(), test_admin_permission_checks_role_staff_and_active_flags(), test_builtin_roles_are_seeded(), test_me_returns_role_and_permissions_for_staff_user() (+5 more)

### Community 51 - "Notification"
Cohesion: 0.18
Nodes (9): Meta, Notification, list_user_notifications(), unread_count(), create_notification(), mark_notifications_read(), shared_task, send_notification_task() (+1 more)

### Community 52 - "specialists/views.py"
Cohesion: 0.21
Nodes (8): StandardPageNumberPagination, AttachmentUploadResponseSerializer, AttachmentUploadSerializer, SpecialistCategoryTreeSerializer, ProjectRequestUploadAttachmentView, PublicSpecialistCategoryTreeView, PublicSpecialistListView, PageNumberPagination

### Community 53 - "notifications/views.py"
Cohesion: 0.24
Nodes (9): MarkReadResponseSerializer, MarkReadSerializer, Meta, NotificationListSerializer, NotificationSerializer, NotificationListView, NotificationMarkReadView, APIView (+1 more)

### Community 54 - "orders/tests/conftest.py"
Cohesion: 0.21
Nodes (12): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+4 more)

### Community 55 - "quotes/tests/conftest.py"
Cohesion: 0.21
Nodes (12): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+4 more)

### Community 56 - "site.ts"
Cohesion: 0.17
Nodes (11): isMock, year, mockCodeHint, icons, NavItem, site, values, isMock (+3 more)

### Community 57 - "data.ts"
Cohesion: 0.13
Nodes (13): categoryIndex, MockAttribute, mockCategories, mockCategoryAttributes, mockProducts, mockSpecialistCategories, mockSpecialists, mockSpecLabels (+5 more)

### Community 58 - "requests/[id].vue"
Cohesion: 0.13
Nodes (15): canMockProposal, confirmDecision, decide(), deciding, error, load(), loading, mockError (+7 more)

### Community 59 - "checkout.vue"
Cohesion: 0.15
Nodes (15): address, auth, cart, clearErrors(), confirmPriceChanges(), errors, priceChanges, profileIncomplete (+7 more)

### Community 60 - "specialists/index.vue"
Cohesion: 0.13
Nodes (13): applySearch(), categoryDropdownOptions, categoryOptions, cityDropdownOptions, flatQuery, hasFilters, route, router (+5 more)

### Community 61 - "CartDrawer.vue"
Cohesion: 0.15
Nodes (9): applyQuantity(), busyId, cart, drafts, removeItem(), resetDraft(), route, stepQuantity() (+1 more)

### Community 62 - "project-request.vue"
Cohesion: 0.13
Nodes (13): auth, cityDropdownOptions, errors, form, nextSteps, route, serviceDropdownOptions, serviceOptions (+5 more)

### Community 63 - "generate_private_url"
Cohesion: 0.26
Nodes (12): export_contract_url(), StorageServiceUnavailable, _build_client(), _client(), generate_private_url(), upload_private_file(), parametrize, test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash() (+4 more)

### Community 64 - "validate_import_job"
Cohesion: 0.21
Nodes (13): _is_empty(), Exception, Raised when an uploaded spreadsheet cannot be read., read_table(), TableReadError, write_workbook(), create_import_job(), export_products_xlsx() (+5 more)

### Community 65 - "make_staff"
Cohesion: 0.30
Nodes (13): make_staff(), admin_client(), content_manager(), customer(), customer_client(), manager_client(), operator_client(), order_operator() (+5 more)

### Community 66 - "Specialist"
Cohesion: 0.26
Nodes (12): Specialist, SpecialistType, AdminSpecialistBriefSerializer, AdminSpecialistCategorySerializer, AdminSpecialistSerializer, Meta, ProjectAttachmentUrlSerializer, PublicSpecialistDetailSerializer (+4 more)

### Community 67 - "AppHeader.vue"
Cohesion: 0.14
Nodes (7): auth, cart, mobileOpen, mobileSearch, route, search, ui

### Community 68 - "UserProfileSerializer"
Cohesion: 0.22
Nodes (5): UserProfileSerializer, MeView, extend_schema, RefreshTokenView, TokenRefreshView

### Community 69 - "SMSDeliveryError"
Cohesion: 0.32
Nodes (7): Exception, SMSDeliveryError, SmsIrProvider, test_sms_ir_provider_posts_bulk_message(), test_sms_ir_provider_rejects_error_payload(), test_sms_ir_provider_requires_credentials(), test_sms_ir_provider_wraps_network_error()

### Community 70 - "test_otp_auth.py"
Cohesion: 0.29
Nodes (9): _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id(), test_sms_failure_releases_rate_limit_and_otp() (+1 more)

### Community 71 - "ProductCard.vue"
Cohesion: 0.18
Nodes (10): hasPriceRange, image, inStock, isQuote, isQuoteOnly, moq, primaryMedia, props (+2 more)

### Community 72 - "sms.py"
Cohesion: 0.27
Nodes (5): ConsoleSMSProvider, get_sms_provider(), ABC, Development mock provider. Logs the OTP instead of sending an SMS., SMSProvider

### Community 73 - "AdminProjectRequestSerializer"
Cohesion: 0.29
Nodes (6): AdminProjectRequestSerializer, AdminProjectRequestStatusSerializer, AdminSpecialistProposalSerializer, ProposalSubmitSerializer, AdminSpecialistProposalView, AdminSpecialistRequestStatusView

### Community 74 - "mock-gateway.vue"
Cohesion: 0.20
Nodes (9): amount, auth, error, finish(), loading, orderNumber, paymentId, processing (+1 more)

### Community 75 - "test_variants_quantities.py"
Cohesion: 0.25
Nodes (6): admin_client(), category(), fixture, parametrize, test_variant_nested_crud_default_promotion_and_audit(), test_variant_validation_errors()

### Community 77 - "portfolio/[slug].vue"
Cohesion: 0.22
Nodes (7): breadcrumbItems, project, related, requestLink, route, slug, PublicTeamPortfolio

### Community 78 - "SmartImage.vue"
Cohesion: 0.22
Nodes (6): currentSrc, hasFailed, imgRef, isLoaded, props, roundedClass

### Community 79 - "account/index.vue"
Cohesion: 0.29
Nodes (7): auth, errors, form, save(), saving, sync(), ui

### Community 80 - "orders/selectors.py"
Cohesion: 0.48
Nodes (6): OrderRevisionLog, get_admin_order(), get_user_order(), list_admin_orders(), list_user_orders(), _order_detail_queryset()

### Community 81 - "CLAUDE.md — Honar Beton Backend Engineering Guide"
Cohesion: 0.29
Nodes (6): 1. Source of Truth & Architectural Paradigm, 2. Domain Boundaries (Django Apps), 3. Non-Negotiable Business Invariants, 4. Concurrency, Reliability & Testing, 5. Tooling & Workflow Rules (Plugins), CLAUDE.md — Honar Beton Backend Engineering Guide

### Community 82 - "BaseModal.vue"
Cohesion: 0.33
Nodes (6): emit, onKeydown(), panel, props, sizeClass, titleId

### Community 83 - "CountdownTimer.vue"
Cohesion: 0.29
Nodes (6): emit, expired, ms, now, props, wasExpired

### Community 84 - "CapturingSMSProvider"
Cohesion: 0.40
Nodes (3): CapturingSMSProvider, fixture, sms_provider()

### Community 86 - "quantity.ts"
Cohesion: 0.40
Nodes (5): validateQuantity(), calcEffectiveQuantity(), EffectiveQuantityResult, roundToStepDecimals(), stepDecimals()

### Community 89 - "error.vue"
Cohesion: 0.40
Nodes (3): code, is404, props

## Knowledge Gaps
- **511 isolated node(s):** `Migration`, `Migration`, `AuditLogManager`, `Migration`, `ContractSnapshotManager` (+506 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ValidationError` connect `ValidationError` to `make_variant`, `validate_import_job`, `cms/services.py`, `catalog/services.py`, `QuoteRequestItem`, `orders/services.py`, `test_variants_quantities.py`, `orders/selectors.py`, `billing/services.py`, `ProductVariant`, `exceptions.py`, `accounts/services.py`, `SpecialistCategory`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Why does `HasAdminPermission` connect `HasAdminPermission` to `cms/services.py`, `orders/views.py`, `billing/views.py`, `AdminSpecialistPortfolioViewSet`, `catalog/views.py`, `AdminProjectRequestSerializer`, `QuoteRequestItem`, `core/models.py`, `accounts/views.py`, `specialists/views.py`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Why does `BaseModel` connect `ProductVariant` to `make_variant`, `cms/services.py`, `Specialist`, `catalog/services.py`, `QuoteRequestItem`, `orders/services.py`, `AdminRole`, `core/models.py`, `orders/selectors.py`, `billing/services.py`, `Notification`, `accounts/models.py`, `SpecialistCategory`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `ValidationError` (e.g. with `create_role()` and `create_staff()`) actually correct?**
  _`ValidationError` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Are the 28 inferred relationships involving `AuditLog` (e.g. with `AuditLogSerializer` and `record_audit_log()`) actually correct?**
  _`AuditLog` has 28 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Migration`, `Migration`, `AuditLogManager` to the rest of the system?**
  _511 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `make_variant` be split into smaller, more focused modules?**
  _Cohesion score 0.07149122807017544 - nodes in this community are weakly interconnected._