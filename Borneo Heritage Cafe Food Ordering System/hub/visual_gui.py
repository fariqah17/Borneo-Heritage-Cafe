"""PASAR SAMA: original, photo-first kiosk interface for the Hawker Hub.

Keeps the existing validated OOP business layer and cashier workflows, while
replacing the customer experience with a visual multi-stall ordering kiosk.
All payments are simulated. Never enter real payment information.
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import secrets
import datetime
import tempfile
from pathlib import Path
from PIL import Image, ImageTk
from . import gui as legacy
from .gui import HawkerApp, ScrollArea, safe_action
from .models import money, PAYMENT_OPTIONS
from .photos import PhotoLibrary
from .receipt import export_receipt_pdf, export_member_card

# Distinct brand styling; inherited staff tools use the same updated palette.
CREAM='#FFF8F1'; PLUM='#351A38'; BERRY='#6D2B69'; ORANGE='#EF744E'
PINK='#FCE8DF'; MIST='#F2EBF2'; INK='#2D2031'; GREY='#786D79'
PAPER='#FFFFFF'; GREEN='#33795F'; STROKE='#EBDDE4'
legacy.NAVY=PLUM;legacy.DARK=INK;legacy.TEAL=BERRY
legacy.TEAL_LIGHT=MIST;legacy.BG=CREAM;legacy.WHITE=PAPER
legacy.LINE=STROKE;legacy.MUTED=GREY;legacy.GOLD=ORANGE
legacy.RED='#BC5051';legacy.FONT='Arial'

class VisualHawkerApp(HawkerApp):
    """Full-featured shared hawker kiosk with edited menu photos and demo checkout."""

    def __init__(self,db_path,asset_path):
        self.photos=PhotoLibrary(asset_path)
        self._featured_stall=1
        self._current_items=[]
        self._staff_token=None
        super().__init__(db_path,asset_path)
        self.title('PASAR SAMA  •  Samarahan community food hall')
        self.geometry('1430x900')
        self.minsize(1110,730)

    def button(self,parent,text,action,primary=False,small=False,bg=None,**kwargs):
        bg=bg or (ORANGE if primary else MIST)
        fg=PAPER if primary or bg not in (MIST,CREAM,PAPER) else PLUM
        return tk.Button(parent,text=text,command=action,bg=bg,fg=fg,
                         font=('Arial',10 if small else 11,'bold'),
                         activebackground=BERRY,activeforeground=PAPER,
                         relief='flat',cursor='hand2',bd=0,
                         padx=13,pady=7 if small else 12,**kwargs)

    def _create_shell(self):
        self.configure(bg=CREAM)
        header=tk.Frame(self,bg=PLUM,height=106)
        header.pack(fill='x');header.pack_propagate(False)
        top=tk.Frame(header,bg=PLUM)
        top.pack(fill='x',padx=25,pady=(12,7))
        tk.Label(top,text='✦  PASAR SAMA',bg=PLUM,fg=PAPER,
                 font=('Arial',21,'bold')).pack(side='left')
        tk.Label(top,text='SAMARAHAN COMMUNITY FOOD HALL',bg=PLUM,fg='#E9C9DF',
                 font=('Arial',9,'bold')).pack(side='left',padx=18,pady=8)
        self.cart_button=tk.Button(top,text='BASKET  ·  0',command=lambda:self.show_page('Cart & checkout'),
                                   bg=ORANGE,fg=PAPER,activebackground='#E45B38',activeforeground=PAPER,
                                   font=('Arial',10,'bold'),padx=19,pady=8,relief='flat',cursor='hand2')
        self.cart_button.pack(side='right',padx=(10,0))
        tk.Label(top,text='MENU + ORDERING DEMO',bg=PLUM,fg='#EDD8E9',font=('Arial',9)).pack(side='right',pady=10)
        nav=tk.Frame(header,bg=PLUM)
        nav.pack(fill='x',padx=23)
        self.nav_buttons={}
        options=[('Discover','Overview'),('Order food','Explore stalls'),('Checkout','Cart & checkout'),
                 ('Kitchen','Order operations'),('Rewards','Members & rewards'),('Menu studio','Menu studio'),
                 ('Stall admin','Stall manager'),('Reports','Sales reports'),('Scan QR','QR mobile ordering')]
        for title,key in options:
            btn=tk.Button(nav,text=title,command=lambda p=key:self.show_page(p),bg=PLUM,fg='#DCCDDD',
                          activebackground=BERRY,activeforeground=PAPER,relief='flat',borderwidth=0,
                          font=('Arial',9,'bold'),padx=13,pady=7,cursor='hand2')
            btn.pack(side='left',padx=(0,3));self.nav_buttons[key]=btn
        self.workspace=tk.Frame(self,bg=CREAM)
        self.workspace.pack(fill='both',expand=True)
        self.page_host=tk.Frame(self.workspace,bg=CREAM)
        self.page_host.pack(fill='both',expand=True)
        foot=tk.Frame(self.workspace,bg=PLUM,height=28)
        foot.pack(fill='x');foot.pack_propagate(False)
        tk.Label(foot,text='25 FICTIONAL STALLS  •  ONE SHARED ORDER  •  PRICES IN RM',bg=PLUM,
                 fg='#DDC5D6',font=('Arial',8,'bold')).pack(side='left',padx=25,pady=6)
        tk.Label(foot,text='DEMONSTRATION ONLY  ·  NO REAL PAYMENTS',bg=PLUM,
                 fg='#F5BDAE',font=('Arial',8,'bold')).pack(side='right',padx=25,pady=6)

    def show_page(self,page):
        self.current_page=page
        for key,button in self.nav_buttons.items():
            button.configure(bg=BERRY if page==key else PLUM,fg=PAPER if page==key else '#DCCDDD')
        for child in self.page_host.winfo_children():child.destroy()
        frame=tk.Frame(self.page_host,bg=CREAM,padx=27,pady=18)
        frame.pack(fill='both',expand=True)
        pages={'Overview':self.page_overview,'Explore stalls':self.page_explore,
               'Cart & checkout':self.page_cart,'Order operations':self.page_operations,
               'Members & rewards':self.page_members,'Menu studio':self.page_studio,
               'Stall manager':self.page_manager,'Sales reports':self.page_reports,
               'QR mobile ordering':self.page_mobile}
        pages[page](frame)
        if hasattr(self,'cart_button'):
            self.cart_button.configure(text=f'BASKET  ·  {sum(self.cart.values())}')

    def _text(self,parent,content,size=11,color=INK,weight='normal',bg=None,**kw):
        return tk.Label(parent,text=content,bg=bg or parent.cget('bg'),fg=color,
                        font=('Arial',size,weight),**kw)

    def _panel(self,parent,bg=PAPER,pad=16):
        return tk.Frame(parent,bg=bg,padx=pad,pady=pad,
                        highlightbackground=STROKE,highlightthickness=1)

    def _picture(self,parent,item,w=160,h=116):
        photo=self.photos.image(item,(w,h))
        lab=tk.Label(parent,image=photo,bg=parent.cget('bg'),bd=0)
        lab.image=photo
        return lab

    def _headline(self,parent,eyebrow,title,detail):
        self._text(parent,eyebrow.upper(),9,ORANGE,'bold').pack(anchor='w')
        self._text(parent,title,24,PLUM,'bold').pack(anchor='w',pady=(3,5))
        self._text(parent,detail,10,GREY).pack(anchor='w',pady=(0,15))

    def page_overview(self,parent):
        hero=tk.Frame(parent,bg=PLUM,height=230)
        hero.pack(fill='x',pady=(0,15));hero.pack_propagate(False)
        left=tk.Frame(hero,bg=PLUM,padx=26,pady=24)
        left.pack(side='left',fill='both',expand=True)
        self._text(left,'THE SAMARAHAN FOOD HALL',10,'#F6B78B','bold').pack(anchor='w')
        self._text(left,'One place. Every craving.',27,PAPER,'bold').pack(anchor='w',pady=(9,5))
        self._text(left,'From Sarawak laksa and vegetarian bowls to iced tea and fresh juices.\nOrder across 25 stalls in one basket.',
                   12,'#E9D5E7',bg=PLUM,justify='left').pack(anchor='w',pady=(6,15))
        self.button(left,'EXPLORE THE MENU  →',lambda:self.show_page('Explore stalls'),primary=True).pack(anchor='w')
        cover=self.photos.image({'id':1,'stall_id':1,'name':'Sarawak Laksa'},(335,220))
        lab=tk.Label(hero,image=cover,bg=PLUM);lab.image=cover;lab.pack(side='right',padx=(0,6),pady=5)
        stat=self.service.summary()
        row=tk.Frame(parent,bg=CREAM)
        row.pack(fill='x',pady=(0,13))
        for i,(n,label) in enumerate([(str(stat['stalls']),'LOCAL STALLS'),(str(stat['items']),'FOOD & DRINKS'),
                                      (str(stat['orders']),'ORDERS CREATED'),(str(stat['members']),'MEMBERS')]):
            cell=self._panel(row,pad=15)
            cell.grid(row=0,column=i,sticky='nsew',padx=(0,9) if i<3 else 0)
            row.columnconfigure(i,weight=1)
            self._text(cell,n,21,PLUM,'bold').pack(anchor='w')
            self._text(cell,label,9,GREY,'bold').pack(anchor='w')
        self._text(parent,'WHAT ARE YOU IN THE MOOD FOR?',12,PLUM,'bold').pack(anchor='w',pady=(0,10))
        cards=tk.Frame(parent,bg=CREAM)
        cards.pack(fill='both',expand=True)
        ideas=[('LOCAL FAVOURITES','Sarawak laksa, rice and satay',1),('MEAT-FREE PICKS','Tofu, mushrooms and greens',5),
               ('DRINKS & JUICES','Iced coffee, teh tarik and fresh fruit',13),('HERITAGE CLASSICS','Kolo mee, dim sum and wok dishes',10)]
        for i,(title,description,index) in enumerate(ideas):
            c=self._panel(cards,pad=0)
            c.grid(row=0,column=i,sticky='nsew',padx=(0,9) if i<3 else 0)
            cards.columnconfigure(i,weight=1)
            item={'id':index,'stall_id':index,'name':['laksa','tofu','juice','pork'][i]}
            self._picture(c,item,225,137).pack(fill='x')
            body=tk.Frame(c,bg=PAPER,padx=12,pady=10);body.pack(fill='both',expand=True)
            self._text(body,title,11,PLUM,'bold').pack(anchor='w')
            self._text(body,description,9,GREY,wraplength=195,justify='left').pack(anchor='w',pady=5)
            self.button(body,'Browse →',lambda:self.show_page('Explore stalls'),small=True).pack(anchor='w',pady=(5,0))

    def page_explore(self,parent):
        self._headline(parent,'01 / order together','Discover the food hall',
                       'Choose a stall, explore dishes and drinks, then add to your shared basket.')
        filterbar=tk.Frame(parent,bg=CREAM)
        filterbar.pack(fill='x',pady=(0,11))
        for category in ('All','Halal','Vegetarian','Non-halal'):
            self.button(filterbar,category,lambda c=category:self._choose_category(c),
                        primary=category==self.active_category,small=True,
                        bg=ORANGE if category==self.active_category else MIST).pack(side='left',padx=(0,8))
        self._text(filterbar,'SEARCH',9,GREY,'bold').pack(side='left',padx=(12,7))
        field=self.entry(filterbar,self.search_var,width=27)
        field.pack(side='left',ipady=6,padx=(0,7))
        field.bind('<Return>',lambda _:self._render_explore())
        self.button(filterbar,'Find',self._render_explore,small=True).pack(side='left')
        self.button(filterbar,'Go to basket →',lambda:self.show_page('Cart & checkout'),small=True,
                    bg=BERRY).pack(side='right')
        content=tk.Frame(parent,bg=CREAM)
        content.pack(fill='both',expand=True)
        self.stall_pane=ScrollArea(content,CREAM)
        self.stall_pane.pack(side='left',fill='both',expand=True,padx=(0,12))
        menu_wrap=self._panel(content,pad=0)
        menu_wrap.pack(side='right',fill='y')
        menu_wrap.configure(width=440);menu_wrap.pack_propagate(False)
        self.menu_pane=ScrollArea(menu_wrap,PAPER)
        self.menu_pane.pack(fill='both',expand=True)
        self._render_explore()

    def _render_explore(self):
        if not hasattr(self,'stall_pane') or not self.stall_pane.winfo_exists():return
        for child in self.stall_pane.inner.winfo_children():child.destroy()
        term=self.search_var.get().lower().strip()
        stalls=self.service.stalls(self.active_category)
        if term:
            matches={it['stall_id'] for it in self.service.items(query=term)}
            stalls=[s for s in stalls if term in s['name'].lower() or s['id'] in matches]
        self.stall_pane.inner.columnconfigure(0,weight=1)
        self.stall_pane.inner.columnconfigure(1,weight=1)
        for i,stall in enumerate(stalls):
            card=self._panel(self.stall_pane.inner,pad=0)
            card.grid(row=i//2,column=i%2,sticky='nsew',padx=5,pady=5)
            sample=self.service.items(stall_id=stall['id'])[0]
            self._picture(card,sample,230,113).pack(anchor='center',fill='x')
            body=tk.Frame(card,bg=PAPER,padx=11,pady=8);body.pack(fill='both',expand=True)
            badge_color=GREEN if stall['category']=='Vegetarian' else ORANGE if stall['category']=='Halal' else BERRY
            self._text(body,f"STALL {stall['id']:02d}   •   {stall['category'].upper()}",8,badge_color,'bold').pack(anchor='w')
            self._text(body,stall['name'],11,PLUM,'bold',wraplength=200,justify='left').pack(anchor='w',pady=(3,2))
            self._text(body,stall['cuisine'],9,GREY,wraplength=200,justify='left').pack(anchor='w')
            self.button(body,'View 12 choices →',lambda s=stall:self._open_stall(s),small=True,
                        primary=stall['id']==self.selected_stall).pack(anchor='w',pady=(7,0))
        if not stalls:
            self._text(self.stall_pane.inner,'No stalls match. Try another search.',12,GREY).pack(padx=18,pady=22)
        elif self.selected_stall not in {s['id'] for s in stalls}:
            self._open_stall(stalls[0])
        else:
            self._open_stall(next(s for s in stalls if s['id']==self.selected_stall))

    def _open_stall(self,stall):
        self.selected_stall=stall['id']
        pane=self.menu_pane.inner
        for child in pane.winfo_children():child.destroy()
        hdr=tk.Frame(pane,bg=PLUM,padx=17,pady=13)
        hdr.pack(fill='x')
        self._text(hdr,f"STALL {stall['id']:02d}  /  {stall['category'].upper()}",9,'#F6BC99','bold').pack(anchor='w')
        self._text(hdr,stall['name'],17,PAPER,'bold',wraplength=382,justify='left').pack(anchor='w',pady=(5,0))
        self._text(pane,'12 DISHES & DRINKS  ·  STOCK UPDATES LIVE',9,GREY,'bold').pack(anchor='w',padx=12,pady=(12,3))
        for item in self.service.items(stall_id=stall['id']):
            row=tk.Frame(pane,bg=PAPER,padx=10,pady=9)
            row.pack(fill='x')
            self._picture(row,item,100,80).pack(side='left',padx=(0,11))
            col=tk.Frame(row,bg=PAPER);col.pack(side='left',fill='x',expand=True)
            self._text(col,item['name'],10,PLUM,'bold',wraplength=225,justify='left').pack(anchor='w')
            self._text(col,money(item['price_cents']),11,ORANGE,'bold').pack(anchor='w',pady=(4,5))
            if item['available'] and item['stock']>0:
                self.button(col,'+ ADD TO BASKET',lambda x=item:self._add_item(x),small=True,bg=BERRY).pack(anchor='w')
            else:
                self._text(col,'SOLD OUT',9,'#BB4C4C','bold').pack(anchor='w')
            tk.Frame(pane,bg=STROKE,height=1).pack(fill='x',padx=10)

    def _notify(self,message):
        if hasattr(self,'cart_button'):
            self.cart_button.configure(text=f'BASKET  ·  {sum(self.cart.values())}')
        self.status_text.set(message)

    def page_cart(self,parent):
        self._headline(parent,'02 / checkout','Your shared basket',
                       'One order can include food from many stalls. Select collection, table and payment.')
        content=tk.Frame(parent,bg=CREAM)
        content.pack(fill='both',expand=True)
        left=self._panel(content,pad=16)
        left.pack(side='left',fill='both',expand=True,padx=(0,13))
        right=self._panel(content,pad=18)
        right.pack(side='right',fill='y');right.configure(width=370);right.pack_propagate(False)
        self._text(left,'YOUR PICKS',12,PLUM,'bold').pack(anchor='w',pady=(0,12))
        basket=ScrollArea(left,PAPER)
        basket.pack(fill='both',expand=True)
        self._cart_lines=basket.inner
        self._cart_summary=tk.StringVar(value='RM 0.00')
        self._redraw_cart()
        self.button(left,'← More food',lambda:self.show_page('Explore stalls'),small=True).pack(anchor='w',pady=(10,0))
        self._text(right,'YOUR TABLE OR TAKEAWAY',11,PLUM,'bold').pack(anchor='w')
        ttk.Combobox(right,values=['Self-collection','Table delivery'],state='readonly',
                     textvariable=self.fulfillment).pack(fill='x',pady=(8,10))
        self._text(right,'TABLE NUMBER  ·  1–80 IF DELIVERED',9,GREY,'bold').pack(anchor='w')
        self.entry(right,self.table_var).pack(fill='x',ipady=7,pady=(5,12))
        self._text(right,'CHOOSE YOUR DEMO PAYMENT',10,PLUM,'bold').pack(anchor='w')
        ttk.Combobox(right,values=list(PAYMENT_OPTIONS),state='readonly',
                     textvariable=self.payment_var).pack(fill='x',pady=(7,12))
        self._text(right,'MEMBER CARD ID  ·  OPTIONAL',9,GREY,'bold').pack(anchor='w')
        self.entry(right,self.member_var).pack(fill='x',ipady=7,pady=(5,10))
        self._text(right,'VOUCHER CODE  ·  OPTIONAL',9,GREY,'bold').pack(anchor='w')
        self.entry(right,self.voucher_var).pack(fill='x',ipady=7,pady=(5,11))
        tk.Frame(right,height=1,bg=STROKE).pack(fill='x',pady=5)
        self._text(right,'SUBTOTAL BEFORE VOUCHER',9,GREY,'bold').pack(anchor='w',pady=(9,0))
        tk.Label(right,textvariable=self._cart_summary,font=('Arial',20,'bold'),bg=PAPER,fg=PLUM).pack(anchor='w',pady=(3,8))
        self._text(right,'Delivery adds RM2 per order. Final amount is shown in the next step.',9,GREY,
                   wraplength=302,justify='left').pack(anchor='w',pady=(0,10))
        self.button(right,'PLACE ORDER & PAY  →',lambda:safe_action(self._place_order),primary=True).pack(fill='x')
        self._text(right,'SIMULATION ONLY. No payment details, bank app or genuine money required.',9,
                   '#AD4F46',wraplength=310,justify='left').pack(anchor='w',pady=(10,0))

    def _redraw_cart(self):
        if not hasattr(self,'_cart_lines') or not self._cart_lines.winfo_exists():return
        pane=self._cart_lines
        for child in pane.winfo_children():child.destroy()
        catalog={item['id']:item for item in self.service.items() if item['id'] in self.cart}
        total=0
        for item_id,qty in self.cart.items():
            item=catalog.get(item_id)
            if not item:continue
            total+=qty*item['price_cents']
            line=tk.Frame(pane,bg=PAPER,padx=2,pady=12)
            line.pack(fill='x')
            self._picture(line,item,98,72).pack(side='left',padx=(0,12))
            name=tk.Frame(line,bg=PAPER);name.pack(side='left',fill='x',expand=True)
            self._text(name,item['name'],11,PLUM,'bold').pack(anchor='w')
            self._text(name,item['stall_name'],9,GREY).pack(anchor='w',pady=(2,3))
            self._text(name,money(item['price_cents']*qty),10,ORANGE,'bold').pack(anchor='w')
            self.button(line,'+',lambda i=item_id:self._change_cart(i,1),small=True).pack(side='right',padx=(4,0))
            self._text(line,str(qty),11,PLUM,'bold').pack(side='right',padx=9)
            self.button(line,'–',lambda i=item_id:self._change_cart(i,-1),small=True).pack(side='right')
            tk.Frame(pane,bg=STROKE,height=1).pack(fill='x')
        if not self.cart:self._text(pane,'Your basket is empty. Pick a few favourites!',12,GREY).pack(pady=35)
        self._cart_summary.set(money(total))
        if hasattr(self,'cart_button'):self.cart_button.configure(text=f'BASKET  ·  {sum(self.cart.values())}')

    def _place_order(self):
        lines=[{'item_id':k,'qty':v} for k,v in self.cart.items()]
        code=self.service.place_order(lines,self.fulfillment.get(),self.table_var.get(),
                                      self.payment_var.get(),self.member_var.get(),self.voucher_var.get())
        self.cart.clear();self.voucher_var.set('')
        self._demo_payment_dialog(code)

    def _demo_payment_dialog(self,code):
        order=self.service.order(code)
        window=tk.Toplevel(self)
        window.title('PASAR SAMA  ·  Demonstration checkout')
        window.geometry(f'490x610+{max(0,self.winfo_rootx()+(self.winfo_width()-490)//2)}+{max(0,self.winfo_rooty()+(self.winfo_height()-610)//2)}');window.resizable(False,False)
        window.configure(bg=CREAM)
        window.transient(self);window.grab_set()
        tk.Frame(window,bg=PLUM,height=8).pack(fill='x')
        frame=tk.Frame(window,bg=CREAM,padx=26,pady=19);frame.pack(fill='both',expand=True)
        self._text(frame,'CHECKOUT  /  SIMULATED PAYMENT',10,BERRY,'bold').pack(anchor='w')
        self._text(frame,money(order['total_cents']),32,PLUM,'bold').pack(anchor='w',pady=(6,2))
        self._text(frame,f"Order {code}  •  {order['payment_method']}",11,GREY).pack(anchor='w',pady=(0,15))
        method=order['payment_method']
        if method=='Cash':
            self._text(frame,'Enter simulated cash received (RM)',10,PLUM,'bold').pack(anchor='w')
            tender=tk.StringVar(value=f"{order['total_cents']/100:.2f}")
            cash=self.entry(frame,tender);cash.pack(fill='x',ipady=10,pady=(9,10))
            change=tk.StringVar(value='Change: RM 0.00')
            self._text(frame,'Enter an amount equal to or greater than the total.',10,GREY,
                       wraplength=415,justify='left').pack(anchor='w')
            self._text(frame,'Cashier confirms the receipt of sample cash.',10,PLUM).pack(anchor='w',pady=10)
        else:
            reference='DEMO-'+code+'-'+secrets.token_hex(2).upper()
            try:
                import qrcode
                payload=f'PASAR-SAMA-SIMULATION-ONLY|{code}|{order["total_cents"]}|{reference}'
                pic=qrcode.make(payload).convert('RGB').resize((225,225))
                self._demo_qr_img=ImageTk.PhotoImage(pic)
                qr_lab=tk.Label(frame,image=self._demo_qr_img,bg=CREAM)
                qr_lab.pack(pady=(0,11))
            except ImportError:
                self._text(frame,'[ SAMPLE QR CODE ]',15,BERRY,'bold').pack(pady=42)
            self._text(frame,'NOT A BANK OR DUITNOW CODE',10,'#AD4F46','bold').pack(anchor='center')
            self._text(frame,'Simulate a payment confirmation using the button below.\nDo not scan with a real banking app.',
                       10,GREY,justify='center').pack(anchor='center',pady=(7,12))
            self._text(frame,'Reference  '+reference,9,BERRY,'bold').pack(anchor='center')
        def finish():
            if method=='Cash':
                try: amount=int(round(float(tender.get())*100))
                except ValueError:return messagebox.showerror('Check cash','Enter a valid cash amount.',parent=window)
                if amount<order['total_cents']:
                    return messagebox.showerror('Insufficient cash','Received cash must cover the total.',parent=window)
                messagebox.showinfo('Change due',f"Return {money(amount-order['total_cents'])} in simulated change.",parent=window)
            earned=self.service.confirm_demo_payment(code)
            window.grab_release();window.destroy()
            self._paid_success(code,earned)
        def later():
            window.grab_release();window.destroy()
            self.show_page('Order operations')
        bottom=tk.Frame(frame,bg=CREAM);bottom.pack(side='bottom',fill='x',pady=(12,0))
        self.button(bottom,'CONFIRM DEMO PAYMENT',finish,primary=True).pack(fill='x',pady=(0,7))
        self.button(bottom,'Leave unpaid  /  cashier later',later,small=True).pack(fill='x')
        window.protocol('WM_DELETE_WINDOW',later)

    def _paid_success(self,code,earned=0):
        order=self.service.order(code)
        if messagebox.askyesno('Demo payment complete',
                               f'Payment recorded for {code}.\nTotal: {money(order["total_cents"])}\nPoints earned: +{earned} (if member linked)\n\nExport a PDF receipt now?',parent=self):
            target=filedialog.asksaveasfilename(parent=self,defaultextension='.pdf',
                filetypes=[('PDF receipt','*.pdf')],initialfile=f'PasarSama_{code}.pdf')
            if target:
                export_receipt_pdf(order,target)
                messagebox.showinfo('Receipt saved','Your PDF receipt is ready.',parent=self)
        self.show_page('Order operations')

    def page_manager(self,parent):
        """Staff-specific PIN protected CRUD editor; management can select any stall."""
        scope=self.service.staff_scope(self._staff_token)
        self._headline(parent,'staff workspace','Stall menu management',
                       'Authorized staff may add menu items, edit pictures, prices, stock and availability.')
        if scope is None:
            self._manager_login(parent)
        else:
            self._manager_editor(parent,scope)

    def _manager_login(self,parent):
        frame=self._panel(parent,pad=25);frame.pack(anchor='nw',fill='x')
        self._text(frame,'STAFF LOGIN',16,PLUM,'bold').pack(anchor='w',pady=(0,8))
        self._text(frame,'Each stall has its own PIN; management can access all stalls.\nThis is a classroom demo, not production security.',
                   11,GREY,justify='left').pack(anchor='w',pady=(0,14))
        roles=['Stall staff','Management']
        role=tk.StringVar(value=roles[0])
        role_box=ttk.Combobox(frame,values=roles,textvariable=role,state='readonly',width=30)
        role_box.pack(anchor='w',pady=(0,10))
        stalls=self.service.stalls()
        choices={f"{x['id']:02d} · {x['name']}":x['id'] for x in stalls}
        choice=tk.StringVar(value=next(iter(choices)))
        stall_box=ttk.Combobox(frame,values=list(choices),textvariable=choice,state='readonly',width=50)
        stall_box.pack(anchor='w',pady=(0,10))
        pin=tk.StringVar()
        self._text(frame,'STAFF PIN',10,PLUM,'bold').pack(anchor='w')
        tk.Entry(frame,textvariable=pin,show='•',font=('Arial',14),width=24).pack(anchor='w',pady=(6,10),ipady=8)
        def unlock():
            if role.get()=='Management':
                token=self.service.authenticate_management(pin.get())
            else:
                token=self.service.authenticate_stall(choices[choice.get()],pin.get())
            self._staff_token=token
            self.show_page('Stall manager')
        self.button(frame,'UNLOCK MENU EDITOR',lambda:safe_action(unlock),primary=True).pack(anchor='w',pady=(0,12))
        self._text(frame,'Example PIN: 1234 (initially for every stall and management).\nChoose a new PIN in the editor after unlocking.',
                   10,GREY,justify='left').pack(anchor='w')

    def _manager_editor(self,parent,scope):
        top=tk.Frame(parent,bg=CREAM);top.pack(fill='x',pady=(0,12))
        caption='MANAGEMENT · ALL STALLS' if scope==0 else f'STALL {scope:02d} · RESTRICTED ACCESS'
        self._text(top,caption,10,GREEN,'bold').pack(side='left')
        def lock():
            self.service.lock_staff(self._staff_token)
            self._staff_token=None
            self.show_page('Stall manager')
        self.button(top,'LOCK EDITOR',lock,small=True).pack(side='right')
        self.button(top,'EDIT MENU PHOTOS  →',lambda:self.show_page('Menu studio'),small=True).pack(side='right',padx=7)
        layout=tk.Frame(parent,bg=CREAM);layout.pack(fill='both',expand=True)
        left=self._panel(layout,pad=14);left.pack(side='left',fill='both',expand=True,padx=(0,12))
        right_scroll=ScrollArea(layout,background=PAPER)
        right_scroll.pack(side='left',fill='y')
        right_scroll.configure(width=360)
        right_scroll.pack_propagate(False)
        right=tk.Frame(right_scroll.inner,bg=PAPER,padx=17,pady=14);right.pack(fill='both',expand=True)
        self._text(left,'SELECT STALL TO MANAGE',10,PLUM,'bold').pack(anchor='w')
        choices={f"{st['id']:02d} · {st['name']}":st['id'] for st in self.service.stalls() if scope==0 or st['id']==scope}
        stall_choice=tk.StringVar(value=next(iter(choices)))
        stall_box=ttk.Combobox(left,textvariable=stall_choice,state='readonly',values=list(choices))
        stall_box.pack(fill='x',pady=(6,12))
        self._text(left,'CLICK A DISH TO EDIT OR SELECT + NEW DISH',10,GREY,'bold').pack(anchor='w',pady=(0,7))
        columns=('id','name','type','price','stock','live')
        table_wrap=tk.Frame(left,bg=PAPER);table_wrap.pack(fill='both',expand=True)
        tree=ttk.Treeview(table_wrap,columns=columns,show='headings',height=14)
        for key,width in [('id',54),('name',260),('type',70),('price',85),('stock',68),('live',82)]:
            tree.heading(key,text=key.upper());tree.column(key,width=width,stretch=key=='name')
        tree.pack(side='left',fill='both',expand=True)
        scrollbar=ttk.Scrollbar(table_wrap,orient='vertical',command=tree.yview)
        scrollbar.pack(side='right',fill='y');tree.configure(yscrollcommand=scrollbar.set)
        self._text(left,'Only the unlocked stall can be edited. Management may switch stalls.',9,GREY).pack(anchor='w',pady=(10,0))
        self._text(right,'MENU ITEM EDITOR',15,PLUM,'bold').pack(anchor='w',pady=(0,8))
        vars={k:tk.StringVar(value='') for k in ('name','description','price','stock')}
        kind=tk.StringVar(value='Food');available=tk.BooleanVar(value=True)
        selected={'id':None}
        def field(label,key):
            self._text(right,label,9,GREY,'bold').pack(anchor='w',pady=(6,2))
            self.entry(right,vars[key]).pack(fill='x',ipady=6)
        field('NAME','name');field('SHORT DESCRIPTION','description')
        self._text(right,'FOOD OR DRINK',9,GREY,'bold').pack(anchor='w',pady=(6,2))
        ttk.Combobox(right,textvariable=kind,state='readonly',values=['Food','Drink']).pack(fill='x')
        field('SELLING PRICE IN RM','price');field('QUANTITY IN STOCK','stock')
        tk.Checkbutton(right,text='Available on the customer menu',variable=available,bg=PAPER,fg=INK).pack(anchor='w',pady=8)
        def blank():
            selected['id']=None
            for k in vars:vars[k].set('')
            vars['stock'].set('80');kind.set('Food');available.set(True)
            tree.selection_remove(tree.selection())
        def reload():
            tree.delete(*tree.get_children())
            for item in self.service.items(stall_id=choices[stall_choice.get()]):
                tree.insert('', 'end',iid=str(item['id']),values=(item['id'],item['name'],item['kind'],money(item['price_cents']),item['stock'],'YES' if item['available'] else 'NO'))
            blank()
        def selected_item(event=None):
            rows=tree.selection()
            if not rows:return
            rec=next((x for x in self.service.items(stall_id=choices[stall_choice.get()]) if x['id']==int(rows[0])),None)
            if rec:
                selected['id']=rec['id'];vars['name'].set(rec['name']);vars['description'].set(rec['description'])
                vars['price'].set(f"{rec['price_cents']/100:.2f}");vars['stock'].set(str(rec['stock']))
                kind.set(rec['kind']);available.set(bool(rec['available']))
        def save():
            try:
                import decimal
                price=int((decimal.Decimal(vars['price'].get())*100).quantize(decimal.Decimal('1')))
                stock=int(vars['stock'].get())
            except (ValueError,decimal.InvalidOperation):
                raise ValueError('Enter a valid RM price and a whole-number stock quantity.')
            if selected['id']:
                self.service.update_item(selected['id'],price,stock,available.get(),self._staff_token,
                                         vars['name'].get(),vars['description'].get(),kind.get())
                messagebox.showinfo('Menu updated','This menu item has been saved.',parent=self)
            else:
                new_id=self.service.add_menu_item(choices[stall_choice.get()],vars['name'].get(),
                                    vars['description'].get(),kind.get(),price,stock,self._staff_token)
                messagebox.showinfo('New menu item',f'Added menu item #{new_id}. Use Menu studio to upload its picture.',parent=self)
            reload()
        self.button(right,'+ NEW DISH OR DRINK',blank,small=True).pack(fill='x',pady=(8,6))
        self.button(right,'SAVE ITEM TO SHARED MENU',lambda:safe_action(save),primary=True).pack(fill='x')
        self._text(right,'CHANGE YOUR STALL PIN',9,GREY,'bold').pack(anchor='w',pady=(13,4))
        newpin=tk.StringVar()
        tk.Entry(right,textvariable=newpin,show='•',font=('Arial',11)).pack(fill='x',ipady=6)
        def pin_change():
            self.service.change_staff_pin(choices[stall_choice.get()],newpin.get(),self._staff_token)
            newpin.set('');messagebox.showinfo('PIN changed','The selected stall now has its own new PIN.',parent=self)
        self.button(right,'SAVE NEW STALL PIN',lambda:safe_action(pin_change),small=True).pack(fill='x',pady=(7,0))
        if scope==0:
            def manager_pin_change():
                self.service.change_staff_pin(0,newpin.get(),self._staff_token)
                newpin.set('');messagebox.showinfo('Management PIN changed','The management PIN was updated.',parent=self)
            self.button(right,'CHANGE MANAGEMENT PIN',lambda:safe_action(manager_pin_change),small=True).pack(fill='x',pady=(6,0))
        tree.bind('<<TreeviewSelect>>',selected_item)
        stall_box.bind('<<ComboboxSelected>>',lambda e:reload())
        reload()

    def page_studio(self,parent):
        scope=self.service.staff_scope(self._staff_token)
        if scope is None:
            self._headline(parent,'staff access','Menu photo studio is locked',
                           'Sign in with your stall PIN before replacing a food or drink photo.')
            self.button(parent,'OPEN STALL ADMIN  →',lambda:self.show_page('Stall manager'),primary=True).pack(anchor='w')
            self._text(parent,'DEMO ONLY: each stall starts with PIN 1234, then can change it.\nManagement can open any stall.',
                       11,GREY,justify='left').pack(anchor='w',pady=20)
            return
        self._headline(parent,'creative tools','Menu photo studio',
                       'Choose a stall and item, preview its current image, then replace the image without editing code.')
        row=tk.Frame(parent,bg=CREAM);row.pack(fill='both',expand=True)
        left=self._panel(row,pad=20);left.pack(side='left',fill='both',expand=True,padx=(0,14))
        right=self._panel(row,pad=25);right.pack(side='right',fill='both',expand=True)
        self._text(left,'STEP 1  ·  SELECT A STALL',10,PLUM,'bold').pack(anchor='w')
        stalls=[st for st in self.service.stalls() if scope==0 or st['id']==scope]
        self._studio_stalls={f"{s['id']:02d}  ·  {s['name']}":s for s in stalls}
        s_var=tk.StringVar(value=next(iter(self._studio_stalls)))
        s_box=ttk.Combobox(left,state='readonly',textvariable=s_var,values=list(self._studio_stalls),width=47)
        s_box.pack(fill='x',pady=(10,17))
        self._text(left,'STEP 2  ·  CHOOSE A FOOD OR DRINK',10,PLUM,'bold').pack(anchor='w')
        i_var=tk.StringVar()
        i_box=ttk.Combobox(left,state='readonly',textvariable=i_var,width=45)
        i_box.pack(fill='x',pady=(10,18))
        self._text(left,'STEP 3  ·  CHANGE THE PICTURE',10,PLUM,'bold').pack(anchor='w')
        self._text(left,'Choose JPG, PNG or WEBP. The project creates a resized local copy,\nso the original image on your computer remains unchanged.',10,GREY,justify='left').pack(anchor='w',pady=7)
        image_label=tk.Label(right,bg=PAPER)
        image_label.pack(pady=(14,16))
        title_label=self._text(right,'',17,PLUM,'bold');title_label.pack(anchor='center')
        filename_label=self._text(right,'',9,GREY);filename_label.pack(anchor='center',pady=10)
        self._studio_items={}
        def choose_item():
            item=self._studio_items.get(i_var.get())
            if not item:return
            picture=self.photos.image(item,(430,320))
            image_label.configure(image=picture);image_label.image=picture
            title_label.configure(text=item['name'])
            filename_label.configure(text=f'Image: {self.photos.path(item).name}')
        def choose_stall(event=None):
            stall=self._studio_stalls[s_var.get()]
            items=self.service.items(stall_id=stall['id'])
            self._studio_items={f"{it['id']}  ·  {it['name']}":it for it in items}
            i_box['values']=list(self._studio_items)
            i_var.set(next(iter(self._studio_items),'') )
            choose_item()
        def change():
            item=self._studio_items.get(i_var.get())
            if not item:return
            path=filedialog.askopenfilename(parent=self,title='Choose a replacement food photo',
                filetypes=[('Image files','*.jpg *.jpeg *.png *.webp *.bmp')])
            if not path:return
            try:
                self.service.require_stall_access(item['stall_id'],self._staff_token)
                self.photos.replace(item['id'],path)
            except Exception as exc:return messagebox.showerror('Photo error',str(exc),parent=self)
            choose_item()
            messagebox.showinfo('Photo updated','Your new picture will appear on this computer and the QR ordering menu after refreshing.',parent=self)
        def reset():
            item=self._studio_items.get(i_var.get())
            if not item:return
            self.service.require_stall_access(item['stall_id'],self._staff_token)
            self.photos.reset(item['id']);choose_item()
        self.button(left,'UPLOAD PHOTO  ·  SELECT FILE',lambda:safe_action(change),primary=True).pack(fill='x',pady=(14,8))
        self.button(left,'Restore default picture',reset,small=True).pack(fill='x')
        self._text(left,'You are signed in as staff. To edit a different stall, return to Stall admin.\nYour uploaded food photos are stored in assets/custom_photos/.',
                   10,GREY,wraplength=430,justify='left').pack(anchor='w',pady=(22,0))
        s_box.bind('<<ComboboxSelected>>',choose_stall)
        i_box.bind('<<ComboboxSelected>>',lambda _:choose_item())
        choose_stall()

    def page_members(self,parent):
        self._headline(parent,'rewards club','Good food gets rewarded',
                       'Earn 10 points per full RM10 after payment. See your spending and choose RM10–RM100 rewards.')
        layout=tk.Frame(parent,bg=CREAM);layout.pack(fill='both',expand=True)
        left=self._panel(layout,pad=19);left.pack(side='left',fill='y',padx=(0,14));left.configure(width=340);left.pack_propagate(False)
        self._text(left,'JOIN THE CLUB',14,PLUM,'bold').pack(anchor='w',pady=(0,11))
        self._text(left,'NAME FOR YOUR MEMBER CARD',9,GREY,'bold').pack(anchor='w')
        self.new_member_name=tk.StringVar()
        self.entry(left,self.new_member_name).pack(fill='x',ipady=9,pady=(8,11))
        self.button(left,'CREATE MY MEMBER CARD',lambda:safe_action(self._register_member),primary=True).pack(fill='x')
        tk.Frame(left,bg=STROKE,height=1).pack(fill='x',pady=21)
        self._text(left,'ALREADY HAVE A CARD?',13,PLUM,'bold').pack(anchor='w',pady=(0,9))
        self.member_search=tk.StringVar(value=self.member_var.get())
        self.entry(left,self.member_search).pack(fill='x',ipady=9)
        self.button(left,'LOAD MY POINTS & VOUCHERS',lambda:safe_action(self._show_member)).pack(fill='x',pady=(10,0))
        self._text(left,'Confirmed demo payment earns 10 points for every full RM10 paid.\nRM19.99 = 10 points; RM20 = 20 points.\n\nThe QR member card is an ID, not a secure login.',
                   10,GREY,wraplength=285,justify='left').pack(anchor='w',pady=19)
        rewards_scroll=ScrollArea(layout,background=PAPER)
        rewards_scroll.pack(side='left',fill='both',expand=True)
        self.member_details=tk.Frame(rewards_scroll.inner,bg=PAPER,padx=20,pady=14)
        self.member_details.pack(fill='both',expand=True)
        self._text(self.member_details,'YOUR COMMUNITY REWARDS',13,PLUM,'bold').pack(anchor='w')
        self._text(self.member_details,'Create a member or enter an existing ID to preview the card and voucher balance.',
                   11,GREY,wraplength=650,justify='left').pack(anchor='w',pady=17)

    def _show_member(self):
        member_id=self.member_search.get().strip().upper()
        info=self.service.member(member_id)
        if not info:raise ValueError('Member not found. Create a member card first.')
        self.member_var.set(member_id)
        parent=self.member_details
        for child in parent.winfo_children():child.destroy()
        self._text(parent,'YOUR DIGITAL MEMBER CARD',11,ORANGE,'bold').pack(anchor='w',pady=(0,8))
        # Existing receipt-module card generation is reused for the visual preview.
        with tempfile.TemporaryDirectory() as tmp:
            card_path=Path(tmp)/'preview_card.png'
            export_member_card(info,card_path)
            with Image.open(card_path) as card:
                preview=card.convert('RGB');preview.thumbnail((480,188),Image.Resampling.LANCZOS)
                card_photo=ImageTk.PhotoImage(preview)
        card_label=tk.Label(parent,image=card_photo,bg=PAPER)
        card_label.image=card_photo;card_label.pack(anchor='w',pady=(0,10))
        # Visually track lifetime paid spending and next reward.
        stats=tk.Frame(parent,bg=PAPER);stats.pack(fill='x',pady=(1,7))
        for i,(value,label) in enumerate([
            (money(info['total_spent_cents']),'TOTAL SPENT'),
            (f"{info['points']} PTS",'POINTS AVAILABLE'),
            (f"{(100-info['points']%100)%100} PTS",'TO NEXT 100-PT STEP')]):
            cell=self._panel(stats,bg=MIST,pad=9);cell.grid(row=0,column=i,sticky='nsew',padx=(0,7) if i<2 else 0)
            stats.columnconfigure(i,weight=1)
            self._text(cell,value,15,PLUM,'bold',bg=MIST).pack(anchor='w')
            self._text(cell,label,8,GREY,'bold',bg=MIST).pack(anchor='w')
        progress=tk.Frame(parent,bg=PAPER);progress.pack(fill='x',pady=(0,8))
        self._text(progress,'REWARD PROGRESS',9,PLUM,'bold').pack(side='left')
        self.button(progress,'SAVE MEMBER CARD',lambda i=info:safe_action(lambda:self._export_card(i)),small=True).pack(side='right')
        bar=tk.Canvas(parent,height=12,bg=MIST,highlightthickness=0)
        bar.pack(fill='x',pady=(0,9))
        def fillbar(evt):
            bar.delete('all');w=max(10,evt.width)
            current=info['points'] % 100
            bar.create_rectangle(0,0,w,12,fill='#F4E7F2',outline='')
            bar.create_rectangle(0,0,w*current/100,12,fill=ORANGE,outline='')
        bar.bind('<Configure>',fillbar)
        self._text(parent,'CHOOSE YOUR POINTS VOUCHER',11,PLUM,'bold').pack(anchor='w',pady=(1,8))
        row=tk.Frame(parent,bg=PAPER);row.pack(fill='x')
        rewards=[(100,1000,'+ 1 FREE DRINK'),(200,2000,'RM20 DISCOUNT'),
                 (500,5000,'RM50 DISCOUNT'),(1000,10000,'RM100 DISCOUNT')]
        for cost,amount,note in rewards:
            tile=self._panel(row,bg=MIST,pad=9);tile.pack(side='left',fill='both',expand=True,padx=(0,7))
            self._text(tile,money(amount),15,ORANGE,'bold',bg=MIST).pack(anchor='w')
            self._text(tile,f'{cost} POINTS',9,PLUM,'bold',bg=MIST).pack(anchor='w',pady=(3,0))
            self._text(tile,note,8,GREY,bg=MIST,wraplength=140).pack(anchor='w',pady=(3,5))
            button=self.button(tile,'REDEEM',lambda c=cost,mid=member_id:safe_action(lambda:self._redeem(mid,c)),small=True)
            button.configure(state='normal' if info['points']>=cost else 'disabled')
            button.pack(fill='x')
        self._text(parent,'RM10 voucher includes one eligible drink at no extra charge when the basket contains a drink.\nVoucher codes are linked to this member and can only be used once.',
                   9,GREY,wraplength=730,justify='left').pack(anchor='w',pady=(8,6))
        self._text(parent,'YOUR SAVED VOUCHERS',10,PLUM,'bold').pack(anchor='w',pady=(4,5))
        vouchers=self.service.vouchers(member_id)
        if not vouchers:self._text(parent,'No vouchers yet. Pay with a member ID to earn points.',10,GREY).pack(anchor='w')
        for voucher in vouchers[:4]:
            perk=' + free drink' if voucher['free_drink'] else ''
            self._text(parent,f"{voucher['code']}  ·  {money(voucher['amount_cents'])}{perk}  ·  {'USED' if voucher['used_order_id'] else 'READY'}",
                       9,BERRY,'bold').pack(anchor='w',pady=2)

    def _start_mobile(self):
        self.mobile.photos=self.photos
        return super()._start_mobile()
