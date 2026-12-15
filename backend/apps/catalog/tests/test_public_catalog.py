import pytest

from apps.catalog.models import Category, CategoryAttribute

from .helpers import make_category, make_product

pytestmark = pytest.mark.django_db

LIST_URL = "/api/v1/catalog/products/"
TREE_URL = "/api/v1/catalog/categories/"
FILTERS_URL = "/api/v1/catalog/categories/{slug}/filters/"
DETAIL_URL = "/api/v1/catalog/products/{slug}/"


@pytest.fixture
def catalog_data():
    root = make_category("مصالح", "materials", sort_order=2)
    facade = make_category("نما", "facade", parent=root, sort_order=1)
    cement = make_category("سیمان", "cement", parent=root, sort_order=2)
    hidden = make_category("مخفی", "hidden", is_active=False)
    make_category("فرزند مخفی", "hidden-child", parent=hidden)

    CategoryAttribute.objects.create(
        category=root,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )
    CategoryAttribute.objects.create(
        category=root,
        name="مقاومت",
        code="strength",
        data_type="INTEGER",
        is_filterable=True,
    )
    CategoryAttribute.objects.create(
        category=root,
        name="یادداشت",
        code="internal_note",
        data_type="TEXT",
        is_filterable=False,
    )
    CategoryAttribute.objects.create(
        category=facade,
        name="پرداخت سطح",
        code="finish",
        data_type="SELECT",
        options=["کروم", "طلایی"],
    )
    CategoryAttribute.objects.create(
        category=facade,
        name="ضدآب",
        code="waterproof",
        data_type="BOOLEAN",
    )

    p1 = make_product(
        facade,
        "کروم نما",
        "chrome-facade",
        specifications={
            "brand": "ABC",
            "strength": 30,
            "finish": "کروم",
            "waterproof": True,
        },
        variants=[
            {
                "sku": "CHROME-FIXED",
                "variant_name": "فیکس",
                "pricing_type": "FIXED",
                "fixed_price": 120000,
                "is_default": True,
            },
            {
                "sku": "CHROME-QUOTE",
                "variant_name": "استعلامی",
                "pricing_type": "QUOTE",
                "fixed_price": None,
            },
        ],
    )
    p2 = make_product(
        cement,
        "سیمان تیپ ۲",
        "cement-type2",
        specifications={"brand": "XYZ", "strength": 25, "internal_note": "مخفی"},
        description="سیمان پرتلند",
        variants=[
            {
                "sku": "CEM-2",
                "pricing_type": "FIXED",
                "fixed_price": 95000,
                "is_default": True,
            }
        ],
    )
    p3 = make_product(
        cement,
        "محصول غیرفعال",
        "inactive-cement",
        specifications={"brand": "XYZ"},
        is_active=False,
    )
    return {"root": root, "facade": facade, "cement": cement, "p1": p1, "p2": p2, "p3": p3}


def test_category_tree_excludes_inactive_categories(client, catalog_data):
    response = client.get(TREE_URL)
    assert response.status_code == 200
    nodes = response.json()
    assert [node["slug"] for node in nodes] == ["materials"]
    assert [child["slug"] for child in nodes[0]["children"]] == ["facade", "cement"]
    all_slugs = []

    def collect(items):
        for item in items:
            all_slugs.append(item["slug"])
            collect(item["children"])

    collect(nodes)
    assert "hidden" not in all_slugs
    assert "hidden-child" not in all_slugs


