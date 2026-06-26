# =============================================================================
# TEST SCRIPT — Valuation Agent only
# File: test_valuation_agent.py (place in project root)
#
# Run this BEFORE wiring the Valuation Agent into main.py, to verify it
# works standalone and produces sensible narrated output.
#
# USAGE:
#   set GROQ_API_KEY=your_key_here
#   python test_valuation_agent.py
# =============================================================================

import os
import sys
import time

sys.path.append(os.path.dirname(__file__))

from data.company_data import BHFL_DATA
from graph.workflow import build_valuation_graph, build_valuation_initial_state


def main():
    print("=" * 60)
    print("  VALUATION AGENT — STANDALONE TEST")
    print("=" * 60)
    print()

    if not os.environ.get("GROQ_API_KEY"):
        print("ERROR: GROQ_API_KEY is not set.")
        print("Windows CMD: set GROQ_API_KEY=your_key_here")
        sys.exit(1)

    print("Building Valuation Agent graph...")
    app = build_valuation_graph()
    print("Graph compiled.\n")

    initial_state = build_valuation_initial_state(BHFL_DATA)

    print("Running valuation pipeline...\n")
    start = time.time()
    final_state = app.invoke(initial_state)
    elapsed = time.time() - start

    print(f"\nCompleted in {elapsed:.1f} seconds.\n")

    errors = final_state.get("errors", [])
    if errors:
        print(f"Errors ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
    else:
        print("No errors.")

    report = final_state.get("valuation_report", {})

    print("\n" + "=" * 60)
    print("VALUATION REPORT — KEY NUMBERS")
    print("=" * 60)
    print(f"DCF Value/Share:        ₹{report.get('dcf_value_per_share')}")
    print(f"DCF Cost of Equity:     {report.get('dcf_cost_of_equity_pct')}%")
    print(f"Comparables Range:      ₹{report.get('comparables_range_low')} - ₹{report.get('comparables_range_high')}")
    print(f"Blended Range:          ₹{report.get('blended_range_low')} - ₹{report.get('blended_range_high')}")
    print(f"Issue Price vs Range:   {report.get('issue_price_vs_range')}")

    print("\n" + "=" * 60)
    print("VALUATION SUMMARY (DCF + Comparables narrative)")
    print("=" * 60)
    print(report.get("valuation_summary", "[empty]"))

    print("\n" + "=" * 60)
    print("QUALITATIVE FACTORS")
    print("=" * 60)
    print(report.get("qualitative_factors", "[empty]"))

    print("\n" + "=" * 60)
    print("PRICE BAND JUSTIFICATION")
    print("=" * 60)
    print(report.get("price_band_justification", "[empty]"))

    # Save full report to file for review
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "valuation_report_test.txt")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("VALUATION REPORT\n" + "=" * 60 + "\n\n")
        for key, value in report.items():
            f.write(f"\n--- {key} ---\n{value}\n")

    print(f"\n\nFull report saved to: {output_path}")


if __name__ == "__main__":
    main()