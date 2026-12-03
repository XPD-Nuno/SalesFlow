# LangSmith evaluation (Round 2)

Round 1 criteria C1–C4 (and C5 recorded) move here. Classification/extraction cases (synthetic only): `evaluation/classification_cases.json`. Do not upload real mail.

## How to run

```bash
python evaluation/run_langsmith.py
```

This always writes `evaluation/langsmith_experiment_results.json` from a real pipeline run (live BC lookup + OpenAI).

If `LANGSMITH_API_KEY` is set, the script also upserts dataset `quoteground-cronus-r2` and runs experiment prefix `quoteground-live-bc`.

Set `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com` for an EU workspace. The client uses that URL (also copied to `LANGCHAIN_ENDPOINT` in-process). Project name: `capstone`.

If hosted create/read dataset fails, `evaluation/langsmith_experiment_results.json` is left unchanged; status goes to `evaluation/langsmith_hosted_status.json`.

## Evaluator

Deterministic. Same as Round 1: citations, no invented SKU/IP65, price/stock match retrieved BC row, refuse on RFQ-05, compatibility flag on RFQ-06.

## What a pilot should monitor

Citation rate, refuse-on-unknown rate, price/stock match vs BC, human override rate, prompt-injection attempts, token cost.

## Traces

When hosted LangSmith is enabled (`LANGCHAIN_TRACING_V2=true`), OpenAI and pipeline calls appear in the project named by `LANGSMITH_PROJECT`. Do not paste tokens from traces into git.
