# =============================================================================
# VALUATION ENGINE — DETERMINISTIC FUNCTIONS
# File: agents/valuation_engine.py
#
# PRINCIPLE: The LLM never does math. Every number in this file is computed
# by Python. The Valuation Agent's LLM (built in Step 9) only narrates and
# interprets these pre-computed outputs — same pattern enforced throughout
# the DRHP Agent (e.g. P/BV, CAGRs, peer tables are all Python-calculated).
#
# TWO VALUATION METHODS:
#   1. DCF (Discounted Cash Flow) — via Cost of Equity / FCFE, not WACC/FCFF.
#      Rationale: BHFL is a financial services company (HFC). For banks and
#      NBFCs, the standard practitioner approach is to discount Free Cash 
#      Flow to Equity (FCFE) at the Cost of Equity, NOT to build a firm-level
#      WACC/FCFF model. This is because debt/borrowings for an HFC are the
#      raw material of the lending business (analogous to a bank's deposits),
#      not "leverage" in the traditional industrial-firm sense. Using WACC 
#      here would double-count the cost of funds that's already embedded in
#      the company's net interest margin.
#   2. Comparable Company Analysis — P/E and P/BV multiples applied to BHFL's
#      own EPS and Book Value, using the 5 real listed peers already in
#      company_data.py.
#
# COST OF EQUITY (CAPM):
#   Cost of Equity = Risk-Free Rate + Beta x Equity Risk Premium
# =============================================================================

from dataclasses import dataclass, field
from typing import Optional


# -----------------------------------------------------------------------------
# SIMPLIFIED CAPM ASSUMPTIONS — stated explicitly so they can be challenged/changed.
# This is intentionally a simplified CAPM, not a full production model. A real
# model would use regression-derived beta, live G-Sec yields, and a sourced
# ERP (e.g. Damodaran). For this POC, three sector-level assumptions are used
# and stated transparently below, which is the appropriate level of rigor for
# a student demonstration project rather than a production valuation system.
# These are reasonable, defensible inputs for an Indian AAA-rated HFC as of 2024.
# -----------------------------------------------------------------------------

CAPM_ASSUMPTIONS = {
    "risk_free_rate_pct": 7.0,       # 10-year India G-Sec yield, approx mid-2024
    "beta": 1.0,                     # NBFC/HFC sector beta — BHFL is large, stable,
                                      # AAA-rated, so close to sector average (0.9-1.1 range)
    "equity_risk_premium_pct": 6.5,  # India ERP, commonly used range 6-7%
    "rationale": (
        "Simplified CAPM framework. Risk-free rate based on 10-year India G-Sec yield. "
        "Beta of 1.0 reflects BHFL's position as a large, AAA-rated HFC with stability "
        "similar to the broader NBFC/HFC sector. Equity risk premium reflects standard "
        "estimates for the Indian equity market. These are sector-level POC assumptions, "
        "stated transparently rather than derived via regression — a production model "
        "would source live market data and a regression-based beta."
    ),
}


@dataclass
class DCFAssumptions:
    """All inputs to the DCF model, stated explicitly for transparency."""
    base_year_pat_crore: float                  # FY24 PAT — starting point for FCFE proxy
    growth_rates_pct: list                       # year-by-year growth assumptions, e.g. [30,20,15,10,5]
    terminal_growth_rate_pct: float = 5.0        # perpetuity growth after explicit forecast period
    cost_of_equity_pct: float = None             # computed via CAPM if not provided
    risk_free_rate_pct: float = CAPM_ASSUMPTIONS["risk_free_rate_pct"]
    beta: float = CAPM_ASSUMPTIONS["beta"]
    equity_risk_premium_pct: float = CAPM_ASSUMPTIONS["equity_risk_premium_pct"]
    shares_outstanding: float = None             # REQUIRED — pre-IPO shares, must be passed
                                                  # explicitly from company_data (no safe default
                                                  # across companies; omitting silently produces
                                                  # wrong per-share values rather than an error)


@dataclass
class DCFResult:
    cost_of_equity_pct: float
    projected_pat_by_year: list           # [(year, pat_crore), ...]
    discounted_pat_by_year: list          # [(year, discounted_value_crore), ...]
    terminal_value_crore: float
    discounted_terminal_value_crore: float
    sum_of_pv_explicit_period_crore: float
    total_equity_value_crore: float
    implied_value_per_share: float
    assumptions_used: dict


