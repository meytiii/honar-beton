# Graph Report - honar-beton  (2026-12-18)

## Corpus Check
- 255 files · ~142,134 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: .woff2 4, (none) 3, .example 2)

## Summary
- 2625 nodes · 6262 edges · 168 communities (117 shown, 51 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 825 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `077daba0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- make_variant
- cms/views.py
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
- 7. Pages & Component Specifications (implemented)
- sms.py
- accounts/serializers.py
- [orderNumber].vue
- package.json
- billing/services.py
- Category
- ref
- ProductVariant
- ValidationError
- User
- Cart
- exceptions.py
- accounts/models.py
- get_client_ip
- test_bulk_import_export.py
- Specialist
- http.ts
- specialists/[slug].vue
- specialists/tests/test_postgres.py
- ProductFilters.vue
- 3. Screen Rules & State Machines
- AdminSpecialistPortfolioViewSet
- quotes/[id].vue
- catalog/tests/test_postgres.py
- billing/tests/conftest.py
- ProjectRequestSerializer
- format.ts
- estimator.vue
- products/index.vue
- billing/views.py
- test_requests.py
- AdminRole
- core/models.py
- AuthOtpModal.vue
- portfolio/index.vue
- web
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
- OtpInput.vue
- AppHeader.vue
- django_urls
- orders/serializers.py
- HoldConfirmButton.vue
- ProductCard.vue
- jalali.ts
- SpecialistProposal
- mock-gateway.vue
- TeamPortfolio
- Command
- portfolio/[slug].vue
- SmartImage.vue
- account/index.vue
- AdminOrderViewSet
- NotFoundError
- BaseModal.vue
- CountdownTimer.vue
- CapturingSMSProvider
- quantity.ts
- cms/services.py
- test_openapi.py
- error.vue
- 0002_seed_roles.py
- 0002_product_specs_gin.py
- 0002_specialist_cities_gin.py
- django_apps
- TeamServiceLead
- AuditLog
- reveal.ts
- accounts/models.py
- status.ts
- AdminStaffViewSet
- Order
- AdminTeamPortfolioViewSet
- fold
- idempotency.py
- app.vue
- media.ts
- tsconfig.json
- django_db
- ui.ts
- PaymentRecordSerializer
- make_customer
- distribute
- notifications.vue
- CLAUDE.md — هنربتن Frontend Engineering Guide
- dependencies
- focusSlot
- celery.py
- layouts/account.vue
- هنربتن (Honar Beton) — UI/UX Design System & Frontend Decisions
- privacy.vue
- terms.vue
- README.md
- pages/index.vue
- scripts
- descendantSlugs
- nowIso
- 4. Core Business Logic & State Machines
- config/estimator.ts
- secrets
- AdminSpecialistCategoryViewSet
- buildCart
- buildContractPreview
- flattenClassValue
- utils/estimator.ts
- 4. Color System & Design Tokens
- ContractSnapshotQuerySet
- flattenSpecialistCategories
- ContractBrief
- PublicSpecialistDetail

## God Nodes (most connected - your core abstractions)
1. `ValidationError` - 96 edges
2. `Order` - 73 edges
3. `client_for()` - 68 edges
4. `make_variant()` - 68 edges
5. `ProductVariant` - 62 edges
6. `User` - 61 edges
7. `AuditLog` - 58 edges
8. `Product` - 47 edges
9. `CategoryAttribute` - 45 edges
10. `Category` - 43 edges

## Surprising Connections (you probably didn't know these)
- `5.1. Authentication & User Profile (`/auth/`, `/me/`)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → backend/apps/accounts/models.py
- `5.2. Public Catalog (`/catalog/`)` --references--> `CategoryAttribute`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → backend/apps/catalog/models.py
- `4.3. Order & Payment State Machine` --references--> `OrderRevisionLog`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → backend/apps/orders/models.py
- `4.4. Specialist Request Constraints` --references--> `Specialist`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → backend/apps/specialists/models.py
- `3.1. `accounts` & `core`` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → backend/apps/accounts/models.py

## Import Cycles
- 2-file cycle: `backend/apps/orders/services.py -> backend/apps/quotes/services.py -> backend/apps/orders/services.py`

## Communities (168 total, 51 thin omitted)

### Community 0 - "make_variant"
Cohesion: 0.07
Nodes (81): PaymentRecord, Meta, PaymentType, Status, accept_contract(), deposit_paid_order(), gateway_callback(), key() (+73 more)

### Community 1 - "cms/views.py"
Cohesion: 0.16
Nodes (14): get_public_service(), list_public_services(), AdminTeamPortfolioSerializer, Meta, AdminTeamServiceSerializer, Meta, PublicTeamServiceSerializer, Meta (+6 more)

### Community 2 - "JalaliDatePicker.vue"
Cohesion: 0.06
Nodes (37): activeView, CalendarCell, clearDate(), closePopup(), commitManualInput(), contentRef, controlRef, emit (+29 more)

### Community 3 - "orders/views.py"
Cohesion: 0.14
Nodes (18): AdminOrderSetShippingSerializer, AdminOrderStatusSerializer, CartItemAddSerializer, CartItemMutationResponseSerializer, CartItemQuantityUpdateSerializer, OrderDetailSerializer, Meta, OrderRevisionRequestSerializer (+10 more)

### Community 4 - "billing/views.py"
Cohesion: 0.09
Nodes (25): ContractExportSerializer, ContractPreviewSerializer, ContractResponseSerializer, ContractSnapshotSerializer, Meta, DepositInitiationResponseSerializer, FinancialOrderSummarySerializer, FinancialOverviewSerializer (+17 more)

### Community 5 - "handlers.ts"
Cohesion: 0.07
Nodes (16): CartRow, emptyDb(), Handler, load(), MockDB, MockGuest, MockLead, MockOrder (+8 more)

### Community 6 - "types/api.ts"
Cohesion: 0.04
Nodes (49): ApiErrorEnvelope, CartItem, CartItemMutationResponse, CartResponse, CategoryBrief, CategoryFilter, CategoryTree, ContractPreview (+41 more)

### Community 7 - "services/api.ts"
Cohesion: 0.07
Nodes (42): acceptContract(), addCartItem(), createOrder(), decideProjectRequest(), decideQuoteItem(), getCart(), getCategories(), getCategoryFilters() (+34 more)

### Community 8 - "catalog/views.py"
Cohesion: 0.07
Nodes (26): AdminCategoryAttributeSerializer, Meta, AdminCategorySerializer, Meta, AdminProductCreateSerializer, AdminProductSerializer, Meta, AdminProductVariantSerializer (+18 more)

### Community 9 - "catalog/services.py"
Cohesion: 0.11
Nodes (44): write_workbook(), _apply_commit(), _attribute_snapshot(), _audit(), _blank_to_none(), category_chain(), _category_snapshot(), _cell_empty() (+36 more)

### Community 10 - "QuoteRequestItem"
Cohesion: 0.08
Nodes (39): QuoteRequest, Meta, Status, QuoteRequestItem, Meta, Status, get_admin_quote_request(), get_user_quote_request() (+31 more)

### Community 11 - "orders/services.py"
Cohesion: 0.15
Nodes (27): calculate_effective_quantity(), _coerce_positive_quantity(), InvalidStateTransition, PriceChanged, add_accepted_quote_item_to_cart(), add_fixed_item(), add_pending_quote_item_to_cart(), _audit() (+19 more)

### Community 12 - "products/[slug].vue"
Cohesion: 0.05
Nodes (38): adding, auth, breadcrumbItems, cart, categorySlug, doAddToCart(), effectiveInfo, effectiveQty (+30 more)

### Community 13 - "AnimatedDropdown.vue"
Cohesion: 0.08
Nodes (32): activeIndex, attrs, choose(), close(), DropdownOption, emit, firstEnabled(), isInvalid (+24 more)

### Community 14 - "7. Pages & Component Specifications (implemented)"
Cohesion: 0.18
Nodes (11): 7. Pages & Component Specifications (implemented), Account (`/account/*`, `layouts/account.vue`), Cart & Checkout, Catalog & Product, Estimator (`/estimator`) — frontend-side, rates 1405, Forms & Guest Rules, Global shell, Home (`/`) (+3 more)

### Community 15 - "sms.py"
Cohesion: 0.05
Nodes (31): ConsoleSMSProvider, get_sms_provider(), SMSDeliveryError, SmsIrProvider, SMSProvider, FakeResponse, test_sms_ir_provider_posts_bulk_message(), fake_urlopen() (+23 more)

### Community 16 - "accounts/serializers.py"
Cohesion: 0.13
Nodes (13): AuditLogSerializer, Meta, OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, RoleBriefSerializer, Meta (+5 more)

### Community 17 - "[orderNumber].vue"
Cohesion: 0.06
Nodes (34): acceptContract(), accepted, accepting, actionLoading, addressText, auth, canRemoveExpired, cart (+26 more)

### Community 18 - "package.json"
Cohesion: 0.17
Nodes (14): devDependencies, tailwindcss@^4.3.5, @tailwindcss/vite@^4.3.5, @types/node@^24.0.0, typescript@^5.9.0, vue-tsc@^3.4.2, name, private (+6 more)

### Community 19 - "billing/services.py"
Cohesion: 0.15
Nodes (21): _audit(), build_financial_overview(), _callback_result(), _clean_optional_text(), export_contract_url(), handle_gateway_callback(), issue_payment_receipt_url(), normalize_payment_status() (+13 more)

### Community 20 - "Category"
Cohesion: 0.10
Nodes (22): Category, Meta, category_filters(), category_tree(), get_public_product(), list_public_products(), _product_queryset(), _value_sort_key() (+14 more)

### Community 21 - "ref"
Cohesion: 0.06
Nodes (23): isMock, year, icon, icons, image, images, props, icons (+15 more)

### Community 22 - "ProductVariant"
Cohesion: 0.07
Nodes (41): CategoryAttribute, DataType, Meta, Product, Meta, ProductMedia, Meta, ProductVariant (+33 more)

### Community 23 - "ValidationError"
Cohesion: 0.18
Nodes (29): ValidationError, get_effective_max_active_requests(), dispatch_user_notification(), admin_update_request_status(), _apply_portfolio_fields(), _apply_specialist_fields(), _audit(), _category_snapshot() (+21 more)

### Community 24 - "User"
Cohesion: 0.05
Nodes (51): User, _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id() (+43 more)

### Community 25 - "Cart"
Cohesion: 0.12
Nodes (18): Cart, Meta, remove_quote_item_from_cart(), 4.2. Hybrid Cart & Checkout Validation Rules, 5.1. Authentication & User Profile (`/auth/`, `/me/`), 5.2. Public Catalog (`/catalog/`), 5.3. Shopping Cart & Quotes (`/cart/`, `/quotes/`), 5.4. Orders, Contracts & Online Deposit (`/orders/`, `/payments/`) (+10 more)

### Community 26 - "exceptions.py"
Cohesion: 0.15
Nodes (13): _otp_hash(), request_otp(), verify_otp(), api_exception_handler(), _error_response(), _plain_details(), APIError, AuthenticationError (+5 more)

### Community 27 - "accounts/models.py"
Cohesion: 0.19
Nodes (9): normalize_phone(), PhoneNumberField, test_normalize_phone_accepts_iranian_mobile_formats(), test_normalize_phone_rejects_invalid_numbers(), _counts(), _run_seed(), test_seed_demo_data_is_idempotent_and_populates_all_sections(), test_seed_demo_data_requires_force_when_debug_false() (+1 more)

### Community 28 - "get_client_ip"
Cohesion: 0.21
Nodes (13): create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), record_audit_log(), _role_snapshot(), _staff_snapshot() (+5 more)

