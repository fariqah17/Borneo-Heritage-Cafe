"""Mobile ordering server for Borneo Heritage Cafe.

This module implements the MobileServer class from the UML.
It uses the existing CafeService and model classes.
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


MOBILE_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Borneo Heritage Cafe</title>
<style>
body{font-family:Arial,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;background:#f5f3ed;color:#29251f}
h1{color:#4a3426}.menu-item{background:white;padding:14px;margin:10px 0;border-radius:10px}
button{background:#536b45;color:white;border:0;padding:11px 18px;border-radius:7px;cursor:pointer}
input,select{padding:9px;margin:5px;border:1px solid #ccc;border-radius:6px}
#message{white-space:pre-wrap;margin-top:16px}
</style>
</head>
<body>
<h1>Borneo Heritage Cafe</h1>
<p>Sarawak Traditional Food Ordering</p>
<div id="menu">Loading menu...</div>

<h2>Customer Details</h2>
<input id="name" placeholder="Customer name" required>
<input id="phone" placeholder="Phone number" required>

<h2>Fulfillment</h2>
<select id="fulfillment">
  <option value="Self-collection">Self-collection</option>
  <option value="Table service">Table service</option>
</select>
<input id="table" type="number" min="1" placeholder="Table number (for table service)">

<h2>Payment</h2>
<select id="payment"></select>
<button onclick="submitOrder()">Place Order</button>
<div id="message"></div>

<script>
let menuItems = [];

async function loadMenu(){
  const response = await fetch('/api/menu');
  const data = await response.json();
  menuItems = data.items || [];
  document.getElementById('menu').innerHTML = menuItems.map(item => `
    <div class="menu-item">
      <b>${item.name}</b><br>
      RM ${(item.price_cents/100).toFixed(2)}<br>
      Available stock: ${item.stock}<br>
      Quantity:
      <input type="number" min="0" max="${item.stock}" value="0"
             id="qty-${item.item_id}">
    </div>`).join('');
}

async function loadPayments(){
  const response = await fetch('/api/payments');
  const data = await response.json();
  document.getElementById('payment').innerHTML =
    (data.methods || []).map(method =>
      `<option value="${method}">${method}</option>`).join('');
}

async function submitOrder(){
  const items = menuItems.map(item => ({
    item_id: item.item_id,
    quantity: Number(document.getElementById('qty-'+item.item_id).value)
  })).filter(item => item.quantity > 0);

  const payload = {
    name: document.getElementById('name').value.trim(),
    phone: document.getElementById('phone').value.trim(),
    items: items,
    fulfillment: document.getElementById('fulfillment').value,
    table_number: document.getElementById('table').value || null,
    payment_method: document.getElementById('payment').value
  };

  const response = await fetch('/api/order', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify(payload)
  });
  const result = await response.json();

  document.getElementById('message').textContent = response.ok
    ? `Order ${result.order_id} placed. Total: ${result.total}. Status: ${result.status}.\\n${result.payment_instructions}`
    : (result.error || 'Unable to place order.');

  if(response.ok) loadMenu();
}

loadMenu();
loadPayments();
</script>
</body>
</html>"""


