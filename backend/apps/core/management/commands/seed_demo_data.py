from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import AdminRole, User
from apps.accounts.permissions import BUILTIN_ROLE_PERMISSIONS
from apps.accounts.phone import normalize_phone
from apps.catalog import services as catalog_services
from apps.catalog.models import Category, CategoryAttribute, Product
from apps.cms import services as cms_services
from apps.cms.models import TeamPortfolio, TeamService
from apps.specialists import services as specialist_services
from apps.specialists.models import Specialist, SpecialistCategory

STAFF_ACCOUNTS = (
    ("09120000000", "مدیر ارشد هنر بتن", "SuperAdmin", True),
    ("09120000001", "مدیر فروش هنر بتن", "SalesManager", False),
    ("09120000002", "اپراتور سفارش‌های هنر بتن", "OrderOperator", False),
    ("09120000003", "مدیر محتوای هنر بتن", "ContentManager", False),
)

CATALOG_CATEGORIES = (
    ("masaleh-sakhtemani", "مصالح ساختمانی", None),
    ("beton", "بتن", "masaleh-sakhtemani"),
    ("beton-amade", "بتن آماده", "beton"),
    ("milgard-foolad", "میلگرد و فولاد", "masaleh-sakhtemani"),
    ("milgard-ajdar", "میلگرد آجدار", "milgard-foolad"),
)

CATALOG_ATTRIBUTES = {
    "beton-amade": (
        {
            "name": "رده مقاومت",
            "code": "grade",
            "data_type": "SELECT",
            "options": ["C20", "C25", "C30", "C35"],
            "is_required": True,
        },
        {
            "name": "اسلامپ",
            "code": "slump_mm",
            "data_type": "INTEGER",
            "unit_label": "میلی‌متر",
        },
        {
            "name": "پمپ مورد نیاز",
            "code": "pump_required",
            "data_type": "BOOLEAN",
        },
    ),
    "milgard-ajdar": (
        {
            "name": "قطر میلگرد",
            "code": "rebar_diameter_mm",
            "data_type": "DECIMAL",
            "unit_label": "میلی‌متر",
            "is_required": True,
        },
        {
            "name": "رده میلگرد",
            "code": "rebar_grade",
            "data_type": "SELECT",
            "options": ["A2", "A3", "A4"],
            "is_required": True,
        },
        {
            "name": "استاندارد",
            "code": "standard",
            "data_type": "TEXT",
        },
    ),
}

CATALOG_PRODUCTS = (
    {
        "category_slug": "beton-amade",
        "name": "بتن آماده C30",
        "slug": "beton-amade-c30",
        "description": "بتن آماده رده C30 مناسب سازه‌های مسکونی و تجاری.",
        "specifications": {"grade": "C30", "slump_mm": 120, "pump_required": False},
        "variants": [
            {
                "sku": "DEMO-CONC-C30",
                "variant_name": "بتن آماده C30 - متر مکعب",
                "pricing_type": "FIXED",
                "fixed_price": 2850000,
                "sales_unit": "متر مکعب",
                "allow_decimal_quantity": True,
                "package_step": "0.500",
                "min_order_quantity": "5.000",
                "stock_quantity": "200.000",
                "is_default": True,
            }
        ],
    },
    {
        "category_slug": "beton-amade",
        "name": "بتن آماده پمپی C35",
        "slug": "beton-amade-pompi-c35",
        "description": "بتن آماده پمپی ویژه پروژه‌های بزرگ؛ قیمت بر اساس استعلام اعلام می‌شود.",
        "specifications": {"grade": "C35", "slump_mm": 150, "pump_required": True},
        "variants": [
            {
                "sku": "DEMO-CONC-PUMP-C35",
                "variant_name": "بتن آماده پمپی C35 - متر مکعب",
                "pricing_type": "QUOTE",
                "sales_unit": "متر مکعب",
                "allow_decimal_quantity": True,
                "package_step": "1.000",
                "min_order_quantity": "10.000",
                "is_default": True,
            }
        ],
    },
    {
        "category_slug": "milgard-ajdar",
        "name": "میلگرد آجدار A3 سایز 16",
        "slug": "milgard-ajdar-a3-16",
        "description": "میلگرد آجدار رده A3 با قطر ۱۶ میلی‌متر مطابق استاندارد ملی.",
        "specifications": {
            "rebar_diameter_mm": 16,
            "rebar_grade": "A3",
            "standard": "ISIRI 3132",
        },
        "variants": [
            {
                "sku": "DEMO-REBAR-A3-16",
                "variant_name": "میلگرد آجدار A3 سایز 16 - کیلوگرم",
                "pricing_type": "FIXED",
                "fixed_price": 420000,
                "sales_unit": "کیلوگرم",
                "allow_decimal_quantity": True,
                "package_step": "12.000",
                "min_order_quantity": "60.000",
                "stock_quantity": "5000.000",
                "is_default": True,
            }
        ],
    },
)

