# Graph Report - backend  (2026-12-16)

## Corpus Check
- 91 files · ~24,877 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 702 nodes · 1707 edges · 49 communities (23 shown, 26 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 255 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b1f5a40f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- views.py
- services.py
- web
- User
- sms.py
- django_apps
- pytest
- accounts/models.py
- catalog/views.py
- Product
- test_admin_catalog.py
- UserManager
- catalog/services.py
- selectors.py
- test_postgres.py
- test_bulk_import_export.py
- HasAdminPermission
- catalog/serializers.py
- AdminProductVariantViewSet
- CategoryAttribute
- Category
- test_variants_quantities.py
- exception_handler.py
- AdminCategoryAttributeViewSet

## God Nodes (most connected - your core abstractions)
1. `ProductVariant` - 47 edges
2. `User` - 39 edges
3. `Product` - 37 edges
4. `Category` - 36 edges
5. `CategoryAttribute` - 36 edges
6. `ValidationError` - 34 edges
7. `AuditLog` - 32 edges
8. `AdminRole` - 28 edges
9. `ImportJob` - 27 edges
10. `make_category()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `4.1. Quantity Calculation Rule (MOQ & Step Rounding)` --references--> `ProductVariant`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/catalog/models.py
- `5.6. Dedicated Administrative Panel APIs (`/admin/`)` --references--> `AdminRole`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `3.5. `specialists` & `cms`` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `5.1. Authentication & User Profile (`/auth/`, `/me/`)` --references--> `User`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py
- `2. Global Business Rules & Cross-Cutting Concerns` --references--> `AuditLog`  [INFERRED]
  honar_e_beton_software_requirements_specification_srs.md → apps/accounts/models.py

## Import Cycles
- None detected.

## Communities (49 total, 26 thin omitted)

### Community 0 - "views.py"
Cohesion: 0.12
Nodes (12): AuditLogSerializer, Meta, OTPRequestResponseSerializer, OTPRequestSerializer, OTPVerifyResponseSerializer, OTPVerifySerializer, UserProfileSerializer, Meta (+4 more)

### Community 1 - "services.py"
Cohesion: 0.08
Nodes (34): normalize_phone(), PhoneNumberField, create_role(), create_staff(), deactivate_staff(), delete_role(), get_client_ip(), _otp_hash() (+26 more)

### Community 2 - "web"
Cohesion: 0.05
Nodes (46): build, command, depends_on, env_file, environment, volumes, condition, environment (+38 more)

### Community 3 - "User"
Cohesion: 0.06
Nodes (52): AdminRole, Meta, User, AdminRoleSerializer, Meta, RoleBriefSerializer, Meta, _client_for() (+44 more)

### Community 4 - "sms.py"
Cohesion: 0.08
Nodes (21): ConsoleSMSProvider, get_sms_provider(), SMSDeliveryError, SmsIrProvider, SMSProvider, _request_otp(), test_existing_user_logs_in_without_duplicate(), test_expired_otp_is_rejected() (+13 more)

### Community 5 - "django_apps"
Cohesion: 0.08
Nodes (8): AccountsConfig, BillingConfig, CatalogConfig, CmsConfig, CoreConfig, OrdersConfig, QuotesConfig, SpecialistsConfig

### Community 6 - "pytest"
Cohesion: 0.13
Nodes (10): CapturingSMSProvider, sms_provider(), isolated_import_dir(), _build_client(), _client(), generate_private_url(), test_generate_private_url_accepts_shorter_expiry_and_trims_leading_slash(), test_generate_private_url_defaults_to_15_minute_expiry() (+2 more)

### Community 7 - "accounts/models.py"
Cohesion: 0.12
Nodes (10): Migration, AuditLogManager, AuditLogQuerySet, Migration, BaseModel, Meta, TimestampedModel, Meta (+2 more)

### Community 8 - "catalog/views.py"
Cohesion: 0.15
Nodes (5): ImportJobSerializer, Meta, ImportUploadSerializer, ImportCommitView, ImportPreviewView

### Community 9 - "Product"
Cohesion: 0.12
Nodes (14): AuditLog, Meta, Product, Meta, schema_category(), test_attribute_crud_validation_and_audit(), test_deleting_attribute_removes_stale_specs_from_products(), test_product_specs_validated_against_inherited_schema() (+6 more)

### Community 10 - "test_admin_catalog.py"
Cohesion: 0.21
Nodes (14): client_for(), make_customer(), make_staff(), _export_url(), _preview_url(), _template_url(), test_admin_catalog_rbac_matrix(), test_admin_crud_writes_audit_logs_with_before_after_and_ip() (+6 more)

### Community 13 - "catalog/services.py"
Cohesion: 0.08
Nodes (58): TableReadError, write_workbook(), ProductVariant, Meta, PricingType, _apply_commit(), _attribute_snapshot(), _audit() (+50 more)

### Community 19 - "selectors.py"
Cohesion: 0.10
Nodes (20): category_filters(), category_tree(), get_public_product(), list_public_products(), _product_queryset(), _value_sort_key(), CategoryFilterSerializer, CategoryTreeSerializer (+12 more)

### Community 21 - "test_postgres.py"
Cohesion: 0.11
Nodes (9): Migration, _is_empty(), read_table(), Migration, _make_job_via_preview(), test_concurrent_double_commit_is_idempotent_under_row_locking(), worker(), test_import_commit_issues_select_for_update_on_postgres() (+1 more)

### Community 39 - "test_bulk_import_export.py"
Cohesion: 0.17
Nodes (24): ImportJob, Meta, Status, admin_client(), admin_user(), _commit_url(), _export_url(), make_csv() (+16 more)

### Community 40 - "HasAdminPermission"
Cohesion: 0.11
Nodes (8): HasAdminPermission, StaffCreateSerializer, StaffReadSerializer, Meta, StaffUpdateSerializer, AdminRoleViewSet, AdminStaffViewSet, AuditLogViewSet

### Community 41 - "catalog/serializers.py"
Cohesion: 0.15
Nodes (14): AdminCategorySerializer, Meta, AdminProductCreateSerializer, AdminProductSerializer, Meta, AdminProductWriteSerializer, CategoryBriefSerializer, Meta (+6 more)

### Community 42 - "AdminProductVariantViewSet"
Cohesion: 0.16
Nodes (7): AdminProductVariantSerializer, Meta, AdminVariantWriteSerializer, Meta, AdminCategoryViewSet, AdminImportJobViewSet, AdminProductVariantViewSet

### Community 43 - "CategoryAttribute"
Cohesion: 0.13
Nodes (9): CategoryAttribute, DataType, Meta, ProductMedia, Meta, catalog_data(), test_category_tree_excludes_inactive_categories(), collect() (+1 more)

### Community 44 - "Category"
Cohesion: 0.30
Nodes (9): Category, Meta, make_category(), test_auto_generated_slugs_are_unique(), test_category_move_rejected_when_descendant_product_specs_become_invalid(), test_category_move_updates_descendant_paths_and_blocks_cycles(), test_duplicate_slug_and_unknown_parent_validation(), test_move_category_with_compatible_product_succeeds() (+1 more)

### Community 45 - "test_variants_quantities.py"
Cohesion: 0.25
Nodes (8): make_product(), category(), test_explicit_variants_use_toman_bigint_and_validate_payload(), test_product_creation_auto_creates_default_variant(), test_quantity_rounding_moq_and_decimal_rules(), make_variant(), test_variant_nested_crud_default_promotion_and_audit(), test_variant_validation_errors()

### Community 46 - "exception_handler.py"
Cohesion: 0.28
Nodes (3): api_exception_handler(), _error_response(), _plain_details()

### Community 47 - "AdminCategoryAttributeViewSet"
Cohesion: 0.32
Nodes (3): AdminCategoryAttributeSerializer, Meta, AdminCategoryAttributeViewSet

## Knowledge Gaps
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `views.py`, `services.py`, `sms.py`, `accounts/models.py`, `HasAdminPermission`, `test_bulk_import_export.py`, `test_admin_catalog.py`, `test_postgres.py`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `ProductVariant` (e.g. with `list_public_products()` and `_product_queryset()`) actually correct?**
  _`ProductVariant` has 32 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11586452762923351 - nodes in this community are weakly interconnected._
- **Why does `ProductVariant` connect `catalog/services.py` to `User`, `accounts/models.py`, `test_bulk_import_export.py`, `catalog/serializers.py`, `test_admin_catalog.py`, `AdminProductVariantViewSet`, `CategoryAttribute`, `test_variants_quantities.py`, `catalog/views.py`, `Product`, `selectors.py`, `test_postgres.py`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `User` (e.g. with `StaffReadSerializer` and `UserProfileSerializer`) actually correct?**
  _`User` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Should `services.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08350168350168351 - nodes in this community are weakly interconnected._
- **Why does `AuditLog` connect `Product` to `views.py`, `services.py`, `User`, `accounts/models.py`, `HasAdminPermission`, `test_bulk_import_export.py`, `test_admin_catalog.py`, `Category`, `test_variants_quantities.py`, `test_postgres.py`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._