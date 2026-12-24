"""Interactive gallery for Pulse-Widgets.

The gallery ships inside the wheel so anyone can inspect every widget right
after ``pip install``::

    python -m pulsewidgets.gallery
"""

from .app import main
from .window import GalleryWindow

__all__ = ["GalleryWindow", "main"]