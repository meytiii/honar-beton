# Graph Report - backend  (2026-12-16)

## Corpus Check
- 127 files · ~37,239 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 1020 nodes · 2862 edges · 63 communities (36 shown, 27 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 450 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2e716520`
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
- QuoteRequest
- ImportJob
- AuditLog
- test_admin_catalog.py
- UserManager
- catalog/services.py
- APIView
- django_conf
- orders/views.py
- make_variant
- quotes/views.py
- orders/services.py
- test_bulk_import_export.py
- HasAdminPermission
- catalog/serializers.py
- AdminProductVariantViewSet
- CategoryAttribute
- Category
- ProductVariant
- orders/tests/test_postgres.py
- HasAdminPermission
- QuoteRequestItem
- make_staff
- quotes/services.py
- Order
- catalog/views.py
- accounts/serializers.py
- catalog/tests/test_postgres.py
- AdminProductViewSet
- UserProfileSerializer
- AuditLogViewSet

## God Nodes (most connected - your core abstractions)
1. `ProductVariant` - 66 edges
2. `ValidationError` - 52 edges
3. `Order` - 45 edges
4. `User` - 43 edges
5. `make_variant()` - 43 edges
6. `Product` - 41 edges
7. `AuditLog` - 39 edges
8. `client_for()` - 38 edges
9. `Category` - 36 edges
10. `CategoryAttribute` - 36 edges

## Surprising Connections (you probably didn't know these)
- `4.1. Quantity Calculation Rule (MOQ & Step Rounding)` --references--> `ProductVariant`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/catalog/models.py
- `3.1. `accounts` & `core`` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `5.6. Dedicated Administrative Panel APIs (`/admin/`)` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `3.2. `catalog` (Dynamic Specs & Variants)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `3.3. `cart` & `quotes`` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py

## Import Cycles
- 2-file cycle: `apps/orders/services.py -> apps/quotes/services.py -> apps/orders/services.py`

## Communities (63 total, 27 thin omitted)

### Community 0 - "views.py"
Cohesion: 0.15
Nodes (8): OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, MeView, OTPRequestView, OTPVerifyView, RefreshTokenView

### Community 1 - "services.py"
Cohesion: 0.06
Nodes (45): AdminRole, Meta, AdminRoleSerializer, Meta, create_role(), create_staff(), deactivate_staff(), delete_role() (+37 more)

### Community 2 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 3 - "User"
Cohesion: 0.05
Nodes (50): User, _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id() (+42 more)

### Community 4 - "make_customer"
Cohesion: 0.05
Nodes (35): ConsoleSMSProvider, get_sms_provider(), SMSDeliveryError, SmsIrProvider, SMSProvider, test_sms_failure_releases_rate_limit_and_otp(), send_otp(), FakeResponse (+27 more)

### Community 5 - "django_apps"
Cohesion: 0.07
Nodes (9): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, NotificationsConfig, OrdersConfig, QuotesConfig (+1 more)

### Community 6 - "pytest"
Cohesion: 0.13
Nodes (10): CapturingSMSProvider, sms_provider(), isolated_import_dir(), _build_client(), _client(), generate_private_url(), test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash(), test_generate_private_url_defaults_to_15_minute_expiry() (+2 more)

### Community 7 - "QuoteRequest"
Cohesion: 0.13
Nodes (17): BaseModel, Meta, TimestampedModel, Meta, Cart, Meta, delete_cart_item(), QuoteRequest (+9 more)

### Community 8 - "ImportJob"
Cohesion: 0.27
Nodes (8): ImportJob, Meta, Status, ImportJobSerializer, Meta, ImportUploadSerializer, ImportCommitView, ImportPreviewView

### Community 9 - "AuditLog"
Cohesion: 0.13
Nodes (10): AuditLog, Meta, AuditLogManager, AuditLogQuerySet, test_attribute_crud_validation_and_audit(), test_deleting_attribute_removes_stale_specs_from_products(), test_product_specs_validated_against_inherited_schema(), test_variant_nested_crud_default_promotion_and_audit() (+2 more)

### Community 10 - "test_admin_catalog.py"
Cohesion: 0.21
Nodes (11): client_for(), _export_url(), _preview_url(), _template_url(), test_admin_catalog_rbac_matrix(), test_admin_crud_writes_audit_logs_with_before_after_and_ip(), test_product_media_validation_and_replacement(), admin_client() (+3 more)

### Community 13 - "catalog/services.py"
Cohesion: 0.06
Nodes (68): _is_empty(), read_table(), TableReadError, write_workbook(), Product, Meta, category_filters(), category_tree() (+60 more)

### Community 19 - "APIView"
Cohesion: 0.19
Nodes (8): CategoryFilterSerializer, CategoryTreeSerializer, Meta, ExportProductsView, ImportTemplateView, PublicCategoryFiltersView, PublicCategoryTreeView, _xlsx_response()

### Community 21 - "django_conf"
Cohesion: 0.13
Nodes (7): Migration, Migration, Migration, Migration, Migration, Migration, Migration

### Community 29 - "orders/views.py"
Cohesion: 0.06
Nodes (40): OrderItem, Meta, PricingSource, get_admin_order(), get_user_order(), list_admin_orders(), list_user_orders(), _order_detail_queryset() (+32 more)

### Community 31 - "make_variant"
Cohesion: 0.21
Nodes (29): CartItem, Meta, add_cart_item(), make_quoted_item(), make_variant(), post_order(), test_add_fixed_item_applies_package_rounding_and_moq(), test_cart_and_mutations_require_authentication() (+21 more)

### Community 32 - "quotes/views.py"
Cohesion: 0.09
Nodes (19): get_user_quote_request(), AdminQuoteRequestSerializer, Meta, AdminQuoteUserSerializer, QuoteDecisionSerializer, QuoteItemReadSerializer, Meta, QuoteItemRespondSerializer (+11 more)

### Community 34 - "orders/services.py"
Cohesion: 0.20
Nodes (22): CheckoutLocked, ConflictError, InvalidStateTransition, PriceChanged, _audit(), _compute_cart_blockers(), _compute_cart_subtotal(), create_order() (+14 more)

### Community 39 - "test_bulk_import_export.py"
Cohesion: 0.22
Nodes (20): admin_client(), admin_user(), _commit_url(), _export_url(), make_csv(), make_xlsx(), _preview_url(), read_xlsx() (+12 more)

### Community 40 - "HasAdminPermission"
Cohesion: 0.21
Nodes (5): StaffCreateSerializer, StaffReadSerializer, Meta, StaffUpdateSerializer, AdminStaffViewSet

### Community 41 - "catalog/serializers.py"
Cohesion: 0.17
Nodes (11): AdminCategoryAttributeSerializer, Meta, AdminCategorySerializer, Meta, CategoryBriefSerializer, Meta, ProductMediaSerializer, Meta (+3 more)

### Community 42 - "AdminProductVariantViewSet"
Cohesion: 0.33
Nodes (5): AdminProductVariantSerializer, Meta, AdminVariantWriteSerializer, Meta, AdminProductVariantViewSet

### Community 43 - "CategoryAttribute"
Cohesion: 0.18
Nodes (6): ProductMedia, Meta, test_category_tree_excludes_inactive_categories(), collect(), test_product_detail_returns_active_variants_media_and_specs(), 3.2. `catalog` (Dynamic Specs & Variants)

### Community 44 - "Category"
Cohesion: 0.16
Nodes (16): Category, Meta, CategoryAttribute, DataType, Meta, make_category(), schema(), test_auto_generated_slugs_are_unique() (+8 more)

### Community 45 - "ProductVariant"
Cohesion: 0.17
Nodes (13): Migration, ProductVariant, Meta, PricingType, make_product(), test_admin_error_envelopes_and_duplicate_validations(), admin_client(), category() (+5 more)

### Community 46 - "orders/tests/test_postgres.py"
Cohesion: 0.18
Nodes (14): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+6 more)

