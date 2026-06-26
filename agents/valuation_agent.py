# =============================================================================
# VALUATION AGENT
# File: agents/valuation_agent.py
#
# ROLE: Second agent in the multi-agent system. Calls the deterministic
# valuation_engine.py functions (DCF, Comparables, Combined Summary), then
# uses Groq to write the narrative AROUND those pre-computed numbers.
#
# SAME PRINCIPLE AS THE DRHP AGENT: the LLM never does math. Every number
# in the output comes from valuation_engine.py. The LLM's job is purely to
# explain, contextualize, and write in DRHP-appropriate prose.
#
# OUTPUT: a `valuation_report` dict, structured to slot directly into
# Section VII (Basis for Issue Price) of the DRHP Agent via shared
# LangGraph state — this is the join point between the two agents.
# =============================================================================

import os
import sys
from typing import TypedDict, Optional
from langchain_groq import ChatGroq

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

# NOTE: no top-level company-data import here by design — same reasoning
# as drhp_agent.py. Every node reads via state["company_data"].
from agents.valuation_engine import (
    DCFAssumptions,
    run_dcf_valuation,
    run_comparable_analysis,
    build_valuation_summary,
    CAPM_ASSUMPTIONS,
)

# Reuse the same LLM setup and base prompt conventions as the DRHP Agent
from agents.drhp_agent import get_llm, BASE_SYSTEM_PROMPT, clean_llm_output, call_llm


# =============================================================================
# STATE DEFINITION
# This is the "MCP-style message schema" mentioned in the roadmap — a
# structured Python dict (not raw JSON) that the Valuation Agent produces
# and the DRHP Agent consumes via shared LangGraph state.
# =============================================================================

class ValuationState(TypedDict):
    company_data: dict

    # Deterministic outputs (Python dataclasses, not LLM-generated)
    dcf_result: Optional[object]
    comparables_result: Optional[object]
    valuation_summary: Optional[object]

    # LLM-narrated text, written around the deterministic numbers above
    dcf_narrative: Optional[str]
    comparables_narrative: Optional[str]
    qualitative_factors_narrative: Optional[str]
    price_band_justification_narrative: Optional[str]

    # Final structured output — this is what gets passed to the DRHP Agent
    valuation_report: Optional[dict]

    errors: list


# =============================================================================
# NODE 1 — RUN DCF (deterministic, no LLM)
# =============================================================================

def node_run_dcf(state: ValuationState) -> dict:
    print("[Valuation Node 1] Running DCF calculation...")
    d = state["company_data"]

    pat_fy24 = d["financials_pnl"]["FY2024"]["profit_after_tax"]
    pre_ipo_shares = d["ipo_details"]["issue_structure"]["pre_ipo_shares"]
    assumptions = DCFAssumptions(
        base_year_pat_crore=pat_fy24,
        growth_rates_pct=[30, 20, 15, 10, 5],
        terminal_growth_rate_pct=4.0,
        shares_outstanding=pre_ipo_shares,
    )
    dcf_result = run_dcf_valuation(assumptions)

    return {"dcf_result": dcf_result}


# =============================================================================
# NODE 2 — RUN COMPARABLES (deterministic, no LLM)
# =============================================================================

def node_run_comparables(state: ValuationState) -> dict:
    print("[Valuation Node 2] Running Comparable Company Analysis...")
    d = state["company_data"]

    eps_fy24 = d["financials_pnl"]["FY2024"]["eps_basic"]
    net_worth_fy24 = d["financials_balance_sheet"]["FY2024"]["net_worth"]
    fresh_issue_crore = d["ipo_details"]["issue_structure"]["fresh_issue_crore"]
    price_upper = d["ipo_details"]["price_band"]["upper"]

    # Post-money book value — matches real brokerage methodology for this IPO
    shares_pre_ipo = d["ipo_details"]["issue_structure"]["pre_ipo_shares"]
    new_shares = (fresh_issue_crore * 1e7) / price_upper
    shares_post_ipo = shares_pre_ipo + new_shares
    net_worth_post_money = net_worth_fy24 + fresh_issue_crore
    bv_per_share = (net_worth_post_money * 1e7) / shares_post_ipo

    comparables_result = run_comparable_analysis(
        peer_comparables=d["peer_comparables"],
        bhfl_eps=eps_fy24,
        bhfl_book_value_per_share=bv_per_share,
    )

    return {"comparables_result": comparables_result}


# =============================================================================
# NODE 3 — BUILD COMBINED SUMMARY (deterministic, no LLM)
# =============================================================================

def node_build_summary(state: ValuationState) -> dict:
    print("[Valuation Node 3] Building combined valuation summary...")
    d = state["company_data"]

    summary = build_valuation_summary(
        dcf_result=state["dcf_result"],
        comparables_result=state["comparables_result"],
        actual_price_lower=d["ipo_details"]["price_band"]["lower"],
        actual_price_upper=d["ipo_details"]["price_band"]["upper"],
    )

    return {"valuation_summary": summary}


# =============================================================================
# NODE 4 — NARRATE DCF (LLM writes prose around pre-computed numbers)
# =============================================================================

