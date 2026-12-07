"""The rules of specification Part II section 5. Each module `arNN_*.py` registers its rule in `RULES`.

A new rule module is found without an edit here: this file imports every module of the package.
"""

import importlib
import pkgutil

from los.rules.base import RULES

for _module in pkgutil.iter_modules(__path__):
    if _module.name.startswith("ar"):
        importlib.import_module(f"{__name__}.{_module.name}")

__all__ = ["RULES"]
