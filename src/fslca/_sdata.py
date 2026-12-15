"""Import of sdata without its import-time warning on the root logger."""

from __future__ import annotations

import logging

_previous = logging.root.manager.disable
logging.disable(logging.WARNING)
try:
    from sdata.sclass import DataFrame
finally:
    logging.disable(_previous)

__all__ = ["DataFrame"]
