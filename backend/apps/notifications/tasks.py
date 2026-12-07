"""
Email tasks, always run by django-q2 — never inside the request (spec §12.2).
Each email is its own task so a failure is retried without re-sending the other.
"""

import logging

from django.conf import settings
from django.db import transaction
from django.utils import translation
from django_q.tasks import async_task

from apps.leads.models import ContactMessage, QuoteRequest, country_name

from .emails import admin_url, sales_recipients, send_templated

logger = logging.getLogger(__name__)


def queue_quote_emails(quote: QuoteRequest) -> None:
    def enqueue():
        if quote.email:
            async_task(
                "apps.notifications.tasks.send_quote_received",
                quote.pk,
                task_name=f"email:quote_received:{quote.reference}",
            )
        if not quote.confidential:
            async_task(
                "apps.notifications.tasks.send_sales_new_quote",
                quote.pk,
                task_name=f"email:sales_new_quote:{quote.reference}",
            )

    transaction.on_commit(enqueue)


def _quote(pk):
    return QuoteRequest.objects.select_related("product", "collection", "finish").get(pk=pk)


LABELS = {
    "reference": ("رقم الطلب", "Reference"),
    "product": ("المنتج", "Product"),
    "collection": ("المجموعة", "Collection"),
    "finish": ("اللون والخامة", "Finish"),
    "quantity": ("الكمية", "Quantity"),
    "name": ("الاسم", "Name"),
    "phone": ("رقم الموبايل", "Mobile"),
    "email": ("البريد الإلكتروني", "Email"),
    "organization": ("الجهة / الشركة", "Organization"),
    "country": ("الدولة", "Country"),
    "message": ("الرسالة", "Message"),
    "page_url": ("الصفحة", "Page"),
    "language": ("لغة الموقع", "Site language"),
    "utm": ("مصدر الزيارة", "Traffic source"),
}


def _rows(lang, pairs):
    i = 0 if lang == "ar" else 1
    return [(LABELS[key][i], value) for key, value in pairs]


def _quote_context(quote, lang, full=False):
    """Localized summary rows; ``full`` adds every field for the sales team."""
    summary = [
        ("reference", quote.reference),
        ("product", quote.product.name if quote.product else ""),
        ("collection", quote.collection.name if quote.collection else ""),
        ("finish", quote.finish.name if quote.finish else ""),
        ("quantity", quote.quantity or ""),
    ]
    if full:
        summary += [
            ("name", quote.name),
            ("phone", quote.phone),
            ("email", quote.email),
            ("organization", quote.organization),
            ("country", country_name(quote.country, lang)),
            ("message", quote.message),
            ("page_url", quote.page_url),
            ("language", quote.get_language_display()),
            ("utm", ", ".join(f"{k}={v}" for k, v in quote.utm.items())),
        ]
    return {"quote": quote, "rows": _rows(lang, summary)}


def send_quote_received(quote_id: int) -> int:
    """Customer confirmation, in the customer's language."""
    quote = _quote(quote_id)
    if not quote.email:
        return 0
    with translation.override(quote.language):
        context = _quote_context(quote, quote.language)
    return send_templated("quote_received", [quote.email], quote.language, context)


def send_sales_new_quote(quote_id: int) -> int:
    """Notification to [SALES_EMAIL] with every field and an admin link."""
    quote = _quote(quote_id)
    if quote.confidential:
        return 0
    recipients = sales_recipients()
    if not recipients:
        logger.warning("No sales email configured; quote %s not forwarded.", quote.reference)
        return 0
    lang = settings.SALES_EMAIL_LANGUAGE
    with translation.override(lang):
        context = {
            **_quote_context(quote, lang, full=True),
            "admin_link": admin_url(f"leads/quoterequest/{quote.pk}/change/"),
        }
    return send_templated(
        "sales_new_quote",
        recipients,
        lang,
        context,
        reply_to=[quote.email] if quote.email else None,
    )


# --------------------------------------------------------------------------- orders (spec §12.2)

ORDER_LABELS = {
    "reference": ("رقم الطلب", "Order reference"),
    "payment_method": ("طريقة الدفع", "Payment method"),
    "payment_status": ("حالة الدفع", "Payment status"),
    "name": ("الاسم", "Name"),
    "phone": ("رقم الموبايل", "Mobile"),
    "email": ("البريد الإلكتروني", "Email"),
    "address": ("عنوان التوصيل", "Delivery address"),
    "notes": ("ملاحظات العميل", "Customer notes"),
    "language": ("لغة الموقع", "Site language"),
    "utm": ("مصدر الزيارة", "Traffic source"),
    "subtotal": ("المجموع الفرعي", "Subtotal"),
    "shipping": ("الشحن", "Shipping"),
    "total": ("الإجمالي", "Total"),
    "free": ("مجاني", "Free"),
}


def queue_order_emails(order, event: str) -> None:
    """``placed``: COD order created or Paymob order paid → customer + sales.
    ``failed``: Paymob payment failed → customer, with a retry link."""
    tasks = (
        ["send_order_confirmation", "send_sales_new_order"]
        if event == "placed"
        else ["send_payment_failed"]
    )

    def enqueue():
        for name in tasks:
            if name != "send_sales_new_order" and not order.email:
                continue
            async_task(
                f"apps.notifications.tasks.{name}",
                order.pk,
                task_name=f"email:{name.removeprefix('send_')}:{order.reference}",
            )

    transaction.on_commit(enqueue)


