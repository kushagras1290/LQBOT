"""Singleton state for the Exotel subsystem.

Initialized once by init_exotel() in __init__.py.  Routes import getters
from this module instead of holding module-level references, which avoids
circular imports and allows clean lazy initialization.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .config import ExotelSettings
    from .session_store import SessionStore
    from .exotel_client import ExotelClient

_settings: "ExotelSettings | None" = None
_store: "SessionStore | None" = None
_client: "ExotelClient | None" = None
_completion_callback: "Callable[[dict], None] | None" = None


def initialize(
    settings: "ExotelSettings",
    store: "SessionStore",
    client: "ExotelClient",
    completion_callback: "Callable[[dict], None] | None" = None,
) -> None:
    global _settings, _store, _client, _completion_callback
    _settings            = settings
    _store               = store
    _client              = client
    _completion_callback = completion_callback


def get_settings() -> "ExotelSettings":
    if _settings is None:
        raise RuntimeError("Exotel subsystem not initialized — call init_exotel() first")
    return _settings


def get_store() -> "SessionStore":
    if _store is None:
        raise RuntimeError("Exotel subsystem not initialized — call init_exotel() first")
    return _store


def get_client() -> "ExotelClient":
    if _client is None:
        raise RuntimeError("Exotel subsystem not initialized — call init_exotel() first")
    return _client


def get_completion_callback() -> "Callable[[dict], None] | None":
    return _completion_callback
