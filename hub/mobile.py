"""Mobile ordering server for Borneo Heritage Cafe.

This module implements the MobileServer class from the UML.
It uses the existing CafeService and model classes.
"""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from pathlib import Path


MOBILE_HTML = Path(__file__).with_name("borneo_heritage_mobile_ui.html").read_text(encoding="utf-8")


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

                    elif path.startswith("/photos/"):
                        from pathlib import Path
                        from urllib.parse import unquote
                        import mimetypes

                        filename = Path(unquote(path)).name

                        photo_root = Path("assets") / "photos"

                        photo_path = photo_root / filename

                        if (photo_path.is_file()
                            and photo_path.suffix.lower()
                            in (".jpg", ".jpeg", ".png")):
                            body = photo_path.read_bytes()

                            self.send_response(200)
                            self.send_header("Content-Type",mimetypes.guess_type(filename)[0]or "image/jpeg")
                            self.send_header("Content-Length", str(len(body)))
                            self.end_headers()
                            self.wfile.write(body)

                        else:
                            self.send_json({"error": "Photo not found."}, 404)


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
                        from urllib.parse import parse_qs
                        query = parse_qs(urlparse(self.path).query)
                        order_id = query.get("order_id", [""])[0]
                        rows = service.db.query(
                            "SELECT order_id, status, total_cents FROM orders WHERE order_id=?",
                            (order_id,))
                        if not rows:
                            self.send_json({"error": "Order not found."}, 404)
                        else:
                            order = rows[0]
                            self.send_json({
                            "order_id": order["order_id"],
                            "status": order["status"],
                            "total_cents": order["total_cents"]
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
                        fulfillment = Fulfillment("Takeaway")

                    order._fulfillment = fulfillment
                    service.place_order(customer, order, fulfillment)

                    rows = service.db.query(
                        "SELECT total_cents FROM orders WHERE order_id=?",
                        (order.database_id,)
                    )
                    amount = rows[0]["total_cents"]

                    self.send_json({
                        "order_id": order.database_id,
                        "total_cents": amount,
                        "total": f"RM {amount / 100:.2f}",
                        "status": order._status,
                        "message": "Please proceed to the cashier for payment."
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
