"""Tool logic with access policy and auditing. Independent of MCP so it can be tested."""

from __future__ import annotations

from typing import Any

from .audit import AuditLog
from .client import OdooTransport
from .config import Settings


class PolicyError(Exception):
    """Raised when a call is blocked by the server's access policy."""


class OdooService:
    def __init__(self, client: OdooTransport, settings: Settings, audit: AuditLog) -> None:
        self._client = client
        self._settings = settings
        self._audit = audit

    # ---- policy -------------------------------------------------------------

    def _check_model(self, model: str) -> None:
        if model in self._settings.blocked_models:
            raise PolicyError(f"Model '{model}' is blocked by the server policy.")
        if self._settings.allowed_models and model not in self._settings.allowed_models:
            raise PolicyError(f"Model '{model}' is not in the allowed list.")

    def _check_write(self) -> None:
        if not self._settings.allow_write:
            raise PolicyError(
                "Server is in read-only mode. Set ODOO_MCP_ALLOW_WRITE=true to enable writes."
            )

    def _limit(self, limit: int) -> int:
        return max(1, min(limit, self._settings.max_records))

    def _run(self, tool: str, params: dict[str, Any], fn) -> Any:
        try:
            result = fn()
        except Exception as exc:
            self._audit.record(tool, params, "error", str(exc))
            raise
        self._audit.record(tool, params, "ok")
        return result

    # ---- read tools ---------------------------------------------------------

    def list_models(self, search: str = "") -> list[dict[str, Any]]:
        def fn():
            domain = ["|", ("model", "ilike", search), ("name", "ilike", search)] if search else []
            models = self._client.execute_kw(
                "ir.model", "search_read", [domain], {"fields": ["model", "name"], "order": "model"}
            )
            return [
                m
                for m in models
                if m["model"] not in self._settings.blocked_models
                and (not self._settings.allowed_models or m["model"] in self._settings.allowed_models)
            ]

        return self._run("list_models", {"search": search}, fn)

    def get_fields(self, model: str) -> dict[str, Any]:
        def fn():
            self._check_model(model)
            return self._client.execute_kw(
                model,
                "fields_get",
                [],
                {"attributes": ["string", "type", "required", "readonly", "relation", "selection"]},
            )

        return self._run("get_fields", {"model": model}, fn)

    def search_records(
        self,
        model: str,
        domain: list | None = None,
        fields: list[str] | None = None,
        limit: int = 20,
        offset: int = 0,
        order: str | None = None,
    ) -> list[dict[str, Any]]:
        params = {"model": model, "domain": domain, "fields": fields, "limit": limit,
                  "offset": offset, "order": order}

        def fn():
            self._check_model(model)
            kwargs: dict[str, Any] = {"limit": self._limit(limit), "offset": max(0, offset)}
            if fields:
                kwargs["fields"] = fields
            if order:
                kwargs["order"] = order
            return self._client.execute_kw(model, "search_read", [domain or []], kwargs)

        return self._run("search_records", params, fn)

    def count_records(self, model: str, domain: list | None = None) -> int:
        def fn():
            self._check_model(model)
            return self._client.execute_kw(model, "search_count", [domain or []])

        return self._run("count_records", {"model": model, "domain": domain}, fn)

    def read_record(self, model: str, record_id: int, fields: list[str] | None = None) -> dict:
        def fn():
            self._check_model(model)
            kwargs = {"fields": fields} if fields else {}
            rows = self._client.execute_kw(model, "read", [[record_id]], kwargs)
            if not rows:
                raise LookupError(f"Record {model}({record_id}) not found.")
            return rows[0]

        return self._run("read_record", {"model": model, "id": record_id, "fields": fields}, fn)

    # ---- write tools --------------------------------------------------------

    def create_record(self, model: str, values: dict[str, Any]) -> int:
        def fn():
            self._check_write()
            self._check_model(model)
            new_id = self._client.execute_kw(model, "create", [values])
            # Odoo 17+ may return a list when given a list; we always send a dict.
            return new_id[0] if isinstance(new_id, list) else new_id

        return self._run("create_record", {"model": model, "values": values}, fn)

    def update_record(self, model: str, record_id: int, values: dict[str, Any]) -> bool:
        def fn():
            self._check_write()
            self._check_model(model)
            return self._client.execute_kw(model, "write", [[record_id], values])

        return self._run(
            "update_record", {"model": model, "id": record_id, "values": values}, fn
        )
