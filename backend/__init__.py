"""CareBridge backend package.

The MongoDB layer uses top-level ``database.*`` imports, so this package adds
its own directory to ``sys.path`` when the app is imported as ``backend.app``.
"""

import os
import sys

_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
