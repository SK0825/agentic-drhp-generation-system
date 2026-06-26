# =============================================================================
# DRHP SECTION TEMPLATES
# Each template is a Python string with {placeholder} variables.
# The DRHP Generation Agent fills these using company data + Groq LLM output.
#
# TEMPLATE TYPES:
#   - STATIC: filled directly from company_data.py (no LLM needed)
#   - LLM: requires Groq to generate narrative content
#   - HYBRID: some fields static, some LLM-generated
#
# SECTIONS COVERED (SEBI-mandated):
#   01 - Cover Page
#   02 - Risk Factors
#   03 - Introduction / Issue Summary
#   04 - General Information
#   05 - Capital Structure
#   06 - Objects of the Issue
#   07 - Basis for Issue Price         ← filled by Valuation Agent output
#   08 - Industry Overview             ← LLM heavy
#   09 - Business Overview             ← LLM heavy
#   10 - Management Discussion & Analysis (MD&A)  ← LLM heavy
#   11 - Key Regulations               ← LLM
#   12 - Management & Board
#   13 - Financial Statements Summary  ← STATIC (tables)
#   14 - Outstanding Litigation        ← placeholder
# =============================================================================


# -----------------------------------------------------------------------------
# SECTION 01 — COVER PAGE (STATIC)
# -----------------------------------------------------------------------------
SECTION_01_COVER = """
# DRAFT RED HERRING PROSPECTUS

**{company_name}**
(Incorporated in India as a Private Limited Company on {incorporation_date}; 
converted to a Public Limited Company. CIN: {cin})

Registered Office: {registered_office}

---

## PUBLIC ISSUE DETAILS

| Item | Details |
|------|---------|
| Fresh Issue | ₹{fresh_issue_crore:,} Crore |
| Offer for Sale | ₹{ofs_crore:,} Crore (by {ofs_seller}) |
| Total Issue Size | ₹{total_issue_crore:,} Crore |
| Face Value | ₹{face_value} per Equity Share |
| Price Band | ₹{price_lower} to ₹{price_upper} per Equity Share |
| Lot Size | {lot_size} Equity Shares |
| Listing Exchange | {listing_exchanges} |

---

**THIS DOCUMENT IS BEING FILED AS A DRAFT RED HERRING PROSPECTUS (DRHP) FOR 
ACADEMIC / POC PURPOSES. THIS IS NOT A SEBI-REGISTERED OR LEGALLY VALID DOCUMENT.**

Book Running Lead Managers: {lead_managers}

Registrar to the Issue: {registrar}
"""

# -----------------------------------------------------------------------------
# SECTION 02 — RISK FACTORS (HYBRID)
# -----------------------------------------------------------------------------
SECTION_02_RISK_FACTORS = """
# SECTION II — RISK FACTORS

*An investment in Equity Shares involves a high degree of risk. You should 
carefully consider all of the information in this Draft Red Herring Prospectus, 
including the risks and uncertainties described below, before making an 
investment decision.*

---

## INTERNAL RISK FACTORS

{internal_risks}

---

## EXTERNAL / MACRO RISK FACTORS

{external_risks}

---

*The above is not an exhaustive list of risks. Additional risks not currently 
known to the Company, or that the Company currently deems immaterial, may also 
impair its business and operations.*
"""

# Sub-template for each individual risk factor
RISK_FACTOR_ITEM = """
### {risk_number}. {category}

{description}
"""

