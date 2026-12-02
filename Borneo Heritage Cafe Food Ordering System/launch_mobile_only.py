"""Optional browser-only ordering demo when a desktop GUI is unavailable."""
from pathlib import Path
import time
from hub.mobile import MobileServer, local_ip
from hub.service import HawkerService

ROOT = Path(__file__).resolve().parent


def main():
    service = HawkerService(ROOT / "data" / "hawker_hub.sqlite3")
    server = MobileServer(service)
    port = server.start()
    print(f"Open on this computer: http://127.0.0.1:{port}/")
    print(f"Open on same-Wi-Fi phone: http://{local_ip()}:{port}/")
    print("Use Ctrl+C to stop. Cashier actions need the desktop app.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.stop()


if __name__ == "__main__":
    main()
