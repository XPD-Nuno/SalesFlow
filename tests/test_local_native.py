"""Native local mode on a Windows PC without administrator rights.

The VPS bundle stays Docker + Caddy. This PC runs uvicorn and n8n directly.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "scripts" / "local"
GUID = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_local_doc_is_the_native_path_and_points_at_the_vps():
    text = _text(ROOT / "docs" / "LOCAL.md")
    lowered = text.lower()
    assert "sem administrador" in lowered
    assert "wsl2" in lowered
    assert "docker desktop" in lowered
    assert "python 3.14" in lowered
    assert "node" in lowered
    assert "http://127.0.0.1:8000" in text
    assert "http://localhost:5678" in text
    assert "http://localhost:8000" in text
    assert "workflow_orchestrator.json" in text
    assert "workflow_orchestrator_errors.json" in text
    assert "smtp" in lowered
    assert "não existe dry-run" in lowered
    assert "passar para vps" in lowered
    assert "n8n/VPS.md" in text
    assert "python.org" in lowered
    assert "embeddable" in lowered
    assert "scripts/local/start.ps1" in text
    assert "scripts/local/install-autostart.ps1" in text
    assert "sk-" not in text
    assert GUID.search(text) is None
    assert "docker-compose.local.yml" not in text


def test_env_local_example_has_placeholders_only():
    text = _text(ROOT / ".env.local.example")
    assert "SALESFLOW_API_KEY=" in text
    assert "N8N_ENCRYPTION_KEY=" in text
    assert "SALESFLOW_BASE_URL=http://localhost:8000" in text
    assert "SALESFLOW_DOMAIN=" not in text
    assert "ACME_EMAIL=" not in text
    assert "N8N_BASIC_AUTH_HASH=" not in text
    assert "quoteground@example.test" in text
    assert "sk-" not in text
    assert GUID.search(text) is None
    assert "localhost:8000" not in _text(ROOT / ".env.example")


def test_start_script_binds_loopback_and_does_not_need_docker():
    text = _text(LOCAL / "start.ps1")
    assert "127.0.0.1" in text
    assert "--port" in text and "8000" in text
    assert "5678" in text
    assert "N8N_ENCRYPTION_KEY" in text
    assert "N8N_USER_FOLDER" in text
    assert "N8N_LISTEN_ADDRESS" in text
    assert "N8N_BLOCK_ENV_ACCESS_IN_NODE" in text
    assert "http://localhost:8000" in text
    assert "data" in text
    assert "npm install -g" not in text
    assert "docker" not in text.lower()
    assert "1.123.89" in text or "1.123.89" in _text(LOCAL / "package.json")


def test_stop_status_and_smoke_use_health_and_poll_once():
    stop = _text(LOCAL / "stop.ps1")
    status = _text(LOCAL / "status.ps1")
    smoke = _text(LOCAL / "smoke.ps1")
    assert "taskkill" in stop.lower()
    assert "/health" in status
    assert "5678" in status
    assert "/health" in smoke
    assert "/poll-once" in smoke
    assert "X-SalesFlow-Key" in smoke
    assert "dry-run" in smoke.lower()
    assert "docker" not in smoke.lower()
    for script in (stop, status, smoke):
        assert GUID.search(script) is None


def test_autostart_is_the_current_user_without_elevation():
    install = _text(LOCAL / "install-autostart.ps1")
    remove = _text(LOCAL / "uninstall-autostart.ps1")
    assert "Register-ScheduledTask" in install
    assert "AtLogOn" in install
    assert "Limited" in install
    assert "Highest" not in install
    assert "Startup" in install
    assert "RunAs" not in install
    assert "QuoteGroundLocal" in install
    assert "QuoteGroundLocal" in remove
    assert "Unregister-ScheduledTask" in remove
    assert "Startup" in remove


def test_gitignore_covers_local_runtime_files():
    text = _text(ROOT / ".gitignore")
    lines = text.splitlines()
    assert "data/*.log" in lines
    assert "data/*.pid" in lines
    assert "data/n8n/" in lines


def test_vps_compose_stays_the_client_path():
    assert not (ROOT / "docker-compose.local.yml").exists()
    compose = _text(ROOT / "docker-compose.yml")
    assert "caddy:2.10.2" in compose
    assert "n8nio/n8n:1.123.89" in compose
    assert "8000:8000" not in compose
    assert "docs/LOCAL.md" in _text(ROOT / "README.md")


def test_local_package_pins_the_same_n8n_as_the_vps_image():
    text = _text(LOCAL / "package.json")
    assert '"n8n": "1.123.89"' in text
    assert '"private": true' in text