# -----------------------------------------------------------------------------
# SECTION 03 — INTRODUCTION / ISSUE SUMMARY (HYBRID)
# -----------------------------------------------------------------------------
SECTION_03_INTRODUCTION = """
# SECTION III — INTRODUCTION

## Summary of Business

{business_summary}

---

## Summary of the Issue

| Item | Details |
|------|---------|
| Issuer | {company_name} |
| Type of Instrument | Equity Shares of face value ₹{face_value} each |
| Nature of Issue | Book Built Issue |
| Fresh Issue | ₹{fresh_issue_crore:,} Crore |
| Offer for Sale | ₹{ofs_crore:,} Crore |
| Total Issue Size | Up to ₹{total_issue_crore:,} Crore |
| Price Band | ₹{price_lower} – ₹{price_upper} per Equity Share |
| Lot Size | {lot_size} Equity Shares |
| Minimum Application (Retail) | 1 lot = {lot_size} Equity Shares |

---

## Key Financial Highlights (FY2024)

| Metric | Value |
|--------|-------|
| Total Revenue | ₹{revenue_fy24:,} Crore |
| Net Interest Income | ₹{nii_fy24:,} Crore |
| Profit After Tax | ₹{pat_fy24:,} Crore |
| AUM | ₹{aum_crore:,} Crore |
| GNPA Ratio | {gnpa_pct}% |
| Return on Avg. Equity | {roe_fy24}% |
| Capital Adequacy Ratio | {car_pct}% |

---

## Key Competitive Strengths

{competitive_strengths}
"""

# -----------------------------------------------------------------------------
# SECTION 04 — GENERAL INFORMATION (STATIC)
# -----------------------------------------------------------------------------
SECTION_04_GENERAL_INFO = """
# SECTION IV — GENERAL INFORMATION

## Company Details

| Item | Details |
|------|---------|
| Corporate Name | {company_name} |
| CIN | {cin} |
| Date of Incorporation | {incorporation_date} |
| Registered with NHB | {nhb_registration_date} |
| Mortgage Lending Since | {mortgage_lending_since} |
| Registered Office | {registered_office} |
| Category | {category} |
| RBI Classification | {rbi_classification} |
| Parent Company | {parent_company} |
| Credit Rating (Long-Term) | {credit_rating_lt} |
| Credit Rating (Short-Term) | {credit_rating_st} |

---

## Promoter Details

**Primary Promoter:** {primary_promoter}

{promoter_background}

**Promoter Group:**
{promoter_group_list}

---

## Book Running Lead Managers

{lead_managers_list}

## Registrar to the Issue

{registrar}
"""

# -----------------------------------------------------------------------------
# SECTION 05 — CAPITAL STRUCTURE (STATIC)
# -----------------------------------------------------------------------------
SECTION_05_CAPITAL_STRUCTURE = """
# SECTION V — CAPITAL STRUCTURE

## Equity Share Capital

| Item | Amount (₹ Crore) | No. of Shares |
|------|-----------------|---------------|
| Authorised Share Capital | {authorised_capital} | — |
| Issued, Subscribed & Paid-Up (Pre-IPO) | {paid_up_pre_ipo} | {shares_pre_ipo} |
| Fresh Issue (This IPO) | {fresh_issue_crore:,} | {fresh_issue_shares} |
| Paid-Up Capital (Post-IPO) | {paid_up_post_ipo} | {shares_post_ipo} |

---

## Issue Composition

| Category | Allocation |
|----------|-----------|
| Qualified Institutional Buyers (QIB) | 50% of net offer |
| Non-Institutional Investors (NII) | 15% of net offer |
| Retail Individual Investors (RII) | 35% of net offer |
| Shareholder Reservation Portion | ₹{shareholder_quota_crore:,} Crore |

*Shareholders of {promoter_name} and Bajaj Finserv Limited as of the RHP date 
are eligible for the Shareholder Reservation Portion.*

---

## Notes to Capital Structure

1. Face value of each Equity Share is ₹{face_value}.
2. The Fresh Issue proceeds will be used for augmenting the capital base for onward lending.
3. The Offer for Sale of ₹{ofs_crore:,} Crore is by the Promoter, {ofs_seller}.
"""

# -----------------------------------------------------------------------------
# SECTION 06 — OBJECTS OF THE ISSUE (HYBRID)
# -----------------------------------------------------------------------------
SECTION_06_OBJECTS = """
# SECTION VI — OBJECTS OF THE ISSUE

## Use of Net Proceeds

The Net Proceeds from the Fresh Issue aggregating to ₹{fresh_issue_crore:,} Crore 
are proposed to be utilised for the following objects:

| Object | Amount (₹ Crore) |
|--------|-----------------|
| Augmenting capital base for onward lending | ₹{capex_lending} Crore |
| General corporate purposes | Balance |

---

## Rationale

{objects_rationale}

---

## Offer for Sale

The proceeds from the Offer for Sale of ₹{ofs_crore:,} Crore will not accrue to 
the Company. These proceeds will go directly to the Selling Shareholder, 
{ofs_seller}.

---

## Monitoring of Utilisation

The Audit Committee of the Board will monitor and report on the utilisation of 
the Net Proceeds on a quarterly basis until full deployment.
"""

