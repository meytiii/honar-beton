# Graph Report - backend  (2026-12-16)

## Corpus Check
- 167 files · ~59,023 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 1532 nodes · 4674 edges · 82 communities (58 shown, 24 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 709 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b26642d1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- views.py
- accounts/services.py
- web
- User
- Notification
- django_apps
- pytest
- specialists/services.py
- make_staff
- Product
- client_for
- PaymentRecord
- AdminSpecialistPortfolioViewSet
- ValidationError
- billing/serializers.py
- AdminRole
- catalog/views.py
- accounts/models.py
- cms/views.py
- TeamPortfolio
- Software Requirements Specification (SRS)
- orders/views.py
- make_variant
- quotes/services.py
- orders/services.py
- BaseModel
- ProjectRequest
- test_bulk_import_export.py
- HasAdminPermission
- specialists/tests/test_postgres.py
- AdminProductVariantViewSet
- test_rbac_audit.py
- make_staff
- billing/views.py
- orders/tests/test_postgres.py
- AdminCategoryViewSet
- SpecialistProposal
- make_staff
- AuditLog
- Category
- specialists/views.py
- accounts/models.py
- catalog/tests/test_postgres.py
- billing/services.py
- ContractSnapshot
- get_client_ip
- 0002_seed_roles.py
- Order
- ImportJob
- ContractSnapshotQuerySet
- cms/services.py
- specialists/selectors.py
- AdminTeamServiceLeadSerializer
- APIView
- storage.py
- pytest
- AdminTeamPortfolioViewSet
- extend_schema
- CapturingSMSProvider
- build_financial_overview
- DepositInitiationResponseSerializer
- issue_payment_receipt_url

## God Nodes (most connected - your core abstractions)
1. `ValidationError` - 95 edges
2. `Order` - 67 edges
3. `ProductVariant` - 66 edges
4. `client_for()` - 66 edges
5. `make_variant()` - 63 edges
6. `AuditLog` - 53 edges
7. `User` - 48 edges
8. `make_staff()` - 42 edges
9. `NotFoundError` - 42 edges
10. `HasAdminPermission` - 41 edges

## Surprising Connections (you probably didn't know these)
- `5.1. Authentication & User Profile (`/auth/`, `/me/`)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `4.1. Quantity Calculation Rule (MOQ & Step Rounding)` --references--> `ProductVariant`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/catalog/models.py
- `3.1. `accounts` & `core`` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `5.6. Dedicated Administrative Panel APIs (`/admin/`)` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `2. Global Business Rules & Cross-Cutting Concerns` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py

## Import Cycles
- 2-file cycle: `apps/orders/services.py -> apps/quotes/services.py -> apps/orders/services.py`

## Communities (82 total, 24 thin omitted)

### Community 0 - "views.py"
Cohesion: 0.09
Nodes (15): AdminRoleSerializer, Meta, AuditLogSerializer, Meta, OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer (+7 more)

### Community 1 - "accounts/services.py"
Cohesion: 0.15
Nodes (12): _otp_hash(), request_otp(), verify_otp(), api_exception_handler(), _error_response(), _plain_details(), APIError, AuthenticationError (+4 more)

### Community 2 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 3 - "User"
Cohesion: 0.11
Nodes (15): User, _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id() (+7 more)

### Community 4 - "Notification"
Cohesion: 0.07
Nodes (15): Notification, Meta, list_user_notifications(), unread_count(), MarkReadResponseSerializer, MarkReadSerializer, NotificationListSerializer, NotificationSerializer (+7 more)

### Community 5 - "django_apps"
Cohesion: 0.07
Nodes (9): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, NotificationsConfig, OrdersConfig, QuotesConfig (+1 more)

### Community 6 - "pytest"
Cohesion: 0.05
Nodes (27): ConsoleSMSProvider, get_sms_provider(), SMSDeliveryError, SmsIrProvider, SMSProvider, FakeResponse, test_sms_ir_provider_posts_bulk_message(), fake_urlopen() (+19 more)

### Community 7 - "specialists/services.py"
Cohesion: 0.16
Nodes (33): accept_contract(), initiate_deposit_payment(), ConflictError, InvalidStateTransition, NotFoundError, get_effective_max_active_requests(), dispatch_user_notification(), admin_update_request_status() (+25 more)

### Community 8 - "make_staff"
Cohesion: 0.19
Nodes (13): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+5 more)

### Community 9 - "Product"
Cohesion: 0.10
Nodes (17): CategoryAttribute, DataType, Meta, Product, Meta, ProductMedia, Meta, ProductMediaSerializer (+9 more)

### Community 10 - "client_for"
Cohesion: 0.19
Nodes (19): client_for(), make_customer(), test_recursive_category_tree_paths_and_public_nesting(), admin_client(), content_manager(), customer(), customer_client(), manager_client() (+11 more)

### Community 11 - "PaymentRecord"
Cohesion: 0.19
Nodes (20): ContractSnapshotManager, PaymentRecord, Meta, PaymentType, Status, accept_contract(), gateway_callback(), key() (+12 more)

### Community 12 - "AdminSpecialistPortfolioViewSet"
Cohesion: 0.12
Nodes (8): admin_specialist_queryset(), get_admin_specialist(), AdminSpecialistSerializer, Meta, AdminSpecialistCategoryViewSet, AdminSpecialistPortfolioViewSet, AdminSpecialistRequestViewSet, AdminSpecialistViewSet

### Community 13 - "ValidationError"
Cohesion: 0.12
Nodes (42): _apply_commit(), _attribute_snapshot(), _audit(), _blank_to_none(), calculate_effective_quantity(), _category_snapshot(), _cell_empty(), _cell_text() (+34 more)

### Community 16 - "billing/serializers.py"
Cohesion: 0.17
Nodes (11): AdminManualPaymentCreateSerializer, AdminPaymentStatusUpdateSerializer, ContractExportSerializer, FinancialOrderSummarySerializer, FinancialPaymentSummarySerializer, PaymentRecordSerializer, Meta, PaymentStatusSummarySerializer (+3 more)

### Community 18 - "AdminRole"
Cohesion: 0.23
Nodes (12): AdminRole, Meta, RoleBriefSerializer, Meta, IdempotentCreateMixin, _client_for(), IdempotentRoleCreateView, test_failed_validation_does_not_cache_response_or_keep_lock() (+4 more)

### Community 19 - "catalog/views.py"
Cohesion: 0.08
Nodes (28): HasAdminPermission, get_public_product(), AdminCategoryAttributeSerializer, Meta, AdminCategorySerializer, Meta, AdminProductCreateSerializer, AdminProductSerializer (+20 more)

### Community 21 - "accounts/models.py"
Cohesion: 0.11
Nodes (11): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+3 more)

### Community 22 - "cms/views.py"
Cohesion: 0.13
Nodes (18): get_public_service(), list_public_services(), AdminTeamPortfolioSerializer, Meta, AdminTeamServiceSerializer, Meta, PublicTeamPortfolioSerializer, Meta (+10 more)

### Community 24 - "TeamPortfolio"
Cohesion: 0.15
Nodes (16): TeamPortfolio, Meta, TeamService, Meta, TeamServiceLead, Meta, Status, get_admin_portfolio() (+8 more)

### Community 25 - "Software Requirements Specification (SRS)"
Cohesion: 0.13
Nodes (14): 1.1. Purpose, 1.2. Technical Stack & Infrastructure, 1.3. Modular Monolith App Boundaries, 1. System Overview & Architectural Principles, 2. Global Business Rules & Cross-Cutting Concerns, 5.1. Authentication & User Profile (`/auth/`, `/me/`), 5.2. Public Catalog (`/catalog/`), 5.3. Shopping Cart & Quotes (`/cart/`, `/quotes/`) (+6 more)

### Community 29 - "orders/views.py"
Cohesion: 0.06
Nodes (41): ContractBriefSerializer, Meta, get_admin_order(), get_user_order(), list_admin_orders(), list_user_orders(), _order_detail_queryset(), AdminOrderSetShippingSerializer (+33 more)

### Community 31 - "make_variant"
Cohesion: 0.17
Nodes (31): CartItem, Meta, add_cart_item(), make_quoted_item(), make_variant(), post_order(), test_add_fixed_item_applies_package_rounding_and_moq(), test_cart_and_mutations_require_authentication() (+23 more)

### Community 32 - "quotes/services.py"
Cohesion: 0.06
Nodes (59): IdempotencyConflict, IdempotencyInProgress, IdempotencyKeyRequired, _actor_scope(), _cache_keys(), _idempotency_key(), _replay(), _request_fingerprint() (+51 more)

### Community 34 - "orders/services.py"
Cohesion: 0.12
Nodes (31): test_contract_acceptance_blocked_by_expired_quote_and_missing_shipping(), CheckoutLocked, PriceChanged, Cart, Meta, OrderItem, Meta, PricingSource (+23 more)

### Community 35 - "BaseModel"
Cohesion: 0.16
Nodes (13): BaseModel, Meta, SystemSetting, Meta, TimestampedModel, Meta, UUIDModel, Meta (+5 more)

### Community 37 - "ProjectRequest"
Cohesion: 0.11
Nodes (31): ProjectRequest, Meta, Status, Specialist, Meta, SpecialistType, SpecialistCategory, Meta (+23 more)

### Community 39 - "test_bulk_import_export.py"
Cohesion: 0.14
Nodes (23): _is_empty(), read_table(), admin_client(), admin_user(), _commit_url(), _export_url(), make_csv(), make_xlsx() (+15 more)

### Community 40 - "HasAdminPermission"
Cohesion: 0.23
Nodes (5): StaffCreateSerializer, StaffReadSerializer, Meta, StaffUpdateSerializer, AdminStaffViewSet

### Community 41 - "specialists/tests/test_postgres.py"
Cohesion: 0.25
Nodes (13): admin_client(), CapturingMessageProvider, content_manager(), customer(), customer_client(), manager_client(), operator_client(), order_operator() (+5 more)

### Community 42 - "AdminProductVariantViewSet"
Cohesion: 0.19
Nodes (10): ProductVariant, Meta, PricingType, AdminProductVariantSerializer, Meta, AdminVariantWriteSerializer, Meta, ProductVariantPublicSerializer (+2 more)

### Community 43 - "test_rbac_audit.py"
Cohesion: 0.51
Nodes (10): _client_for(), _make_user(), _role_map(), test_admin_permission_checks_role_staff_and_active_flags(), test_builtin_roles_are_seeded(), test_me_returns_role_and_permissions_for_staff_user(), test_rbac_enforced_on_admin_endpoints(), test_role_crud_audit_log_and_immutability() (+2 more)

### Community 44 - "make_staff"
Cohesion: 0.12
Nodes (28): make_category(), make_product(), make_staff(), _export_url(), _preview_url(), _template_url(), test_admin_catalog_rbac_matrix(), test_admin_crud_writes_audit_logs_with_before_after_and_ip() (+20 more)

### Community 45 - "billing/views.py"
Cohesion: 0.20
Nodes (6): build_contract_data(), _format_address(), render_contract(), render_contract_html(), ContractPreviewSerializer, ContractPreviewView

### Community 46 - "orders/tests/test_postgres.py"
Cohesion: 0.25
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 47 - "AdminCategoryViewSet"
Cohesion: 0.18
Nodes (3): AdminCategoryAttributeViewSet, AdminCategoryViewSet, AdminImportJobViewSet

### Community 49 - "SpecialistProposal"
Cohesion: 0.14
Nodes (10): SpecialistProposal, Meta, AdminProjectRequestSerializer, Meta, AdminProjectRequestStatusSerializer, SpecialistProposalSerializer, Meta, build_attachment_urls() (+2 more)

### Community 50 - "make_staff"
Cohesion: 0.21
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 51 - "AuditLog"
Cohesion: 0.17
Nodes (6): AuditLog, Meta, _create_order(), test_admin_order_list_retrieve_filters_and_rbac(), test_order_status_completion_and_cancellation_rules_with_audit(), test_post_deposit_revision_updates_totals_preserves_deposit_and_logs()

### Community 52 - "Category"
Cohesion: 0.14
Nodes (17): write_workbook(), Category, Meta, category_filters(), category_tree(), list_public_products(), _product_queryset(), _value_sort_key() (+9 more)

### Community 53 - "specialists/views.py"
Cohesion: 0.07
Nodes (34): StandardPageNumberPagination, specialist_category_tree(), AdminSpecialistBriefSerializer, Meta, AdminSpecialistCategorySerializer, Meta, AdminSpecialistProposalSerializer, Meta (+26 more)

### Community 54 - "accounts/models.py"
Cohesion: 0.15
Nodes (7): AuditLogManager, AuditLogQuerySet, UserManager, normalize_phone(), PhoneNumberField, test_normalize_phone_accepts_iranian_mobile_formats(), test_normalize_phone_rejects_invalid_numbers()

### Community 55 - "catalog/tests/test_postgres.py"
Cohesion: 0.33
Nodes (5): _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres(), test_postgres_gin_index_exists_and_jsonb_filter_query_runs()

### Community 56 - "billing/services.py"
Cohesion: 0.25
Nodes (13): _audit(), _callback_result(), _clean_optional_text(), handle_gateway_callback(), normalize_payment_status(), _order_financial_snapshot(), _payment_snapshot(), record_manual_payment() (+5 more)

### Community 57 - "ContractSnapshot"
Cohesion: 0.12
Nodes (15): ContractSnapshot, Meta, OrderRevisionLog, Meta, 1. Source of Truth & Architectural Paradigm, 2. Domain Boundaries (Django Apps), 3. Non-Negotiable Business Invariants, 4. Concurrency, Reliability & Testing (+7 more)

### Community 58 - "get_client_ip"
Cohesion: 0.24
Nodes (11): create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), record_audit_log(), _role_snapshot(), _staff_snapshot() (+3 more)

### Community 64 - "Order"
Cohesion: 0.26
Nodes (12): deposit_paid_order(), manual_url(), status_url(), test_installments_and_balance_reflect_post_deposit_revision(), test_manual_cash_and_bank_transfer_verified_immediately_with_audit_and_history(), test_manual_check_pending_cleared_bounced_balance_math_and_audit(), test_manual_payment_attachment_upload_and_receipt_signed_url_permissions(), test_manual_payment_rbac_and_financial_overview() (+4 more)

### Community 65 - "ImportJob"
Cohesion: 0.17
Nodes (11): TableReadError, ImportJob, Meta, Status, create_import_job(), import_file_path(), _mark_job_failed(), _save_job_status() (+3 more)

### Community 68 - "cms/services.py"
Cohesion: 0.33
Nodes (15): _audit(), _clean_text(), create_portfolio(), create_service(), create_team_lead(), delete_portfolio(), delete_service(), _lead_snapshot() (+7 more)

### Community 69 - "specialists/selectors.py"
Cohesion: 0.21
Nodes (10): get_admin_category(), get_admin_project_request(), get_public_specialist(), get_user_project_request(), list_admin_categories(), list_admin_project_requests(), list_public_specialists(), list_user_project_requests() (+2 more)

### Community 70 - "AdminTeamServiceLeadSerializer"
Cohesion: 0.24
Nodes (6): get_admin_lead(), list_admin_leads(), AdminTeamLeadStatusSerializer, AdminTeamServiceLeadSerializer, Meta, AdminTeamServiceLeadViewSet

### Community 71 - "APIView"
Cohesion: 0.24
Nodes (8): ContractResponseSerializer, ContractSnapshotSerializer, Meta, PaymentHistorySerializer, get_user_contract(), ContractAcceptView, ContractView, PaymentHistoryView

### Community 72 - "storage.py"
Cohesion: 0.23
Nodes (7): export_contract_url(), test_upload_private_file_helper_uses_private_bucket(), StorageServiceUnavailable, _build_client(), _client(), upload_private_file(), store_project_attachment()

### Community 73 - "pytest"
Cohesion: 0.27
Nodes (6): isolated_import_dir(), generate_private_url(), test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash(), test_generate_private_url_defaults_to_15_minute_expiry(), test_generate_private_url_rejects_invalid_expiry(), test_generate_private_url_requires_file_key()

### Community 75 - "extend_schema"
Cohesion: 0.48
Nodes (3): GatewayCallbackResponseSerializer, _callback_param(), GatewayCallbackView

### Community 77 - "build_financial_overview"
Cohesion: 0.50
Nodes (4): FinancialOverviewSerializer, build_financial_overview(), _zero(), AdminFinancialOverviewView

### Community 78 - "DepositInitiationResponseSerializer"
Cohesion: 0.67
Nodes (3): DepositInitiationResponseSerializer, DepositInitiateView, action()

### Community 79 - "issue_payment_receipt_url"
Cohesion: 0.67
Nodes (3): PaymentReceiptUrlSerializer, issue_payment_receipt_url(), PaymentReceiptUrlView

## Knowledge Gaps
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ValidationError` connect `ValidationError` to `accounts/services.py`, `specialists/services.py`, `PaymentRecord`, `TeamPortfolio`, `orders/views.py`, `make_variant`, `quotes/services.py`, `orders/services.py`, `make_staff`, `orders/tests/test_postgres.py`, `Category`, `billing/services.py`, `ContractSnapshot`, `get_client_ip`, `ImportJob`, `cms/services.py`, `specialists/selectors.py`, `AdminTeamServiceLeadSerializer`, `storage.py`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `ValidationError` (e.g. with `create_role()` and `create_staff()`) actually correct?**
  _`ValidationError` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09358974358974359 - nodes in this community are weakly interconnected._
- **Why does `User` connect `User` to `views.py`, `accounts/services.py`, `Notification`, `specialists/services.py`, `Product`, `client_for`, `PaymentRecord`, `AdminRole`, `Software Requirements Specification (SRS)`, `make_variant`, `ProjectRequest`, `test_bulk_import_export.py`, `HasAdminPermission`, `specialists/tests/test_postgres.py`, `test_rbac_audit.py`, `make_staff`, `orders/tests/test_postgres.py`, `accounts/models.py`, `catalog/tests/test_postgres.py`, `ContractSnapshot`, `get_client_ip`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 49 inferred relationships involving `Order` (e.g. with `accept_contract()` and `build_financial_overview()`) actually correct?**
  _`Order` has 49 INFERRED edges - model-reasoned connections that need verification._
- **Should `web` be split into smaller, more focused modules?**
  _Cohesion score 0.05365402405180388 - nodes in this community are weakly interconnected._
- **Why does `BaseModel` connect `BaseModel` to `Order`, `ImportJob`, `orders/services.py`, `quotes/services.py`, `Notification`, `ProjectRequest`, `Product`, `AdminProductVariantViewSet`, `PaymentRecord`, `SpecialistProposal`, `AdminRole`, `Category`, `accounts/models.py`, `TeamPortfolio`, `ContractSnapshot`, `make_variant`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._