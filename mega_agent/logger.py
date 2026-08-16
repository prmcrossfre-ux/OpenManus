"""Логирование агента."""

from __future__ import annotations

import logging
import sys


_logger = logging.getLogger("mega_agent")
if not _logger.handlers:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%H:%M:%S")
    )
    _logger.addHandler(handler)
    _logger.setLevel(logging.INFO)

logger = _logger
