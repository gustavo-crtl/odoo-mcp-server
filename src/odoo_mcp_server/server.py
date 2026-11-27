"""MCP entry point. Exposes OdooService methods as MCP tools over stdio."""

from __future__ import annotations

import functools
import logging
import sys
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from .audit import AuditLog
from .client import OdooClient, OdooError
from .config import Settings
from .service import OdooService, PolicyError

# stdio transport uses stdout for protocol messages: log to stderr only.
logging.basicConfig(stream=sys.stderr, level=logging.INFO)

mcp = MCPServer("odoo", instructions="Query and operate an Odoo ERP. Call list_models and get_fields before searching an unfamiliar model.")

# Hints let MCP clients tell safe reads apart from writes.
READ = ToolAnnotations(read_only_hint=True, open_world_hint=False)
WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
_service: OdooService | None = None


def _svc() -> OdooService:
    global _service
    if _service is None:
        settings = Settings.from_env()
        client = OdooClient(settings.url, settings.db, settings.username, settings.api_key)
        _service = OdooService(client, settings, AuditLog(settings.audit_log))
    return _service


def expected_errors(fn):
    """Turn known failures into ToolError so the model sees the reason.

    The MCP SDK hides the message of any other exception from the client.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (PolicyError, OdooError, LookupError, RuntimeError) as exc:
            raise ToolError(str(exc)) from exc

    return wrapper


@mcp.tool(annotations=READ)
@expected_errors
def list_models(search: str = "") -> list[dict[str, Any]]:
    """List Odoo models (technical name and label). Optional text filter, e.g. 'sale' or 'invoice'."""
    return _svc().list_models(search)


@mcp.tool(annotations=READ)
@expected_errors
def get_fields(model: str) -> dict[str, Any]:
    """Describe the fields of an Odoo model (type, label, relation). Call before searching a model you don't know."""
    return _svc().get_fields(model)


@mcp.tool(annotations=READ)
@expected_errors
def search_records(
    model: str,
    domain: list | None = None,
    fields: list[str] | None = None,
    limit: int = 20,
    offset: int = 0,
    order: str | None = None,
) -> list[dict[str, Any]]:
    """Search records using an Odoo domain, e.g. [["state", "=", "sale"]]. Always pass `fields` to keep results small."""
    return _svc().search_records(model, domain, fields, limit, offset, order)


@mcp.tool(annotations=READ)
@expected_errors
def count_records(model: str, domain: list | None = None) -> int:
    """Count records matching an Odoo domain."""
    return _svc().count_records(model, domain)


@mcp.tool(annotations=READ)
@expected_errors
def read_record(model: str, record_id: int, fields: list[str] | None = None) -> dict[str, Any]:
    """Read one record by ID."""
    return _svc().read_record(model, record_id, fields)


@mcp.tool(annotations=WRITE)
@expected_errors
def create_record(model: str, values: dict[str, Any]) -> int:
    """Create a record and return its ID. Disabled unless the server runs with ODOO_MCP_ALLOW_WRITE=true."""
    return _svc().create_record(model, values)


@mcp.tool(annotations=WRITE)
@expected_errors
def update_record(model: str, record_id: int, values: dict[str, Any]) -> bool:
    """Update fields of one record. Disabled unless the server runs with ODOO_MCP_ALLOW_WRITE=true."""
    return _svc().update_record(model, record_id, values)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