### Community 29 - "test_bulk_import_export.py"
Cohesion: 0.12
Nodes (28): ImportJob, Meta, Status, _mark_job_failed(), commit_import_job_task(), validate_import_job_task(), admin_client(), admin_user() (+20 more)

### Community 30 - "Specialist"
Cohesion: 0.13
Nodes (19): Specialist, Meta, SpecialistType, SpecialistCategory, Meta, admin_specialist_queryset(), get_admin_category(), get_public_specialist() (+11 more)

### Community 31 - "http.ts"
Cohesion: 0.16
Nodes (14): mockHandle(), resetMockDb(), ApiError, cleanQuery(), clearTokens(), getAccessToken(), isMockMode(), realRequest() (+6 more)

### Community 32 - "specialists/[slug].vue"
Cohesion: 0.08
Nodes (20): AttachmentItem, attachments, auth, breadcrumbItems, checkExisting(), cityDropdownOptions, errors, existingActive (+12 more)

### Community 33 - "specialists/tests/test_postgres.py"
Cohesion: 0.25
Nodes (13): admin_client(), CapturingMessageProvider, content_manager(), customer(), customer_client(), manager_client(), operator_client(), order_operator() (+5 more)

### Community 34 - "ProductFilters.vue"
Cohesion: 0.31
Nodes (6): emit, hasActiveFilters, props, selectCategory(), selectPricing(), toggleAttr()

