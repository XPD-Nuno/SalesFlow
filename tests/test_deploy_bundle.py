"""Deploy bundle: private quoting service, n8n scheduler, Caddy TLS. No secrets in git."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from mvp.api import app

SECRET = "deploy-secret-value"
TOKEN = "deploy-token-value"
OPENAI = "sk-deploy-openai"


def _client() -> TestClient:
    return TestClient(app)


def test_health_ready_true_only_when_configured(monkeypatch):
    monkeypatch.setenv("SALESFLOW_API_KEY", "test-api-key")
    monkeypatch.setenv("BC_TENANT_ID", "tenant-test")
    monkeypatch.setenv("BC_CLIENT_ID", "bc-client")
    monkeypatch.setenv("BC_CLIENT_SECRET", SECRET)
    monkeypatch.setenv("BC_COMPANY_ID", "company-test")
    monkeypatch.setenv("GRAPH_TENANT_ID", "graph-tenant")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "graph-client")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", SECRET)
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "quoteground@example.test")
    monkeypatch.setenv("OPENAI_API_KEY", OPENAI)
    response = _client().get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["send_enabled"] is False
    assert body["csv_enabled"] is False
    assert body["ready"] == {"bc": True, "graph": True, "openai": True}
    assert SECRET not in response.text
    assert OPENAI not in response.text


def test_health_bc_token_counts_as_ready_without_echoing_it(monkeypatch):
    monkeypatch.setenv("BC_TENANT_ID", "tenant-test")
    monkeypatch.setenv("BC_CLIENT_ID", "bc-client")
    monkeypatch.setenv("BC_CLIENT_SECRET", "")
    monkeypatch.setenv("BC_ACCESS_TOKEN", TOKEN)
    monkeypatch.setenv("BC_COMPANY_ID", "")
    monkeypatch.setenv("BC_COMPANY_NAME_CONTAINS", "CRONUS")
    monkeypatch.setenv("GRAPH_TENANT_ID", "")
    monkeypatch.setenv("GRAPH_CLIENT_ID", "")
    monkeypatch.setenv("GRAPH_CLIENT_SECRET", "")
    monkeypatch.setenv("QUOTEGROUND_MAILBOX_ADDRESS", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    response = _client().get("/health")
    assert response.json()["ready"] == {"bc": True, "graph": False, "openai": False}
    assert TOKEN not in response.text


def test_health_ready_false_when_values_blank(monkeypatch):
    for name in (
        "BC_TENANT_ID",
        "BC_CLIENT_ID",
        "BC_CLIENT_SECRET",
        "BC_ACCESS_TOKEN",
        "BC_COMPANY_ID",
        "BC_COMPANY_NAME_CONTAINS",
        "GRAPH_TENANT_ID",
        "GRAPH_CLIENT_ID",
        "GRAPH_CLIENT_SECRET",
        "QUOTEGROUND_MAILBOX_ADDRESS",
        "OPENAI_API_KEY",
    ):
        monkeypatch.setenv(name, "")
    response = _client().get("/health")
    assert response.json()["ready"] == {"bc": False, "graph": False, "openai": False}


def test_dockerfile_binds_all_interfaces_and_port():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "0.0.0.0" in text
    assert "PORT" in text
    assert "mvp.api:app" in text


def test_dockerignore_excludes_env_file():
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines


def test_compose_keeps_quoting_service_private_and_pins_images():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "n8nio/n8n:1.123.89" in text
    assert "caddy:2.10.2" in text
    assert "salesflow-dedupe:" in text
    assert "/var/lib/salesflow" in text
    assert "salesflow_private" in text
    assert "8000:8000" not in text
    assert "5678:5678" not in text
    assert "80:80" in text
    assert "443:443" in text
    assert "SALESFLOW_API_KEY=" not in text
    assert "password:" not in text.lower()
    for line in text.splitlines():
        if "N8N_ENCRYPTION_KEY" in line or "N8N_BASIC_AUTH" in line or "ACME_EMAIL" in line:
            assert ":?" in line or "${" in line


def test_caddyfile_publishes_n8n_and_one_api_path_and_has_no_secret():
    text = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    assert "reverse_proxy n8n:5678" in text
    assert text.count("reverse_proxy salesflow:8000") == 1
    assert "path /graph-notifications" in text
    assert "method POST" in text
    assert "max_size" in text
    api_block = text.split("handle @graph_notifications", 1)[1].split("handle {", 1)[0]
    assert "basic_auth" not in api_block
    assert "basic_auth" in text.split("handle {", 1)[1]
    assert "{$N8N_BASIC_AUTH_HASH}" in text
    assert "{$SALESFLOW_DOMAIN}" in text
    assert "localhost" not in text
    assert "secret" not in text.lower()


def test_vps_doc_tells_nuno_what_to_set_without_a_real_secret():
    text = (ROOT / "n8n" / "VPS.md").read_text(encoding="utf-8")
    assert "Hetzner" in text
    assert "SALESFLOW_API_KEY" in text
    assert "Python" in text
    assert ".env" in text
    assert "sk-" not in text
    assert "BEGIN PRIVATE" not in text
