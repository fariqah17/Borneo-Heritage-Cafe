"""Create a styled PDF receipt for a Borneo Heritage Cafe order."""
from pathlib import Path
from datetime import datetime

from .models import Currency


def export_receipt_pdf(order, destination, fulfillment=None, payment_method=""):
    """Save an Order object as an A5 Borneo Heritage Cafe PDF receipt."""
    try:
        from reportlab.lib.pagesizes import A5
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise RuntimeError(
            "Please install reportlab first: pip install reportlab"
        ) from exc

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    width, height = A5
    pdf = canvas.Canvas(str(destination), pagesize=A5)

    order_id = getattr(order, "_order_id", "N/A")
    customer = getattr(order, "_customer", None)
    fulfillment = fulfillment or getattr(order, "_fulfillment", None)

    subtotal = order.calculate_total()
    service_fee = 0
    if fulfillment is not None:
        fee_method = getattr(fulfillment, "delivery_fee", None)
        if callable(fee_method):
            service_fee = fee_method()
    discount = 0
    total = subtotal + service_fee - discount

    burgundy = colors.HexColor("#54252D")
    gold = colors.HexColor("#D8B46C")
    cream = colors.HexColor("#FAF7F0")
    muted = colors.HexColor("#6F6862")
    line_color = colors.HexColor("#E5DED2")

    pdf.setTitle(f"Borneo Heritage Cafe Receipt - Order {order_id}")

    # Header band
    pdf.setFillColor(burgundy)
    pdf.rect(0, height - 100, width, 100, stroke=0, fill=1)
    pdf.setFillColor(gold)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(27, height - 29, "SARAWAK TRADITIONAL CUISINE")
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(27, height - 53, "BORNEO HERITAGE CAFE")
    pdf.setFont("Helvetica", 8.5)
    pdf.drawString(27, height - 72, "TRADITIONAL SARAWAK FOOD  |  ORDER RECEIPT")

    # Receipt paper background
    pdf.setFillColor(cream)
    pdf.roundRect(20, 22, width - 40, height - 137, 7, stroke=0, fill=1)

    left = 34
    right = width - 34
    y = height - 126

    def draw_detail(label, value):
        nonlocal y
        pdf.setFillColor(muted)
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(left, y, label)
        pdf.setFillColor(colors.HexColor("#292522"))
        pdf.setFont("Helvetica", 8)
        pdf.drawRightString(right, y, str(value or "-")[:42])
        y -= 14

    draw_detail("Order", order_id)
    draw_detail("Date", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    draw_detail("Customer", getattr(customer, "name", "Guest"))
    draw_detail("Phone", getattr(customer, "phone", "-"))
    draw_detail("Fulfilment", getattr(fulfillment, "mode", "-"))
    table_number = getattr(fulfillment, "table_number", None) if fulfillment else None
    draw_detail("Table", table_number or "-")
    draw_detail("Payment", payment_method or "-")
    draw_detail("Payment status", getattr(order, "_status", "Pending"))

    y -= 3
    pdf.setStrokeColor(line_color)
    pdf.line(left, y, right, y)
    y -= 20

    pdf.setFillColor(burgundy)
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(left, y, "ORDER ITEMS")
    y -= 17

    for line in order._lines:
        if y < 75:
            pdf.showPage()
            y = height - 45
        item_name = str(line.menu_item.name)
        description = f"{line.quantity} x {item_name}"
        pdf.setFillColor(colors.HexColor("#38322E"))
        pdf.setFont("Helvetica", 8)
        pdf.drawString(left + 3, y, description[:43])
        pdf.setFont("Helvetica", 8)
        pdf.drawRightString(right, y, Currency.format(line.subtotal()))
        y -= 17

    y -= 5
    pdf.setStrokeColor(line_color)
    pdf.line(left, y, right, y)
    y -= 18

    rows = [
        ("Subtotal", subtotal, False),
        ("Table service", service_fee, False),
        ("Voucher discount", -discount, False),
    ]
    for label, amount, _ in rows:
        pdf.setFillColor(muted)
        pdf.setFont("Helvetica", 8.5)
        pdf.drawString(left, y, label)
        pdf.setFillColor(colors.HexColor("#292522"))
        pdf.drawRightString(right, y, Currency.format(amount))
        y -= 16

    y -= 2
    pdf.setStrokeColor(gold)
    pdf.setLineWidth(1.2)
    pdf.line(left, y, right, y)
    y -= 21
    pdf.setFillColor(burgundy)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(left, y, "TOTAL")
    pdf.drawRightString(right, y, Currency.format(total))

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica-Oblique", 7.5)
    pdf.drawCentredString(
        width / 2, 36,
        "Thank you for enjoying Sarawak heritage food with us."
    )
    pdf.save()
    return str(destination)
