"""Minimal local Streamlit demo. Run: uv run --extra ui streamlit run streamlit_app.py

Output is an AI-generated advisory, not a pricing or underwriting decision. Screening results are
alerts that require explicit human acknowledgement before the context is treated as complete.
"""

from __future__ import annotations

import streamlit as st

from quote_assistant.app import run_quote
from quote_assistant.domain.models import QuoteRequest

st.set_page_config(page_title="Quote Assistant", page_icon=None)
st.title("Quote Assistant")
st.caption("AI-generated advisory. Not a pricing or underwriting decision.")

with st.form("quote"):
    address = st.text_input("Address")
    company = st.text_input("Company name or SIREN")
    col1, col2 = st.columns(2)
    sum_insured = col1.number_input("Sum insured", min_value=0.0, value=1_000_000.0, step=10_000.0)
    currency = col2.text_input("Currency", value="EUR")
    submitted = st.form_submit_button("Assemble quote context")

if submitted:
    request = QuoteRequest(
        sum_insured=float(sum_insured),
        currency=currency.strip().upper(),
        address=address.strip() or None,
        company_or_siren=company.strip() or None,
    )
    with st.spinner("Calling tools..."):
        ctx, summary = run_quote(request)

    st.subheader("Summary")
    st.code(summary, language="text")

    if ctx.alerts:
        st.subheader("Screening alerts (human acknowledgement required)")
        acked = [
            st.checkbox(f"[{a.kind}] {a.subject}: acknowledged", key=f"ack-{i}")
            for i, a in enumerate(ctx.alerts)
        ]
        done = all(acked)
        st.info("All alerts acknowledged." if done else "Acknowledge every alert to complete the context.")

    st.subheader("QuoteContext (grounded + cited)")
    st.json(ctx.model_dump(mode="json"))