def calculate_cost_of_equity(risk_free_rate_pct: float, beta: float, equity_risk_premium_pct: float) -> float:
    """
    CAPM: Cost of Equity = Rf + Beta x ERP
    All inputs and output in percentage terms (e.g. 7.0 means 7.0%, not 0.07).
    """
    return round(risk_free_rate_pct + beta * equity_risk_premium_pct, 2)


def run_dcf_valuation(assumptions: DCFAssumptions) -> DCFResult:
    """
    Runs a Free-Cash-Flow-to-Equity (FCFE) style DCF using PAT as the proxy
    for distributable equity cash flow — standard simplification for
    financial services companies where PAT closely approximates FCFE
    (since capex and working capital changes are embedded in balance sheet
    growth, which is already captured via the loan book growth assumption).

    Args:
        assumptions: DCFAssumptions dataclass with all required inputs

    Returns:
        DCFResult with full year-by-year breakdown and final equity value
    """
    if not assumptions.shares_outstanding:
        raise ValueError(
            "DCFAssumptions.shares_outstanding is required and must be a "
            "positive number — pass it explicitly from company_data "
            "(e.g. company_data['ipo_details']['issue_structure']['pre_ipo_shares'])."
        )

    # Step 1: Cost of equity via CAPM (or use provided override)
    if assumptions.cost_of_equity_pct is not None:
        cost_of_equity = assumptions.cost_of_equity_pct
    else:
        cost_of_equity = calculate_cost_of_equity(
            assumptions.risk_free_rate_pct,
            assumptions.beta,
            assumptions.equity_risk_premium_pct,
        )

    discount_rate = cost_of_equity / 100.0

    # Step 2: Project PAT forward using the declining growth schedule
    projected_pat = []
    current_pat = assumptions.base_year_pat_crore
    for year_idx, growth_pct in enumerate(assumptions.growth_rates_pct, start=1):
        current_pat = current_pat * (1 + growth_pct / 100.0)
        projected_pat.append((year_idx, round(current_pat, 2)))

    # Step 3: Discount each year's projected PAT back to present value
    discounted_pat = []
    sum_of_pv = 0.0
    for year_idx, pat_value in projected_pat:
        pv = pat_value / ((1 + discount_rate) ** year_idx)
        discounted_pat.append((year_idx, round(pv, 2)))
        sum_of_pv += pv

    # Step 4: Terminal value via Gordon Growth Model at end of explicit period
    final_year_pat = projected_pat[-1][1]
    terminal_growth = assumptions.terminal_growth_rate_pct / 100.0
    terminal_value = (final_year_pat * (1 + terminal_growth)) / (discount_rate - terminal_growth)
    n_years = len(assumptions.growth_rates_pct)
    discounted_terminal_value = terminal_value / ((1 + discount_rate) ** n_years)

    # Step 5: Total equity value = PV of explicit period + PV of terminal value
    total_equity_value = sum_of_pv + discounted_terminal_value

    # Step 6: Per-share value (equity value is in Crore; convert to ₹ per share)
    implied_value_per_share = (total_equity_value * 1e7) / assumptions.shares_outstanding

    return DCFResult(
        cost_of_equity_pct=cost_of_equity,
        projected_pat_by_year=projected_pat,
        discounted_pat_by_year=discounted_pat,
        terminal_value_crore=round(terminal_value, 2),
        discounted_terminal_value_crore=round(discounted_terminal_value, 2),
        sum_of_pv_explicit_period_crore=round(sum_of_pv, 2),
        total_equity_value_crore=round(total_equity_value, 2),
        implied_value_per_share=round(implied_value_per_share, 2),
        assumptions_used={
            "base_year_pat_crore": assumptions.base_year_pat_crore,
            "growth_rates_pct": assumptions.growth_rates_pct,
            "terminal_growth_rate_pct": assumptions.terminal_growth_rate_pct,
            "cost_of_equity_pct": cost_of_equity,
            "risk_free_rate_pct": assumptions.risk_free_rate_pct,
            "beta": assumptions.beta,
            "equity_risk_premium_pct": assumptions.equity_risk_premium_pct,
            "shares_outstanding": assumptions.shares_outstanding,
        },
    )


# =============================================================================
# COMPARABLE COMPANY ANALYSIS
# =============================================================================

@dataclass
class ComparablesResult:
    peer_pe_median: float
    peer_pe_mean: float
    peer_pbv_median: float
    peer_pbv_mean: float
    implied_value_pe_median: float
    implied_value_pe_mean: float
    implied_value_pbv_median: float
    implied_value_pbv_mean: float
    valuation_range_low: float
    valuation_range_high: float
    peer_table: list


def _median(values: list) -> float:
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2 == 0:
        return (s[mid - 1] + s[mid]) / 2
    return s[mid]


