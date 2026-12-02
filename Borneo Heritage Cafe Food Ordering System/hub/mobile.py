"""Local-network mobile self-order website, accessible by table QR code.

Educational demo, no login, no HTTPS or real payment gateway. Do not expose
this service to the internet or operate it as a production payment service.
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs,urlparse
from .models import HubError, PAYMENT_OPTIONS

from pathlib import Path
import re
from .photos import PhotoLibrary
MOBILE_HTML = Path(__file__).with_name('mobile_ui.html').read_text(encoding='utf-8')


def local_ip():
    """Find the local LAN address for a trusted same-Wi-Fi demo."""
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(('192.0.2.1',80))
            return sock.getsockname()[0]
    except OSError:
        try:return socket.gethostbyname(socket.gethostname())
        except OSError:return '127.0.0.1'


class MobileServer:
    """Runs a limited localhost/LAN HTTP ordering interface on a background thread."""
    def __init__(self,service):
        self.service=service
        self.httpd=None
        self.thread=None
        self.photos=PhotoLibrary(Path(__file__).resolve().parent.parent / "assets")

    def start(self,host='0.0.0.0',port=8765):
        if self.httpd: return self.httpd.server_address[1]
        service=self.service
        photos=self.photos
        class Handler(BaseHTTPRequestHandler):
            """Serve only local ordering GET/POST requests."""

            def __init__(self, request, client_address, server):
                super().__init__(request, client_address, server)

            def log_message(self,fmt,*args): pass
            def _json(self,obj,status=200):
                data=json.dumps(obj,ensure_ascii=False).encode('utf-8')
                self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
                self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            def do_GET(self):
                u=urlparse(self.path);q=parse_qs(u.query)
                try:
                    if u.path in ('/','/index.html'):
                        data=MOBILE_HTML.encode('utf-8')
                        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
                    elif u.path.startswith('/photos/'):
                        parts=u.path.strip('/').split('/')
                        if len(parts)==2 and re.fullmatch(r'food_\d{2}\.jpg',parts[1]):
                            photo_path=photos.photos / parts[1]
                        elif len(parts)==3 and parts[1]=='custom' and re.fullmatch(r'item_\d+\.jpg',parts[2]):
                            photo_path=photos.custom / parts[2]
                        else:return self._json({'error':'Photo not found'},404)
                        if not photo_path.is_file():return self._json({'error':'Photo not found'},404)
                        data=photo_path.read_bytes()
                        self.send_response(200);self.send_header('Content-Type','image/jpeg')
                        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
                        self.end_headers();self.wfile.write(data)
                    elif u.path=='/health':self._json({'ok':True,'system':'Samarahan Community Hawker Hub'})
                    elif u.path=='/api/stalls':
                        stalls=service.stalls()
                        for stall in stalls:
                            choices=service.items(stall_id=stall['id'])
                            stall['cover_url']=photos.url(choices[0]) if choices else ''
                        self._json({'stalls':stalls})
                    elif u.path=='/api/payments':self._json({'methods':list(PAYMENT_OPTIONS)})
                    elif u.path=='/api/menu':
                        stall=int(q.get('stall',['0'])[0])
                        items=service.items(stall_id=stall)
                        for item in items:item['photo_url']=photos.url(item)
                        self._json({'items':items})
                    elif u.path=='/api/order-status':
                        o=service.order(q.get('code',[''])[0])
                        if not o:self._json({'error':'Order not found'},404)
                        else:self._json({k:o[k] for k in ('code','status','fulfillment','table_number','total_cents')})
                    else:self._json({'error':'Not found'},404)
                except (ValueError,HubError) as e:self._json({'error':str(e)},400)
                except Exception:self._json({'error':'An unexpected server error occurred.'},500)
            def do_POST(self):
                if urlparse(self.path).path!='/api/order':return self._json({'error':'Not found'},404)
                try:
                    length=int(self.headers.get('Content-Length','0'))
                    if length<1 or length>65536:return self._json({'error':'Request size is invalid'},413)
                    payload=json.loads(self.rfile.read(length).decode('utf-8'))
                    if not isinstance(payload,dict):raise ValueError('Expected JSON object')
                    code=service.place_order(payload.get('items',[]),payload.get('fulfillment',''),payload.get('table_number'),payload.get('payment_method',''),payload.get('member_id',''),payload.get('voucher_code',''))
                    o=service.order(code);self._json({'code':code,'total_cents':o['total_cents'],'payment_status':o['payment_status']},201)
                except (ValueError,HubError,KeyError,TypeError) as e:self._json({'error':str(e)},400)
                except Exception:self._json({'error':'Could not create order.'},500)
        self.httpd=ThreadingHTTPServer((host,port),Handler)
        self.httpd.daemon_threads=True
        self.thread=threading.Thread(target=self.httpd.serve_forever,daemon=True,name='hawker-mobile-demo')
        self.thread.start()
        return self.httpd.server_address[1]

    def stop(self):
        if self.httpd:
            self.httpd.shutdown();self.httpd.server_close();self.httpd=None
