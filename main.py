# =============================================================================
# MAIN ENTRY POINT
# File: main.py
#
# HOW TO RUN:
#   1. Set your Groq API key:
#        export GROQ_API_KEY=your_key_here       (Mac/Linux)
#        set GROQ_API_KEY=your_key_here          (Windows)
#
#   2. Install dependencies:
#        pip install langgraph langchain-groq
#
#   3. Run:
#        python main.py
#
# OUTPUT:
#   - Prints progress as each section is generated
#   - Saves the full draft DRHP as: output/bhfl_draft_drhp.md
# =============================================================================

import os
import sys
import time

# Add project root to path so all internal imports work
sys.path.append(os.path.dirname(__file__))

from data.company_data import BHFL_DATA
from graph.workflow import (
    build_drhp_graph, build_initial_state,
    build_valuation_graph, build_valuation_initial_state,
)
from cache_utils import check_cache, save_cache

# Valuation assumptions that affect output but live outside company_data.py —
# included in the cache hash so changing these also invalidates the cache.
VALUATION_ASSUMPTIONS = {
    "growth_rates_pct": [30, 20, 15, 10, 5],
    "terminal_growth_rate_pct": 4.0,
}


def main():
    print("=" * 60)
    print("  BHFL DRHP GENERATION AGENT")
    print("  Bajaj Housing Finance Limited — Draft Red Herring Prospectus")
    print("=" * 60)
    print()

    # ------------------------------------------------------------------
    # 1. Check for API key before doing anything
    # ------------------------------------------------------------------
    if not os.environ.get("GROQ_API_KEY"):
        print("ERROR: GROQ_API_KEY is not set.")
        print("Mac/Linux:  export GROQ_API_KEY=your_key_here")
        print("Windows CMD: set GROQ_API_KEY=your_key_here")
        print("PowerShell: $env:GROQ_API_KEY='your_key_here'")
        sys.exit(1)

    # ------------------------------------------------------------------
    # 1.5. Check cache BEFORE making any LLM calls.
    #      --force on the command line bypasses the cache and regenerates.
    # ------------------------------------------------------------------
    force_regenerate = "--force" in sys.argv

    cache_hit, cached_data, current_hash = check_cache(BHFL_DATA, VALUATION_ASSUMPTIONS)

    if cache_hit and not force_regenerate:
        print("CACHE HIT — inputs unchanged since last run. Skipping LLM pipeline.")
        print(f"(Input hash: {current_hash[:16]}...)")
        print("Run with --force to regenerate anyway: python main.py --force\n")

        final_drhp = cached_data["final_drhp"]
        valuation_report = cached_data.get("valuation_report")

        output_dir = os.path.join(os.path.dirname(__file__), "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "bhfl_draft_drhp.md")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(final_drhp)

        print(f"Draft DRHP (from cache) saved to: {output_path}")
        print(f"File size: {len(final_drhp):,} characters")
        if valuation_report:
            print(f"\nDCF value/share: ₹{valuation_report.get('dcf_value_per_share')}")
            print(f"Comparables range: ₹{valuation_report.get('comparables_range_low')} - ₹{valuation_report.get('comparables_range_high')}")
        print("\nDone. (No tokens used — served from cache.)")
        return

    if force_regenerate:
        print("--force flag detected: bypassing cache, regenerating from scratch.\n")
    else:
        print("No valid cache found — running full pipeline.\n")

    # ------------------------------------------------------------------
    # 2. Build and run the Valuation Agent FIRST
    #    Its output (valuation_report) feeds into the DRHP Agent's
    #    Section VII (Basis for Issue Price).
    # ------------------------------------------------------------------
    print("Building Valuation Agent graph...")
    valuation_app = build_valuation_graph()
    print("Valuation graph compiled.\n")

    print("Running Valuation Agent (DCF + Comparables + narrative)...\n")
    val_start_time = time.time()

    valuation_initial_state = build_valuation_initial_state(company_data=BHFL_DATA)
    valuation_final_state = valuation_app.invoke(valuation_initial_state)

    val_elapsed = time.time() - val_start_time
    print(f"Valuation Agent complete in {val_elapsed:.1f} seconds.")

    valuation_errors = valuation_final_state.get("errors", [])
    if valuation_errors:
        print(f"Valuation Agent errors ({len(valuation_errors)}):")
        for err in valuation_errors:
            print(f"  - {err}")
    else:
        print("Valuation Agent: no errors.")

    valuation_report = valuation_final_state.get("valuation_report")
    if valuation_report:
        print(f"\nDCF value/share: ₹{valuation_report.get('dcf_value_per_share')}")
        print(f"Comparables range: ₹{valuation_report.get('comparables_range_low')} - ₹{valuation_report.get('comparables_range_high')}")
        print(f"Issue price vs model range: {valuation_report.get('issue_price_vs_range')}")
    else:
        print("\nWARNING: Valuation Agent produced no report. DRHP Section VII will use placeholders.")
    print()

    # ------------------------------------------------------------------
    # 3. Build the DRHP LangGraph
    # ------------------------------------------------------------------
    print("Building DRHP LangGraph workflow...")
    app = build_drhp_graph()
    print("Graph compiled successfully.\n")

    # ------------------------------------------------------------------
    # 4. Build initial state — valuation_report now flows in from Step 2
    # ------------------------------------------------------------------
    initial_state = build_initial_state(
        company_data=BHFL_DATA,
        valuation_report=valuation_report,
    )

    # ------------------------------------------------------------------
    # 5. Run the DRHP graph
    #    app.invoke() runs all nodes in order and returns the final state
    # ------------------------------------------------------------------
    print("Starting DRHP generation...\n")
    start_time = time.time()

    final_state = app.invoke(initial_state)

    elapsed = time.time() - start_time
    print(f"\nDRHP generation complete in {elapsed:.1f} seconds.")
    print(f"Total pipeline time (Valuation + DRHP): {val_elapsed + elapsed:.1f} seconds.")

    # ------------------------------------------------------------------
    # 6. Report results
    # ------------------------------------------------------------------
    completed = final_state.get("sections_completed", [])
    errors = final_state.get("errors", [])

    print(f"\nSections generated: {len(completed)} / 14")
    if errors:
        print(f"Errors ({len(errors)}):")
        for err in errors:
            print(f"  - {err}")
    else:
        print("No errors.")

    # ------------------------------------------------------------------
    # 7. Save output
    # ------------------------------------------------------------------
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "bhfl_draft_drhp.md")

    final_drhp = final_state.get("final_drhp", "")
    if final_drhp:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(final_drhp)
        print(f"\nDraft DRHP saved to: {output_path}")
        print(f"File size: {len(final_drhp):,} characters")

        # ------------------------------------------------------------------
        # 7.5. Save to cache so the next identical run can skip the LLM
        #      pipeline entirely. Only cache successful, non-empty output.
        #      Individual sections are also saved (not just the joined
        #      final_drhp string) so the Streamlit UI can navigate per-section
        #      without fragile splitting on the "---" separator.
        # ------------------------------------------------------------------
        section_keys = [
            "section_01_cover", "section_02_risk_factors", "section_03_introduction",
            "section_04_general_info", "section_05_capital", "section_06_objects",
            "section_07_basis_price", "section_08_industry", "section_09_business",
            "section_10_mda", "section_11_regulations", "section_12_management",
            "section_13_financials", "section_14_litigation",
        ]
        sections = {key: final_state.get(key, "") for key in section_keys}

        save_cache(current_hash, final_drhp, valuation_report, sections=sections)
        print(f"Cached for future runs (hash: {current_hash[:16]}...).")
    else:
        print("\nWARNING: final_drhp is empty. Check errors above.")

    print("\nDone.")


if __name__ == "__main__":
    main()