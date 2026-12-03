"""Read-only Business Central connectivity test. Never prints secrets or tokens."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from poc.bc_client import BusinessCentralApiError, BusinessCentralClient, sanitize_http_body
from poc.bc_config import load_bc_environment


SAFE_ITEM_FIELDS = ("number", "displayName", "unitPrice", "inventory")


def _classify(exc: BusinessCentralApiError) -> str:
    status = exc.status_code
    body = (exc.body or "").lower()
    if exc.stage == "token_acquisition":
        if status in (400, 401) and ("invalid_client" in body or "aadsts7000215" in body or "aadsts700016" in body):
            return "BC application registration failure (client id or secret)"
        if "aadsts65001" in body or "consent" in body or "aadsts70011" in body:
            return "admin-consent failure"
        if "invalid_scope" in body or "aadsts500011" in body:
            return "admin-consent failure (API permission / scope)"
        return "token acquisition failure"
    if status == 404:
        return "tenant or environment URL failure"
    if status in (401, 403) and exc.stage == "companies_endpoint":
        if "unauthorized" in body or status == 401:
            return "BC application registration failure (app not enabled in BC, or token audience)"
        return "BC permission-set failure"
    if status in (401, 403) and exc.stage == "items_endpoint":
        return "BC permission-set failure"
    if exc.stage in ("companies_endpoint", "items_endpoint"):
        return f"{exc.stage.replace('_', ' ')} failure"
    return "unknown failure"


def _safe_items(items: list[dict], limit: int = 5) -> list[dict]:
    sample = []
    for item in items[:limit]:
        sample.append({field: item.get(field) for field in SAFE_ITEM_FIELDS})
    return sample


def main() -> None:
    env = load_bc_environment()
    print("tenant_id:", env.tenant_id)
    print("environment:", env.environment)
    print("base_url:", env.base_url)
    print("oauth_app_configured:", env.ready_for_oauth())
    print("access_token_in_env:", bool(env.access_token))
    print("client_id_present:", bool(env.client_id))
    print("client_secret_present:", bool(env.client_secret))

    if not env.tenant_id or not env.environment:
        print("FAIL stage=config: Set BC_TENANT_ID and BC_ENVIRONMENT in .env")
        raise SystemExit(2)

    if not env.ready_for_token():
        print("FAIL stage=token_acquisition: missing BC_CLIENT_ID / BC_CLIENT_SECRET")
        raise SystemExit(2)

    client = BusinessCentralClient(env)
    token_status = None
    companies_status = None
    items_status = None

    try:
        client.get_token()
        token_status = 200
        print("authentication: PASS")
        print("token_http_status:", token_status)
        print("access_token_acquired: True")
    except BusinessCentralApiError as exc:
        print("authentication: FAIL")
        print("failing_stage:", exc.stage)
        print("http_status:", exc.status_code)
        print("sanitized_body:", sanitize_http_body(exc.body))
        print("likely_cause:", _classify(exc))
        print("recommended_correction: Check Entra app BC Demo API, client secret Value, admin consent on API.ReadWrite.All.")
        raise SystemExit(1) from exc

    try:
        companies = client.list_companies()
        companies_status = 200
        print("companies_endpoint: PASS")
        print("companies_http_status:", companies_status)
        print("company_count:", len(companies))
        for company in companies:
            print(
                "company:",
                company.get("displayName") or company.get("name"),
                "| id:",
                company.get("id"),
            )
    except BusinessCentralApiError as exc:
        print("companies_endpoint: FAIL")
        print("failing_stage:", exc.stage)
        print("http_status:", exc.status_code)
        print("sanitized_body:", sanitize_http_body(exc.body))
        print("likely_cause:", _classify(exc))
        if exc.status_code == 404:
            print("recommended_correction: Confirm BC_TENANT_ID and BC_ENVIRONMENT (expected Production).")
        elif exc.status_code in (401, 403):
            print("recommended_correction: In BC, enable Microsoft Entra Application 'BC Demo API' and keep D365 permission sets.")
        else:
            print("recommended_correction: Recheck companies URL tenant/environment and BC API published.")
        raise SystemExit(1) from exc

    chosen = client.pick_company()
    chosen_name = chosen.get("displayName") or chosen.get("name")
    print("company_selected:", chosen_name)
    print("company_selected_id:", chosen.get("id"))

    try:
        items = client.list_items(chosen["id"], top=10)
        items_status = 200
        print("items_endpoint: PASS")
        print("items_http_status:", items_status)
        print("items_returned:", len(items))
        print("items_sample:")
        print(json.dumps(_safe_items(items), indent=2, ensure_ascii=False))
    except BusinessCentralApiError as exc:
        print("items_endpoint: FAIL")
        print("failing_stage:", exc.stage)
        print("http_status:", exc.status_code)
        print("sanitized_body:", sanitize_http_body(exc.body))
        print("likely_cause:", _classify(exc))
        print("recommended_correction: Confirm the company GUID and that the Entra app permission sets can read items.")
        raise SystemExit(1) from exc

    print("OVERALL: PASS")
    print("auth_http_status:", token_status)
    print("companies_http_status:", companies_status)
    print("items_http_status:", items_status)


if __name__ == "__main__":
    main()