def run_comparable_analysis(
    peer_comparables: dict,
    bhfl_eps: float,
    bhfl_book_value_per_share: float,
) -> ComparablesResult:
    """
    Applies peer P/E and P/BV multiples to BHFL's own EPS and Book Value
    to derive an implied share price range.

    Args:
        peer_comparables: the 'peer_comparables' dict from company_data.py
        bhfl_eps: BHFL's FY24 basic EPS (₹)
        bhfl_book_value_per_share: BHFL's book value per share (₹)

    Returns:
        ComparablesResult with implied valuations under each method
    """
    peers = peer_comparables["peers"]

    pe_values = [p["pe_ratio"] for p in peers]
    pbv_values = [p["p_bv"] for p in peers]

    pe_median = round(_median(pe_values), 2)
    pe_mean = round(sum(pe_values) / len(pe_values), 2)
    pbv_median = round(_median(pbv_values), 2)
    pbv_mean = round(sum(pbv_values) / len(pbv_values), 2)

    implied_value_pe_median = round(bhfl_eps * pe_median, 2)
    implied_value_pe_mean = round(bhfl_eps * pe_mean, 2)
    implied_value_pbv_median = round(bhfl_book_value_per_share * pbv_median, 2)
    implied_value_pbv_mean = round(bhfl_book_value_per_share * pbv_mean, 2)

    all_implied = [implied_value_pe_median, implied_value_pe_mean,
                   implied_value_pbv_median, implied_value_pbv_mean]

    peer_table = [
        {
            "name": p["name"],
            "pe_ratio": p["pe_ratio"],
            "p_bv": p["p_bv"],
            "roe_pct": p["roe_pct"],
            "gnpa_pct": p["gnpa_pct"],
        }
        for p in peers
    ]

    return ComparablesResult(
        peer_pe_median=pe_median,
        peer_pe_mean=pe_mean,
        peer_pbv_median=pbv_median,
        peer_pbv_mean=pbv_mean,
        implied_value_pe_median=implied_value_pe_median,
        implied_value_pe_mean=implied_value_pe_mean,
        implied_value_pbv_median=implied_value_pbv_median,
        implied_value_pbv_mean=implied_value_pbv_mean,
        valuation_range_low=round(min(all_implied), 2),
        valuation_range_high=round(max(all_implied), 2),
        peer_table=peer_table,
    )


# =============================================================================
# COMBINED VALUATION SUMMARY
# Blends DCF + Comparables into a single reference range, and checks where
# the actual IPO issue price falls relative to that range.
# =============================================================================

@dataclass
class ValuationSummary:
    dcf_value_per_share: float
    comparables_range_low: float
    comparables_range_high: float
    blended_range_low: float
    blended_range_high: float
    actual_issue_price_lower: float
    actual_issue_price_upper: float
    issue_price_vs_range: str   # "within range" | "above range" | "below range"
    premium_to_blended_high_pct: float  # % premium of actual upper price vs blended_range_high
                                          # (negative if actual price is below the range)


def build_valuation_summary(
    dcf_result: DCFResult,
    comparables_result: ComparablesResult,
    actual_price_lower: float,
    actual_price_upper: float,
) -> ValuationSummary:
    """
    Combines DCF and Comparables into one blended range, and classifies
    where the actual IPO price band sits relative to the model's output.
    This classification is computed in Python — the LLM only narrates it.
    """
    all_values = [
        dcf_result.implied_value_per_share,
        comparables_result.valuation_range_low,
        comparables_result.valuation_range_high,
    ]
    blended_low = round(min(all_values), 2)
    blended_high = round(max(all_values), 2)

    if actual_price_upper < blended_low:
        position = "below range"
    elif actual_price_lower > blended_high:
        position = "above range"
    else:
        position = "within range"

    # Premium of actual upper price over the blended range's high end.
    # Positive = actual price is above the model range by this %.
    # Negative = actual price is below the model range by this %.
    premium_pct = round(((actual_price_upper - blended_high) / blended_high) * 100, 1)

    return ValuationSummary(
        dcf_value_per_share=dcf_result.implied_value_per_share,
        comparables_range_low=comparables_result.valuation_range_low,
        comparables_range_high=comparables_result.valuation_range_high,
        blended_range_low=blended_low,
        blended_range_high=blended_high,
        actual_issue_price_lower=actual_price_lower,
        actual_issue_price_upper=actual_price_upper,
        issue_price_vs_range=position,
        premium_to_blended_high_pct=premium_pct,
    )


# =============================================================================
# SELF-TEST — run with: python agents/valuation_engine.py
# =============================================================================

