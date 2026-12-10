"""Manual/optional GUI screenshot smoke check under xvfb; uses temporary DB."""
import tempfile
from pathlib import Path
from PIL import ImageGrab
from hub.models import Cafe, PaymentDirectory
from hub.database import CafeDatabase
from hub.service import CafeService
from hub.visual_gui import VisualCafeApp

ROOT = Path(__file__).resolve().parents[1]


with tempfile.TemporaryDirectory() as tmp:
  db = CafeDatabase(Path(tmp)/'borneo_heritage_cafe_smoke.db')
  cafe = Cafe(1, 'Borneo Heritage Cafe')
  service = CafeService(cafe, db, PaymentDirectory.defaults())
  app = VisualCafeApp(service, ROOT/'assets')
  app.update();app.update_idletasks()
  app.geometry('1430x900+20+20');app.update();app.after(100)
  def shot(name):
    app.update();app.update_idletasks()
    x=app.winfo_rootx();y=app.winfo_rooty();w=app.winfo_width();h=app.winfo_height()
    ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(ROOT/'docs'/name)
  app.show_page('Explore Menu');shot('borneo_cafe_explore_menu.png')
  app.show_page('Cart & Checkout');shot('borneo_cafe_cart_checkout.png')
  app.show_page('Order Details');shot('borneo_cafe_order_details.png')
  print('GUI checked: Borneo Heritage Cafe')
  app.destroy()