### Community 35 - "3. Screen Rules & State Machines"
Cohesion: 0.12
Nodes (15): 2. Authentication, Errors & Permissions, 3.1 Catalog, fixed vs. quote items, and the mixed cart, 3.2 `PRICE_CHANGED` re-confirmation, 3.3 Checkout, shipping pause & order state machine, 3.4 Contract preview/acceptance & 5% deposit flow, 3.5 Private S3 signed URLs, 3.6 Specialists directory & brokerage, 3.7 Honar Beton Team showcase & lead form (+7 more)

### Community 36 - "AdminSpecialistPortfolioViewSet"
Cohesion: 0.17
Nodes (4): get_admin_specialist(), AdminSpecialistPortfolioViewSet, AdminSpecialistRequestViewSet, AdminSpecialistViewSet

### Community 37 - "quotes/[id].vue"
Cohesion: 0.10
Nodes (18): acceptedCount, busyItem, cart, decide(), error, isMock, load(), loading (+10 more)

### Community 38 - "catalog/tests/test_postgres.py"
Cohesion: 0.21
Nodes (8): _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres(), test_postgres_gin_index_exists_and_jsonb_filter_query_runs(), test_concurrent_duplicate_request_to_same_specialist_only_one_succeeds(), worker(), test_specialist_operating_cities_gin_index_exists()

