# =============================================================================
# PIPELINE CACHE
# File: cache_utils.py
#
# PURPOSE: Avoid re-running the full Valuation + DRHP LangGraph pipeline
# (29 LLM calls per run) when nothing relevant has changed. This matters
# because Groq's free tier has a 100,000 token/day cap — repeated test runs
# during development burn through it fast, as we discovered firsthand.
#
# HOW IT WORKS:
#   1. Compute a hash of company_data.py's content + key valuation assumptions
#      (growth rates, terminal growth, CAPM inputs) — anything that would
#      change the LLM's output if modified.
#   2. If a cache file exists with a matching hash, load and return the saved
#      result instead of calling the LLM pipeline.
#   3. If hashes don't match (data changed) or no cache exists, run the real
#      pipeline and save its result + the new hash for next time.
#
# THIS IS FILE-BASED, NOT IN-MEMORY: a fresh `python main.py` process has no
# memory of previous runs, so the cache must persist to disk to be useful
# across separate executions — which is the actual repeated-run pattern we
# hit during testing today.
#
# NOTE: This same module can be reused later for the Streamlit app (Step 7),
# since the caching need is identical there — avoid regenerating on every
# button click if the underlying data hasn't changed.
# =============================================================================

import os
import json
import hashlib
import inspect


CACHE_DIR = os.path.join(os.path.dirname(__file__), "output", ".cache")
CACHE_FILE = os.path.join(CACHE_DIR, "pipeline_cache.json")


def compute_input_hash(company_data: dict, valuation_assumptions: dict = None) -> str:
    """
    Computes a stable hash representing all inputs that affect LLM output.

    Args:
        company_data: the BHFL_DATA dict (or any company data dict)
        valuation_assumptions: optional dict of DCF/valuation assumptions
                                (growth rates, terminal growth, CAPM inputs)
                                that aren't part of company_data but still
                                affect output if changed.

    Returns:
        A hex string hash. Same inputs always produce the same hash;
        any change to either dict changes the hash.
    """
    # json.dumps with sort_keys=True gives a stable string representation
    # regardless of dict insertion order, so the hash is reproducible.
    combined = {
        "company_data": company_data,
        "valuation_assumptions": valuation_assumptions or {},
    }
    serialized = json.dumps(combined, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def load_cache() -> dict:
    """
    Loads the cache file if it exists. Returns an empty cache structure if not.
    """
    empty = {"input_hash": None, "final_drhp": None, "valuation_report": None, "sections": None, "generated_at": None}
    if not os.path.exists(CACHE_FILE):
        return empty

    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Backward compatible: older cache files won't have 'sections'
            data.setdefault("sections", None)
            data.setdefault("generated_at", None)
            return data
    except (json.JSONDecodeError, OSError):
        # Corrupted or unreadable cache file — treat as no cache
        return empty


def save_cache(input_hash: str, final_drhp: str, valuation_report: dict, sections: dict = None) -> None:
    """
    Saves the pipeline's output to the cache file, keyed by the input hash
    that produced it.

    Args:
        sections: optional dict of individual section keys -> markdown text
                  (e.g. {"section_01_cover": "...", "section_02_risk_factors": "...", ...}).
                  Stored alongside the joined final_drhp so consumers like the
                  Streamlit UI can navigate per-section without fragile
                  string-splitting on the "---" separator.
    """
    import datetime
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache_data = {
        "input_hash": input_hash,
        "final_drhp": final_drhp,
        "valuation_report": valuation_report,
        "sections": sections,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, indent=2, default=str)


def check_cache(company_data: dict, valuation_assumptions: dict = None):
    """
    Checks whether a valid cache exists for the given inputs.

    Returns:
        (cache_hit: bool, cached_data: dict or None, current_hash: str)

        If cache_hit is True, cached_data contains 'final_drhp' and
        'valuation_report' ready to use directly — skip the pipeline.
        If cache_hit is False, run the pipeline normally, then call
        save_cache() with current_hash when done.
    """
    current_hash = compute_input_hash(company_data, valuation_assumptions)
    cached = load_cache()

    if cached.get("input_hash") == current_hash and cached.get("final_drhp"):
        return True, cached, current_hash

    return False, None, current_hash


def clear_cache() -> bool:
    """
    Deletes the cache file. Useful for forcing a fresh regeneration.
    Returns True if a cache file was deleted, False if none existed.
    """
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
        return True
    return False


if __name__ == "__main__":
    # Quick self-test — run with: python cache_utils.py
    import sys
    sys.path.append(os.path.dirname(__file__))
    from data.company_data import BHFL_DATA

    test_assumptions = {
        "growth_rates_pct": [30, 20, 15, 10, 5],
        "terminal_growth_rate_pct": 4.0,
    }

    hit, cached, current_hash = check_cache(BHFL_DATA, test_assumptions)
    print(f"Cache hit: {hit}")
    print(f"Current input hash: {current_hash[:16]}...")

    if not hit:
        print("No valid cache — would run pipeline now.")
        # Simulate saving a result
        save_cache(current_hash, "FAKE DRHP CONTENT FOR TEST", {"dcf_value_per_share": 36.92})
        print("Saved a test cache entry.")

        # Verify it now hits
        hit2, cached2, _ = check_cache(BHFL_DATA, test_assumptions)
        print(f"Cache hit after saving: {hit2}")
        assert hit2, "Cache should hit after saving!"
        print("Self-test passed.")
    else:
        print("Cache already populated from a previous run.")
        print(f"Cached DRHP length: {len(cached['final_drhp'])} characters")