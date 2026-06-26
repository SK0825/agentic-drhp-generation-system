# =============================================================================
# STREAMLIT UI — BHFL DRHP AGENTIC SYSTEM
# File: app.py
#
# RUN:
#   set GROQ_API_KEY=your_key_here     (Windows CMD)
#   streamlit run app.py
#
# DESIGN NOTES:
#   - Always checks cache first. The pipeline (29 LLM calls) only runs on a
#     genuine cache miss, exactly like main.py — this app does NOT add any
#     new token cost on its own.
#   - Sidebar navigation lets you jump directly to any of the 14 DRHP
#     sections or the Valuation dashboard, without scrolling a 50,000+
#     character single page.
#   - Force-regenerate is intentionally NOT a one-click button on the main
#     screen. It's tucked into an "Advanced" expander with an explicit
#     warning, since one accidental click during a demo would burn ~29 LLM
#     calls worth of daily token quota.
# =============================================================================

import os
import sys
import time

import streamlit as st

sys.path.append(os.path.dirname(__file__))

from data.company_data import BHFL_DATA
from graph.workflow import (
    build_drhp_graph, build_initial_state,
    build_valuation_graph, build_valuation_initial_state,
)
from cache_utils import check_cache, save_cache, clear_cache


VALUATION_ASSUMPTIONS = {
    "growth_rates_pct": [30, 20, 15, 10, 5],
    "terminal_growth_rate_pct": 4.0,
}

SECTION_LABELS = {
    "section_01_cover": "Cover Page",
    "section_02_risk_factors": "Risk Factors",
    "section_03_introduction": "Introduction",
    "section_04_general_info": "General Information",
    "section_05_capital": "Capital Structure",
    "section_06_objects": "Objects of the Issue",
    "section_07_basis_price": "Basis for Issue Price",
    "section_08_industry": "Industry Overview",
    "section_09_business": "Business Overview",
    "section_10_mda": "Management Discussion & Analysis",
    "section_11_regulations": "Key Regulations",
    "section_12_management": "Management & Board",
    "section_13_financials": "Financial Statements",
    "section_14_litigation": "Outstanding Litigation",
}

# Grouped navigation structure — sidebar shows these top-level groups instead
# of 14 flat Roman-numeral section names. Each group's page renders its
# member sections as stacked headers on one page (Streamlit's native sidebar
# widgets don't support real nested/collapsible tree nav, so this flat-group
# approach is the right level of complexity for a POC rather than fighting
# the framework).
NAV_GROUPS = {
    "🏠 Executive Dashboard": None,  # special case, rendered separately
    "📊 Valuation": ["section_07_basis_price"],  # + valuation_report dashboard
    "⚠️ Risk Factors": ["section_02_risk_factors"],
    "🏢 Business & Industry": ["section_08_industry", "section_09_business"],
    "📈 Financials & MD&A": ["section_10_mda", "section_13_financials"],
    "📄 Full DRHP": list(SECTION_LABELS.keys()),  # everything, in order
}


def run_full_pipeline(progress_callback=None):
    """
    Runs the Valuation Agent then the DRHP Agent, exactly as main.py does.
    Returns (final_drhp, valuation_report, sections_dict, errors).

    progress_callback: optional function(message: str) called at each major
                        step, used to update the Streamlit UI live.

    NOTE: per-node LLM failures are already caught inside drhp_agent.py and
    valuation_agent.py (each node has its own try/except with a fallback
    string). This function's try/except is a second layer for failures
    OUTSIDE any node — e.g. an invalid API key rejected on the very first
    call, a network error, or a LangGraph compilation issue — which would
    otherwise propagate as a raw traceback in the Streamlit UI mid-demo.
    """
    def notify(msg):
        if progress_callback:
            progress_callback(msg)

    try:
        notify("Running Valuation Agent (DCF + Comparables + narrative)...")
        valuation_app = build_valuation_graph()
        valuation_initial_state = build_valuation_initial_state(company_data=BHFL_DATA)
        valuation_final_state = valuation_app.invoke(valuation_initial_state)
        valuation_report = valuation_final_state.get("valuation_report")

        notify("Running DRHP Generation Agent (14 sections)...")
        drhp_app = build_drhp_graph()
        initial_state = build_initial_state(company_data=BHFL_DATA, valuation_report=valuation_report)
        final_state = drhp_app.invoke(initial_state)

        final_drhp = final_state.get("final_drhp", "")
        errors = final_state.get("errors", []) + valuation_final_state.get("errors", [])

        sections = {key: final_state.get(key, "") for key in SECTION_LABELS.keys()}

        notify("Done.")
        return final_drhp, valuation_report, sections, errors

    except Exception as e:
        # Pipeline-level failure (not caught by any individual node) —
        # return empty results plus the error, rather than crashing the app.
        notify("Failed.")
        return "", None, None, [f"Pipeline-level failure: {type(e).__name__}: {str(e)}"]


