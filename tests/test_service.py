import json

import pytest

from odoo_mcp_server.audit import AuditLog
from odoo_mcp_server.config import Settings
from odoo_mcp_server.service import OdooService, PolicyError


class FakeClient:
    def __init__(self, responses=None):
        self.calls = []
        self.responses = responses or {}

    def execute_kw(self, model, method, args, kwargs=None):
        self.calls.append((model, method, args, kwargs or {}))
        return self.responses.get((model, method), [])


def make(tmp_path, client=None, **overrides):
    settings = Settings(url="http://x", db="d", username="u", api_key="k", **overrides)
    audit_path = tmp_path / "audit.jsonl"
    client = client or FakeClient()
    return OdooService(client, settings, AuditLog(audit_path)), client, audit_path


def test_blocked_model_is_rejected(tmp_path):
    svc, client, _ = make(tmp_path)
    with pytest.raises(PolicyError):
        svc.search_records("res.users")
    assert client.calls == []


def test_allowed_list_restricts_models(tmp_path):
    svc, _, _ = make(tmp_path, allowed_models=frozenset({"res.partner"}))
    svc.search_records("res.partner")
    with pytest.raises(PolicyError):
        svc.search_records("sale.order")


def test_writes_disabled_by_default(tmp_path):
    svc, client, _ = make(tmp_path)
    with pytest.raises(PolicyError):
        svc.create_record("res.partner", {"name": "X"})
    with pytest.raises(PolicyError):
        svc.update_record("res.partner", 1, {"name": "Y"})
    assert client.calls == []


def test_write_enabled_creates(tmp_path):
    client = FakeClient({("res.partner", "create"): 42})
    svc, _, _ = make(tmp_path, client=client, allow_write=True)
    assert svc.create_record("res.partner", {"name": "X"}) == 42


def test_limit_is_capped(tmp_path):
    svc, client, _ = make(tmp_path, max_records=10)
    svc.search_records("res.partner", limit=5000)
    assert client.calls[0][3]["limit"] == 10


def test_list_models_hides_blocked(tmp_path):
    client = FakeClient(
        {("ir.model", "search_read"): [
            {"model": "res.partner", "name": "Contact"},
            {"model": "res.users", "name": "User"},
        ]}
    )
    svc, _, _ = make(tmp_path, client=client)
    assert [m["model"] for m in svc.list_models()] == ["res.partner"]


def test_read_record_not_found(tmp_path):
    svc, _, _ = make(tmp_path)
    with pytest.raises(LookupError):
        svc.read_record("res.partner", 999)


def test_audit_log_records_ok_and_error(tmp_path):
    svc, _, audit_path = make(tmp_path)
    svc.count_records("res.partner")
    with pytest.raises(PolicyError):
        svc.count_records("res.users")
    lines = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    assert [(e["tool"], e["status"]) for e in lines] == [
        ("count_records", "ok"),
        ("count_records", "error"),
    ]