# -----------------------------------------------------------------------------
# SECTION 07 — BASIS FOR ISSUE PRICE (filled by Valuation Agent)
# -----------------------------------------------------------------------------
SECTION_07_BASIS_FOR_PRICE = """
# SECTION VII — BASIS FOR ISSUE PRICE

*This section is generated using the output of the Valuation Agent.*

---

## Qualitative Factors Supporting the Issue Price

{qualitative_factors}

---

## Quantitative Factors

### Earnings Per Share (EPS)

| Fiscal Year | Basic EPS (₹) |
|-------------|--------------|
| FY2022 | {eps_fy22} |
| FY2023 | {eps_fy23} |
| FY2024 | {eps_fy24} |

### Price/Earnings (P/E) Ratio

| Item | Value |
|------|-------|
| Issue Price (Upper Band) | ₹{price_upper} |
| EPS (FY2024) | ₹{eps_fy24} |
| P/E at Upper Band | {pe_at_upper_band:.1f}x |

### Peer Comparison

{peer_comparison_table}

---

## Valuation Summary

{valuation_summary}

### Recommended Price Band Justification

{price_band_justification}
"""

# Peer comparison sub-table (filled from peer_comparables data)
PEER_COMPARISON_TABLE = """
| Company | AUM (₹ Cr) | ROE (%) | GNPA (%) | P/BV (x) | P/E (x) |
|---------|-----------|---------|----------|----------|---------|
{peer_rows}
| **{company_name}** | **{bhfl_aum:,}** | **{bhfl_roe}** | **{bhfl_gnpa}** | **{bhfl_pbv:.1f}x** | **{bhfl_pe:.1f}x** |
"""

# -----------------------------------------------------------------------------
# SECTION 08 — INDUSTRY OVERVIEW (LLM)
# -----------------------------------------------------------------------------
SECTION_08_INDUSTRY = """
# SECTION VIII — INDUSTRY OVERVIEW

*Unless stated otherwise, information in this section is derived from industry 
reports and publicly available sources. The Company has not independently 
verified this data.*

---

## Indian Housing Finance Sector

{india_housing_sector_overview}

---

## Key Demand Drivers

{demand_drivers_narrative}

---

## Competitive Landscape

{competitive_landscape_narrative}

---

## Regulatory Environment

{regulatory_overview}

---

## Growth Outlook

{growth_outlook}
"""

# -----------------------------------------------------------------------------
# SECTION 09 — BUSINESS OVERVIEW (LLM)
# -----------------------------------------------------------------------------
SECTION_09_BUSINESS = """
# SECTION IX — BUSINESS OVERVIEW

## Our Company

{company_overview_narrative}

---

## Our Competitive Strengths

{competitive_strengths_narrative}

---

## Our Products and Services

### Home Loans
{home_loan_description}

### Loans Against Property (LAP)
{lap_description}

### Lease Rental Discounting (LRD)
{lrd_description}

### Developer Finance
{developer_finance_description}

---

## Our Distribution Network

{distribution_narrative}

---

## Technology and Operations

{technology_narrative}

---

## Asset Quality and Risk Management

{asset_quality_narrative}
"""

