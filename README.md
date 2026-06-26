# Agentic DRHP Generation System

A multi-agent AI system that drafts a Draft Red Herring Prospectus (DRHP) — the document an Indian company files with SEBI ahead of an IPO — using LangGraph and Groq, backed by a deterministic financial valuation engine.

**Case study: Bajaj Housing Finance Limited**, whose real IPO (September 2024) is used as ground truth, since BHFL's actual filed DRHP is public — letting this project's output be checked against the real thing rather than just judged on whether it sounds plausible.

> Academic / portfolio project. Not a SEBI-registered document and not intended to be used as one. See [Limitations](#8-limitations) for what this system deliberately does and doesn't do.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Key Results & Validation](#2-key-results--validation)
3. [System Architecture](#3-system-architecture)
4. [Features](#4-features)
5. [Project Structure](#5-project-structure)
6. [Installation & Setup](#6-installation--setup)
7. [How to Run](#7-how-to-run)
8. [Limitations](#8-limitations)
9. [Future Enhancements](#9-future-enhancements)

---

## 1. Project Overview

A real DRHP is the central legal document of an IPO — hundreds of pages covering the business, financials, risk factors, and the basis for the offer price, drafted over weeks by investment bankers and law firms. This project asks: how much of that process can a small multi-agent LLM pipeline replicate, and where does it genuinely fall short?

**Two agents, two different jobs:**

- A **Valuation Agent** that runs a real DCF model and comparable-company analysis in plain Python (no LLM math), then has Groq write the narrative around the numbers it's handed.
- A **DRHP Agent** that generates all 14 substantive sections of the filing — Risk Factors, Business Overview, MD&A, Financial Statements, and more — consuming the Valuation Agent's output for its "Basis for Issue Price" section.

The two agents communicate through a structured Python dict (a lightweight, MCP-style message schema), orchestrated as two separate LangGraph state machines, with a file-based cache to avoid re-spending LLM tokens on identical inputs.

A Streamlit dashboard sits on top, showing the generated document, the valuation story, and the live pipeline architecture.

---

## 2. Key Results & Validation

Most student AI projects stop at "it generates plausible text." This one goes further: the real Bajaj Housing Finance DRHP (474 pages, filed June 2024, publicly available) was obtained and checked line-by-line against this system's output and its underlying reference data.

### What the comparison found

**Confirmed exactly correct against the real filing:** Total Income, PAT (FY23/FY24), AUM, AUM CAGR, Capital Adequacy Ratio — all matched the real document to the decimal on first generation.

**Real bugs found and fixed**, using the real filing as ground truth:
- Pre-IPO share count was off by 7.4% (8.40bn vs. the real 7.82bn) — silently inflating every per-share calculation
- Two real listed peer companies (Aadhar Housing Finance, Aptus Value Housing Finance) were missing from the comparable set entirely
- Several P&L and balance sheet line items across all three fiscal years had not been independently verified against the primary source

**The headline finding:** fixing these data issues — without changing any modeling methodology — **narrowed the model's "premium over fair value" conclusion from 24.8% to 9.6%**:

| Round | DCF value/share | Comparables range | Premium vs. actual issue price |
|---|---|---|---|
| Original | ₹36.92 | ₹30.9 – ₹56.07 | 24.8% |
| After share-count + peer-set fix | ₹39.66 | ₹37.08 – ₹61.82 | 13.2% |
| After full financial restatement | ₹39.66 | ₹46.80 – ₹63.84 | **9.6%** |

This is the clearest demonstration in the whole project of a simple but important lesson: a methodologically sound valuation model running on partially-wrong inputs produces a confidently wrong conclusion. Fixing the inputs — not the model — is what made the output trustworthy.

**A structural finding, not a bug:** real DRHPs don't contain a DCF valuation at all. SEBI's "Basis for Offer Price" section uses a fixed framework — weighted-average EPS, P/E at the price band, an industry peer P/E and P/B range, Return on Net Worth, NAV per share — with no Cost of Equity, no CAPM, no "implied value per share." This system's Valuation Agent builds a more analytically rigorous model than what's actually required, which is a genuine strength to highlight, alongside the honest caveat that it isn't replicating the real document's actual valuation methodology.

**Full findings, with exact quotes from the real filing and a complete section-by-section breakdown**, are in [`drhp_comparison_report.md`](./drhp_comparison_report.md).

---

## 3. System Architecture

![Agentic DRHP system architecture](./docs/architecture_diagram.svg)

```text
Company Data (data/company_data.py)
        │
        ▼
┌───────────────────┐
│  Valuation Agent   │   3 deterministic nodes (DCF, Comparables, Summary — pure Python)
│  (LangGraph)        │   4 LLM narration nodes (Groq writes prose around the numbers)
└─────────┬──────────┘
          │  valuation_report (structured dict)
          ▼
┌───────────────────┐
│   DRHP Agent        │   14 sections, SEBI-template-driven
│  (LangGraph)        │   Consumes valuation_report for Section VII
└─────────┬──────────┘
          │  final_drhp (markdown)
          ▼
┌───────────────────┐
│  Cache Layer         │   Hashes inputs → skips the ~29-call LLM pipeline
│ (cache_utils.py)    │   entirely when nothing relevant has changed
└─────────┬──────────┘
          │
          ▼
┌───────────────────┐
│  Streamlit UI        │   Executive Dashboard, Valuation page, full DRHP,
│   (app.py)           │   gated Force-Regenerate, cache status
└───────────────────┘
```

**LangGraph** orchestrates each agent as an explicit state machine — every node reads and writes to a shared, typed state dict, which is what makes the pipeline debuggable (each node's output is independently inspectable) and what enables the deterministic/LLM split within the Valuation Agent.

**Groq** (`llama-3.3-70b-versatile`) provides the LLM narration layer. The system enforces a strict separation throughout: **the LLM never does math.** Every number in the final document — DCF value, P/E ratios, premium percentages — is computed in Python and handed to the LLM as a fact to narrate, not a calculation to perform. This was a deliberate, repeatedly-enforced design decision after an early bug where the LLM computed its own (slightly wrong) premium percentage despite being given the correct one.

**The cache** hashes `company_data.py`'s contents plus the DCF growth-rate assumptions. An unchanged hash skips the entire ~29-LLM-call pipeline and serves the last successful result instantly, at zero token cost — built specifically after repeatedly hitting Groq's free-tier 100,000 token/day cap during development.

---

## 4. Features

- **End-to-end DRHP generation** — 14 SEBI-structured sections: Risk Factors, Introduction, Capital Structure, Objects of the Issue, Basis for Issue Price, Industry Overview, Business Overview, MD&A, Key Regulations, Management, Financial Statements, and a clearly-marked legal-placeholder Litigation section.
- **Deterministic DCF valuation** — Free Cash Flow to Equity via a 5-year declining growth schedule, Cost of Equity via a simplified CAPM, Gordon Growth terminal value. Fully unit-tested, zero LLM involvement in the math.
- **Comparable company analysis** — P/E and P/BV multiples across 7 real listed HFC peers, applied to BHFL's own EPS and post-money book value.
- **Cross-section context isolation** — MD&A's 8 subsections each receive only the facts relevant to that specific subsection, preventing the LLM from repeating the same 2-3 headline metrics in every paragraph (a real bug, found and fixed mid-project).
- **Token-optimized pipeline** — system prompt shortened, low-risk subsections merged into single LLM calls (Risk Factors 8→1, Industry Overview 5→1, Regulations 4→1), cutting the full pipeline from 43 to 29 LLM calls per run.
- **File-based caching** — `--force` flag to bypass when needed; otherwise, repeated runs with unchanged data cost zero tokens.
- **Streamlit dashboard** — grouped navigation, a live pipeline diagram, a valuation snapshot with an automatic "premium vs. model" warning badge, and a gated Advanced panel (explicit confirmation required before any token-spending regeneration).
- **Validated against the real filing** — see [Section 2](#2-key-results--validation).

---

## 5. Project Structure

```text
agentic-rhp-drafting-system/
│
├── agents/
│   ├── drhp_agent.py          # 14-node DRHP generation graph
│   ├── valuation_agent.py     # 8-node valuation graph (3 deterministic + 4 LLM)
│   └── valuation_engine.py    # Pure-Python DCF + comparables math, zero LLM
│
├── graph/
│   └── workflow.py            # LangGraph builders for both agents
│
├── data/
│   └── company_data.py        # BHFL structured data, verified against the real DRHP
│
├── templates/
│   └── drhp_templates.py      # 14 SEBI-section markdown templates
│
├── docs/
│   └── architecture_diagram.svg
│
├── output/
│   ├── bhfl_draft_drhp.md     # Generated DRHP (created on first run)
│   └── .cache/                # Pipeline cache (created automatically)
│
├── app.py                     # Streamlit UI
├── main.py                    # CLI entry point
├── cache_utils.py             # File-based caching logic
├── test_valuation_agent.py    # Standalone Valuation Agent test
├── requirements.txt
├── README.md
└── drhp_comparison_report.md   # Full real-DRHP comparison findings
```

---

## 6. Installation & Setup

**Requirements:** Python 3.10+, a free [Groq API key](https://console.groq.com).

```bash
git clone <repo-url>
cd agentic-rhp-drafting-system
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

Set your Groq API key:

```bash
# Windows CMD
set GROQ_API_KEY=your_key_here

# Windows PowerShell
$env:GROQ_API_KEY='your_key_here'

# Mac/Linux
export GROQ_API_KEY=your_key_here
```

> Groq's free tier caps at 100,000 tokens/day. A full pipeline run uses roughly 25,000–30,000 tokens — see the caching notes in [Section 3](#3-system-architecture) before running repeatedly in one day.

---

## 7. How to Run

### Generate the DRHP (command line)

```bash
python main.py
```

First run executes the full ~29-call pipeline (2–3 minutes). Subsequent runs with unchanged data load instantly from cache, at zero token cost.

```bash
python main.py --force   # bypass cache, regenerate even if inputs are unchanged
```

### Launch the dashboard

```bash
streamlit run app.py
```

Opens a browser tab with the Executive Dashboard, per-section navigation, and the full generated document. Auto-loads from cache if available — the "Generate DRHP" button only appears when no cached result exists.

### Run the Valuation Agent standalone

```bash
python test_valuation_agent.py
```

Useful for testing valuation changes (e.g. different growth assumptions) without running the full 14-section DRHP pipeline.

---

## 8. Limitations

Stated plainly, not hidden:

- **Not a legally valid or SEBI-compliant document.** It is structured like one and uses SEBI's section headings, but carries no legal weight and was not produced with legal review.
- **The valuation methodology is more sophisticated than what real DRHPs contain.** Real DRHPs use a fixed weighted-EPS / peer-multiple framework, not a DCF. This system's DCF-and-comparables blend is a deliberate enhancement, not a replication of SEBI's actual requirement — see [Section 2](#2-key-results--validation).
- **Risk Factors covers ~8 categories; the real filing discloses 50+.** Every category this system generates maps to a real, present risk in the actual filing — but SEBI's exhaustive legal disclosure requirement goes far beyond what this system attempts.
- **Roughly 11 real DRHP sub-sections are not built at all** (Articles of Association provisions, Offer Procedure mechanics, Statement of Special Tax Benefits, and similar formulaic/legal-boilerplate sections that add little value to generate with an LLM).
- **Single-company scope.** While the agent code itself reads company data generically (no hardcoded company-specific logic remains in `agents/`), the LLM prompts still assume a Housing Finance Company's regulatory context (NHB, NBFC-UL). True multi-company support would need broader prompt work, not just a data swap.
- **The Litigation section is an intentional static placeholder.** Legal disclosure requires actual legal counsel and real case data — generating plausible-sounding litigation text would be actively misleading, so this section explicitly says so instead.
- **Cache invalidation is data-aware, not code-aware.** Changing `company_data.py` correctly triggers regeneration; changing the agent logic itself does not, and requires `--force`.

---

## 9. Future Enhancements

- A dedicated **Validation Agent** that automatically cross-checks generated figures against a structured ground-truth source, rather than the current manual comparison process.
- **Dynamic company ingestion** — a structured intake process for a new company's data, rather than hand-building `company_data.py` per company.
- **Multi-company support** — generalizing the LLM prompts beyond HFC-specific regulatory framing.
- **Automated financial data extraction** directly from a company's actual financial statements (PDF/XBRL) rather than manual entry.
- Expanding Risk Factors coverage toward the real document's exhaustive disclosure list.