### Community 47 - "HasAdminPermission"
Cohesion: 0.15
Nodes (4): HasAdminPermission, AdminCategoryAttributeViewSet, AdminCategoryViewSet, AdminImportJobViewSet

### Community 49 - "QuoteRequestItem"
Cohesion: 0.22
Nodes (14): QuoteRequestItem, Meta, Status, expire_overdue_quotes_task(), submit_quote(), test_accept_after_pending_cart_item_removed_recreates_cart_item(), test_admin_respond_sets_price_expiry_audit_and_sends_notification(), test_admin_respond_validation_and_rbac() (+6 more)

### Community 50 - "make_staff"
Cohesion: 0.21
Nodes (12): make_staff(), admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator() (+4 more)

### Community 51 - "quotes/services.py"
Cohesion: 0.20
Nodes (14): dispatch_user_notification(), add_accepted_quote_item_to_cart(), add_pending_quote_item_to_cart(), _lock_cart(), remove_quote_item_from_cart(), _compute_request_status(), decide_quote_item(), _generate_tracking_code() (+6 more)

### Community 52 - "Order"
Cohesion: 0.18
Nodes (8): Order, Meta, ShippingMethod, Status, _create_order(), test_admin_order_list_retrieve_filters_and_rbac(), test_order_status_completion_and_cancellation_rules_with_audit(), test_post_deposit_revision_updates_totals_preserves_deposit_and_logs()

