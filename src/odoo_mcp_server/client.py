"""Thin client for Odoo's external XML-RPC API (Odoo 17 and 18)."""

from __future__ import annotations

import xmlrpc.client
from typing import Any, Protocol


class OdooError(Exception):
    """Raised when Odoo rejects a call."""


class OdooTransport(Protocol):
    """What the service layer needs from a client. Lets tests use a fake."""

    def execute_kw(
        self, model: str, method: str, args: list[Any], kwargs: dict[str, Any] | None = None
    ) -> Any: ...


class OdooClient:
    def __init__(self, url: str, db: str, username: str, api_key: str) -> None:
        self._db = db
        self._username = username
        self._api_key = api_key
        self._common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common", allow_none=True)
        self._models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
        self._uid: int | None = None

    def _authenticate(self) -> int:
        if self._uid is None:
            uid = self._common.authenticate(self._db, self._username, self._api_key, {})
            if not uid:
                raise OdooError("Authentication failed: check database, username and API key.")
            self._uid = uid
        return self._uid

    def execute_kw(
        self, model: str, method: str, args: list[Any], kwargs: dict[str, Any] | None = None
    ) -> Any:
        uid = self._authenticate()
        try:
            return self._models.execute_kw(
                self._db, uid, self._api_key, model, method, args, kwargs or {}
            )
        except xmlrpc.client.Fault as exc:
            # Odoo puts the full server traceback in faultString; keep only the last line.
            message = exc.faultString.strip().splitlines()[-1] if exc.faultString else str(exc)
            raise OdooError(message) from exc