SPECIALIST_CATEGORIES = (
    ("engineers", "مهندسان", None),
    ("civil-engineer", "مهندس عمران", "engineers"),
    ("architect", "مهندس معماری", "engineers"),
    ("contractors", "پیمانکاران", None),
    ("building-contractor", "پیمانکار ساختمان", "contractors"),
    ("mep-contractor", "پیمانکار تأسیسات", "contractors"),
)

SPECIALISTS = (
    {
        "full_name": "مهندس علی رضایی",
        "slug": "ali-rezaei",
        "specialist_type": "ENGINEER",
        "category_slugs": ["civil-engineer", "architect"],
        "operating_cities": ["تهران", "کرج"],
        "bio": "مهندس عمران با تمرکز بر اجرا و نظارت پروژه‌های مسکونی و بتنی.",
        "specialty_tags": ["ساختمان مسکونی", "نظارت", "بتن‌ریزی"],
        "experience_years": 12,
        "resume_summary": "کارشناس ارشد سازه با ۱۲ سال سابقه اجرای پروژه‌های مسکونی و تجاری در تهران و کرج.",
        "avatar_key": "specialists/demo/ali-rezaei-avatar.jpg",
        "internal_phone": "02188001122",
        "portfolio": (
            {
                "title": "پروژه برج مسکونی نیلوفر",
                "description": "اجرا و نظارت سازه بتنی ۱۴ طبقه.",
                "city": "تهران",
                "media_keys": ["specialists/demo/ali-rezaei-1.jpg"],
            },
            {
                "title": "بازسازی مجتمع اداری",
                "description": "بازسازی کامل سازه و نما.",
                "city": "کرج",
                "media_keys": ["specialists/demo/ali-rezaei-2.jpg"],
            },
        ),
    },
    {
        "full_name": "مهندس سارا محمدی",
        "slug": "sara-mohammadi",
        "specialist_type": "ENGINEER",
        "category_slugs": ["architect"],
        "operating_cities": ["تهران", "اصفهان"],
        "bio": "معمار و طراح فضاهای مسکونی و تجاری با تمرکز بر نور و بافت.",
        "specialty_tags": ["طراحی معماری", "بازسازی", "نمای ساختمان"],
        "experience_years": 8,
        "resume_summary": "کارشناس ارشد معماری با ۸ سال سابقه طراحی و نظارت بر نما و بازسازی.",
        "avatar_key": "specialists/demo/sara-mohammadi-avatar.jpg",
        "internal_phone": "02188001123",
        "portfolio": (
            {
                "title": "طراحی ویلای دوبلکس",
                "description": "طراحی معماری و جزئیات نما.",
                "city": "اصفهان",
                "media_keys": ["specialists/demo/sara-mohammadi-1.jpg"],
            },
        ),
    },
    {
        "full_name": "شرکت پیمانکاری آبان",
        "slug": "aban-contracting",
        "specialist_type": "CONTRACTOR",
        "category_slugs": ["building-contractor", "mep-contractor"],
        "operating_cities": ["تهران", "شیراز"],
        "bio": "پیمانکار عمومی ساختمان و تأسیسات مکانیکی و الکتریکی.",
        "specialty_tags": ["پیمانکاری عمومی", "تأسیسات مکانیکی", "تأسیسات برقی"],
        "experience_years": 15,
        "resume_summary": "شرکت پیمانکاری با ۱۵ سال سابقه اجرای پروژه‌های ساختمانی و تأسیساتی.",
        "avatar_key": "specialists/demo/aban-contracting-avatar.jpg",
        "internal_phone": "02188001124",
        "portfolio": (
            {
                "title": "مجتمع تجاری آفتاب",
                "description": "اجرای سازه و تأسیسات مجتمع تجاری.",
                "city": "تهران",
                "media_keys": ["specialists/demo/aban-contracting-1.jpg"],
            },
        ),
    },
)

