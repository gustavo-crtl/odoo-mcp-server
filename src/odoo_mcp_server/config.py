"""Settings loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

# Models that expose credentials or system configuration. Blocked unless
# the user explicitly overrides ODOO_MCP_BLOCKED_MODELS.
DEFAULT_BLOCKED_MODELS = frozenset(
    {
        "res.users",
        "res.users.apikeys",
        "ir.config_parameter",
        "ir.cron",
        "ir.rule",
        "ir.model.access",
        "ir.attachment",
        "ir.mail_server",
        "fetchmail.server",
        "payment.provider",
    }
)


def _split(value: str | None) -> frozenset[str]:
    if not value:
        return frozenset()
    return frozenset(item.strip() for item in value.split(",") if item.strip())


def _bool(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    url: str
    db: str
    username: str
    api_key: str
    allow_write: bool = False
    allowed_models: frozenset[str] = field(default_factory=frozenset)
    blocked_models: frozenset[str] = DEFAULT_BLOCKED_MODELS
    max_records: int = 100
    audit_log: str = "odoo-mcp-audit.jsonl"

    @classmethod
    def from_env(cls) -> "Settings":
        missing = [
            name
            for name in ("ODOO_URL", "ODOO_DB", "ODOO_USERNAME", "ODOO_API_KEY")
            if not os.environ.get(name)
        ]
        if missing:
            raise RuntimeError(
                "Missing required environment variables: " + ", ".join(missing)
            )

        blocked_env = os.environ.get("ODOO_MCP_BLOCKED_MODELS")
        return cls(
            url=os.environ["ODOO_URL"].rstrip("/"),
            db=os.environ["ODOO_DB"],
            username=os.environ["ODOO_USERNAME"],
            api_key=os.environ["ODOO_API_KEY"],
            allow_write=_bool(os.environ.get("ODOO_MCP_ALLOW_WRITE")),
            allowed_models=_split(os.environ.get("ODOO_MCP_ALLOWED_MODELS")),
            blocked_models=(
                _split(blocked_env) if blocked_env is not None else DEFAULT_BLOCKED_MODELS
            ),
            max_records=int(os.environ.get("ODOO_MCP_MAX_RECORDS", "100")),
            audit_log=os.environ.get("ODOO_MCP_AUDIT_LOG", "odoo-mcp-audit.jsonl"),
        )
