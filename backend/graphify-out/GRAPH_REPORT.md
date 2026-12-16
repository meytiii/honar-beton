# Graph Report - backend  (2026-12-16)

## Corpus Check
- 173 files · ~75,043 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 1574 nodes · 4821 edges · 97 communities (66 shown, 31 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 748 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8981464a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- views.py
- accounts/services.py
- web
- test_otp_auth.py
- Notification
- django_apps
- pytest
- specialists/services.py
- make_staff
- CategoryAttribute
- client_for
- PaymentRecord
- AdminSpecialistPortfolioViewSet
- catalog/services.py
- billing/views.py
- AdminRole
- ImportJobSerializer
- accounts/models.py
- PublicTeamPortfolioSerializer
- test_seed_demo_data.py
- Software Requirements Specification (SRS)
- orders/views.py
- make_variant
- quotes/services.py
- orders/services.py
- specialists/views.py
- ProjectRequest
- test_bulk_import_export.py
- NotFoundError
- specialists/tests/test_postgres.py
- AdminProductVariantViewSet
- test_rbac_audit.py
- Category
- contract.py
- orders/tests/test_postgres.py
- _audit
- SpecialistProposal
- make_staff
- effective_attributes
- ProjectRequestSerializer
- accounts/models.py
- catalog/tests/test_postgres.py
- billing/services.py
- ContractSnapshot
- get_client_ip
- 0002_seed_roles.py
- Order
- bulk.py
- ContractSnapshotQuerySet
- cms/services.py
- specialists/selectors.py
- AdminTeamServiceLeadSerializer
- Product
- SmsIrProvider
- specialists/serializers.py
- AdminTeamPortfolioViewSet
- ConsoleSMSProvider
- ImportJob
- sms.py
- ProductVariant
- catalog/serializers.py
- orders/serializers.py
- make_customer
- Command
- AuditLog
- AdminProductViewSet
- Specialist
- exception_handler.py
- SpecialistCategoryTreeSerializer
- 0002_product_specs_gin.py
- django_core_cache
- collect

## God Nodes (most connected - your core abstractions)
1. `ValidationError` - 95 edges
2. `ProductVariant` - 69 edges
3. `Order` - 67 edges
4. `client_for()` - 66 edges
5. `make_variant()` - 63 edges
6. `AuditLog` - 55 edges
7. `User` - 54 edges
8. `Product` - 45 edges
9. `HasAdminPermission` - 42 edges
10. `CategoryAttribute` - 42 edges

## Surprising Connections (you probably didn't know these)
- `5.1. Authentication & User Profile (`/auth/`, `/me/`)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `RBAC` --references--> `HasAdminPermission`  [INFERRED]
  docs/FRONTEND_HANDOFF.md → apps/accounts/permissions.py
- `4.1. Quantity Calculation Rule (MOQ & Step Rounding)` --references--> `ProductVariant`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/catalog/models.py
- `3.6 Specialists directory & brokerage` --references--> `SystemSetting`  [INFERRED]
  docs/FRONTEND_HANDOFF.md → apps/core/models.py
- `4.3. Order & Payment State Machine` --references--> `OrderRevisionLog`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/orders/models.py

## Import Cycles
- 2-file cycle: `apps/orders/services.py -> apps/quotes/services.py -> apps/orders/services.py`

## Communities (97 total, 31 thin omitted)

### Community 0 - "views.py"
Cohesion: 0.07
Nodes (21): AuditLogSerializer, Meta, OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, RoleBriefSerializer, Meta (+13 more)

### Community 1 - "accounts/services.py"
Cohesion: 0.17
Nodes (18): _otp_hash(), request_otp(), verify_otp(), APIError, AuthenticationError, IdempotencyConflict, IdempotencyInProgress, IdempotencyKeyRequired (+10 more)

### Community 2 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 3 - "test_otp_auth.py"
Cohesion: 0.24
Nodes (8): _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected(), test_otp_invalidated_after_max_attempts(), test_otp_request_and_verify_issues_jwt_and_creates_user(), test_otp_request_rate_limited_per_phone(), test_patch_me_updates_profile_and_validates_national_id(), _wrong_code()

### Community 4 - "Notification"
Cohesion: 0.08
Nodes (15): Notification, Meta, list_user_notifications(), unread_count(), MarkReadResponseSerializer, MarkReadSerializer, NotificationListSerializer, NotificationSerializer (+7 more)

### Community 5 - "django_apps"
Cohesion: 0.07
Nodes (9): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, NotificationsConfig, OrdersConfig, QuotesConfig (+1 more)

### Community 6 - "pytest"
Cohesion: 0.06
Nodes (27): CapturingSMSProvider, sms_provider(), get_payment_gateway(), MockZarinpalGateway, PaymentGateway, PaymentInitiation, PaymentVerification, ZarinpalGateway (+19 more)

### Community 7 - "specialists/services.py"
Cohesion: 0.19
Nodes (28): ValidationError, get_effective_max_active_requests(), admin_update_request_status(), _apply_portfolio_fields(), _apply_specialist_fields(), _audit(), _category_snapshot(), _clean_text() (+20 more)

### Community 8 - "make_staff"
Cohesion: 0.18
Nodes (14): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+6 more)

### Community 9 - "CategoryAttribute"
Cohesion: 0.18
Nodes (9): CategoryAttribute, DataType, Meta, admin_client(), schema_category(), test_attribute_crud_validation_and_audit(), test_deleting_attribute_removes_stale_specs_from_products(), test_product_specs_validated_against_inherited_schema() (+1 more)

### Community 10 - "client_for"
Cohesion: 0.21
Nodes (14): client_for(), admin_client(), admin_client(), admin_client(), content_manager(), customer(), customer_client(), manager_client() (+6 more)

### Community 11 - "PaymentRecord"
Cohesion: 0.20
Nodes (21): ContractSnapshotManager, PaymentRecord, Meta, PaymentType, Status, accept_contract(), deposit_paid_order(), gateway_callback() (+13 more)

### Community 12 - "AdminSpecialistPortfolioViewSet"
Cohesion: 0.14
Nodes (6): admin_specialist_queryset(), get_admin_specialist(), AdminSpecialistCategoryViewSet, AdminSpecialistPortfolioViewSet, AdminSpecialistRequestViewSet, AdminSpecialistViewSet

### Community 13 - "catalog/services.py"
Cohesion: 0.14
Nodes (23): _apply_commit(), _blank_to_none(), _cell_empty(), _cell_text(), _coerce_bool(), _coerce_decimal(), _coerce_int(), _coerce_spec_value() (+15 more)

### Community 16 - "billing/views.py"
Cohesion: 0.08
Nodes (33): AdminManualPaymentCreateSerializer, AdminPaymentStatusUpdateSerializer, ContractBriefSerializer, Meta, ContractExportSerializer, ContractPreviewSerializer, ContractResponseSerializer, ContractSnapshotSerializer (+25 more)

### Community 18 - "AdminRole"
Cohesion: 0.21
Nodes (12): AdminRole, Meta, AdminRoleSerializer, Meta, IdempotentCreateMixin, _client_for(), IdempotentRoleCreateView, test_failed_validation_does_not_cache_response_or_keep_lock() (+4 more)

### Community 19 - "ImportJobSerializer"
Cohesion: 0.11
Nodes (18): category_tree(), CategoryFilterSerializer, CategoryTreeSerializer, Meta, ImportJobSerializer, Meta, ImportUploadSerializer, PublicProductSerializer (+10 more)

### Community 21 - "accounts/models.py"
Cohesion: 0.13
Nodes (11): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+3 more)

### Community 22 - "PublicTeamPortfolioSerializer"
Cohesion: 0.19
Nodes (10): list_public_portfolio(), list_public_services(), PublicTeamPortfolioSerializer, Meta, PublicTeamServiceSerializer, Meta, PublicTeamPortfolioDetailView, PublicTeamPortfolioListView (+2 more)

### Community 24 - "test_seed_demo_data.py"
Cohesion: 0.22
Nodes (10): TeamPortfolio, Meta, TeamService, Meta, _counts(), _run_seed(), test_seed_demo_data_is_idempotent_and_populates_all_sections(), test_seed_demo_data_requires_force_when_debug_false() (+2 more)

### Community 25 - "Software Requirements Specification (SRS)"
Cohesion: 0.09
Nodes (22): Cart, Meta, 1.1. Purpose, 1.2. Technical Stack & Infrastructure, 1.3. Modular Monolith App Boundaries, 1. System Overview & Architectural Principles, 2. Global Business Rules & Cross-Cutting Concerns, 3.4. `orders` (Orders, Shipping Inquiry, Contracts, Payments, Revisions) (+14 more)

### Community 29 - "orders/views.py"
Cohesion: 0.06
Nodes (30): get_admin_order(), get_user_order(), list_admin_orders(), list_user_orders(), _order_detail_queryset(), AdminOrderSetShippingSerializer, AdminOrderStatusSerializer, CartItemAddSerializer (+22 more)

### Community 31 - "make_variant"
Cohesion: 0.14
Nodes (35): CartItem, Meta, add_cart_item(), make_quoted_item(), make_variant(), post_order(), _create_order(), test_admin_order_list_retrieve_filters_and_rbac() (+27 more)

### Community 32 - "quotes/services.py"
Cohesion: 0.07
Nodes (44): QuoteRequest, Meta, Status, QuoteRequestItem, Meta, Status, get_admin_quote_request(), get_user_quote_request() (+36 more)

### Community 34 - "orders/services.py"
Cohesion: 0.11
Nodes (35): test_contract_acceptance_blocked_by_expired_quote_and_missing_shipping(), calculate_effective_quantity(), _coerce_positive_quantity(), CheckoutLocked, PriceChanged, OrderItem, Meta, PricingSource (+27 more)

### Community 35 - "specialists/views.py"
Cohesion: 0.13
Nodes (9): HasAdminPermission, AdminImportJobViewSet, ImportTemplateView, SystemSetting, Meta, SystemSettingSerializer, Meta, AdminSystemSettingsView (+1 more)

### Community 37 - "ProjectRequest"
Cohesion: 0.16
Nodes (24): ProjectRequest, Meta, Status, SpecialistCategory, Meta, SpecialistPortfolioItem, Meta, add_portfolio() (+16 more)

### Community 39 - "test_bulk_import_export.py"
Cohesion: 0.21
Nodes (21): admin_client(), admin_user(), _commit_url(), _export_url(), make_csv(), make_xlsx(), _preview_url(), read_xlsx() (+13 more)

### Community 40 - "NotFoundError"
Cohesion: 0.20
Nodes (18): accept_contract(), initiate_deposit_payment(), commit_import_job(), get_admin_lead(), get_admin_portfolio(), get_admin_service(), get_public_portfolio(), get_public_service() (+10 more)

### Community 41 - "specialists/tests/test_postgres.py"
Cohesion: 0.21
Nodes (14): admin_client(), CapturingMessageProvider, content_manager(), customer(), customer_client(), manager_client(), operator_client(), order_operator() (+6 more)

### Community 42 - "AdminProductVariantViewSet"
Cohesion: 0.27
Nodes (8): AdminProductVariantSerializer, Meta, AdminVariantWriteSerializer, Meta, create_variant(), update_variant(), _variant_snapshot(), AdminProductVariantViewSet

### Community 43 - "test_rbac_audit.py"
Cohesion: 0.51
Nodes (10): _client_for(), _make_user(), _role_map(), test_admin_permission_checks_role_staff_and_active_flags(), test_builtin_roles_are_seeded(), test_me_returns_role_and_permissions_for_staff_user(), test_rbac_enforced_on_admin_endpoints(), test_role_crud_audit_log_and_immutability() (+2 more)

### Community 44 - "Category"
Cohesion: 0.17
Nodes (13): Category, Meta, make_category(), make_product(), test_admin_error_envelopes_and_duplicate_validations(), test_auto_generated_slugs_are_unique(), test_category_move_rejected_when_descendant_product_specs_become_invalid(), test_category_move_updates_descendant_paths_and_blocks_cycles() (+5 more)

### Community 45 - "contract.py"
Cohesion: 0.39
Nodes (5): build_contract_data(), _format_address(), render_contract(), render_contract_html(), render_contract_json()

### Community 46 - "orders/tests/test_postgres.py"
Cohesion: 0.21
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 47 - "_audit"
Cohesion: 0.12
Nodes (16): _attribute_snapshot(), _audit(), _category_snapshot(), create_attribute(), create_category(), delete_attribute(), delete_category(), delete_product() (+8 more)

### Community 49 - "SpecialistProposal"
Cohesion: 0.12
Nodes (14): SpecialistProposal, Meta, AdminProjectRequestSerializer, Meta, AdminProjectRequestStatusSerializer, AdminSpecialistProposalSerializer, Meta, ProposalSubmitSerializer (+6 more)

### Community 50 - "make_staff"
Cohesion: 0.21
Nodes (11): admin_client(), CapturingMessageProvider, category(), content_manager(), customer(), customer_client(), order_operator(), other_client() (+3 more)

### Community 52 - "effective_attributes"
Cohesion: 0.38
Nodes (7): write_workbook(), category_chain(), effective_attributes(), export_products_xlsx(), _parse_export_filters(), render_import_template(), template_headers()

### Community 53 - "ProjectRequestSerializer"
Cohesion: 0.16
Nodes (14): get_user_project_request(), ProjectDecisionSerializer, ProjectRequestCreateSerializer, ProjectRequestSerializer, Meta, PublicSpecialistDetailSerializer, Meta, PublicSpecialistListSerializer (+6 more)

### Community 54 - "accounts/models.py"
Cohesion: 0.14
Nodes (7): AuditLogManager, AuditLogQuerySet, UserManager, normalize_phone(), PhoneNumberField, test_normalize_phone_accepts_iranian_mobile_formats(), test_normalize_phone_rejects_invalid_numbers()

### Community 55 - "catalog/tests/test_postgres.py"
Cohesion: 0.22
Nodes (6): User, _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres(), test_postgres_gin_index_exists_and_jsonb_filter_query_runs()

### Community 56 - "billing/services.py"
Cohesion: 0.19
Nodes (17): _audit(), build_financial_overview(), _callback_result(), _clean_optional_text(), handle_gateway_callback(), issue_payment_receipt_url(), normalize_payment_status(), _order_financial_snapshot() (+9 more)

### Community 57 - "ContractSnapshot"
Cohesion: 0.10
Nodes (19): ContractSnapshot, Meta, OrderRevisionLog, Meta, 1. Source of Truth & Architectural Paradigm, 2. Domain Boundaries (Django Apps), 3. Non-Negotiable Business Invariants, 4. Concurrency, Reliability & Testing (+11 more)

### Community 58 - "get_client_ip"
Cohesion: 0.29
Nodes (12): create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), record_audit_log(), _role_snapshot(), _staff_snapshot() (+4 more)

### Community 64 - "Order"
Cohesion: 0.20
Nodes (11): manual_url(), status_url(), test_installments_and_balance_reflect_post_deposit_revision(), test_manual_cash_and_bank_transfer_verified_immediately_with_audit_and_history(), test_manual_check_pending_cleared_bounced_balance_math_and_audit(), test_manual_payment_attachment_upload_and_receipt_signed_url_permissions(), test_manual_payment_rbac_and_financial_overview(), Order (+3 more)

### Community 65 - "bulk.py"
Cohesion: 0.22
Nodes (6): _is_empty(), read_table(), TableReadError, create_import_job(), import_file_path(), validate_import_job()

### Community 68 - "cms/services.py"
Cohesion: 0.33
Nodes (15): _audit(), _clean_text(), create_portfolio(), create_service(), create_team_lead(), delete_portfolio(), delete_service(), _lead_snapshot() (+7 more)

### Community 69 - "specialists/selectors.py"
Cohesion: 0.27
Nodes (9): get_admin_category(), get_admin_project_request(), get_public_specialist(), list_admin_categories(), list_admin_project_requests(), list_public_specialists(), list_user_project_requests(), _public_specialist_queryset() (+1 more)

### Community 70 - "AdminTeamServiceLeadSerializer"
Cohesion: 0.17
Nodes (12): TeamServiceLead, Meta, Status, list_admin_leads(), AdminTeamLeadStatusSerializer, AdminTeamServiceLeadSerializer, Meta, TeamServiceLeadCreateSerializer (+4 more)

### Community 71 - "Product"
Cohesion: 0.18
Nodes (13): Product, Meta, category_filters(), get_public_product(), list_public_products(), _product_queryset(), _value_sort_key(), BaseModel (+5 more)

### Community 72 - "SmsIrProvider"
Cohesion: 0.21
Nodes (7): SmsIrProvider, FakeResponse, test_sms_ir_provider_posts_bulk_message(), fake_urlopen(), test_sms_ir_provider_rejects_error_payload(), test_sms_ir_provider_requires_credentials(), test_sms_ir_provider_wraps_network_error()

### Community 73 - "specialists/serializers.py"
Cohesion: 0.15
Nodes (14): AdminSpecialistBriefSerializer, Meta, AdminSpecialistCategorySerializer, Meta, AdminSpecialistSerializer, Meta, AttachmentUploadResponseSerializer, AttachmentUploadSerializer (+6 more)

### Community 74 - "AdminTeamPortfolioViewSet"
Cohesion: 0.12
Nodes (8): list_admin_portfolio(), list_admin_services(), AdminTeamPortfolioSerializer, Meta, AdminTeamServiceSerializer, Meta, AdminTeamPortfolioViewSet, AdminTeamServiceViewSet

### Community 75 - "ConsoleSMSProvider"
Cohesion: 0.14
Nodes (11): ConsoleSMSProvider, 1. Local Development & Demo Data, 2. Authentication, Errors & Permissions, Conventions, Error envelope, Honar-e-Beton Backend — Frontend Handoff, Idempotency-Key, Option A — Full stack with Docker Compose (+3 more)

### Community 76 - "ImportJob"
Cohesion: 0.19
Nodes (12): ImportJob, Meta, Status, ProductMedia, Meta, _export_url(), _preview_url(), _template_url() (+4 more)

### Community 77 - "sms.py"
Cohesion: 0.21
Nodes (6): get_sms_provider(), SMSDeliveryError, SMSProvider, test_sms_failure_releases_rate_limit_and_otp(), send_otp(), send_message()

### Community 79 - "ProductVariant"
Cohesion: 0.21
Nodes (10): ProductVariant, Meta, PricingType, category(), test_explicit_variants_use_toman_bigint_and_validate_payload(), test_product_creation_auto_creates_default_variant(), test_quantity_rounding_moq_and_decimal_rules(), make_variant() (+2 more)

### Community 82 - "catalog/serializers.py"
Cohesion: 0.17
Nodes (11): AdminCategoryAttributeSerializer, Meta, AdminCategorySerializer, Meta, CategoryBriefSerializer, Meta, ProductMediaSerializer, Meta (+3 more)

### Community 83 - "orders/serializers.py"
Cohesion: 0.17
Nodes (9): OrderItemSerializer, Meta, OrderListSerializer, Meta, OrderRevisionSerializer, Meta, RevisionAddItemSerializer, RevisionItemUpdateSerializer (+1 more)

### Community 84 - "make_customer"
Cohesion: 0.36
Nodes (7): make_customer(), test_recursive_category_tree_paths_and_public_nesting(), _customer(), test_dispatch_creates_in_app_notification_and_sends_sms(), test_mark_notifications_read_specific_and_all(), test_notifications_require_auth_and_are_owner_scoped(), test_sms_failure_still_persists_notification()

### Community 86 - "AuditLog"
Cohesion: 0.36
Nodes (5): AuditLog, Meta, test_admin_cms_portfolio_crud_public_reads_rbac_and_audit(), test_admin_cms_services_crud_rbac_audit_and_public(), test_team_lead_form_and_admin_status_management()

### Community 87 - "AdminProductViewSet"
Cohesion: 0.43
Nodes (5): AdminProductCreateSerializer, AdminProductSerializer, Meta, AdminProductWriteSerializer, AdminProductViewSet

### Community 88 - "Specialist"
Cohesion: 0.25
Nodes (6): Specialist, Meta, SpecialistType, test_concurrent_duplicate_request_to_same_specialist_only_one_succeeds(), worker(), 4.4. Specialist Request Constraints

### Community 89 - "exception_handler.py"
Cohesion: 0.38
Nodes (3): api_exception_handler(), _error_response(), _plain_details()

### Community 90 - "SpecialistCategoryTreeSerializer"
Cohesion: 0.40
Nodes (4): specialist_category_tree(), SpecialistCategoryTreeSerializer, Meta, PublicSpecialistCategoryTreeView

## Knowledge Gaps
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ValidationError` connect `specialists/services.py` to `accounts/services.py`, `PaymentRecord`, `catalog/services.py`, `PublicTeamPortfolioSerializer`, `orders/views.py`, `make_variant`, `quotes/services.py`, `orders/services.py`, `NotFoundError`, `AdminProductVariantViewSet`, `_audit`, `effective_attributes`, `billing/services.py`, `ContractSnapshot`, `get_client_ip`, `bulk.py`, `cms/services.py`, `specialists/selectors.py`, `AdminTeamServiceLeadSerializer`, `Product`, `ProductVariant`, `exception_handler.py`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `ValidationError` (e.g. with `create_role()` and `create_staff()`) actually correct?**
  _`ValidationError` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06787330316742081 - nodes in this community are weakly interconnected._
- **Why does `BaseModel` connect `Product` to `Notification`, `CategoryAttribute`, `PaymentRecord`, `AdminRole`, `test_seed_demo_data.py`, `Software Requirements Specification (SRS)`, `make_variant`, `quotes/services.py`, `orders/services.py`, `specialists/views.py`, `ProjectRequest`, `Category`, `SpecialistProposal`, `accounts/models.py`, `ContractSnapshot`, `Order`, `AdminTeamServiceLeadSerializer`, `ImportJob`, `ProductVariant`, `Specialist`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Are the 46 inferred relationships involving `ProductVariant` (e.g. with `list_public_products()` and `_product_queryset()`) actually correct?**
  _`ProductVariant` has 46 INFERRED edges - model-reasoned connections that need verification._
- **Should `web` be split into smaller, more focused modules?**
  _Cohesion score 0.05365402405180388 - nodes in this community are weakly interconnected._
- **Why does `User` connect `catalog/tests/test_postgres.py` to `views.py`, `accounts/services.py`, `test_otp_auth.py`, `Notification`, `specialists/services.py`, `make_staff`, `PaymentRecord`, `AdminRole`, `test_seed_demo_data.py`, `Software Requirements Specification (SRS)`, `make_variant`, `quotes/services.py`, `specialists/views.py`, `ProjectRequest`, `test_bulk_import_export.py`, `specialists/tests/test_postgres.py`, `test_rbac_audit.py`, `Category`, `accounts/models.py`, `get_client_ip`, `ImportJob`, `make_customer`, `Command`, `Specialist`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._