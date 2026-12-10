"""Create a PDF receipt for a Borneo Heritage Cafe order."""
from pathlib import Path
from datetime import datetime

from .models import Currency


def export_receipt_pdf(order, destination, fulfillment=None, payment_method=""):
    """Save an Order object as an A5 PDF receipt."""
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
    total = subtotal

    pdf.setTitle(f"Borneo Heritage Cafe Receipt - Order {order_id}")

    # Header
    pdf.setFillColor(colors.HexColor("#536b45"))
    pdf.rect(0, height - 93, width, 93, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(25, height - 38, "BORNEO HERITAGE CAFE")
    pdf.setFont("Helvetica", 9)
    pdf.drawString(25, height - 59, "SARAWAK TRADITIONAL FOOD")
    pdf.drawString(25, height - 74, "OFFICIAL ORDER RECEIPT")

    # Order details
    details = [
        ("Order ID", order_id),
        ("Date", datetime.now().strftime("%d %b %Y %H:%M")),
        ("Customer", getattr(customer, "name", "Guest")),
        ("Phone", getattr(customer, "phone", "-")),
        ("Fulfillment", getattr(fulfillment, "mode", "-")),
        ("Table Number", getattr(fulfillment, "table_number", None) or "-"),
        ("Payment Method", payment_method or "-"),
        ("Payment Status", getattr(order, "_status", "Pending")),
    ]

    y = height - 122
    pdf.setFillColor(colors.black)
    for label, value in details:
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawString(25, y, str(label))
        pdf.setFont("Helvetica", 9)
        pdf.drawRightString(width - 25, y, str(value)[:48])
        y -= 16

    # Ordered items
    y -= 8
    pdf.setStrokeColor(colors.HexColor("#cbd9d6"))
    pdf.line(25, y, width - 25, y)
    y -= 20

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(25, y, "ORDER ITEMS")
    y -= 18

    for line in order._lines:
        if y < 90:
            pdf.showPage()
            y = height - 40

        item_name = line.menu_item.name
        pdf.setFont("Helvetica", 8)
        pdf.drawString(29, y, f"{line.quantity} x {item_name}"[:48])
        pdf.drawRightString(
            width - 25, y, Currency.format(line.subtotal())
        )
        y -= 15

    # Total
    y -= 12
    for label, amount in [("Subtotal", subtotal), ("TOTAL", total)]:
        if y < 75:
            pdf.showPage()
            y = height - 40

        is_total = label == "TOTAL"
        pdf.setFont(
            "Helvetica-Bold" if is_total else "Helvetica",
            11 if is_total else 9
        )
        pdf.drawString(25, y, label)
        pdf.drawRightString(width - 25, y, Currency.format(amount))
        y -= 20

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(
        25, max(30, y - 12),
        "Thank you for supporting Sarawak heritage food."
    )

    pdf.save()
    return str(destination)