### Community 39 - "billing/tests/conftest.py"
Cohesion: 0.18
Nodes (13): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+5 more)

### Community 40 - "ProjectRequestSerializer"
Cohesion: 0.13
Nodes (15): get_user_project_request(), list_admin_project_requests(), list_user_project_requests(), _request_queryset(), specialist_category_tree(), ProjectDecisionSerializer, ProjectRequestCreateSerializer, ProjectRequestSerializer (+7 more)

### Community 41 - "format.ts"
Cohesion: 0.22
Nodes (16): displayPhone(), formatDate(), formatNumber(), formatQty(), formatRemaining(), formatToman(), formatTomanCompact(), isValidIranMobile() (+8 more)

### Community 42 - "estimator.vue"
Cohesion: 0.20
Nodes (8): area, floorOptions, floors, hasMaterials, quality, requestLink, result, structure

### Community 43 - "products/index.vue"
Cohesion: 0.15
Nodes (17): activeChips, applySearch(), attrLabel(), categoryName(), clearFilters(), defaultVariant(), flatQuery, hasAnyFilter (+9 more)

### Community 45 - "test_requests.py"
Cohesion: 0.20
Nodes (20): ProjectRequest, Meta, Status, SpecialistPortfolioItem, Meta, add_portfolio(), all_key_names(), create_request_via_api() (+12 more)

### Community 46 - "AdminRole"
Cohesion: 0.21
Nodes (12): AdminRole, Meta, AdminRoleSerializer, Meta, IdempotentCreateMixin, _client_for(), IdempotentRoleCreateView, test_failed_validation_does_not_cache_response_or_keep_lock() (+4 more)

### Community 47 - "core/models.py"
Cohesion: 0.27
Nodes (5): SystemSetting, Meta, SystemSettingSerializer, Meta, AdminSystemSettingsView

### Community 48 - "AuthOtpModal.vue"
Cohesion: 0.12
Nodes (13): auth, code, error, loading, mockCodeHint, otpInput, phone, phoneInput (+5 more)