def render_valuation_dashboard(valuation_report: dict):
    """Renders the valuation numbers as a clean dashboard, not just raw text."""
    if not valuation_report:
        st.warning("No valuation data available.")
        return

    st.subheader("Valuation Snapshot")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("DCF Value / Share", f"₹{valuation_report.get('dcf_value_per_share', '—')}")
        st.caption(f"Cost of Equity: {valuation_report.get('dcf_cost_of_equity_pct', '—')}%")
    with col2:
        low = valuation_report.get('comparables_range_low', '—')
        high = valuation_report.get('comparables_range_high', '—')
        st.metric("Comparables Range", f"₹{low} – ₹{high}")
    with col3:
        position = valuation_report.get('issue_price_vs_range', '—')
        st.metric("Issue Price vs Model", position.upper() if isinstance(position, str) else position)

    actual_lower = BHFL_DATA["ipo_details"]["price_band"]["lower"]
    actual_upper = BHFL_DATA["ipo_details"]["price_band"]["upper"]
    st.caption(f"Actual IPO price band: ₹{actual_lower} – ₹{actual_upper}")

    if position == "above range":
        st.info(
            "The actual issue price sits above the model's pure DCF + Comparables "
            "range — a premium attributed to qualitative factors (brand, asset "
            "quality, parentage) not captured by quantitative methods alone. "
            "This mirrors how analysts actually discussed this IPO's pricing."
        )

    st.divider()
    st.markdown("**Valuation Summary**")
    st.markdown(valuation_report.get("valuation_summary", "_Not available_"))

    st.markdown("**Qualitative Factors**")
    st.markdown(valuation_report.get("qualitative_factors", "_Not available_"))

    st.markdown("**Recommended Price Band Justification**")
    st.markdown(valuation_report.get("price_band_justification", "_Not available_"))


def render_pipeline_diagram():
    """
    Simple text-based architecture diagram shown at the top of the Overview
    page. Makes the multi-agent structure visible at a glance, without
    requiring the viewer to read code or have it explained verbally.
    """
    st.markdown(
        """
<div style="display: flex; align-items: center; justify-content: center; gap: 8px; flex-wrap: wrap; padding: 12px 0;">
<span style="background:#f0f2f6; padding:6px 14px; border-radius:6px; font-size:14px;">Company Data</span>
<span>→</span>
<span style="background:#f0f2f6; padding:6px 14px; border-radius:6px; font-size:14px;">Valuation Agent</span>
<span>→</span>
<span style="background:#f0f2f6; padding:6px 14px; border-radius:6px; font-size:14px;">DRHP Agent</span>
<span>→</span>
<span style="background:#f0f2f6; padding:6px 14px; border-radius:6px; font-size:14px;">Cache Layer</span>
<span>→</span>
<span style="background:#f0f2f6; padding:6px 14px; border-radius:6px; font-size:14px;">Draft DRHP</span>
</div>
""",
        unsafe_allow_html=True,
    )
    st.caption(
        "Two LangGraph agents run in sequence: the Valuation Agent computes "
        "DCF/Comparables deterministically and narrates the result; its "
        "output feeds into the DRHP Agent's Section VII. Identical inputs "
        "are served from cache without re-running either agent."
    )