def node_narrate_dcf(state: ValuationState) -> dict:
    print("[Valuation Node 4] Generating DCF narrative...")
    errors = state.get("errors", [])
    dcf = state["dcf_result"]

    prompt = f"""
Write a DCF (Discounted Cash Flow) methodology and results paragraph for a DRHP 
Basis for Issue Price section. Use ONLY these pre-computed figures — do not 
recalculate or alter any number:

Methodology: Free Cash Flow to Equity (FCFE) using PAT as proxy, discounted at 
Cost of Equity (simplified CAPM, not full WACC — appropriate for an HFC where 
borrowings are the core lending raw material rather than financial leverage).
Cost of Equity: {dcf.cost_of_equity_pct}% (Risk-free {CAPM_ASSUMPTIONS['risk_free_rate_pct']}% + 
Beta {CAPM_ASSUMPTIONS['beta']} x ERP {CAPM_ASSUMPTIONS['equity_risk_premium_pct']}%)
Growth assumptions: 30% / 20% / 15% / 10% / 5% over 5 years, declining toward a 
{dcf.assumptions_used['terminal_growth_rate_pct']}% terminal growth rate.
Sum of PV of explicit forecast period: ₹{dcf.sum_of_pv_explicit_period_crore:,} Crore
Terminal Value (undiscounted): ₹{dcf.terminal_value_crore:,} Crore
PV of Terminal Value: ₹{dcf.discounted_terminal_value_crore:,} Crore
Total Equity Value: ₹{dcf.total_equity_value_crore:,} Crore
Implied Value per Share: ₹{dcf.implied_value_per_share}

State clearly that the CAPM inputs are simplified, sector-level assumptions 
appropriate for a POC, not regression-derived. 5-6 sentences. Output body 
paragraphs only. No heading.
"""
    try:
        narrative = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, prompt))
    except Exception as e:
        narrative = (
            f"A DCF analysis using Free Cash Flow to Equity, discounted at a "
            f"Cost of Equity of {dcf.cost_of_equity_pct}%, implies a value per "
            f"share of ₹{dcf.implied_value_per_share}."
        )
        errors.append(f"Valuation Node 4 - DCF narrative LLM failed: {str(e)}")

    return {"dcf_narrative": narrative, "errors": errors}


# =============================================================================
# NODE 5 — NARRATE COMPARABLES (LLM writes prose around pre-computed numbers)
# =============================================================================

def node_narrate_comparables(state: ValuationState) -> dict:
    print("[Valuation Node 5] Generating Comparables narrative...")
    errors = state.get("errors", [])
    comps = state["comparables_result"]
    d = state["company_data"]

    peer_names = ", ".join(p["name"] for p in comps.peer_table)

    prompt = f"""
Write a Comparable Company Analysis paragraph for a DRHP Basis for Issue Price 
section. Use ONLY these pre-computed figures — do not recalculate any number:

Peers used: {peer_names}
Peer P/E — median: {comps.peer_pe_median}x, mean: {comps.peer_pe_mean}x
Peer P/BV — median: {comps.peer_pbv_median}x, mean: {comps.peer_pbv_mean}x
Implied value applying peer P/E median to BHFL EPS: ₹{comps.implied_value_pe_median}
Implied value applying peer P/E mean to BHFL EPS: ₹{comps.implied_value_pe_mean}
Implied value applying peer P/BV median to BHFL book value: ₹{comps.implied_value_pbv_median}
Implied value applying peer P/BV mean to BHFL book value: ₹{comps.implied_value_pbv_mean}
Resulting comparables range: ₹{comps.valuation_range_low} - ₹{comps.valuation_range_high}

5-6 sentences. Output body paragraphs only. No heading.
"""
    try:
        narrative = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, prompt))
    except Exception as e:
        narrative = (
            f"Applying peer P/E and P/BV multiples to BHFL's own EPS and book "
            f"value implies a valuation range of ₹{comps.valuation_range_low} "
            f"to ₹{comps.valuation_range_high} per share."
        )
        errors.append(f"Valuation Node 5 - Comparables narrative LLM failed: {str(e)}")

    return {"comparables_narrative": narrative, "errors": errors}


# =============================================================================
# NODE 6 — NARRATE PRICE BAND JUSTIFICATION
# This is the most sensitive node: our model says fair value is ₹31-56,
# but BHFL actually IPO'd at ₹66-70 — a real, well-documented premium.
# The LLM must explain this honestly, not paper over it.
# =============================================================================

