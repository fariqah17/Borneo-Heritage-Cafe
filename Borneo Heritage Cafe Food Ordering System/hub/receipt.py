"""Generate a PDF receipt and a printable member card for the demonstration."""
from pathlib import Path
from .models import money

def export_receipt_pdf(order, destination):
    try:
        from reportlab.lib.pagesizes import A5
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise RuntimeError("Install reportlab to export receipts: pip install reportlab") from exc
    Path(destination).parent.mkdir(parents=True,exist_ok=True)
    w,h=A5
    pdf=canvas.Canvas(str(destination),pagesize=A5)
    pdf.setTitle(f"Pasar Sama {order['code']} receipt")
    pdf.setFillColor(colors.HexColor('#351a38'));pdf.rect(0,h-93,w,93,stroke=0,fill=1)
    pdf.setFillColor(colors.white);pdf.setFont('Helvetica-Bold',17);pdf.drawString(25,h-38,'PASAR SAMA  |  HAWKER HUB')
    pdf.setFont('Helvetica',9);pdf.drawString(25,h-59,'Community Food Court  |  DEMO RECEIPT')
    y=h-122;pdf.setFillColor(colors.black)
    for field,value in [('Order',order['code']),('Date',order['created_at']),('Fulfilment',order['fulfillment']),('Table',str(order['table_number'] or 'Self-collect')),('Payment',order['payment_method']),('Payment status',order['payment_status']),('Member',order['member_id'] or 'Guest')]:
        pdf.setFont('Helvetica-Bold',9);pdf.drawString(25,y,field)
        pdf.setFont('Helvetica',9);pdf.drawRightString(w-25,y,str(value)[:52]);y-=17
    y-=10;pdf.setStrokeColor(colors.HexColor('#cbd9d6'));pdf.line(25,y,w-25,y);y-=20
    prev_stall=None
    for item in order['items']:
        if y<100:
            pdf.showPage();y=h-40
        if item['stall_name']!=prev_stall:
            prev_stall=item['stall_name'];pdf.setFont('Helvetica-Bold',10);pdf.setFillColor(colors.HexColor('#6d2b69'))
            pdf.drawString(25,y,prev_stall[:50]);y-=17;pdf.setFillColor(colors.black)
        name=f"{item['quantity']} x {item['item_name']}"
        pdf.setFont('Helvetica',8);pdf.drawString(29,y,name[:51]);pdf.drawRightString(w-25,y,money(item['quantity']*item['unit_price_cents']));y-=15
    y-=12
    for label,amount in [('Subtotal',order['subtotal_cents']),('Table service',order['delivery_fee_cents']),('Voucher discount',-order['discount_cents']),('TOTAL',order['total_cents'])]:
        if y<90:pdf.showPage();y=h-40
        pdf.setFont('Helvetica-Bold' if label=='TOTAL' else 'Helvetica',11 if label=='TOTAL' else 9)
        pdf.drawString(25,y,label);pdf.drawRightString(w-25,y,money(amount));y-=20
    if order.get('free_drink_discount_cents',0):
        pdf.setFont('Helvetica',8)
        pdf.drawString(25,max(48,y-5),f"Includes free drink: {money(order['free_drink_discount_cents'])} saving")
        y-=16
    if order.get('member_id'):
        pdf.setFont('Helvetica',8)
        pdf.drawString(25,max(42,y-5),f"Reward points after payment: +{order.get('points_earned',0)}")
        y-=16
    pdf.setFont('Helvetica-Oblique',9);pdf.drawString(25,max(30,y-12),'Educational demonstration. No live bank integration.')
    pdf.save()
    return str(destination)


def export_member_card(member, destination):
    """Member card is a visual ID, not a secure identity credential."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import qrcode
    except ImportError as exc:
        raise RuntimeError('Install pillow and qrcode: pip install pillow qrcode[pil]') from exc
    def font(size, bold=False):
        """Choose a common font on Windows, macOS or Linux."""
        candidates = [
            'C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',
            '/Library/Fonts/Arial Bold.ttf' if bold else '/Library/Fonts/Arial.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
            else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ]
        for candidate in candidates:
            try:
                return ImageFont.truetype(candidate, size)
            except (OSError, ValueError):
                continue
        return ImageFont.load_default()

    pic=Image.new('RGB',(1000,570),'#351a38');d=ImageDraw.Draw(pic)
    d.rounded_rectangle((32,32,968,538),radius=36,fill='#6d2b69',outline='#ef744e',width=3)
    d.text((78,88),'PASAR SAMA  /  SAMARAHAN',fill='#ffd3ba',font=font(23, True))
    d.text((78,125),'COMMUNITY MEMBER',fill='white',font=font(33, True))
    body_font=font(25)
    d.text((78,235),member['name'][:35],fill='white',font=body_font)
    d.text((78,285),member['id'],fill='#ffdfab',font=font(42, True))
    d.text((78,368),f"Reward points: {member['points']}",fill='#ffe5ee',font=body_font)
    d.text((78,405),f"Total spent: {money(member.get('total_spent_cents',0))}",fill='#ffe5ee',font=font(20))
    d.text((78,469),'DEMO CARD · SHOW AT COUNTER',fill='#e0cbdc',font=body_font)
    qr=qrcode.make(member['id']).convert('RGB').resize((225,225))
    pic.paste(qr,(700,226))
    Path(destination).parent.mkdir(parents=True,exist_ok=True);pic.save(destination)
    return str(destination)