### Community 53 - "catalog/views.py"
Cohesion: 0.22
Nodes (5): PublicProductSerializer, Meta, PublicProductDetailView, PublicProductListView, StandardPageNumberPagination

### Community 54 - "accounts/serializers.py"
Cohesion: 0.29
Nodes (6): normalize_phone(), PhoneNumberField, RoleBriefSerializer, Meta, test_normalize_phone_accepts_iranian_mobile_formats(), test_normalize_phone_rejects_invalid_numbers()

### Community 55 - "catalog/tests/test_postgres.py"
Cohesion: 0.33
Nodes (5): _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres(), test_postgres_gin_index_exists_and_jsonb_filter_query_runs()

### Community 56 - "AdminProductViewSet"
Cohesion: 0.36
Nodes (5): AdminProductCreateSerializer, AdminProductSerializer, Meta, AdminProductWriteSerializer, AdminProductViewSet

### Community 58 - "AuditLogViewSet"
Cohesion: 0.40
Nodes (3): AuditLogSerializer, Meta, AuditLogViewSet

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ProductVariant` connect `ProductVariant` to `quotes/views.py`, `orders/services.py`, `User`, `QuoteRequest`, `test_bulk_import_export.py`, `catalog/serializers.py`, `AdminProductVariantViewSet`, `test_admin_catalog.py`, `CategoryAttribute`, `catalog/services.py`, `Category`, `QuoteRequestItem`, `quotes/services.py`, `catalog/views.py`, `catalog/tests/test_postgres.py`, `orders/views.py`, `make_variant`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `ProductVariant` (e.g. with `list_public_products()` and `_product_queryset()`) actually correct?**
  _`ProductVariant` has 44 INFERRED edges - model-reasoned connections that need verification._
- **Should `services.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05719298245614035 - nodes in this community are weakly interconnected._
- **Why does `User` connect `User` to `views.py`, `services.py`, `make_customer`, `test_bulk_import_export.py`, `HasAdminPermission`, `AuditLog`, `QuoteRequest`, `CategoryAttribute`, `ProductVariant`, `orders/tests/test_postgres.py`, `make_staff`, `accounts/serializers.py`, `catalog/tests/test_postgres.py`, `UserProfileSerializer`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `ValidationError` (e.g. with `create_role()` and `create_staff()`) actually correct?**
  _`ValidationError` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `web` be split into smaller, more focused modules?**
  _Cohesion score 0.05365402405180388 - nodes in this community are weakly interconnected._
- **Why does `AuditLog` connect `AuditLog` to `views.py`, `services.py`, `User`, `test_bulk_import_export.py`, `test_admin_catalog.py`, `Category`, `ProductVariant`, `QuoteRequestItem`, `Order`, `accounts/serializers.py`, `catalog/tests/test_postgres.py`, `AuditLogViewSet`, `make_variant`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._