def node_narrate_price_band(state: ValuationState) -> dict:
    print("[Valuation Node 6] Generating price band justification...")
    errors = state.get("errors", [])
    summary = state["valuation_summary"]
    d = state["company_data"]

    prompt = f"""
Write a "Recommended Price Band Justification" paragraph for a DRHP Basis for 
Issue Price section. Use ONLY these pre-computed figures — do not calculate 
or derive any percentage yourself, use the premium figure given below exactly:

Blended model valuation range (DCF + Comparables): ₹{summary.blended_range_low} - ₹{summary.blended_range_high} per share
Actual IPO price band: ₹{summary.actual_issue_price_lower} - ₹{summary.actual_issue_price_upper} per share
Model classification: actual price band is {summary.issue_price_vs_range.upper()} the model's blended range
Premium of actual upper price band over the blended range's upper end: {summary.premium_to_blended_high_pct}%

The actual price band is ABOVE the model's pure DCF/Comparables range. Explain 
this gap honestly, using the {summary.premium_to_blended_high_pct}% premium figure 
exactly as given — do not recompute it. 

A separate "Qualitative Factors" paragraph elsewhere in this document already 
covers asset quality, credit ratings, parentage, and growth metrics in detail — 
do NOT repeat those facts or figures here. Instead, simply attribute the premium 
to "the qualitative factors discussed above" in one brief clause, and spend the 
rest of the paragraph on what the gap means for an investor reading this 
section: that pure quantitative methods alone would not have justified this 
price, and the premium reflects factors not captured by DCF or peer multiples.

This is an intellectually honest acknowledgment, mirroring how real analysts 
discussed this IPO's pricing. Do not hide or minimize the gap. 
4-5 sentences. Output body paragraphs only. No heading.
"""
    try:
        narrative = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, prompt))
    except Exception as e:
        narrative = (
            f"The model's blended valuation range of ₹{summary.blended_range_low}-"
            f"₹{summary.blended_range_high} per share sits below the actual issue "
            f"price band of ₹{summary.actual_issue_price_lower}-₹{summary.actual_issue_price_upper}. "
            f"This premium reflects qualitative factors including credit rating, "
            f"parentage, and asset quality not fully captured in pure multiple-based methods."
        )
        errors.append(f"Valuation Node 6 - Price band narrative LLM failed: {str(e)}")

    return {"price_band_justification_narrative": narrative, "errors": errors}


# =============================================================================
# NODE 7 — NARRATE QUALITATIVE FACTORS (for the existing qualitative_factors
# placeholder slot in Section VII — kept separate from price band justification
# since the DRHP template has two distinct slots)
# =============================================================================

def node_narrate_qualitative(state: ValuationState) -> dict:
    print("[Valuation Node 7] Generating qualitative factors narrative...")
    errors = state.get("errors", [])
    d = state["company_data"]

    prompt = f"""
Write a qualitative factors paragraph supporting the IPO issue price, for a 
DRHP Basis for Issue Price section. Use ONLY these facts:

AUM: ₹{d['portfolio']['aum_total_crore']:,} Crore, CAGR {d['portfolio']['aum_cagr_fy22_fy24_pct']}% (FY22-24)
GNPA: {d['asset_quality']['gnpa_pct']}%, lowest among large HFCs per public disclosures
Credit Rating: {d['company_profile']['credit_ratings']['long_term']}
ROE (FY24): {d['financials_pnl']['FY2024']['return_on_avg_equity']}%
PAT CAGR (FY22-24): {d['derived']['pat_cagr_fy22_fy24_pct']}%
Parent: {d['company_profile']['parent_company']}

Do not use the words 'robust', 'strong', or 'impressive'.
4-5 sentences. Output body paragraphs only. No heading.
"""
    try:
        narrative = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, prompt))
    except Exception as e:
        narrative = (
            f"GNPA of {d['asset_quality']['gnpa_pct']}% and ROE of "
            f"{d['financials_pnl']['FY2024']['return_on_avg_equity']}% support the issue price."
        )
        errors.append(f"Valuation Node 7 - Qualitative narrative LLM failed: {str(e)}")

    return {"qualitative_factors_narrative": narrative, "errors": errors}


# =============================================================================
# NODE FINAL — ASSEMBLE VALUATION REPORT
# Packages everything into the structured dict that the DRHP Agent's
# node_basis_for_price (Section VII) consumes via shared LangGraph state.
# =============================================================================

def node_assemble_valuation_report(state: ValuationState) -> dict:
    print("[Valuation Node Final] Assembling valuation report...")
    dcf = state["dcf_result"]
    comps = state["comparables_result"]
    summary = state["valuation_summary"]

    valuation_report = {
        # Narrative text — matches the keys node_basis_for_price expects
        "valuation_summary": (
            state.get("dcf_narrative", "") + "\n\n" +
            state.get("comparables_narrative", "")
        ),
        "price_band_justification": state.get("price_band_justification_narrative", ""),
        "qualitative_factors": state.get("qualitative_factors_narrative", ""),

        # Raw numbers, kept available in case the DRHP Agent wants them directly
        "dcf_value_per_share": dcf.implied_value_per_share,
        "dcf_cost_of_equity_pct": dcf.cost_of_equity_pct,
        "comparables_range_low": comps.valuation_range_low,
        "comparables_range_high": comps.valuation_range_high,
        "blended_range_low": summary.blended_range_low,
        "blended_range_high": summary.blended_range_high,
        "issue_price_vs_range": summary.issue_price_vs_range,
        "premium_to_blended_high_pct": summary.premium_to_blended_high_pct,
    }

    return {
        "valuation_report": valuation_report,
        "errors": state.get("errors", []),
    }