### Community 49 - "portfolio/index.vue"
Cohesion: 0.12
Nodes (14): applySearch(), categoryDropdownOptions, categoryOptions, flatQuery, hasFilters, locationDropdownOptions, locationOptions, query (+6 more)

### Community 50 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 51 - "Notification"
Cohesion: 0.15
Nodes (12): BaseModel, Meta, TimestampedModel, Meta, Notification, Meta, list_user_notifications(), unread_count() (+4 more)

### Community 52 - "specialists/views.py"
Cohesion: 0.14
Nodes (16): StandardPageNumberPagination, AdminSpecialistCategorySerializer, Meta, AttachmentUploadResponseSerializer, AttachmentUploadSerializer, PaginatedPublicSpecialistListSerializer, ProjectAttachmentUrlSerializer, PublicSpecialistDetailSerializer (+8 more)

### Community 53 - "notifications/views.py"
Cohesion: 0.29
Nodes (7): MarkReadResponseSerializer, MarkReadSerializer, NotificationListSerializer, NotificationSerializer, Meta, NotificationListView, NotificationMarkReadView

### Community 54 - "orders/tests/conftest.py"
Cohesion: 0.23
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 55 - "quotes/tests/conftest.py"
Cohesion: 0.21
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 57 - "data.ts"
Cohesion: 0.13
Nodes (12): categoryIndex, localProductImages, MockAttribute, mockCategories, mockCategoryAttributes, mockProducts, mockSpecialistCategories, mockSpecialists (+4 more)

### Community 58 - "requests/[id].vue"
Cohesion: 0.12
Nodes (15): canMockProposal, confirmDecision, decide(), deciding, error, isMock, load(), loading (+7 more)

### Community 59 - "checkout.vue"
Cohesion: 0.16
Nodes (14): address, auth, cart, clearErrors(), confirmPriceChanges(), errors, priceChanges, profileIncomplete (+6 more)

### Community 60 - "specialists/index.vue"
Cohesion: 0.14
Nodes (12): applySearch(), categoryDropdownOptions, categoryOptions, cityDropdownOptions, flatQuery, hasFilters, route, router (+4 more)

### Community 61 - "CartDrawer.vue"
Cohesion: 0.16
Nodes (8): applyQuantity(), busyId, cart, drafts, resetDraft(), route, stepQuantity(), ui

### Community 62 - "project-request.vue"
Cohesion: 0.13
Nodes (12): auth, cityDropdownOptions, errors, form, nextSteps, route, serviceDropdownOptions, serviceOptions (+4 more)

### Community 63 - "generate_private_url"
Cohesion: 0.24
Nodes (7): _build_client(), _client(), generate_private_url(), test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash(), test_generate_private_url_defaults_to_15_minute_expiry(), test_generate_private_url_rejects_invalid_expiry(), test_generate_private_url_requires_file_key()

### Community 64 - "validate_import_job"
Cohesion: 0.22
Nodes (6): _is_empty(), read_table(), TableReadError, create_import_job(), import_file_path(), validate_import_job()

### Community 65 - "make_staff"
Cohesion: 0.20
Nodes (17): client_for(), make_staff(), test_admin_crud_writes_audit_logs_with_before_after_and_ip(), admin_client(), admin_client(), admin_client(), admin_client(), content_manager() (+9 more)

### Community 66 - "OtpInput.vue"
Cohesion: 0.05
Nodes (28): arcEls, burstEl, busy, cellExists(), DigitAnim, digitEls, glowEls, gridCols (+20 more)

### Community 67 - "AppHeader.vue"
Cohesion: 0.06
Nodes (37): activeNavIndex, activeResult, auth, cart, catalog, catalogError, catalogLoaded, catalogLoading (+29 more)

### Community 68 - "django_urls"
Cohesion: 0.13
Nodes (3): AdminRoleViewSet, AuditLogViewSet, RefreshTokenView

### Community 69 - "orders/serializers.py"
Cohesion: 0.09
Nodes (14): ContractBriefSerializer, Meta, CartItemSerializer, Meta, CartResponseSerializer, OrderItemSerializer, Meta, OrderRevisionSerializer (+6 more)

