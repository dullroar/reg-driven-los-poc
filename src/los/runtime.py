"""The runtime object, the plug-in discovery and the start-up hooks."""

from __future__ import annotations

import importlib
import pkgutil
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import los
from los.calendars import Calendars
from los.catalog import Catalog, load_catalog
from los.clock import Clock, default_clock
from los.db.connection import connect
from los.facts import FactStore
from los.params import Params

DEFAULT_REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"

# Packages that discovery does not import: the interfaces reach the product only through operations.
EXCLUDED = ("los.web", "los.api", "los.commands")

# Registry of start-up hooks. Modules fill it when they are imported (architecture section 11).
STARTUP: list[Callable[[Runtime], None]] = []

_discovered = False


@dataclass
class Runtime:
    """What each process function and each service needs, in one argument."""

    conn: sqlite3.Connection
    catalog: Catalog
    clock: Clock
    store: FactStore
    params: Params
    calendars: Calendars
    reference_dir: Path


def on_startup(function: Callable[[Runtime], None]) -> Callable[[Runtime], None]:
    """Add `function(rt)` to `STARTUP`. `open_runtime` calls it once for each runtime."""
    if function not in STARTUP:
        STARTUP.append(function)
    return function


def _excluded(name: str) -> bool:
    return any(name == prefix or name.startswith(prefix + ".") for prefix in EXCLUDED)


def discover() -> None:
    """Import each module of the package `los` (not the interfaces) so that the decorators register.

    It runs once for each process. An import error stops the program and names the module.
    """
    global _discovered
    if _discovered:
        return
    for info in pkgutil.walk_packages(los.__path__, prefix="los.", onerror=_walk_error):
        if _excluded(info.name):
            continue
        try:
            importlib.import_module(info.name)
        except Exception as error:
            raise RuntimeError(f"discovery failed: cannot import module {info.name}: {error}") from error
    _discovered = True


def _walk_error(name: str) -> None:
    if not _excluded(name):
        raise RuntimeError(f"discovery failed: cannot import package {name}")


def runtime_for(conn: sqlite3.Connection, catalog: Catalog, clock: Clock, reference_dir: str | Path) -> Runtime:
    """Build the runtime parts over an open connection. It does not run discovery or hooks."""
    reference = Path(reference_dir)
    return Runtime(
        conn=conn,
        catalog=catalog,
        clock=clock,
        store=FactStore(conn, catalog, clock),
        params=Params(conn, clock),
        calendars=Calendars.from_reference(
            reference,
            conn=conn if reference.resolve() == DEFAULT_REFERENCE.resolve() else None,
            as_of=clock.today,
        ),
        reference_dir=reference,
    )


def open_runtime(
    db_path: str | Path | None = None,
    *,
    clock: Clock | None = None,
    reference_dir: str | Path | None = None,
) -> Runtime:
    """Connect, load the catalog, build the parts, run discovery once and call each start-up hook."""
    reference = Path(reference_dir) if reference_dir is not None else DEFAULT_REFERENCE
    conn = connect(db_path)
    try:
        rt = runtime_for(conn, load_catalog(reference), clock or default_clock(), reference)
        discover()
        for hook in list(STARTUP):
            hook(rt)
    except BaseException:
        conn.close()
        raise
    return rt


def close_runtime(rt: Runtime) -> None:
    """Close the connection of the runtime."""
    rt.conn.close()