TEAM_PORTFOLIOS = (
    {
        "title": "برج مسکونی نیلوفر",
        "slug": "borj-maskooni-niloofar",
        "category_label": "پروژه مسکونی",
        "description": "اجرای کامل سازه بتنی و نازک‌کاری برج مسکونی ۱۴ طبقه.",
        "location": "تهران",
        "completion_year": 1402,
        "media_keys": ["team/projects/niloofar-1.jpg"],
        "sort_order": 1,
    },
    {
        "title": "مجتمع تجاری آفتاب",
        "slug": "majtame-tejari-aftab",
        "category_label": "پروژه تجاری",
        "description": "اجرای سازه، تأسیسات و نما با تحویل کلید در زمان مقرر.",
        "location": "اصفهان",
        "completion_year": 1401,
        "media_keys": ["team/projects/aftab-1.jpg"],
        "sort_order": 2,
    },
)

TEAM_SERVICES = (
    {
        "title": "اجرای بتن‌ریزی و سازه",
        "slug": "ejraye-beton-rizi-va-sazeh",
        "summary": "اجرای تخصصی سازه‌های بتنی با تجهیزات پمپ و نظارت مهندسی.",
        "description": "تیم اجرایی هنر بتن از قالب‌بندی و آرماتوربندی تا بتن‌ریزی و کیورینگ را پوشش می‌دهد.",
        "features": ["متره و برآورد اولیه", "قالب‌بندی و آرماتوربندی", "بتن‌ریزی با پمپ", "کنترل کیفیت و آزمایش"],
        "media_keys": ["team/services/beton-rizi.jpg"],
        "sort_order": 1,
    },
    {
        "title": "بازسازی و نوسازی ساختمان",
        "slug": "bazsazi-va-novsazi-sakhteman",
        "summary": "بازسازی سازه، نما و تأسیسات ساختمان‌های قدیمی.",
        "description": "ارزیابی وضعیت موجود و اجرای مرحله‌به‌مرحله بازسازی با کمترین اختلال برای ساکنان.",
        "features": ["بازدید و ارزیابی فنی", "طراحی نقشه بازسازی", "اجرای نما و تأسیسات", "تحویل و کنترل نهایی"],
        "media_keys": ["team/services/bazsazi.jpg"],
        "sort_order": 2,
    },
)