if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
    from data.company_data import BHFL_DATA

    print("=" * 60)
    print("VALUATION ENGINE SELF-TEST")
    print("=" * 60)

    d = BHFL_DATA
    pat_fy24 = d["financials_pnl"]["FY2024"]["profit_after_tax"]
    eps_fy24 = d["financials_pnl"]["FY2024"]["eps_basic"]
    net_worth_fy24 = d["financials_balance_sheet"]["FY2024"]["net_worth"]
    shares_pre_ipo = d["ipo_details"]["issue_structure"]["pre_ipo_shares"]

    # POST-MONEY book value per share — this is the correct convention for
    # "Basis for Issue Price" since the IPO itself adds fresh equity capital.
    # Real brokerages (e.g. Deven Choksey Research, at BHFL's actual IPO)
    # used post-money book value, not pre-money, when computing P/BV at issue.
    fresh_issue_crore = d["ipo_details"]["issue_structure"]["fresh_issue_crore"]
    price_upper = d["ipo_details"]["price_band"]["upper"]
    new_shares = (fresh_issue_crore * 1e7) / price_upper
    shares_post_ipo = shares_pre_ipo + new_shares
    net_worth_post_money = net_worth_fy24 + fresh_issue_crore
    bv_per_share = (net_worth_post_money * 1e7) / shares_post_ipo

    print(f"\nInputs: FY24 PAT=₹{pat_fy24}Cr, EPS=₹{eps_fy24}, Post-money BV/share=₹{bv_per_share:.2f}")
    print(f"(Post-money convention: pre-IPO net worth + fresh issue proceeds, "
          f"divided by post-IPO share count — matches real brokerage methodology)")

    # --- DCF ---
    print("\n--- DCF VALUATION ---")
    assumptions = DCFAssumptions(
        base_year_pat_crore=pat_fy24,
        growth_rates_pct=[30, 20, 15, 10, 5],
        terminal_growth_rate_pct=4.0,
        shares_outstanding=shares_pre_ipo,
    )
    dcf = run_dcf_valuation(assumptions)
    print(f"Cost of Equity (CAPM): {dcf.cost_of_equity_pct}%")
    print(f"Projected PAT by year: {dcf.projected_pat_by_year}")
    print(f"Sum of PV (explicit period): ₹{dcf.sum_of_pv_explicit_period_crore:,} Cr")
    print(f"Terminal Value: ₹{dcf.terminal_value_crore:,} Cr")
    print(f"Discounted Terminal Value: ₹{dcf.discounted_terminal_value_crore:,} Cr")
    print(f"Total Equity Value: ₹{dcf.total_equity_value_crore:,} Cr")
    print(f"Implied Value per Share: ₹{dcf.implied_value_per_share}")

    # --- Comparables ---
    print("\n--- COMPARABLE COMPANY ANALYSIS ---")
    comps = run_comparable_analysis(d["peer_comparables"], eps_fy24, bv_per_share)
    print(f"Peer P/E median: {comps.peer_pe_median}x, mean: {comps.peer_pe_mean}x")
    print(f"Peer P/BV median: {comps.peer_pbv_median}x, mean: {comps.peer_pbv_mean}x")
    print(f"Implied value (P/E median): ₹{comps.implied_value_pe_median}")
    print(f"Implied value (P/E mean): ₹{comps.implied_value_pe_mean}")
    print(f"Implied value (P/BV median): ₹{comps.implied_value_pbv_median}")
    print(f"Implied value (P/BV mean): ₹{comps.implied_value_pbv_mean}")
    print(f"Comparables range: ₹{comps.valuation_range_low} - ₹{comps.valuation_range_high}")

    # --- Combined Summary ---
    print("\n--- COMBINED VALUATION SUMMARY ---")
    summary = build_valuation_summary(
        dcf, comps,
        actual_price_lower=d["ipo_details"]["price_band"]["lower"],
        actual_price_upper=d["ipo_details"]["price_band"]["upper"],
    )
    print(f"DCF value/share: ₹{summary.dcf_value_per_share}")
    print(f"Comparables range: ₹{summary.comparables_range_low} - ₹{summary.comparables_range_high}")
    print(f"Blended range: ₹{summary.blended_range_low} - ₹{summary.blended_range_high}")
    print(f"Actual IPO price band: ₹{summary.actual_issue_price_lower} - ₹{summary.actual_issue_price_upper}")
    print(f"Issue price vs model range: {summary.issue_price_vs_range.upper()}")

    print("\n" + "=" * 60)
    print("Self-test complete.")