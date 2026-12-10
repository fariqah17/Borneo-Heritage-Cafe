"""Optional browser-only ordering demo for Borneo Heritage Cafe.

Use this launcher when the desktop GUI is not needed.
The cafe, database and service are initialized using the Borneo Heritage Cafe
project classes.
"""
from pathlib import Path
import time

from hub.models import Cafe, PaymentDirectory
from hub.database import CafeDatabase
from hub.service import CafeService
from hub.mobile import MobileServer, local_ip


ROOT = Path(__file__).resolve().parent


def main():
    """Initialize Borneo Heritage Cafe and start its mobile ordering server."""
    data_folder = ROOT / "data"
    data_folder.mkdir(parents=True, exist_ok=True)

    db = CafeDatabase(data_folder / "borneo_heritage_cafe.db")
    cafe = Cafe(1, "Borneo Heritage Cafe")

    payments = PaymentDirectory.defaults()
    service = CafeService(cafe, db, payments)

    # Load the available Borneo Heritage Cafe menu from the database.
    cafe.menu = service.get_available_menu()

    server = MobileServer(service)
    port = server.start()

    print(f"Borneo Heritage Cafe mobile ordering is running.")
    print(f"Open on this computer: http://127.0.0.1:{port}/")
    print(f"Open on a phone using the same Wi-Fi: http://{local_ip()}:{port}/")
    print("Press Ctrl+C to stop the mobile server.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Borneo Heritage Cafe mobile server...")
        server.stop()


if __name__ == "__main__":
    main()