def render_overview_page(valuation_report: dict, cache_meta: dict, sections: dict):
    """
    Landing page: pipeline diagram + valuation snapshot + company snapshot
    + cache status. Valuation Snapshot is shown FIRST, ahead of the generic
    company metrics — the DCF-vs-comparables-vs-actual-price story is the
    sharpest, most differentiated thing in this project and deserves the
    first 10 seconds of attention, not buried below generic AUM/GNPA cards.
    """
    d = BHFL_DATA

    render_pipeline_diagram()
    st.divider()

    if valuation_report:
        st.subheader("Valuation Snapshot")

        position = valuation_report.get('issue_price_vs_range', '—')
        premium_pct = valuation_report.get('premium_to_blended_high_pct')

        if position == "above range" and premium_pct is not None:
            st.warning(
                f"⚠ **IPO premium vs model: +{premium_pct}%** — the actual issue "
                f"price sits {premium_pct}% above this model's DCF + Comparables "
                f"range upper bound."
            )
        elif position == "below range" and premium_pct is not None:
            st.info(
                f"**IPO discount vs model: {premium_pct}%** — the actual issue "
                f"price sits below this model's range."
            )

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("DCF Value / Share", f"₹{valuation_report.get('dcf_value_per_share', '—')}")
        with col2:
            low = valuation_report.get('comparables_range_low', '—')
            high = valuation_report.get('comparables_range_high', '—')
            st.metric("Comparables Range", f"₹{low} – ₹{high}")
        with col3:
            actual_lower = d["ipo_details"]["price_band"]["lower"]
            actual_upper = d["ipo_details"]["price_band"]["upper"]
            st.metric("Actual IPO Price", f"₹{actual_lower} – ₹{actual_upper}")
        st.divider()

    st.subheader("Company Snapshot")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("AUM", f"₹{d['portfolio']['aum_total_crore']:,} Cr")
        st.caption(f"CAGR {d['portfolio']['aum_cagr_fy22_fy24_pct']}% (FY22-24)")
    with col2:
        st.metric("GNPA", f"{d['asset_quality']['gnpa_pct']}%")
        st.caption("Lowest among large HFCs")
    with col3:
        st.metric("ROE (FY24)", f"{d['financials_pnl']['FY2024']['return_on_avg_equity']}%")
    with col4:
        st.metric("Issue Size", f"₹{d['ipo_details']['issue_structure']['total_issue_size_crore']:,} Cr")
        st.caption(f"₹{d['ipo_details']['price_band']['lower']}–₹{d['ipo_details']['price_band']['upper']}/share")

    st.divider()

    st.subheader("Cache Status")
    if cache_meta.get("hit"):
        st.success("CACHE HIT — this content was served with zero API tokens.")
    else:
        st.warning("No cache yet — generating will use the full LLM pipeline (~29 calls).")

    col1, col2, col3 = st.columns(3)
    with col1:
        gen_at = cache_meta.get("generated_at")
        st.caption(f"**Last Generated:** {gen_at if gen_at else '—'}")
    with col2:
        h = cache_meta.get("hash")
        st.caption(f"**Input Hash:** {h[:16] + '...' if h else '—'}")
    with col3:
        # "Sections Generated" — counts non-empty section entries out of 14.
        # Derived directly from session_state.sections rather than a separate
        # tracked field, since the dict already has exactly what we need.
        if sections:
            non_empty = sum(1 for v in sections.values() if v and v.strip())
            st.caption(f"**Sections Generated:** {non_empty}/{len(SECTION_LABELS)}")
        else:
            st.caption("**Sections Generated:** —")