def test_product_list_category_subtree_search_pricing_and_pagination(client, catalog_data):
    response = client.get(LIST_URL, {"category": "materials", "page_size": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert len(body["results"]) == 1
    assert body["next"] is not None

    ids = {
        item["slug"]
        for item in client.get(LIST_URL, {"category": "cement"}).json()["results"]
    }
    assert ids == {"cement-type2"}

    search_name = client.get(LIST_URL, {"search": "کروم"}).json()
    assert {item["slug"] for item in search_name["results"]} == {"chrome-facade"}

    search_description = client.get(LIST_URL, {"search": "پرتلند"}).json()
    assert {item["slug"] for item in search_description["results"]} == {"cement-type2"}

    search_sku = client.get(LIST_URL, {"search": "CHROME-QUOTE"}).json()
    assert {item["slug"] for item in search_sku["results"]} == {"chrome-facade"}

    fixed_only = client.get(LIST_URL, {"pricing_type": "FIXED"}).json()
    assert {item["slug"] for item in fixed_only["results"]} == {
        "chrome-facade",
        "cement-type2",
    }

    quote_only = client.get(LIST_URL, {"pricing_type": "quote"}).json()
    assert {item["slug"] for item in quote_only["results"]} == {"chrome-facade"}

    inactive = client.get(LIST_URL, {"search": "غیرفعال"}).json()
    assert inactive["count"] == 0


def test_dynamic_attribute_filters(client, catalog_data):
    by_brand = client.get(LIST_URL, {"attr_brand": "ABC"}).json()
    assert {item["slug"] for item in by_brand["results"]} == {"chrome-facade"}

    by_strength = client.get(LIST_URL, {"attr_strength": "30"}).json()
    assert {item["slug"] for item in by_strength["results"]} == {"chrome-facade"}

    by_finish = client.get(LIST_URL, {"attr_finish": "کروم"}).json()
    assert {item["slug"] for item in by_finish["results"]} == {"chrome-facade"}

    by_bool = client.get(LIST_URL, {"attr_waterproof": "true"}).json()
    assert {item["slug"] for item in by_bool["results"]} == {"chrome-facade"}

    combined = client.get(
        LIST_URL,
        {"category": "materials", "attr_brand": "ABC", "attr_strength": 30},
    ).json()
    assert {item["slug"] for item in combined["results"]} == {"chrome-facade"}

    none_match = client.get(LIST_URL, {"attr_strength": 99}).json()
    assert none_match["count"] == 0


def test_invalid_filters_return_validation_errors(client, catalog_data):
    bad_int = client.get(LIST_URL, {"attr_strength": "abc"})
    assert bad_int.status_code == 400
    assert bad_int.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "attr_strength" in bad_int.json()["error"]["details"]

    unknown_attr = client.get(LIST_URL, {"attr_unknown": "x"})
    assert unknown_attr.status_code == 400
    assert "attr_unknown" in unknown_attr.json()["error"]["details"]

    non_filterable = client.get(LIST_URL, {"attr_internal_note": "x"})
    assert non_filterable.status_code == 400

    bad_category = client.get(LIST_URL, {"category": "missing"})
    assert bad_category.status_code == 400
    assert "category" in bad_category.json()["error"]["details"]

    bad_pricing = client.get(LIST_URL, {"pricing_type": "BARTER"})
    assert bad_pricing.status_code == 400

    bad_select = client.get(LIST_URL, {"attr_finish": "مس"})
    assert bad_select.status_code == 400


def test_category_filters_endpoint_returns_inherited_filterable_definitions(
    client, catalog_data
):
    response = client.get(FILTERS_URL.format(slug="facade"))
    assert response.status_code == 200
    items = {item["code"]: item for item in response.json()}
    assert set(items) == {"brand", "strength", "finish", "waterproof"}
    assert "internal_note" not in items
    assert items["brand"]["values"] == ["ABC"]
    assert items["strength"]["values"] == [30]
    assert items["finish"]["options"] == ["کروم", "طلایی"]
    assert items["finish"]["values"] == ["کروم"]
    assert items["waterproof"]["values"] == [True]

    missing = client.get(FILTERS_URL.format(slug="nope"))
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_product_detail_returns_active_variants_media_and_specs(client, catalog_data):
    from apps.catalog.models import ProductMedia, ProductVariant

    product = catalog_data["p1"]
    ProductMedia.objects.create(product=product, file_key="a.jpg", sort_order=2)
    ProductMedia.objects.create(
        product=product, file_key="main.jpg", is_primary=True, sort_order=1
    )
    ProductVariant.objects.filter(sku="CHROME-QUOTE").update(is_active=False)

    response = client.get(DETAIL_URL.format(slug="chrome-facade"))
    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "chrome-facade"
    assert body["category"]["slug"] == "facade"
    assert body["specifications"]["strength"] == 30
    assert [media["file_key"] for media in body["media"]] == ["main.jpg", "a.jpg"]
    assert [variant["sku"] for variant in body["variants"]] == ["CHROME-FIXED"]

    inactive = client.get(DETAIL_URL.format(slug="inactive-cement"))
    assert inactive.status_code == 404
    assert inactive.json()["error"]["code"] == "NOT_FOUND"

    missing = client.get(DETAIL_URL.format(slug="does-not-exist"))
    assert missing.status_code == 404