def local_ip():
    """Return the local IP address for a same-Wi-Fi demonstration."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"


class MobileServer:
    """Start and stop the cafe's local mobile ordering web server."""

    def __init__(self, service, photos=None):
        self.service = service
        self.photos = photos
        self.httpd = None
        self.thread = None

    def start(self, host="0.0.0.0", port=8765):
        """Start the server and return the port number."""
        if self.httpd is not None:
            return self.httpd.server_address[1]

        service = self.service

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def send_json(self, data, status=200):
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = urlparse(self.path).path

                try:
                    if path in ("/", "/index.html"):
                        body = MOBILE_HTML.encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)

                    elif path == "/health":
                        self.send_json({"ok": True, "system": service.cafe.name})

                    elif path == "/api/menu":
                        menu = []
                        for item in service.get_available_menu():
                            menu.append({
                                "item_id": item.item_id,
                                "cafe_id": item.cafe_id,
                                "name": item.name,
                                "price_cents": item.price_cents,
                                "stock": item.stock,
                                "available": item.available
                            })
                        self.send_json({"cafe": service.cafe.name, "items": menu})

                    elif path == "/api/payments":
                        self.send_json({
                            "methods": list(service.payments.payments.keys())
                        })

                    elif path == "/api/order-status":
                        from .models import PaymentError, InvalidOrderError
                        from urllib.parse import parse_qs
                        query = parse_qs(urlparse(self.path).query)
                        order_id = query.get("order_id", [""])[0]
                        order = next(
                            (o for o in service.cafe.orders
                             if str(o._order_id) == str(order_id)),
                            None
                        )
                        if order is None:
                            self.send_json({"error": "Order not found."}, 404)
                        else:
                            self.send_json({
                                "order_id": order._order_id,
                                "status": order._status,
                                "total_cents": order.calculate_total()
                            })
                    else:
                        self.send_json({"error": "Not found."}, 404)

                except Exception as exc:
                    self.send_json({"error": str(exc)}, 400)

            def do_POST(self):
                if urlparse(self.path).path != "/api/order":
                    self.send_json({"error": "Not found."}, 404)
                    return

                try:
                    from .models import (
                        Customer, Fulfillment, InvalidOrderError, PaymentError
                    )

                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 1 or length > 65536:
                        self.send_json({"error": "Invalid request size."}, 413)
                        return

                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    if not isinstance(payload, dict):
                        raise ValueError("Expected a JSON object.")

                    name = str(payload.get("name", "")).strip()
                    phone = str(payload.get("phone", "")).strip()
                    if not name or not phone:
                        raise InvalidOrderError(
                            "Customer name and phone are required."
                        )

                    customer = Customer.create_customer(name, phone)
                    order = customer.place_order()

                    menu_by_id = {
                        item.item_id: item
                        for item in service.get_available_menu()
                    }
                    requested_items = payload.get("items", [])
                    if not isinstance(requested_items, list) or not requested_items:
                        raise InvalidOrderError(
                            "Please select at least one menu item."
                        )

                    for entry in requested_items:
                        if not isinstance(entry, dict):
                            raise InvalidOrderError("Invalid order item.")
                        item_id = int(entry.get("item_id", 0))
                        quantity = int(entry.get("quantity", 0))
                        item = menu_by_id.get(item_id)
                        if item is None:
                            raise InvalidOrderError(
                                "A selected menu item is unavailable."
                            )
                        order.add_item(item, quantity)

                    mode = str(payload.get("fulfillment", "Self-collection"))
                    table_number = payload.get("table_number")
                    if mode.lower() == "table service":
                        if not table_number:
                            raise InvalidOrderError(
                                "A table number is required for table service."
                            )
                        fulfillment = Fulfillment(mode, int(table_number))
                    else:
                        fulfillment = Fulfillment("Self-collection")

                    order._fulfillment = fulfillment
                    service.place_order(customer, order)

                    payment_method = str(payload.get("payment_method", ""))
                    amount = order.calculate_total()
                    instructions = service.process_payment(
                        order, payment_method, amount
                    )

                    self.send_json({
                        "order_id": order._order_id,
                        "total_cents": amount,
                        "total": f"RM {amount / 100:.2f}",
                        "status": order._status,
                        "payment_instructions": instructions
                    }, 201)

                except (ValueError, TypeError, InvalidOrderError, PaymentError) as exc:
                    self.send_json({"error": str(exc)}, 400)
                except Exception:
                    self.send_json(
                        {"error": "Could not create the order."}, 500
                    )

        self.httpd = ThreadingHTTPServer((host, port), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(
            target=self.httpd.serve_forever,
            daemon=True,
            name="borneo-cafe-mobile"
        )
        self.thread.start()
        return self.httpd.server_address[1]

    def stop(self):
        """Stop the mobile ordering server."""
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
            self.thread = None