def main():
    st.set_page_config(page_title="Agentic DRHP System", layout="wide")

    st.title("Agentic DRHP Generation System")
    st.caption("Case study: Bajaj Housing Finance Limited (IPO, 2024)")
    st.caption(
        "Multi-agent AI system (LangGraph + Groq) generating a Draft Red Herring "
        "Prospectus from structured company data. Academic POC — not a "
        "SEBI-registered document."
    )

    # ------------------------------------------------------------------
    # Initialize session state
    # ------------------------------------------------------------------
    if "final_drhp" not in st.session_state:
        st.session_state.final_drhp = None
        st.session_state.valuation_report = None
        st.session_state.sections = None
        st.session_state.from_cache = None
        st.session_state.generated_at = None

    # ------------------------------------------------------------------
    # API key check
    # ------------------------------------------------------------------
    if not os.environ.get("GROQ_API_KEY"):
        st.error(
            "GROQ_API_KEY is not set. Set it in your terminal before running "
            "Streamlit:\n\n"
            "Windows CMD: `set GROQ_API_KEY=your_key_here`\n\n"
            "Then restart: `streamlit run app.py`"
        )
        st.stop()

    # ------------------------------------------------------------------
    # Sidebar — navigation + generation controls
    # ------------------------------------------------------------------
    with st.sidebar:
        st.header("Navigation")

        cache_hit, cached_data, current_hash = check_cache(BHFL_DATA, VALUATION_ASSUMPTIONS)

        # Auto-load from cache on first page load, without using any tokens
        if cache_hit and st.session_state.final_drhp is None:
            st.session_state.final_drhp = cached_data["final_drhp"]
            st.session_state.valuation_report = cached_data.get("valuation_report")
            st.session_state.sections = cached_data.get("sections")
            st.session_state.generated_at = cached_data.get("generated_at")
            st.session_state.from_cache = True

        has_content = st.session_state.final_drhp is not None

        if has_content:
            if st.session_state.from_cache:
                st.success("Loaded from cache (no tokens used)")
            else:
                st.success("Freshly generated this session")
        else:
            st.info("No DRHP generated yet.")

        st.divider()

        if not has_content:
            if st.button("Generate DRHP", type="primary", use_container_width=True):
                progress_text = st.empty()
                with st.spinner("Running multi-agent pipeline (~2-3 minutes)..."):
                    final_drhp, valuation_report, sections, errors = run_full_pipeline(
                        progress_callback=lambda msg: progress_text.text(msg)
                    )
                if final_drhp:
                    save_cache(current_hash, final_drhp, valuation_report, sections=sections)
                    st.session_state.final_drhp = final_drhp
                    st.session_state.valuation_report = valuation_report
                    st.session_state.sections = sections
                    st.session_state.from_cache = False
                    st.rerun()
                else:
                    st.error("Generation failed — check errors.")
                    if errors:
                        with st.expander("Show errors"):
                            for e in errors:
                                st.text(e)

        if has_content:
            st.subheader("Sections")
            nav_choice = st.radio(
                "Jump to:",
                list(NAV_GROUPS.keys()),
                label_visibility="collapsed",
            )
        else:
            nav_choice = None

        st.divider()

        # ------------------------------------------------------------------
        # Force-regenerate: gated behind an expander + explicit warning.
        # Deliberately NOT a prominent one-click button — accidental clicks
        # during a demo would burn ~29 LLM calls of daily token quota.
        # ------------------------------------------------------------------
        with st.expander("⚙️ Advanced"):
            st.caption("**Cache Status**")
            st.text(f"Hit: {'Yes' if cache_hit else 'No'}")
            st.text(f"Hash: {current_hash[:16]}...")
            st.text(f"Generated: {st.session_state.generated_at or '—'}")

            st.divider()
            st.caption(
                "Regenerating re-runs the full multi-agent pipeline "
                "(~29 LLM calls). Only do this if you've changed company "
                "data or want fresh wording despite an unchanged cache."
            )
            confirm = st.checkbox("I understand this will use API tokens")
            if st.button("Force Regenerate", disabled=not confirm, use_container_width=True):
                progress_text = st.empty()
                with st.spinner("Regenerating from scratch..."):
                    final_drhp, valuation_report, sections, errors = run_full_pipeline(
                        progress_callback=lambda msg: progress_text.text(msg)
                    )
                if final_drhp:
                    save_cache(current_hash, final_drhp, valuation_report, sections=sections)
                    st.session_state.final_drhp = final_drhp
                    st.session_state.valuation_report = valuation_report
                    st.session_state.sections = sections
                    st.session_state.from_cache = False
                    st.session_state.generated_at = None  # refreshed on next cache read
                    st.rerun()
                else:
                    st.error("Regeneration failed — check errors below.")
                    if errors:
                        with st.expander("Show errors"):
                            for e in errors:
                                st.text(e)

            if st.button("Clear Cache", use_container_width=True):
                cleared = clear_cache()
                st.session_state.final_drhp = None
                st.session_state.valuation_report = None
                st.session_state.sections = None
                st.session_state.generated_at = None
                st.toast("Cache cleared." if cleared else "No cache to clear.")
                st.rerun()

    # ------------------------------------------------------------------
    # Main content area
    # ------------------------------------------------------------------
    if not has_content:
        st.markdown(
            "Click **Generate DRHP** in the sidebar to run the pipeline for "
            "the first time. After that, results are cached — reloading this "
            "page won't use any additional API tokens."
        )
        return

    cache_meta = {
        "hit": st.session_state.from_cache,
        "generated_at": st.session_state.generated_at,
        "hash": current_hash,
    }

    if nav_choice == "🏠 Executive Dashboard":
        render_overview_page(st.session_state.valuation_report, cache_meta, st.session_state.sections)

    elif nav_choice == "📊 Valuation":
        render_valuation_dashboard(st.session_state.valuation_report)
        st.divider()
        st.markdown("**Full Section VII Text**")
        if st.session_state.sections:
            st.markdown(st.session_state.sections.get("section_07_basis_price", "_Not available_"))

    elif nav_choice in NAV_GROUPS:
        # Generic group renderer: stack each member section with a header.
        # If old cache lacks per-section data, fall back to the full joined doc.
        section_keys = NAV_GROUPS[nav_choice]
        if st.session_state.sections:
            for key in section_keys:
                label = SECTION_LABELS.get(key, key)
                st.markdown(f"### {label}")
                st.markdown(st.session_state.sections.get(key, "_Section not available_"))
                st.divider()
        else:
            st.warning(
                "This DRHP was generated before per-section caching was added. "
                "Regenerate once to enable section-by-section navigation."
            )
            st.markdown(st.session_state.final_drhp)

    st.divider()
    st.download_button(
        "Download Full DRHP (.md)",
        data=st.session_state.final_drhp,
        file_name="bhfl_draft_drhp.md",
        mime="text/markdown",
    )


if __name__ == "__main__":
    main()