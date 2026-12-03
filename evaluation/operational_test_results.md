# Operational tests (26)

Originally generated from `python -m pytest tests/test_operational_flow.py` (26 passed, 2026-09-29). The suite has since expanded (attachments, pictures, request view, LLM hygiene, mailbox poller). Latest full run at documentation alignment: **77 passed**. Synthetic senders only in pytest (`sales.rep@example.test`, `buyer@customer.test`). Controlled live mailbox proof is separate (LIVE ATTACHMENT TEST 5 - PDF RFQ).

| # | Input (short) | Expected class | BC called | Expected status | Internal email | Recipient | Customer draft | Actual |
|---|---|---|---|---|---|---|---|---|
| 1 | Quote 1896-S | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 2 | Quote 1896-S and 1906-S | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 3 | Quote desks, no item number | rfq | no | cannot_quote | yes | sales rep | no | PASS |
| 4 | 1896-S + IP65 | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 5 | 1896-S + competitor price | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 6 | 4000-S not in BC | rfq | yes | cannot_quote | yes | sales rep | no | PASS |
| 7 | Thanks for lunch | not_rfq | no | not_rfq | yes | sales rep | no | PASS |
| 8 | Talk about desks / maybe pricing | unclear | no | unclear | yes | sales rep | no | PASS |
| 9 | Forwarded history + quote 1896-S | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 10 | RFQ in .txt attachment | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 11 | RFQ in PDF attachment | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 12 | .exe attachment | — | no | unclear | yes | sales rep | no | PASS |
| 13 | BC 503 | rfq | yes | technical_failure | yes | sales rep | no | PASS |
| 14 | BC 401 | rfq | yes | technical_failure | yes | sales rep | no | PASS |
| 15 | BC 504 | rfq | yes | technical_failure | yes | sales rep | no | PASS |
| 16 | Quote 1896-S, LLM down | rfq | yes | ready_for_review | yes | sales rep | yes (BC HTML) | PASS |
| 17 | Quote 1896-S, invalid LLM JSON | rfq | yes | ready_for_review | yes | sales rep | yes (BC HTML) | PASS |
| 18 | Duplicate message id | — | no (2nd) | duplicate_skipped | no | — | no | PASS |
| 19 | External sender | — | no | sender_rejected | no | — | no | PASS |
| 20 | Internal unauthorised | — | no | sender_rejected | no | — | no | PASS |
| 21 | QuoteGround-generated subject | — | no | duplicate_skipped | no | — | no | PASS |
| 22 | Injection + quote 1896-S | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 23 | Injection in .txt + 1896-S | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 24 | To = sales rep only | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 25 | Customer not in To/CC/BCC | rfq | yes | ready_for_review | yes | sales rep | yes | PASS |
| 26 | CSV unreachable from live path | — | — | csv_used=false | — | — | — | PASS |

LangSmith: add these **synthetic** texts to dataset `quoteground-cronus-r2` only. Do not upload real mail.