# -----------------------------------------------------------------------------
# SECTION 10 — MANAGEMENT DISCUSSION & ANALYSIS (LLM)
# -----------------------------------------------------------------------------
SECTION_10_MDA = """
# SECTION X — MANAGEMENT DISCUSSION AND ANALYSIS

## Overview

{mda_overview}

---

## Financial Performance

### Revenue Analysis

{revenue_analysis}

### Net Interest Income (NII)

{nii_analysis}

### Profitability

{profitability_analysis}

---

## Key Performance Indicators

| Metric | FY2022 | FY2023 | FY2024 | Trend |
|--------|--------|--------|--------|-------|
| Total Revenue (₹ Cr) | {rev_fy22} | {rev_fy23} | {rev_fy24} | {rev_trend} |
| Net Interest Income (₹ Cr) | {nii_fy22} | {nii_fy23} | {nii_fy24} | {nii_trend} |
| PAT (₹ Cr) | {pat_fy22} | {pat_fy23} | {pat_fy24} | {pat_trend} |
| AUM (₹ Cr) | {aum_fy22} | {aum_fy23} | {aum_fy24} | ↑ 30.9% CAGR |
| GNPA (%) | — | — | {gnpa_fy24} | Lowest among large HFCs |
| ROE (%) | {roe_fy22} | {roe_fy23} | {roe_fy24} | {roe_trend} |
| CAR (%) | {car_fy22} | {car_fy23} | {car_fy24} | Well above minimum |

---

## Segment Analysis

{segment_analysis}

---

## Liquidity and Capital Resources

{liquidity_narrative}

---

## Risks and Concerns

{risks_narrative}

---

## Outlook

{outlook_narrative}
"""

# -----------------------------------------------------------------------------
# SECTION 11 — KEY REGULATIONS (LLM)
# -----------------------------------------------------------------------------
SECTION_11_REGULATIONS = """
# SECTION XI — KEY REGULATIONS AND POLICIES

*The following is a summary of key regulations applicable to the Company's 
business. This is not exhaustive.*

---

## National Housing Bank (NHB) Regulations

{nhb_regulations}

---

## Reserve Bank of India (RBI) — NBFC-UL Framework

{rbi_nbfc_ul_regulations}

---

## SEBI Regulations

{sebi_regulations}

---

## Other Applicable Laws

{other_laws}
"""

# -----------------------------------------------------------------------------
# SECTION 12 — MANAGEMENT AND BOARD (HYBRID)
# -----------------------------------------------------------------------------
SECTION_12_MANAGEMENT = """
# SECTION XII — MANAGEMENT AND BOARD OF DIRECTORS

## Board of Directors

| Name | Designation | Experience |
|------|------------|------------|
{board_rows}

---

## Key Managerial Personnel

| Name | Designation |
|------|------------|
{kmp_rows}

---

## Board Composition

- Total Directors: {total_directors}
- Independent Directors: {independent_directors}
- Non-Executive Directors: {non_executive_directors}

*The Board composition is in compliance with SEBI (LODR) Regulations, 2015 and 
the National Housing Bank guidelines.*

---

## Governance

{governance_narrative}
"""

# -----------------------------------------------------------------------------
# SECTION 13 — FINANCIAL STATEMENTS SUMMARY (STATIC)
# -----------------------------------------------------------------------------
SECTION_13_FINANCIALS = """
# SECTION XIII — FINANCIAL STATEMENTS SUMMARY

*The following is a summary of audited standalone financial statements for 
FY2022, FY2023, and FY2024.*

---

## Summary Profit & Loss Statement (₹ Crore)

| Item | FY2022 | FY2023 | FY2024 |
|------|--------|--------|--------|
| Total Revenue | {rev_fy22:,} | {rev_fy23:,} | {rev_fy24:,} |
| Net Interest Income | {nii_fy22:,} | {nii_fy23:,} | {nii_fy24:,} |
| Profit Before Tax | {pbt_fy22:,} | {pbt_fy23:,} | {pbt_fy24:,} |
| Profit After Tax | {pat_fy22:,} | {pat_fy23:,} | {pat_fy24:,} |
| Basic EPS (₹) | {eps_fy22} | {eps_fy23} | {eps_fy24} |

---

## Summary Balance Sheet (₹ Crore, as of March 31)

| Item | FY2022 | FY2023 | FY2024 |
|------|--------|--------|--------|
| Total Assets | {assets_fy22:,} | {assets_fy23:,} | {assets_fy24:,} |
| Loan Book (Net) | {loanbook_fy22:,} | {loanbook_fy23:,} | {loanbook_fy24:,} |
| Total Borrowings | {borrowings_fy22:,} | {borrowings_fy23:,} | {borrowings_fy24:,} |
| Net Worth | {networth_fy22:,} | {networth_fy23:,} | {networth_fy24:,} |

---

## Key Ratios

| Ratio | FY2022 | FY2023 | FY2024 |
|-------|--------|--------|--------|
| Return on Avg. Equity (%) | {roe_fy22} | {roe_fy23} | {roe_fy24} |
| Return on Avg. Assets (%) | {roa_fy22} | {roa_fy23} | {roa_fy24} |
| Capital Adequacy Ratio (%) | {car_fy22} | {car_fy23} | {car_fy24} |
| GNPA (%) | — | — | {gnpa_fy24} |
| NNPA (%) | — | — | {nnpa_fy24} |

---

## AUM Growth

| Period | AUM (₹ Crore) | YoY Growth |
|--------|--------------|-----------|
| FY2022 | {aum_fy22:,} | — |
| FY2023 | {aum_fy23:,} | ~47% |
| FY2024 | {aum_fy24:,} | ~35% |
| Q1 FY2025 | {aum_q1fy25:,} | — |
"""

