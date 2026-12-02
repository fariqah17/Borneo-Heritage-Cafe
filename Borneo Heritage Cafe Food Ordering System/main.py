"""Main entry point for the Samarahan Community Hawker Hub desktop application."""
from pathlib import Path

from hub.visual_gui import VisualHawkerApp


PROJECT_ROOT = Path(__file__).resolve().parent


def launch():
    """Start the desktop food-court system from Python or an existing Jupyter notebook."""
    app = VisualHawkerApp(PROJECT_ROOT / "data" / "hawker_hub.sqlite3",
                    PROJECT_ROOT / "assets")
    app.mainloop()
    return app


if __name__ == "__main__":
    launch()
