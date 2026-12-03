"""Streamlit MVP: classify and draft from live BC. Internal review only."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

import streamlit as st
import streamlit.components.v1 as components

from poc.pipeline import run_quote

st.set_page_config(page_title="QuoteGround", layout="wide")
st.title("QuoteGround")
st.caption(
    "Developer harness for the Python quoting path (same as mailbox poller / POST /process-forward). "
    "Facts come from live Business Central. The HTML table is built even if the language model is down. "
    "n8n does not send the review email. Nothing is sent to the customer from this screen."
)

rfq = st.text_area(
    "Forwarded RFQ (synthetic)",
    value="Please quote 2 ATHENS desks (1896-S).",
    height=140,
)

if st.button("Process for sales review"):
    with st.spinner("Classifying and retrieving from live Business Central…"):
        result = run_quote(rfq)
    st.subheader("Outcome")
    st.write(
        {
            "status": result["status"],
            "query_bc": result["query_bc"],
            "csv_used": result["csv_used"],
            "llm_used": (result.get("agent") or {}).get("llm_used"),
            "auto_send": False,
            "send_to_customer": False,
        }
    )
    if result.get("internal_email"):
        mail = result["internal_email"]
        st.subheader("Internal email (to sales rep only)")
        st.write({"to": mail.get("to"), "cc": mail.get("cc"), "bcc": mail.get("bcc"), "subject": mail.get("subject")})
        html = mail.get("body_html")
        if html:
            st.markdown("**Customer-facing draft (HTML, not sent)**")
            components.html(html, height=520, scrolling=True)
        else:
            st.text(mail.get("body") or "")
    st.subheader("Retrieved from live BC")
    st.json(
        [
            {
                "number": row.get("sku"),
                "displayName": row.get("description"),
                "unit_price": row.get("unit_price") or row.get("list_price"),
                "currency_code": row.get("currency_code"),
                "inventory": row.get("stock_qty"),
                "source": f"{row.get('source_system')}:{row.get('source_id')}",
            }
            for row in result.get("retrieved") or []
        ]
    )
    st.warning("Do not send this to a customer from this screen.")
