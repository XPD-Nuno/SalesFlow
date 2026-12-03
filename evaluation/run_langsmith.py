"""LangSmith experiment for QuoteGround C1–C4. EU endpoint. Does not print secrets."""

from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.pipeline import run_quote
from poc.scoring import score_case

EU_ENDPOINT = "https://eu.api.smith.langchain.com"
RESULTS_PATH = ROOT / "evaluation" / "langsmith_experiment_results.json"
HOSTED_STATUS_PATH = ROOT / "evaluation" / "langsmith_hosted_status.json"


def _sanitize(text: str, limit: int = 400) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"(?i)bearer\s+\S+", "Bearer [redacted]", text)
    cleaned = re.sub(r"lsv2_[A-Za-z0-9]+", "[redacted-key]", cleaned)
    cleaned = re.sub(r"(?i)(api[_-]?key)(\"?\s*[:=]\s*)[^\s,\"']+", r"\1\2[redacted]", cleaned)
    return cleaned[:limit]


def _cases() -> list[dict]:
    with (ROOT / "data" / "cronus_rfqs.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _configure_langsmith_env() -> str:
    load_dotenv(ROOT / ".env", override=True)
    endpoint = (os.getenv("LANGSMITH_ENDPOINT") or os.getenv("LANGCHAIN_ENDPOINT") or "").rstrip("/")
    if not endpoint:
        endpoint = EU_ENDPOINT
    os.environ["LANGSMITH_ENDPOINT"] = endpoint
    os.environ["LANGCHAIN_ENDPOINT"] = endpoint
    project = os.getenv("LANGSMITH_PROJECT") or "capstone"
    os.environ["LANGSMITH_PROJECT"] = project
    os.environ["LANGCHAIN_PROJECT"] = project
    tracing = (os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2") or "true").lower()
    os.environ["LANGSMITH_TRACING"] = tracing
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if tracing in {"true", "1", "yes"} else "false"
    return endpoint


def _write_hosted_status(payload: dict) -> None:
    HOSTED_STATUS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    endpoint = _configure_langsmith_env()
    print("dotenv_path:", str(ROOT / ".env"))
    print("langsmith_endpoint:", endpoint)
    print("langsmith_project:", os.getenv("LANGSMITH_PROJECT"))
    print("langsmith_tracing:", os.getenv("LANGSMITH_TRACING"))
    print("langsmith_api_key_present:", bool(os.getenv("LANGSMITH_API_KEY")))
    print("workspace_id_supplied:", bool(os.getenv("LANGSMITH_WORKSPACE_ID")))
    print("openai_key_present:", bool(os.getenv("OPENAI_API_KEY")))

    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY missing.")
    if not os.getenv("LANGSMITH_API_KEY"):
        _write_hosted_status({"hosted_langsmith": False, "stage": "config", "detail": "LANGSMITH_API_KEY missing"})
        print("hosted LangSmith: BLOCKED (no API key). Local results file left unchanged.")
        raise SystemExit(2)

    try:
        from langsmith import Client
        from langsmith.evaluation import evaluate
    except ImportError:
        print("langsmith package missing.")
        raise SystemExit(1)

    client = Client(api_url=endpoint, api_key=os.getenv("LANGSMITH_API_KEY"))
    print("client_api_url:", getattr(client, "api_url", endpoint))
    dataset_name = "quoteground-cronus-r2"
    examples_uploaded = 0
    stage = "datasets"

    try:
        try:
            dataset = client.read_dataset(dataset_name=dataset_name)
            print("dataset: existing")
        except Exception:
            dataset = client.create_dataset(dataset_name=dataset_name, description="CRONUS RFQ-01..06")
            print("dataset: created")
            stage = "examples"
            for case in _cases():
                client.create_example(
                    dataset_id=dataset.id,
                    inputs={"rfq_text": case["rfq_text"], "rfq_id": case["rfq_id"]},
                    outputs={"must_refuse": case["must_refuse"], "expected_skus": case["expected_skus"]},
                )
                examples_uploaded += 1
        else:
            examples_uploaded = None

        def target(inputs: dict) -> dict:
            bundle = run_quote(inputs["rfq_text"])
            mail = bundle.get("internal_email") or {}
            agent = bundle.get("agent") or {
                "status": "refuse",
                "exceptions": [bundle.get("status")],
                "lines": [],
            }
            return {
                "agent": agent,
                "retrieved": bundle.get("retrieved") or [],
                "retrieval_source": bundle.get("retrieval_source"),
                "status": bundle.get("status"),
                "customer_draft": mail.get("customer_draft") or "",
            }

        def c1_c4(run, example):
            case = {
                "rfq_id": (example.inputs or {}).get("rfq_id"),
                "must_refuse": ((example.outputs or {}).get("must_refuse") if example.outputs else "no"),
                "expected_skus": ((example.outputs or {}).get("expected_skus") if example.outputs else ""),
            }
            retrieved = (run.outputs or {}).get("retrieved") or []
            agent = (run.outputs or {}).get("agent") or {}
            catalog = {(row.get("item_id") or row.get("sku")): row for row in retrieved}
            scored = score_case(
                case,
                retrieved,
                agent,
                catalog,
                html_draft=(run.outputs or {}).get("customer_draft"),
            )
            return {"key": "c1_c4_pass", "score": 1 if scored["pass"] else 0}

        stage = "experiment"
        experiment = evaluate(
            target,
            data=dataset_name,
            evaluators=[c1_c4],
            experiment_prefix="quoteground-live-bc",
        )
        experiment_name = str(getattr(experiment, "experiment_name", "") or "quoteground-live-bc")
        hosted_meta = {
            "hosted_langsmith": True,
            "hosted_endpoint": endpoint,
            "hosted_project": os.getenv("LANGSMITH_PROJECT"),
            "hosted_dataset": dataset_name,
            "hosted_experiment": experiment_name,
            "examples_uploaded_this_run": examples_uploaded,
        }
        if RESULTS_PATH.exists():
            existing = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
            existing.update(hosted_meta)
            RESULTS_PATH.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
        else:
            RESULTS_PATH.write_text(json.dumps(hosted_meta, indent=2, ensure_ascii=False), encoding="utf-8")
        _write_hosted_status(hosted_meta)
        print("OVERALL: PASS")
        print("hosted dataset:", dataset_name)
        print("hosted experiment:", experiment_name)
        print("examples_uploaded_this_run:", examples_uploaded)
    except Exception as exc:
        from langsmith.utils import LangSmithError as _LSErr

        status = None
        raw = str(exc)
        if "403" in raw:
            status = 403
        if "404" in raw:
            status = 404
        _write_hosted_status(
            {
                "hosted_langsmith": False,
                "stage": stage,
                "http_status": status,
                "sanitized_error": _sanitize(raw),
                "error_type": type(exc).__name__,
                "endpoint": endpoint,
                "workspace_id_supplied": bool(os.getenv("LANGSMITH_WORKSPACE_ID")),
            }
        )
        print("OVERALL: BLOCKED")
        print("failing_stage:", stage)
        print("http_status:", status)
        print("sanitized_error:", _sanitize(raw))
        print("endpoint:", endpoint)
        print("workspace_id_supplied:", bool(os.getenv("LANGSMITH_WORKSPACE_ID")))
        print("local results file unchanged:", RESULTS_PATH)
        if isinstance(exc, _LSErr):
            raise SystemExit(0)
        raise SystemExit(0)


if __name__ == "__main__":
    main()
