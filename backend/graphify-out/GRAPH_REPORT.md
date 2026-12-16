# Graph Report - backend  (2026-12-16)

## Corpus Check
- 142 files · ~46,231 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 1214 nodes · 3578 edges · 68 communities (39 shown, 29 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 546 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `02b28e13`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- views.py
- services.py
- web
- User
- make_customer
- django_apps
- pytest
- NotFoundError
- make_staff
- test_attributes_specs.py
- test_admin_catalog.py
- UserManager
- catalog/services.py
- billing/views.py
- AdminRole
- APIView
- accounts/models.py
- Software Requirements Specification (SRS)
- orders/views.py
- Order
- quotes/views.py
- orders/services.py
- test_bulk_import_export.py
- HasAdminPermission
- AdminCategoryAttributeViewSet
- AdminProductVariantViewSet
- test_rbac_audit.py
- Category
- OrderItem
- orders/tests/test_postgres.py
- AdminCategoryViewSet
- Cart
- make_staff
- quotes/services.py
- CategoryTreeSerializer
- catalog/views.py
- accounts/serializers.py
- catalog/tests/test_postgres.py
- AdminProductViewSet
- ContractSnapshot
- accounts/urls.py
- 0002_seed_roles.py
- 0002_product_specs_gin.py
- AuditLogQuerySet
- ContractSnapshotQuerySet

## God Nodes (most connected - your core abstractions)
1. `Order` - 67 edges
2. `ProductVariant` - 66 edges
3. `ValidationError` - 64 edges
4. `make_variant()` - 63 edges
5. `client_for()` - 45 edges
6. `User` - 44 edges
7. `AuditLog` - 42 edges
8. `Product` - 41 edges
9. `Category` - 36 edges
10. `CategoryAttribute` - 36 edges

## Surprising Connections (you probably didn't know these)
- `5.1. Authentication & User Profile (`/auth/`, `/me/`)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `4.1. Quantity Calculation Rule (MOQ & Step Rounding)` --references--> `ProductVariant`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/catalog/models.py
- `4.3. Order & Payment State Machine` --references--> `OrderRevisionLog`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/orders/models.py
- `3.1. `accounts` & `core`` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `5.6. Dedicated Administrative Panel APIs (`/admin/`)` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py

## Import Cycles
- 2-file cycle: `apps/orders/services.py -> apps/quotes/services.py -> apps/orders/services.py`

## Communities (68 total, 29 thin omitted)

### Community 0 - "views.py"
Cohesion: 0.14
Nodes (9): OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, UserProfileSerializer, Meta, MeView, OTPRequestView (+1 more)

### Community 1 - "services.py"
Cohesion: 0.06
Nodes (53): create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), _otp_hash(), record_audit_log(), request_otp() (+45 more)

### Community 2 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 3 - "User"
Cohesion: 0.13
Nodes (14): User, _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id() (+6 more)

### Community 4 - "make_customer"
Cohesion: 0.06
Nodes (35): ConsoleSMSProvider, get_sms_provider(), SMSDeliveryError, SmsIrProvider, SMSProvider, FakeResponse, test_sms_ir_provider_posts_bulk_message(), fake_urlopen() (+27 more)

### Community 5 - "django_apps"
Cohesion: 0.07
Nodes (9): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, NotificationsConfig, OrdersConfig, QuotesConfig (+1 more)

### Community 6 - "pytest"
Cohesion: 0.05
Nodes (28): CapturingSMSProvider, sms_provider(), get_payment_gateway(), MockZarinpalGateway, PaymentGateway, PaymentInitiation, PaymentVerification, ZarinpalGateway (+20 more)

### Community 7 - "NotFoundError"
Cohesion: 0.28
Nodes (11): get_user_contract(), NotFoundError, get_user_order(), list_admin_orders(), _order_detail_queryset(), delete_cart_item(), get_admin_quote_request(), get_user_quote_request() (+3 more)

### Community 8 - "make_staff"
Cohesion: 0.20
Nodes (14): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+6 more)

### Community 9 - "test_attributes_specs.py"
Cohesion: 0.29
Nodes (4): admin_client(), schema_category(), test_attribute_crud_validation_and_audit(), test_product_specs_validated_against_inherited_schema()

### Community 10 - "test_admin_catalog.py"
Cohesion: 0.31
Nodes (9): client_for(), _export_url(), _preview_url(), _template_url(), test_admin_catalog_rbac_matrix(), test_admin_crud_writes_audit_logs_with_before_after_and_ip(), test_admin_error_envelopes_and_duplicate_validations(), test_product_media_validation_and_replacement() (+1 more)

### Community 13 - "catalog/services.py"
Cohesion: 0.05
Nodes (86): TableReadError, write_workbook(), CategoryAttribute, DataType, Meta, Product, Meta, ProductMedia (+78 more)

### Community 16 - "billing/views.py"
Cohesion: 0.08
Nodes (31): HasAdminPermission, AdminManualPaymentCreateSerializer, AdminPaymentStatusUpdateSerializer, ContractExportSerializer, ContractPreviewSerializer, ContractResponseSerializer, ContractSnapshotSerializer, Meta (+23 more)

### Community 18 - "AdminRole"
Cohesion: 0.21
Nodes (12): AdminRole, Meta, AdminRoleSerializer, Meta, IdempotentCreateMixin, _client_for(), IdempotentRoleCreateView, test_failed_validation_does_not_cache_response_or_keep_lock() (+4 more)

### Community 19 - "APIView"
Cohesion: 0.19
Nodes (10): CategoryFilterSerializer, ImportJobSerializer, Meta, ImportUploadSerializer, ExportProductsView, ImportCommitView, ImportPreviewView, ImportTemplateView (+2 more)

### Community 21 - "accounts/models.py"
Cohesion: 0.12
Nodes (15): Migration, AuditLogManager, Migration, ContractSnapshotManager, Migration, BaseModel, Meta, TimestampedModel (+7 more)

### Community 25 - "Software Requirements Specification (SRS)"
Cohesion: 0.13
Nodes (14): 1.1. Purpose, 1.2. Technical Stack & Infrastructure, 1.3. Modular Monolith App Boundaries, 1. System Overview & Architectural Principles, 2. Global Business Rules & Cross-Cutting Concerns, 4.1. Quantity Calculation Rule (MOQ & Step Rounding), 4.2. Hybrid Cart & Checkout Validation Rules, 4.3. Order & Payment State Machine (+6 more)

### Community 29 - "orders/views.py"
Cohesion: 0.07
Nodes (34): ContractBriefSerializer, Meta, get_admin_order(), list_user_orders(), AdminOrderSetShippingSerializer, AdminOrderStatusSerializer, CartItemAddSerializer, CartItemMutationResponseSerializer (+26 more)

### Community 31 - "Order"
Cohesion: 0.06
Nodes (84): AuditLog, Meta, PaymentRecord, Meta, PaymentType, Status, accept_contract(), deposit_paid_order() (+76 more)

### Community 32 - "quotes/views.py"
Cohesion: 0.12
Nodes (17): AdminQuoteRequestSerializer, Meta, AdminQuoteUserSerializer, QuoteDecisionSerializer, QuoteItemReadSerializer, Meta, QuoteItemRespondSerializer, QuoteRequestSerializer (+9 more)

### Community 34 - "orders/services.py"
Cohesion: 0.18
Nodes (24): initiate_deposit_payment(), ConflictError, InvalidStateTransition, PriceChanged, add_accepted_quote_item_to_cart(), add_pending_quote_item_to_cart(), _audit(), _compute_cart_blockers() (+16 more)

### Community 39 - "test_bulk_import_export.py"
Cohesion: 0.17
Nodes (24): ImportJob, Meta, Status, admin_client(), admin_user(), _commit_url(), _export_url(), make_csv() (+16 more)

### Community 40 - "HasAdminPermission"
Cohesion: 0.21
Nodes (5): StaffCreateSerializer, StaffReadSerializer, Meta, StaffUpdateSerializer, AdminStaffViewSet

### Community 41 - "AdminCategoryAttributeViewSet"
Cohesion: 0.32
Nodes (3): AdminCategoryAttributeSerializer, Meta, AdminCategoryAttributeViewSet

### Community 42 - "AdminProductVariantViewSet"
Cohesion: 0.33
Nodes (5): AdminProductVariantSerializer, Meta, AdminVariantWriteSerializer, Meta, AdminProductVariantViewSet

### Community 43 - "test_rbac_audit.py"
Cohesion: 0.51
Nodes (10): _client_for(), _make_user(), _role_map(), test_admin_permission_checks_role_staff_and_active_flags(), test_builtin_roles_are_seeded(), test_me_returns_role_and_permissions_for_staff_user(), test_rbac_enforced_on_admin_endpoints(), test_role_crud_audit_log_and_immutability() (+2 more)

### Community 44 - "Category"
Cohesion: 0.12
Nodes (17): Category, Meta, make_category(), make_product(), test_auto_generated_slugs_are_unique(), test_category_move_rejected_when_descendant_product_specs_become_invalid(), test_category_move_updates_descendant_paths_and_blocks_cycles(), test_duplicate_slug_and_unknown_parent_validation() (+9 more)

### Community 45 - "OrderItem"
Cohesion: 0.18
Nodes (10): OrderItem, Meta, PricingSource, OrderRevisionLog, Meta, OrderItemSerializer, Meta, OrderRevisionSerializer (+2 more)

### Community 46 - "orders/tests/test_postgres.py"
Cohesion: 0.25
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 47 - "AdminCategoryViewSet"
Cohesion: 0.20
Nodes (4): AdminCategorySerializer, Meta, AdminCategoryViewSet, AdminImportJobViewSet

### Community 49 - "Cart"
Cohesion: 0.22
Nodes (9): Cart, Meta, remove_quote_item_from_cart(), 5.1. Authentication & User Profile (`/auth/`, `/me/`), 5.3. Shopping Cart & Quotes (`/cart/`, `/quotes/`), 5.4. Orders, Contracts & Online Deposit (`/orders/`, `/payments/`), 5.5. Specialists Brokerage & Execution Team (`/specialists/`, `/team/`), 5.6. Dedicated Administrative Panel APIs (`/admin/`) (+1 more)

### Community 50 - "make_staff"
Cohesion: 0.21
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 51 - "quotes/services.py"
Cohesion: 0.18
Nodes (17): QuoteRequest, Meta, Status, QuoteRequestItem, Meta, Status, _compute_request_status(), decide_quote_item() (+9 more)

### Community 52 - "CategoryTreeSerializer"
Cohesion: 0.40
Nodes (4): category_tree(), CategoryTreeSerializer, Meta, PublicCategoryTreeView

### Community 53 - "catalog/views.py"
Cohesion: 0.22
Nodes (5): PublicProductSerializer, Meta, PublicProductDetailView, PublicProductListView, StandardPageNumberPagination

### Community 54 - "accounts/serializers.py"
Cohesion: 0.29
Nodes (6): normalize_phone(), PhoneNumberField, RoleBriefSerializer, Meta, test_normalize_phone_accepts_iranian_mobile_formats(), test_normalize_phone_rejects_invalid_numbers()

### Community 55 - "catalog/tests/test_postgres.py"
Cohesion: 0.19
Nodes (7): _is_empty(), read_table(), _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres(), test_postgres_gin_index_exists_and_jsonb_filter_query_runs()

### Community 56 - "AdminProductViewSet"
Cohesion: 0.17
Nodes (12): AdminProductCreateSerializer, AdminProductSerializer, Meta, AdminProductWriteSerializer, CategoryBriefSerializer, Meta, ProductMediaSerializer, Meta (+4 more)

### Community 58 - "accounts/urls.py"
Cohesion: 0.11
Nodes (5): AuditLogSerializer, Meta, AdminRoleViewSet, AuditLogViewSet, RefreshTokenView

## Knowledge Gaps
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ProductVariant` connect `catalog/services.py` to `quotes/views.py`, `orders/services.py`, `test_bulk_import_export.py`, `AdminProductVariantViewSet`, `test_admin_catalog.py`, `Category`, `OrderItem`, `quotes/services.py`, `accounts/models.py`, `catalog/views.py`, `catalog/tests/test_postgres.py`, `AdminProductViewSet`, `Software Requirements Specification (SRS)`, `orders/views.py`, `Order`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **Are the 49 inferred relationships involving `Order` (e.g. with `accept_contract()` and `build_financial_overview()`) actually correct?**
  _`Order` has 49 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14 - nodes in this community are weakly interconnected._
- **Why does `User` connect `User` to `views.py`, `services.py`, `make_customer`, `make_staff`, `catalog/services.py`, `AdminRole`, `accounts/models.py`, `Software Requirements Specification (SRS)`, `Order`, `test_bulk_import_export.py`, `HasAdminPermission`, `test_rbac_audit.py`, `Category`, `OrderItem`, `orders/tests/test_postgres.py`, `Cart`, `quotes/services.py`, `accounts/serializers.py`, `catalog/tests/test_postgres.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `ProductVariant` (e.g. with `list_public_products()` and `_product_queryset()`) actually correct?**
  _`ProductVariant` has 44 INFERRED edges - model-reasoned connections that need verification._
- **Should `services.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05506329113924051 - nodes in this community are weakly interconnected._
- **Why does `Order` connect `Order` to `services.py`, `orders/services.py`, `NotFoundError`, `catalog/services.py`, `orders/tests/test_postgres.py`, `OrderItem`, `Cart`, `accounts/models.py`, `Software Requirements Specification (SRS)`, `orders/views.py`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._