### Community 70 - "HoldConfirmButton.vue"
Cohesion: 0.18
Nodes (20): attachGlobalListeners(), busy, clearHoldTimer(), clearResetTimer(), detachGlobalListeners(), emit, fired, holding (+12 more)

### Community 71 - "ProductCard.vue"
Cohesion: 0.20
Nodes (9): hasPriceRange, image, inStock, isQuote, isQuoteOnly, moq, primaryMedia, props (+1 more)

### Community 72 - "jalali.ts"
Cohesion: 0.25
Nodes (18): d2g(), d2j(), div(), g2d(), getJalaliMonthDays(), getTodayJalali(), GregorianDate, gregorianToJalali() (+10 more)

### Community 73 - "SpecialistProposal"
Cohesion: 0.12
Nodes (14): SpecialistProposal, Meta, get_admin_project_request(), AdminProjectRequestSerializer, Meta, AdminProjectRequestStatusSerializer, AdminSpecialistProposalSerializer, Meta (+6 more)

### Community 74 - "mock-gateway.vue"
Cohesion: 0.20
Nodes (8): amount, auth, error, loading, orderNumber, paymentId, processing, route

### Community 75 - "TeamPortfolio"
Cohesion: 0.18
Nodes (11): TeamPortfolio, Meta, get_admin_portfolio(), get_admin_service(), get_public_portfolio(), list_admin_portfolio(), list_public_portfolio(), PublicTeamPortfolioSerializer (+3 more)

### Community 77 - "portfolio/[slug].vue"
Cohesion: 0.22
Nodes (7): breadcrumbItems, jsonLd, project, related, requestLink, route, slug

### Community 78 - "SmartImage.vue"
Cohesion: 0.15
Nodes (9): currentSrc, hasFailed, imgRef, isLoaded, props, roundedClass, SeoText, vue@^3.5.46 (+1 more)

### Community 79 - "account/index.vue"
Cohesion: 0.29
Nodes (7): auth, errors, form, save(), saving, sync(), ui

### Community 80 - "AdminOrderViewSet"
Cohesion: 0.16
Nodes (7): list_user_orders(), OrderCreateSerializer, OrderListSerializer, Meta, AdminOrderViewSet, OrderListCreateView, action()

### Community 81 - "NotFoundError"
Cohesion: 0.14
Nodes (18): get_user_contract(), NotFoundError, OrderItem, Meta, PricingSource, OrderRevisionLog, Meta, get_admin_order() (+10 more)

### Community 82 - "BaseModal.vue"
Cohesion: 0.33
Nodes (6): emit, onKeydown(), panel, props, sizeClass, titleId

### Community 83 - "CountdownTimer.vue"
Cohesion: 0.29
Nodes (6): emit, expired, ms, now, props, wasExpired

### Community 86 - "quantity.ts"
Cohesion: 0.50
Nodes (3): EffectiveQuantityResult, roundToStepDecimals(), stepDecimals()

### Community 87 - "cms/services.py"
Cohesion: 0.31
Nodes (16): _audit(), _clean_text(), create_portfolio(), create_service(), create_team_lead(), delete_portfolio(), delete_service(), _generate_tracking_code() (+8 more)

### Community 89 - "error.vue"
Cohesion: 0.33
Nodes (3): code, is404, props

### Community 93 - "django_apps"
Cohesion: 0.07
Nodes (9): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, NotificationsConfig, OrdersConfig, QuotesConfig (+1 more)

### Community 94 - "TeamServiceLead"
Cohesion: 0.22
Nodes (9): TeamServiceLead, Meta, Status, get_admin_lead(), list_admin_leads(), AdminTeamLeadStatusSerializer, AdminTeamServiceLeadSerializer, Meta (+1 more)

### Community 95 - "AuditLog"
Cohesion: 0.17
Nodes (11): AuditLog, Meta, TeamService, Meta, test_admin_cms_portfolio_crud_public_reads_rbac_and_audit(), test_admin_cms_services_crud_rbac_audit_and_public(), test_team_lead_form_and_admin_status_management(), 1. Local Development & Demo Data (+3 more)