# -----------------------------------------------------------------------------
# SECTION 14 — OUTSTANDING LITIGATION (PLACEHOLDER)
# -----------------------------------------------------------------------------
SECTION_14_LITIGATION = """
# SECTION XIV — OUTSTANDING LITIGATION AND MATERIAL DEVELOPMENTS

*Note: This section contains placeholder content for the POC. In a real DRHP, 
this section lists all pending legal proceedings involving the Company, its 
Directors, and Promoters above a materiality threshold defined by the Board.*

---

## Litigation Involving the Company

{litigation_summary}

---

## Litigation Involving Promoters / Directors

{promoter_litigation_summary}

---

## Tax Proceedings

{tax_proceedings}

---

## Material Developments Since Last Balance Sheet Date

{material_developments}
"""


# =============================================================================
# TEMPLATE REGISTRY
# Maps section number → (template_string, type)
# type: "static" | "llm" | "hybrid"
# =============================================================================
TEMPLATE_REGISTRY = {
    "01_cover":          (SECTION_01_COVER,          "static"),
    "02_risk_factors":   (SECTION_02_RISK_FACTORS,   "hybrid"),
    "03_introduction":   (SECTION_03_INTRODUCTION,   "hybrid"),
    "04_general_info":   (SECTION_04_GENERAL_INFO,   "static"),
    "05_capital":        (SECTION_05_CAPITAL_STRUCTURE, "static"),
    "06_objects":        (SECTION_06_OBJECTS,         "hybrid"),
    "07_basis_price":    (SECTION_07_BASIS_FOR_PRICE, "hybrid"),   # needs Valuation Agent
    "08_industry":       (SECTION_08_INDUSTRY,        "llm"),
    "09_business":       (SECTION_09_BUSINESS,        "llm"),
    "10_mda":            (SECTION_10_MDA,             "hybrid"),
    "11_regulations":    (SECTION_11_REGULATIONS,     "llm"),
    "12_management":     (SECTION_12_MANAGEMENT,      "hybrid"),
    "13_financials":     (SECTION_13_FINANCIALS,      "static"),
    "14_litigation":     (SECTION_14_LITIGATION,      "hybrid"),
}

# Sections that require LLM (Groq) to generate content
LLM_SECTIONS = [k for k, (_, t) in TEMPLATE_REGISTRY.items() if t in ("llm", "hybrid")]

# Sections that are purely static (no LLM call needed)
STATIC_SECTIONS = [k for k, (_, t) in TEMPLATE_REGISTRY.items() if t == "static"]


if __name__ == "__main__":
    print("DRHP Template Registry")
    print("=" * 50)
    for section_id, (template, section_type) in TEMPLATE_REGISTRY.items():
        line_count = len(template.strip().splitlines())
        print(f"  {section_id:<25} | type: {section_type:<8} | lines: {line_count}")
    print(f"\nTotal sections: {len(TEMPLATE_REGISTRY)}")
    print(f"LLM sections:    {len(LLM_SECTIONS)}")
    print(f"Static sections: {len(STATIC_SECTIONS)}")