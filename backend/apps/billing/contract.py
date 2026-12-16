import json

from django.conf import settings
from django.utils.html import escape

TERMS_VERSION = "1.0"

SHIPPING_METHOD_LABELS = {
    "CUSTOMER_PICKUP": "تحویل حضوری توسط خریدار",
    "COMPANY_DELIVERY": "ارسال با شرکت هنر بتن",
}


def build_contract_data(order) -> dict:
    items = list(order.items.all().order_by("created_at", "id"))
    customer = order.user
    return {
        "terms_version": TERMS_VERSION,
        "order_id": str(order.id),
        "order_number": order.order_number,
        "customer": {
            "id": str(customer.id),
            "full_name": customer.full_name or "",
            "phone_number": customer.phone_number,
            "national_id": customer.national_id or "",
            "company_name": customer.company_name or "",
        },
        "shipping": {
            "method": order.shipping_method,
            "method_label": SHIPPING_METHOD_LABELS.get(
                order.shipping_method, order.shipping_method
            ),
            "address": order.shipping_address or {},
            "cost": int(order.shipping_cost),
            "note": order.shipping_note or "",
        },
        "items": [
            {
                "product_name": item.product_name_snapshot,
                "variant_name": item.variant_name_snapshot,
                "sku": item.sku_snapshot,
                "sales_unit": item.sales_unit_snapshot,
                "pricing_source": item.pricing_source,
                "quantity": f"{item.quantity:.3f}",
                "unit_price": int(item.unit_price),
                "line_total": int(item.line_total),
            }
            for item in items
        ],
        "items_subtotal": int(order.items_subtotal),
        "total_amount": int(order.total_amount),
        "deposit_percentage": str(settings.DEPOSIT_PERCENTAGE),
        "deposit_amount": int(order.deposit_amount),
        "remaining_after_deposit": int(order.total_amount) - int(order.deposit_amount),
        "currency": "TOMAN",
    }


def _format_address(address) -> str:
    if not address:
        return "—"
    if isinstance(address, dict):
        return "، ".join(
            f"{escape(str(key))}: {escape(str(value))}"
            for key, value in address.items()
            if value not in (None, "")
        ) or "—"
    return escape(str(address))


def render_contract_html(data: dict) -> str:
    customer = data["customer"]
    shipping = data["shipping"]
    rows = "".join(
        (
            "<tr>"
            f"<td>{index}</td>"
            f"<td>{escape(item['product_name'])}</td>"
            f"<td>{escape(item['variant_name'])}</td>"
            f"<td>{escape(item['sku'])}</td>"
            f"<td>{escape(item['quantity'])} {escape(item['sales_unit'])}</td>"
            f"<td>{item['unit_price']:,}</td>"
            f"<td>{item['line_total']:,}</td>"
            "</tr>"
        )
        for index, item in enumerate(data["items"], start=1)
    )
    customer_name = customer["full_name"] or "مشتری"
    address_html = _format_address(shipping["address"])
    shipping_note = escape(shipping["note"]) if shipping["note"] else "—"
    method_label = escape(shipping["method_label"])
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<title>قرارداد فروش {escape(data['order_number'])}</title>
</head>
<body>
<h1>قرارداد فروش و تحویل محصولات هنر بتن</h1>
<p>نسخه شرایط عمومی: {escape(str(data['terms_version']))} — شماره سفارش: <strong>{escape(data['order_number'])}</strong></p>
<h2>مشخصات خریدار</h2>
<ul>
<li>نام خریدار: {escape(customer_name)}</li>
<li>شماره تماس: {escape(customer['phone_number'])}</li>
<li>کد ملی: {escape(customer['national_id']) or '—'}</li>
<li>نام شرکت: {escape(customer['company_name']) or '—'}</li>
</ul>
<h2>روش تحویل و ارسال</h2>
<ul>
<li>روش ارسال: {method_label}</li>
<li>نشانی: {address_html}</li>
<li>هزینه ارسال: {shipping['cost']:,} تومان</li>
<li>توضیحات ارسال: {shipping_note}</li>
</ul>
<h2>اقلام سفارش</h2>
<table border="1" cellspacing="0" cellpadding="6">
<thead>
<tr>
<th>ردیف</th><th>نام محصول</th><th>واریانت</th><th>SKU</th><th>مقدار</th><th>قیمت واحد (تومان)</th><th>جمع (تومان)</th>
</tr>
</thead>
<tbody>{rows}</tbody>
</table>
<h2>مبالغ قرارداد</h2>
<ul>
<li>جمع اقلام: {data['items_subtotal']:,} تومان</li>
<li>هزینه ارسال: {shipping['cost']:,} تومان</li>
<li>مبلغ کل قرارداد: <strong>{data['total_amount']:,} تومان</strong></li>
<li>بیعانه آنلاین ({escape(str(data['deposit_percentage']))} درصد): <strong>{data['deposit_amount']:,} تومان</strong></li>
<li>مانده پس از پرداخت بیعانه: {data['remaining_after_deposit']:,} تومان</li>
</ul>
<h2>شرایط و تعهدات</h2>
<ol>
<li>کلیه مبالغ این قرارداد به تومان و شامل مالیات بر ارزش افزوده است.</li>
<li>پرداخت بیعانه به میزان {escape(str(data['deposit_percentage']))} درصد مبلغ کل قرارداد به صورت آنلاین از طریق درگاه پرداخت انجام می‌شود.</li>
<li>مابقی مبلغ قرارداد طبق توافق با واحد فروش به صورت نقدی، انتقال بانکی، چک یا اقساط قابل پرداخت است.</li>
<li>تغییرات احتمالی پس از پرداخت بیعانه تنها با توافق طرفین و ثبت در سوابق ویرایش سفارش انجام می‌شود و این سند به عنوان سابقه توافق اولیه بدون تغییر باقی می‌ماند.</li>
<li>تحویل کالا بر اساس روش ارسال انتخاب‌شده و پس از تأیید پرداخت‌ها انجام می‌شود.</li>
</ol>
<p>با پذیرش این قرارداد، خریدار مفاد فوق را مطالعه و تأیید کرده است.</p>
</body>
</html>"""


def render_contract(order):
    data = build_contract_data(order)
    return data, render_contract_html(data)


def render_contract_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True)