### Community 96 - "reveal.ts"
Cohesion: 0.21
Nodes (11): ensureObserver(), META, mounted(), parseBinding(), prefersReducedMotion(), RevealMeta, RevealOptions, RevealValue (+3 more)

### Community 97 - "accounts/models.py"
Cohesion: 0.18
Nodes (5): AuditLogManager, AuditLogQuerySet, UserManager, UUIDModel, Meta

### Community 98 - "status.ts"
Cohesion: 0.15
Nodes (11): CART_QUOTE_STATUS_LABEL, ORDER_STATUS, PAYMENT_STATUS, PAYMENT_TYPE_LABEL, PROJECT_STATUS, QUOTE_ITEM_STATUS, QUOTE_STATUS, SHIPPING_METHOD_LABEL (+3 more)

### Community 99 - "AdminStaffViewSet"
Cohesion: 0.23
Nodes (5): StaffCreateSerializer, StaffReadSerializer, Meta, StaffUpdateSerializer, AdminStaffViewSet

### Community 100 - "Order"
Cohesion: 0.21
Nodes (10): ContractSnapshot, Meta, accept_contract(), initiate_deposit_payment(), Order, Meta, ShippingMethod, Status (+2 more)

### Community 101 - "AdminTeamPortfolioViewSet"
Cohesion: 0.18
Nodes (3): list_admin_services(), AdminTeamPortfolioViewSet, AdminTeamServiceViewSet

### Community 102 - "fold"
Cohesion: 0.24
Nodes (12): celebrate(), charge(), drawWire(), fold(), later(), measure(), placeWire(), play() (+4 more)

### Community 103 - "idempotency.py"
Cohesion: 0.36
Nodes (9): IdempotencyConflict, IdempotencyInProgress, IdempotencyKeyRequired, _actor_scope(), _cache_keys(), _idempotency_key(), _replay(), _request_fingerprint() (+1 more)

### Community 107 - "django_db"
Cohesion: 0.14
Nodes (11): Migration, Migration, ContractSnapshotManager, Migration, Migration, Migration, Migration, Migration (+3 more)

### Community 108 - "ui.ts"
Cohesion: 0.29
Nodes (8): removeItem(), requestOtp(), verifyOtp(), useAuthStore, useCartStore, Toast, useUiStore, pinia

### Community 109 - "PaymentRecordSerializer"
Cohesion: 0.29
Nodes (6): AdminManualPaymentCreateSerializer, AdminPaymentStatusUpdateSerializer, PaymentRecordSerializer, Meta, AdminManualPaymentView, AdminPaymentStatusView

### Community 110 - "make_customer"
Cohesion: 0.31
Nodes (8): make_customer(), test_recursive_category_tree_paths_and_public_nesting(), _customer(), test_dispatch_creates_in_app_notification_and_sends_sms(), test_mark_notifications_read_specific_and_all(), test_notifications_require_auth_and_are_owner_scoped(), test_sms_failure_still_persists_notification(), send_message()

### Community 111 - "distribute"
Cohesion: 0.40
Nodes (10): clearAt(), commit(), distribute(), emit, handleInput(), handleKeydown(), handlePaste(), leaveError() (+2 more)

### Community 112 - "notifications.vue"
Cohesion: 0.22
Nodes (8): error, load(), loading, markAll(), marking, notifications, ui, unread

### Community 113 - "CLAUDE.md — هنربتن Frontend Engineering Guide"
Cohesion: 0.22
Nodes (7): 1. Stack & Commands, 2. Folder Map, 3. Routes, 6. Assets & Placeholders, 7. Current Known Gaps / Next Steps, 9. Codebase Graph (graphify) — mandatory first reference, CLAUDE.md — هنربتن Frontend Engineering Guide

### Community 114 - "dependencies"
Cohesion: 0.22
Nodes (9): dependencies, lucide-vue-next@^1.0.0, nuxt@^4.7.1, pinia@^4.1.0, @pinia/nuxt@^1.0.3, vue-router@^4.6.0, nuxt, @pinia/nuxt (+1 more)

### Community 115 - "focusSlot"
Cohesion: 0.29
Nodes (7): firstEmpty(), focusFirst(), focusLast(), focusSlot(), handleFocus(), reset(), stopAnimations()

