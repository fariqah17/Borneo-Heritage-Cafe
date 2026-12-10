"""Main entry point for the Borneo Heritage Cafe application."""
from pathlib import Path

from hub.visual_gui import VisualCafeApp


PROJECT_ROOT = Path(__file__).resolve().parent


def launch():
    """Start the Borneo Heritage Cafe desktop application."""
    app = VisualCafeApp(
        PROJECT_ROOT / "data" / "borneo_heritage_cafe.db",
        PROJECT_ROOT / "assets"
    )
    app.mainloop()
    return app


if __name__ == "__main__":
    launch()