def _order(pk):
    from apps.orders.models import Order

    return (
        Order.objects.select_related("governorate")
        .prefetch_related("items__product", "items__finish")
        .get(pk=pk)
    )


def money(amount, lang) -> str:
    return f"{amount:,.2f} " + ("ج.م" if lang == "ar" else "EGP")


def _order_context(order, lang, full=False):
    i = 0 if lang == "ar" else 1

    def label(key):
        return ORDER_LABELS[key][i]

    address = ", ".join(
        part
        for part in (
            order.address_line1,
            order.address_line2,
            order.city,
            order.governorate.governorate,
        )
        if part
    )
    rows = [
        (label("reference"), order.reference),
        (label("payment_method"), order.get_payment_method_display()),
    ]
    if full:
        rows += [
            (label("payment_status"), order.get_payment_status_display()),
            (label("name"), order.name),
            (label("phone"), order.phone),
            (label("email"), order.email),
        ]
    rows += [(label("address"), address), (label("notes"), order.notes)]
    if full:
        rows += [
            (label("language"), order.get_language_display()),
            (label("utm"), ", ".join(f"{k}={v}" for k, v in order.utm.items())),
        ]
    lines = []
    for item in order.items.all():
        details = [item.finish.name] if item.finish else []
        details += [str(v) for v in item.personalization.values() if v]
        lines.append(
            {
                "name": item.product.name,
                "details": " · ".join(details),
                "qty": item.qty,
                "line_total": money(item.line_total, lang),
            }
        )
    totals = [
        (label("subtotal"), money(order.subtotal, lang)),
        (
            label("shipping"),
            money(order.shipping_fee, lang) if order.shipping_fee else label("free"),
        ),
        (label("total"), money(order.total, lang)),
    ]
    return {"order": order, "rows": rows, "lines": lines, "totals": totals}


def _result_url(order) -> str:
    from apps.orders.paymob import result_url
    from apps.orders.services import make_token

    return result_url(order, make_token(order.reference))


def send_order_confirmation(order_id: int) -> int:
    """Customer confirmation (COD placed, or Paymob paid), in the customer's language."""
    order = _order(order_id)
    if not order.email:
        return 0
    with translation.override(order.language):
        context = {**_order_context(order, order.language), "result_url": _result_url(order)}
    return send_templated("order_confirmation", [order.email], order.language, context)


def send_sales_new_order(order_id: int) -> int:
    order = _order(order_id)
    recipients = sales_recipients()
    if not recipients:
        logger.warning("No sales email configured; order %s not forwarded.", order.reference)
        return 0
    lang = settings.SALES_EMAIL_LANGUAGE
    with translation.override(lang):
        context = {
            **_order_context(order, lang, full=True),
            "admin_link": admin_url(f"orders/order/{order.pk}/change/"),
        }
    return send_templated(
        "sales_new_order",
        recipients,
        lang,
        context,
        reply_to=[order.email] if order.email else None,
    )


def send_payment_failed(order_id: int) -> int:
    """Online payment failed: tell the customer and give them a retry link."""
    from apps.orders.models import PaymentStatus

    order = _order(order_id)
    if not order.email or order.payment_status != PaymentStatus.FAILED:
        return 0
    with translation.override(order.language):
        context = {**_order_context(order, order.language), "retry_url": _result_url(order)}
    return send_templated("payment_failed", [order.email], order.language, context)


# --------------------------------------------------------------------------- contact (spec §12.2)

CONTACT_LABELS = {
    "subject": ("الموضوع", "Subject"),
    "name": ("الاسم", "Name"),
    "phone": ("رقم الموبايل", "Mobile"),
    "email": ("البريد الإلكتروني", "Email"),
    "message": ("الرسالة", "Message"),
    "language": ("لغة الموقع", "Site language"),
    "utm": ("مصدر الزيارة", "Traffic source"),
}


def queue_contact_email(message: ContactMessage) -> None:
    def enqueue():
        async_task(
            "apps.notifications.tasks.send_sales_new_contact",
            message.pk,
            task_name=f"email:sales_new_contact:{message.pk}",
        )

    transaction.on_commit(enqueue)


def send_sales_new_contact(message_id: int) -> int:
    """Contact-form message forwarded to [SALES_EMAIL] with an admin link."""
    contact = ContactMessage.objects.get(pk=message_id)
    recipients = sales_recipients()
    if not recipients:
        logger.warning("No sales email configured; contact message %s not forwarded.", contact.pk)
        return 0
    lang = settings.SALES_EMAIL_LANGUAGE
    i = 0 if lang == "ar" else 1
    pairs = [
        ("subject", contact.subject_label(lang)),
        ("name", contact.name),
        ("phone", contact.phone),
        ("email", contact.email),
        ("message", contact.message),
        ("language", contact.get_language_display()),
        ("utm", ", ".join(f"{k}={v}" for k, v in contact.utm.items())),
    ]
    with translation.override(lang):
        context = {
            "contact": contact,
            "subject_label": contact.subject_label(lang),
            "rows": [(CONTACT_LABELS[key][i], value) for key, value in pairs],
            "admin_link": admin_url(f"leads/contactmessage/{contact.pk}/change/"),
        }
    return send_templated(
        "sales_new_contact",
        recipients,
        lang,
        context,
        reply_to=[contact.email] if contact.email else None,
    )
