"""Manual/optional GUI screenshot smoke check under xvfb; uses temporary DB."""
import tempfile
from pathlib import Path
from PIL import ImageGrab
from hub.visual_gui import VisualHawkerApp

with tempfile.TemporaryDirectory() as tmp:
  app=VisualHawkerApp(Path(tmp)/'smoke.db',Path(__file__).resolve().parents[1]/'assets')
  app.update();app.update_idletasks()
  app.geometry('1430x900+20+20');app.update();app.after(100)
  def shot(name):
    app.update();app.update_idletasks()
    x=app.winfo_rootx();y=app.winfo_rooty();w=app.winfo_width();h=app.winfo_height()
    ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(__file__).resolve().parents[1]/'docs'/name)
  app.show_page('Stall manager');shot('new_stall_login.png')
  app._staff_token=app.service.authenticate_stall(1,'1234')
  app.show_page('Stall manager');shot('new_stall_editor.png')
  app.show_page('Menu studio');shot('new_photo_editor_unlocked.png')
  app.service.lock_staff(app._staff_token);app._staff_token=None
  app.show_page('Menu studio');shot('new_photo_locked.png')
  member=app.service.register_member('Demo Rewards Member')
  order=app.service.place_order([{'item_id':40,'qty':12}],'Self-collection',None,'Cash',member)
  app.service.confirm_demo_payment(order)
  app.show_page('Members & rewards')
  app.member_search.set(member)
  app._show_member();shot('new_rewards_tiers.png')
  print('GUI checked', member, app.service.member(member))
  app.destroy()