class Command(BaseCommand):
    help = "Seed idempotent demo data for local frontend development."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Allow running even when DEBUG=False.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "seed_demo_data refuses to run when DEBUG=False. Pass --force to override."
            )
        self._created = {}
        with transaction.atomic():
            actor = self._seed_staff()
            self._seed_catalog(actor)
            self._seed_specialists(actor)
            self._seed_cms(actor)
        summary = ", ".join(f"{key}={value}" for key, value in self._created.items())
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data is ready (idempotent). Created this run: {summary or 'none'}."
            )
        )

    def _mark_created(self, kind):
        self._created[kind] = self._created.get(kind, 0) + 1

    def _seed_staff(self):
        roles = {}
        for name, permissions in BUILTIN_ROLE_PERMISSIONS.items():
            role, created = AdminRole.objects.get_or_create(
                name=name, defaults={"permissions": permissions}
            )
            roles[name] = role
            if created:
                self._mark_created("roles")
        superadmin = None
        for phone, full_name, role_name, is_superuser in STAFF_ACCOUNTS:
            user, created = User.objects.update_or_create(
                phone_number=normalize_phone(phone),
                defaults={
                    "full_name": full_name,
                    "role": roles[role_name],
                    "is_staff": True,
                    "is_active": True,
                    "is_superuser": is_superuser,
                },
            )
            if created or not user.password:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            if created:
                self._mark_created("users")
            if role_name == "SuperAdmin":
                superadmin = user
        return superadmin

    def _seed_catalog(self, actor):
        categories = {}
        for slug, name, parent_slug in CATALOG_CATEGORIES:
            existing = Category.objects.filter(slug=slug).first()
            if existing is None:
                existing = catalog_services.create_category(
                    actor=actor,
                    name=name,
                    slug=slug,
                    parent=categories.get(parent_slug),
                )
                self._mark_created("catalog_categories")
            categories[slug] = existing

        for category_slug, attributes in CATALOG_ATTRIBUTES.items():
            category = categories[category_slug]
            for attribute in attributes:
                code = attribute["code"]
                if CategoryAttribute.objects.filter(category=category, code=code).exists():
                    continue
                catalog_services.create_attribute(
                    actor=actor,
                    category=category,
                    validated_data={
                        "name": attribute["name"],
                        "code": code,
                        "data_type": attribute["data_type"],
                        "options": attribute.get("options"),
                        "unit_label": attribute.get("unit_label"),
                        "is_required": attribute.get("is_required", False),
                        "is_filterable": attribute.get("is_filterable", True),
                    },
                )
                self._mark_created("catalog_attributes")

        for product in CATALOG_PRODUCTS:
            if Product.objects.filter(slug=product["slug"]).exists():
                continue
            catalog_services.create_product(
                actor=actor,
                validated_data={
                    "category": categories[product["category_slug"]],
                    "name": product["name"],
                    "slug": product["slug"],
                    "description": product["description"],
                    "specifications": product["specifications"],
                    "is_active": True,
                    "media": [],
                    "variants": list(product["variants"]),
                },
            )
            self._mark_created("products")

    def _seed_specialists(self, actor):
        categories = {}
        for slug, name, parent_slug in SPECIALIST_CATEGORIES:
            existing = SpecialistCategory.objects.filter(slug=slug).first()
            if existing is None:
                existing = specialist_services.create_specialist_category(
                    actor=actor,
                    name=name,
                    slug=slug,
                    parent=categories.get(parent_slug),
                )
                self._mark_created("specialist_categories")
            categories[slug] = existing

        for spec in SPECIALISTS:
            specialist = Specialist.objects.filter(slug=spec["slug"]).first()
            if specialist is None:
                specialist = specialist_services.create_specialist(
                    actor=actor,
                    data={
                        "full_name": spec["full_name"],
                        "slug": spec["slug"],
                        "specialist_type": spec["specialist_type"],
                        "categories": [
                            categories[slug] for slug in spec["category_slugs"]
                        ],
                        "operating_cities": list(spec["operating_cities"]),
                        "bio": spec["bio"],
                        "specialty_tags": list(spec["specialty_tags"]),
                        "experience_years": spec["experience_years"],
                        "resume_summary": spec["resume_summary"],
                        "avatar_key": spec["avatar_key"],
                        "internal_phone": spec["internal_phone"],
                        "is_active": True,
                    },
                )
                self._mark_created("specialists")
            for item in spec["portfolio"]:
                if specialist.portfolio_items.filter(title=item["title"]).exists():
                    continue
                specialist_services.create_portfolio_item(
                    actor=actor,
                    specialist=specialist,
                    data={
                        "title": item["title"],
                        "description": item["description"],
                        "city": item["city"],
                        "media_keys": list(item["media_keys"]),
                    },
                )
                self._mark_created("specialist_portfolio_items")

    def _seed_cms(self, actor):
        for item in TEAM_PORTFOLIOS:
            if TeamPortfolio.objects.filter(slug=item["slug"]).exists():
                continue
            cms_services.create_portfolio(actor=actor, data={**item, "is_active": True})
            self._mark_created("team_portfolios")
        for item in TEAM_SERVICES:
            if TeamService.objects.filter(slug=item["slug"]).exists():
                continue
            cms_services.create_service(actor=actor, data={**item, "is_active": True})
            self._mark_created("team_services")
