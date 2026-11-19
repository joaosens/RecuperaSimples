"""Fixture compartilhada de caminho para importar scripts da raiz do monorepo nos testes."""

from __future__ import annotations

import sys
from pathlib import Path

MONOREPO_ROOT = Path(__file__).resolve().parents[2]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))