### Community 116 - "celery.py"
Cohesion: 0.17
Nodes (3): main(), 8. Git Workflow (mandatory), 11. Git Workflow (mandatory)

### Community 117 - "layouts/account.vue"
Cohesion: 0.29
Nodes (5): auth, logout(), nav, route, ui

### Community 118 - "هنربتن (Honar Beton) — UI/UX Design System & Frontend Decisions"
Cohesion: 0.20
Nodes (11): usePageSeo(), 5. UI Rules (short version — full detail in DESIGN_SYSTEM.md), 10. Open Items for the Client / Next Phases, 1. Visual Philosophy & RTL Architecture, 2. Brand & Content Decisions (from interview), 3. Tech Stack & Project Setup (contract-mandated), 6. Layout, Spacing, Radius & Elevation, 8. SEO & Metadata (implemented) (+3 more)

### Community 144 - "pages/index.vue"
Cohesion: 0.33
Nodes (6): categoryCounts, collectSlugs(), featuredPortfolio, founderFeatures, ktmFeatures, pathwayIcons

### Community 146 - "scripts"
Cohesion: 0.29
Nodes (7): scripts, build, dev, dev:mock, postinstall, preview, typecheck

### Community 147 - "descendantSlugs"
Cohesion: 0.53
Nodes (6): attributesFor(), categoryFilters(), descendantSlugs(), findCategory(), flattenCategories(), productQuery()

### Community 149 - "nowIso"
Cohesion: 0.33
Nodes (6): expireQuotes(), nowIso(), pushNotification(), recalcOrder(), recomputeQuoteStatus(), rid()

### Community 152 - "4. Core Business Logic & State Machines"
Cohesion: 0.33
Nodes (6): 4.1. Quantity Calculation Rule (MOQ & Step Rounding), 4.2. Hybrid Cart & Checkout Validation Rules, 4.3. Order & Payment State Machine, 4.4. Specialist Request Constraints, 4.5. Category-Specific Excel Bulk Import Pipeline, 4. Core Business Logic & State Machines

### Community 153 - "config/estimator.ts"
Cohesion: 0.40
Nodes (4): ESTIMATOR, EstimatorInput, QualityType, StructureType

### Community 156 - "buildCart"
Cohesion: 0.67
Nodes (4): buildCart(), buildCartItem(), findQuoteItem(), findVariant()

### Community 157 - "buildContractPreview"
Cohesion: 0.50
Nodes (4): buildContractData(), buildContractPreview(), escapeHtml(), renderContractHtml()

### Community 158 - "flattenClassValue"
Cohesion: 0.67
Nodes (3): ClassValue, cn(), flattenClassValue()

### Community 160 - "4. Color System & Design Tokens"
Cohesion: 0.50
Nodes (4): 4. Color System & Design Tokens, Color rules, Core tokens (`app/assets/css/main.css` → `@theme`), Semantic status colors

## Knowledge Gaps
- **1 isolated node(s):** `./.nuxt/tsconfig.json`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1016 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **51 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `summary()` connect `ref` to `User`, `test_bulk_import_export.py`?**
  _High betweenness centrality (0.346) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `ValidationError` (e.g. with `create_role()` and `create_staff()`) actually correct?**
  _`ValidationError` has 18 INFERRED edges - model-reasoned connections that need verification._
- **What connects `./.nuxt/tsconfig.json` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `make_variant` be split into smaller, more focused modules?**
  _Cohesion score 0.06555462885738116 - nodes in this community are weakly interconnected._
- **Why does `3.2. `catalog` (Dynamic Specs & Variants)` connect `test_bulk_import_export.py` to `User`, `Category`, `ref`, `ProductVariant`?**
  _High betweenness centrality (0.172) - this node is a cross-community bridge._
- **Are the 55 inferred relationships involving `Order` (e.g. with `accept_contract()` and `build_financial_overview()`) actually correct?**
  _`Order` has 55 INFERRED edges - model-reasoned connections that need verification._
- **Should `JalaliDatePicker.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.06090808416389812 - nodes in this community are weakly interconnected._