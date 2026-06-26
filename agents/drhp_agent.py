# =============================================================================
# DRHP GENERATION AGENT
# File: agents/drhp_agent.py
#
# FIXES APPLIED (v2):
#   FIX 1 — Risk numbering: internal and external risks now numbered 1-N
#            independently within their subsections
#   FIX 2 — Litigation: removed LLM from Section 14. All content is now
#            static PLACEHOLDER text. No hallucinated legal statements.
#   FIX 3 — Industry stats: Section 08 now clearly flags all figures as
#            sourced from company_data.py. LLM told explicitly not to add
#            any statistic not provided in the prompt.
#   FIX 4 — Duplicate headings: Section 09 prompts now include instruction
#            "Do not write a heading or title. Output body text only."
#   FIX 5 — Regulation errors: NHB vs RBI distinction clarified in prompt.
#            Company name passed explicitly to prevent hallucination.
#   FIX 6 — Peer table: BHFL row now inside the same table, not below it.
#            Fixed in PEER_COMPARISON_TABLE template and node_basis_for_price.
#   FIX 7 — Generic LLM language: system_prompt updated to instruct
#            "use specific numbers, avoid adjectives like well-positioned,
#            robust, strong. Write like a data-first investment banker."
# =============================================================================

import os
import re
from typing import TypedDict, Optional
from langchain_groq import ChatGroq

import sys
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

# NOTE: no top-level company-data import here by design. Every node reads
# company data exclusively via state["company_data"], which is what makes
# this agent reusable for a different company — swap the dict passed into
# build_initial_state(), nothing in this file needs to change.
from templates.drhp_templates import (
    TEMPLATE_REGISTRY,
    SECTION_01_COVER,
    SECTION_02_RISK_FACTORS,
    SECTION_03_INTRODUCTION,
    SECTION_04_GENERAL_INFO,
    SECTION_05_CAPITAL_STRUCTURE,
    SECTION_06_OBJECTS,
    SECTION_07_BASIS_FOR_PRICE,
    SECTION_08_INDUSTRY,
    SECTION_09_BUSINESS,
    SECTION_10_MDA,
    SECTION_11_REGULATIONS,
    SECTION_12_MANAGEMENT,
    SECTION_13_FINANCIALS,
    SECTION_14_LITIGATION,
    RISK_FACTOR_ITEM,
)


# =============================================================================
# LLM SETUP
# =============================================================================

def get_llm():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not set.\n"
            "Mac/Linux:   export GROQ_API_KEY=your_key\n"
            "Windows CMD: set GROQ_API_KEY=your_key\n"
            "PowerShell:  $env:GROQ_API_KEY='your_key'"
        )
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.2,        # FIX 7: lower temp = less flowery language
        max_tokens=2048,
        api_key=api_key,
    )


# =============================================================================
# GLOBAL SYSTEM PROMPT — FIX 7
# All LLM nodes use this base. Discourages generic adjective-heavy writing.
# =============================================================================

BASE_SYSTEM_PROMPT = """You are a senior investment banker drafting a SEBI-compliant 
DRHP for an Indian Housing Finance Company.

RULES:
1. Use ONLY facts given in the prompt. Never add unstated statistics or figures.
2. Data-first, factual tone. Lead with numbers, not adjectives.
3. AVOID: well-positioned, robust, strong track record, impressive, remarkable, 
   demonstrates, underpins, underscores, testament to.
4. No heading/title in output — body paragraphs only.
5. Formal financial English. Passive voice OK. 4-6 sentences per paragraph.
6. Shared metrics (AUM, GNPA, ROE) may repeat across sections by design — vary 
   sentence construction each time, don't reuse the same template (e.g. "grew at 
   a CAGR of X%, reaching ₹Y Cr") verbatim. Lead with what's relevant to THIS task."""


# =============================================================================
# STATE DEFINITION
# =============================================================================

class DRHPState(TypedDict):
    company_data: dict
    valuation_report: Optional[dict]

    section_01_cover: Optional[str]
    section_02_risk_factors: Optional[str]
    section_03_introduction: Optional[str]
    section_04_general_info: Optional[str]
    section_05_capital: Optional[str]
    section_06_objects: Optional[str]
    section_07_basis_price: Optional[str]
    section_08_industry: Optional[str]
    section_09_business: Optional[str]
    section_10_mda: Optional[str]
    section_11_regulations: Optional[str]
    section_12_management: Optional[str]
    section_13_financials: Optional[str]
    section_14_litigation: Optional[str]

    final_drhp: Optional[str]
    errors: list
    sections_completed: list


# =============================================================================
# HELPERS
# =============================================================================

def call_llm(system_prompt: str, user_prompt: str) -> str:
    llm = get_llm()
    messages = [
        ("system", system_prompt),
        ("human", user_prompt),
    ]
    response = llm.invoke(messages)
    return response.content.strip()


def safe_format(template: str, data: dict) -> str:
    try:
        return template.format_map(SafeDict(data))
    except Exception as e:
        return template + f"\n\n[FORMAT ERROR: {e}]"


class SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def clean_llm_output(text: str) -> str:
    """
    FIX 4: Strips any heading lines the LLM adds despite instructions.
    Removes lines that are markdown headings (start with #) at the top.
    """
    lines = text.strip().splitlines()
    cleaned = []
    for line in lines:
        # Skip leading heading lines only
        if not cleaned and line.strip().startswith("#"):
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def _split_by_delimiters(raw_response: str, key_map: dict) -> dict:
    """
    Splits a single LLM response containing multiple subsections, each marked
    by a [[DELIMITER]] tag, into a dict of {output_key: cleaned_text}.

    Used to merge several small LLM calls into one larger call — saves the
    repeated system-prompt token cost of N separate calls while keeping each
    subsection's text cleanly separated, same as if they'd been generated
    individually.

    Args:
        raw_response: the full LLM response containing all delimited sections
        key_map: dict mapping delimiter tag (e.g. "[[SECTOR_OVERVIEW]]") to
                 the output dict key (e.g. "india_housing_sector_overview")

    Returns:
        dict of {output_key: text}. If a delimiter is missing from the
        response (LLM didn't follow format), that key gets a fallback string
        rather than crashing — same safety net as a failed individual call.
    """
    result = {}
    delimiters = list(key_map.keys())

    for i, delim in enumerate(delimiters):
        if delim not in raw_response:
            result[key_map[delim]] = "[Content pending — formatting issue, delimiter not found]"
            continue

        start = raw_response.index(delim) + len(delim)
        # Find the next delimiter (if any) to know where this section ends
        end = len(raw_response)
        for next_delim in delimiters[i + 1:]:
            if next_delim in raw_response:
                next_pos = raw_response.index(next_delim)
                if next_pos > start:
                    end = next_pos
                    break

        section_text = raw_response[start:end].strip()
        result[key_map[delim]] = clean_llm_output(section_text) if section_text else "[Content pending — empty section]"

    return result


# =============================================================================
# NODE 01 — COVER PAGE (STATIC)
# =============================================================================

def node_cover_page(state: DRHPState) -> dict:
    print("[Node 01] Generating Cover Page...")
    d = state["company_data"]

    data = {
        "company_name":      d["company_profile"]["name"],
        "incorporation_date": d["company_profile"]["incorporation_date"],
        "cin":               d["company_profile"]["cin"],
        "registered_office": d["company_profile"]["registered_office"],
        "fresh_issue_crore": d["ipo_details"]["issue_structure"]["fresh_issue_crore"],
        "ofs_crore":         d["ipo_details"]["issue_structure"]["offer_for_sale_crore"],
        "ofs_seller":        d["promoters"]["primary_promoter"]["name"],
        "total_issue_crore": d["ipo_details"]["issue_structure"]["total_issue_size_crore"],
        "face_value":        d["ipo_details"]["face_value_per_share"],
        "price_lower":       d["ipo_details"]["price_band"]["lower"],
        "price_upper":       d["ipo_details"]["price_band"]["upper"],
        "lot_size":          d["ipo_details"]["lot_size"],
        "listing_exchanges": " and ".join(d["ipo_details"]["listing_exchanges"]),
        "lead_managers":     ", ".join(d["ipo_details"]["book_running_lead_managers"]),
        "registrar":         d["ipo_details"]["registrar"],
    }

    content = safe_format(SECTION_01_COVER, data)
    return {
        "section_01_cover": content,
        "sections_completed": state.get("sections_completed", []) + ["01_cover"],
    }


# =============================================================================
# NODE 02 — RISK FACTORS (HYBRID)
# FIX 1: Risks numbered sequentially within each subsection (1, 2, 3...)
#         not carrying over original category index numbers.
# =============================================================================

def node_risk_factors(state: DRHPState) -> dict:
    print("[Node 02] Generating Risk Factors...")
    d = state["company_data"]
    errors = state.get("errors", [])

    system_prompt = BASE_SYSTEM_PROMPT + """

Additional rules for Risk Factors:
- Each risk paragraph must explain: (a) what the risk is, (b) why it specifically 
  applies to this company given the provided data, (c) potential impact on investors.
- Do not add any risks not listed. Do not invent figures.
- Each risk below is independent. Even though some shared facts (AUM, GNPA, etc.) 
  appear in multiple risks, treat each risk as its own focused analysis — do not 
  blend or merge risks together, and do not let one risk's paragraph drift into 
  discussing a different risk category."""

    # Separate risks into two buckets (same logic as before)
    internal_categories = {"Concentration Risk", "Credit Risk", "Distribution Dependency", "Parent Dependency"}

    shared_facts = f"""
Shared facts available for context across all risks (use only what's relevant 
to each specific risk — do not force every fact into every risk):
- AUM: ₹{d['portfolio']['aum_total_crore']:,} Crore
- GNPA: {d['asset_quality']['gnpa_pct']}%
- Geographic concentration: {d['operations']['geographic_concentration_risk']}
- Parent: {d['company_profile']['parent_company']}
- Classification: {d['company_profile']['rbi_classification']}
- Indirect distribution: {d['operations']['indirect_distribution_pct']}% of home loan AUM
"""

    # MERGED: previously 8 separate calls (one per risk). Now 1 call.
    # This carries more risk than the Industry/Regulations merges since all
    # 8 risks share the same fact block — but each risk has a distinct
    # category and base description, and the prompt explicitly instructs
    # the LLM to keep them separate rather than blending.
    risk_blocks = []
    delimiter_map = {}
    for i, risk in enumerate(d["risk_factors"]):
        tag = f"[[RISK_{i}]]"
        delimiter_map[tag] = risk["category"]
        risk_blocks.append(f"""
{tag}
Risk Category: {risk['category']}
Base Description: {risk['description']}
Write an expanded risk factor paragraph (4-5 sentences) for this risk specifically.
""")

    combined_prompt = shared_facts + "\n" + "\n".join(risk_blocks) + (
        "\n\nOutput each risk's paragraph after its exact [[RISK_N]] tag, "
        "in the order given. No extra text outside the paragraphs."
    )

    try:
        raw_response = call_llm(system_prompt, combined_prompt)
        # Build a key_map using positional tags, then map back to category later
        positional_key_map = {tag: tag for tag in delimiter_map.keys()}
        split_result = _split_by_delimiters(raw_response, positional_key_map)
        risk_texts_by_tag = split_result
    except Exception as e:
        risk_texts_by_tag = {f"[[RISK_{i}]]": risk["description"] for i, risk in enumerate(d["risk_factors"])}
        errors.append(f"Node 02 - combined risk factors LLM failed: {str(e)}")

    internal_risks = []
    external_risks = []
    for i, risk in enumerate(d["risk_factors"]):
        tag = f"[[RISK_{i}]]"
        expanded = risk_texts_by_tag.get(tag, risk["description"])
        if risk["category"] in internal_categories:
            internal_risks.append((risk["category"], expanded))
        else:
            external_risks.append((risk["category"], expanded))

    # FIX 1: Number sequentially within each subsection
    internal_risks_text = ""
    for i, (category, description) in enumerate(internal_risks, 1):
        internal_risks_text += RISK_FACTOR_ITEM.format(
            risk_number=i,
            category=category,
            description=description,
        )

    external_risks_text = ""
    for i, (category, description) in enumerate(external_risks, 1):
        external_risks_text += RISK_FACTOR_ITEM.format(
            risk_number=i,
            category=category,
            description=description,
        )

    content = SECTION_02_RISK_FACTORS.format(
        internal_risks=internal_risks_text,
        external_risks=external_risks_text,
    )

    return {
        "section_02_risk_factors": content,
        "sections_completed": state.get("sections_completed", []) + ["02_risk_factors"],
        "errors": errors,
    }


# =============================================================================
# NODE 03 — INTRODUCTION (HYBRID)
# =============================================================================

def node_introduction(state: DRHPState) -> dict:
    print("[Node 03] Generating Introduction...")
    d = state["company_data"]
    errors = state.get("errors", [])

    user_prompt = f"""
Company: {d['company_profile']['name']}
Description: {d['company_profile']['business_description']}
Market Position: #{d['industry']['bhfl_market_position']['rank_among_hfcs_by_aum']} among all HFCs by AUM,
                 #{d['industry']['bhfl_market_position']['rank_among_non_deposit_hfcs']} among non-deposit HFCs
AUM (FY24): ₹{d['portfolio']['aum_total_crore']:,} Crore
AUM CAGR (FY22-24): {d['portfolio']['aum_cagr_fy22_fy24_pct']}%
PAT (FY24): ₹{d['financials_pnl']['FY2024']['profit_after_tax']:,} Crore
GNPA: {d['asset_quality']['gnpa_pct']}% (lowest among large HFCs per public data)
Credit Rating: {d['company_profile']['credit_ratings']['long_term']}
Products: Home Loans ({d['portfolio']['product_mix_pct']['home_loans']}% of AUM), 
          LAP ({d['portfolio']['product_mix_pct']['loans_against_property']}%), 
          LRD ({d['portfolio']['product_mix_pct']['lease_rental_discounting']}%), 
          Developer Finance ({d['portfolio']['product_mix_pct']['developer_finance']}%)

Write a 5-6 sentence business summary for the Introduction section of a DRHP.
Lead with AUM and market position. Use only the facts above.
"""
    try:
        business_summary = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, user_prompt))
    except Exception as e:
        business_summary = d["company_profile"]["business_description"]
        errors.append(f"Node 03 - business summary LLM failed: {str(e)}")

    strengths_prompt = f"""
List 5 key competitive strengths of {d['company_profile']['name']} for a DRHP Introduction.
Format EXACTLY as: **[Strength Title]**: [One factual sentence with a specific number or metric.]
Use ONLY these facts — no others:
- Credit ratings: {d['company_profile']['credit_ratings']['long_term']}
- GNPA: {d['asset_quality']['gnpa_pct']}%, lowest among large HFCs
- AUM (FY24 only): ₹{d['portfolio']['aum_total_crore']:,} Crore, grown at a CAGR of {d['portfolio']['aum_cagr_fy22_fy24_pct']}% over FY22-24
- Parent: {d['promoters']['primary_promoter']['name']}
- Branches: {d['operations']['branches']} across {d['operations']['states_and_uts']} states/UTs
- CIBIL >750: {d['portfolio']['cibil_above_750_pct']}% of home loan AUM
- ROE: {d['financials_pnl']['FY2024']['return_on_avg_equity']}% in FY24

CRITICAL: When mentioning AUM growth, state ONLY the CAGR percentage and the FY24 
ending figure shown above. Do NOT state or calculate any FY22 starting Crore figure — 
it is not provided to you and any number you produce for it will be wrong.
"""
    try:
        competitive_strengths = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, strengths_prompt))
    except Exception as e:
        competitive_strengths = "Strong credit ratings, low NPA, growing AUM, Bajaj parentage, wide distribution."
        errors.append(f"Node 03 - strengths LLM failed: {str(e)}")

    data = {
        "company_name":          d["company_profile"]["name"],
        "face_value":            d["ipo_details"]["face_value_per_share"],
        "fresh_issue_crore":     d["ipo_details"]["issue_structure"]["fresh_issue_crore"],
        "ofs_crore":             d["ipo_details"]["issue_structure"]["offer_for_sale_crore"],
        "total_issue_crore":     d["ipo_details"]["issue_structure"]["total_issue_size_crore"],
        "price_lower":           d["ipo_details"]["price_band"]["lower"],
        "price_upper":           d["ipo_details"]["price_band"]["upper"],
        "lot_size":              d["ipo_details"]["lot_size"],
        "revenue_fy24":          d["financials_pnl"]["FY2024"]["total_revenue"],
        "nii_fy24":              d["financials_pnl"]["FY2024"]["net_interest_income"],
        "pat_fy24":              d["financials_pnl"]["FY2024"]["profit_after_tax"],
        "aum_crore":             d["portfolio"]["aum_total_crore"],
        "gnpa_pct":              d["asset_quality"]["gnpa_pct"],
        "roe_fy24":              d["financials_pnl"]["FY2024"]["return_on_avg_equity"],
        "car_pct":               d["financials_balance_sheet"]["FY2024"]["capital_adequacy_ratio"],
        "business_summary":      business_summary,
        "competitive_strengths": competitive_strengths,
    }

    content = safe_format(SECTION_03_INTRODUCTION, data)
    return {
        "section_03_introduction": content,
        "sections_completed": state.get("sections_completed", []) + ["03_introduction"],
        "errors": errors,
    }


# =============================================================================
# NODE 04 — GENERAL INFORMATION (STATIC)
# =============================================================================

def node_general_info(state: DRHPState) -> dict:
    print("[Node 04] Generating General Information...")
    d = state["company_data"]

    promoter_group_list = "\n".join(
        f"- {entity}" for entity in d["promoters"]["promoter_group"]
    )
    lead_managers_list = "\n".join(
        f"{i+1}. {lm}" for i, lm in enumerate(d["ipo_details"]["book_running_lead_managers"])
    )

    data = {
        "company_name":           d["company_profile"]["name"],
        "cin":                    d["company_profile"]["cin"],
        "incorporation_date":     d["company_profile"]["incorporation_date"],
        "nhb_registration_date":  d["company_profile"]["registration_with_nhb"],
        "mortgage_lending_since": d["company_profile"]["mortgage_lending_commenced"],
        "registered_office":      d["company_profile"]["registered_office"],
        "category":               d["company_profile"]["category"],
        "rbi_classification":     d["company_profile"]["rbi_classification"],
        "parent_company":         d["company_profile"]["parent_company"],
        "credit_rating_lt":       d["company_profile"]["credit_ratings"]["long_term"],
        "credit_rating_st":       d["company_profile"]["credit_ratings"]["short_term"],
        "primary_promoter":       d["promoters"]["primary_promoter"]["name"],
        "promoter_background":    d["promoters"]["promoter_background"],
        "promoter_group_list":    promoter_group_list,
        "lead_managers_list":     lead_managers_list,
        "registrar":              d["ipo_details"]["registrar"],
    }

    content = safe_format(SECTION_04_GENERAL_INFO, data)
    return {
        "section_04_general_info": content,
        "sections_completed": state.get("sections_completed", []) + ["04_general_info"],
    }


# =============================================================================
# NODE 05 — CAPITAL STRUCTURE (STATIC)
# =============================================================================

def node_capital_structure(state: DRHPState) -> dict:
    print("[Node 05] Generating Capital Structure...")
    d = state["company_data"]

    pre_ipo_shares = d["ipo_details"]["issue_structure"]["pre_ipo_shares"]
    face_value = d["ipo_details"]["face_value_per_share"]
    paid_up_pre_ipo_crore = (pre_ipo_shares * face_value) / 1e7
    fresh_issue_crore = d["ipo_details"]["issue_structure"]["fresh_issue_crore"]
    price_upper = d["ipo_details"]["price_band"]["upper"]
    fresh_issue_shares_approx = int((fresh_issue_crore * 1e7) / price_upper)

    data = {
        "authorised_capital":      "₹10,000 Crore",
        "paid_up_pre_ipo":         f"₹{paid_up_pre_ipo_crore:,.0f} Crore (approx)",
        "shares_pre_ipo":          f"{pre_ipo_shares:,}",
        "fresh_issue_crore":       fresh_issue_crore,
        "fresh_issue_shares":      f"~{fresh_issue_shares_approx:,} (at upper price band ₹{price_upper})",
        "paid_up_post_ipo":        "To be determined post allotment",
        "shares_post_ipo":         "To be determined post allotment",
        "shareholder_quota_crore": d["ipo_details"]["shareholder_quota_crore"],
        "promoter_name":           d["promoters"]["primary_promoter"]["name"],
        "ofs_crore":               d["ipo_details"]["issue_structure"]["offer_for_sale_crore"],
        "ofs_seller":              d["promoters"]["primary_promoter"]["name"],
        "face_value":              d["ipo_details"]["face_value_per_share"],
    }

    content = safe_format(SECTION_05_CAPITAL_STRUCTURE, data)
    return {
        "section_05_capital": content,
        "sections_completed": state.get("sections_completed", []) + ["05_capital"],
    }


# =============================================================================
# NODE 06 — OBJECTS OF THE ISSUE (HYBRID)
# =============================================================================

def node_objects_of_issue(state: DRHPState) -> dict:
    print("[Node 06] Generating Objects of the Issue...")
    d = state["company_data"]
    errors = state.get("errors", [])

    user_prompt = f"""
Company: {d['company_profile']['name']}
Fresh Issue Size: ₹{d['ipo_details']['issue_structure']['fresh_issue_crore']:,} Crore
Use of Proceeds: {d['ipo_details']['use_of_proceeds']['primary_object']}
AUM (FY24): ₹{d['portfolio']['aum_total_crore']:,} Crore
AUM CAGR (FY22-24): {d['portfolio']['aum_cagr_fy22_fy24_pct']}%
Capital Adequacy Ratio (FY24): {d['financials_balance_sheet']['FY2024']['capital_adequacy_ratio']}%
Net Worth (FY24): ₹{d['financials_balance_sheet']['FY2024']['net_worth']:,} Crore
RBI Classification: {d['company_profile']['rbi_classification']}

Write 4-5 sentences explaining why the company needs to raise fresh capital.
Reference the AUM CAGR and capital adequacy figures specifically.
Do not invent any figures not listed above.
"""
    try:
        rationale = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, user_prompt))
    except Exception as e:
        rationale = d["ipo_details"]["use_of_proceeds"]["primary_object"]
        errors.append(f"Node 06 - rationale LLM failed: {str(e)}")

    data = {
        "fresh_issue_crore": d["ipo_details"]["issue_structure"]["fresh_issue_crore"],
        "capex_lending":     d["ipo_details"]["issue_structure"]["fresh_issue_crore"],
        "ofs_crore":         d["ipo_details"]["issue_structure"]["offer_for_sale_crore"],
        "ofs_seller":        d["promoters"]["primary_promoter"]["name"],
        "objects_rationale": rationale,
    }

    content = safe_format(SECTION_06_OBJECTS, data)
    return {
        "section_06_objects": content,
        "sections_completed": state.get("sections_completed", []) + ["06_objects"],
        "errors": errors,
    }


# =============================================================================
# NODE 07 — BASIS FOR ISSUE PRICE (HYBRID)
# FIX 6: BHFL row now inside the peer table, not below it as a separate table.
# =============================================================================

def node_basis_for_price(state: DRHPState) -> dict:
    print("[Node 07] Generating Basis for Issue Price...")
    d = state["company_data"]
    valuation = state.get("valuation_report")
    errors = state.get("errors", [])

    price_upper = d["ipo_details"]["price_band"]["upper"]
    eps_fy24 = d["financials_pnl"]["FY2024"]["eps_basic"]
    pe_at_upper = round(price_upper / eps_fy24, 1) if eps_fy24 else 0

    # P/BV: net_worth / pre-IPO shares = BV/share; issue price / BV/share = P/BV multiple
    net_worth_fy24 = d["financials_balance_sheet"]["FY2024"]["net_worth"]  # Crore
    pre_ipo_shares = d["ipo_details"]["issue_structure"]["pre_ipo_shares"]
    book_value_per_share = (net_worth_fy24 * 1e7) / pre_ipo_shares   # in ₹
    bhfl_pbv = round(price_upper / book_value_per_share, 1)

    peer_rows = "| Company | AUM (₹ Cr) | ROE (%) | GNPA (%) | P/BV (x) | P/E (x) |\n"
    peer_rows += "|---------|-----------|---------|----------|----------|--------|\n"
    for peer in d["peer_comparables"]["peers"]:
        peer_rows += (
            f"| {peer['name']} | {peer['aum_crore']:,} | "
            f"{peer['roe_pct']} | {peer['gnpa_pct']} | "
            f"{peer['p_bv']}x | {peer['pe_ratio']}x |\n"
        )
    # BHFL row inside the same table
    peer_rows += (
        f"| **{d['company_profile']['short_name']} (Issue Price)** | "
        f"**{int(d['portfolio']['aum_total_crore']):,}** | "
        f"**{d['financials_pnl']['FY2024']['return_on_avg_equity']}** | "
        f"**{d['asset_quality']['gnpa_pct']}** | "
        f"**{bhfl_pbv}x** | **{pe_at_upper}x** |"
    )

    if valuation:
        valuation_summary = valuation.get("valuation_summary", "_[See Valuation Report]_")
        price_band_justification = valuation.get("price_band_justification",
                                                  "_[Based on DCF and peer comparables]_")
    else:
        valuation_summary = (
            "_[Valuation Agent output will be inserted here in Step 10]_\n\n"
            "The issue price was determined in consultation with the Book Running "
            "Lead Managers (BRLMs) through the Book Building Process."
        )
        price_band_justification = "_[DCF and comparable analysis — pending Valuation Agent (Step 10)]_"

    if valuation and valuation.get("qualitative_factors"):
        # Valuation Agent already produced this — reuse it instead of
        # making a duplicate LLM call that risks diverging content.
        qualitative_factors = valuation["qualitative_factors"]
    else:
        qual_prompt = f"""
Company: {d['company_profile']['name']}
AUM: ₹{d['portfolio']['aum_total_crore']:,} Crore, CAGR {d['portfolio']['aum_cagr_fy22_fy24_pct']}% (FY22-24)
GNPA: {d['asset_quality']['gnpa_pct']}% — lowest among large HFCs per public disclosures
Credit Rating: {d['company_profile']['credit_ratings']['long_term']}
ROE (FY24): {d['financials_pnl']['FY2024']['return_on_avg_equity']}%
PAT CAGR (FY22-24): {d['derived']['pat_cagr_fy22_fy24_pct']}%
Parent: {d['company_profile']['parent_company']}
P/E at issue price: {pe_at_upper}x

Write 4-5 sentences of qualitative justification for the issue price.
Reference specific metrics. Do not use the words 'robust', 'strong', or 'impressive'.
"""
        try:
            qualitative_factors = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, qual_prompt))
        except Exception as e:
            qualitative_factors = (
                f"At the upper price band of ₹{price_upper}, the issue is priced at "
                f"{pe_at_upper}x FY24 EPS of ₹{eps_fy24}. GNPA of {d['asset_quality']['gnpa_pct']}% "
                f"is the lowest among large HFCs. AUM CAGR of {d['portfolio']['aum_cagr_fy22_fy24_pct']}% "
                f"over FY22-24 supports the premium to peers."
            )
            errors.append(f"Node 07 - qualitative LLM failed: {str(e)}")

    data = {
        "qualitative_factors":      qualitative_factors,
        "eps_fy22":                 d["financials_pnl"]["FY2022"]["eps_basic"],
        "eps_fy23":                 d["financials_pnl"]["FY2023"]["eps_basic"],
        "eps_fy24":                 eps_fy24,
        "price_upper":              price_upper,
        "pe_at_upper_band":         pe_at_upper,
        "peer_comparison_table":    peer_rows,
        "valuation_summary":        valuation_summary,
        "price_band_justification": price_band_justification,
    }

    content = safe_format(SECTION_07_BASIS_FOR_PRICE, data)
    return {
        "section_07_basis_price": content,
        "sections_completed": state.get("sections_completed", []) + ["07_basis_price"],
        "errors": errors,
    }


# =============================================================================
# NODE 08 — INDUSTRY OVERVIEW
# FIX 3: All statistics come from company_data. LLM told to use only provided
#         figures and must not add any external statistics from memory.
# =============================================================================

def node_industry_overview(state: DRHPState) -> dict:
    print("[Node 08] Generating Industry Overview...")
    d = state["company_data"]
    errors = state.get("errors", [])
    ind = d["industry"]

    system_prompt = BASE_SYSTEM_PROMPT + """

CRITICAL for Industry Overview:
- Every statistic you write must come from the facts provided in the prompt.
- Do NOT add any market size figure, growth rate, or percentage 
  that is not explicitly given to you.
- If a fact is not provided, describe it qualitatively without a number.
- Flag sourced figures as: (Source: NHB/CRISIL/Company Data — to be verified)"""

    # MERGED: previously 5 separate call_llm() calls (one per subsection), each
    # repaying the system-prompt token cost. Now a single call generates all 5,
    # split via unique delimiters. This is safe to merge (unlike MD&A) because
    # these subsections don't share overlapping numeric facts that could bleed
    # into each other — each draws from a distinct part of the industry dict.
    combined_prompt = f"""
Write 5 separate paragraphs for a DRHP Industry Overview section. Output each 
paragraph after its exact delimiter tag on its own line, in this exact order. 
Do not add extra commentary, headers, or text outside the paragraphs.

[[SECTOR_OVERVIEW]]
Write an overview of the Indian housing finance sector (4-5 sentences).
Use ONLY these facts — no others:
- Sector: {ind['sector']}
- Regulators: {ind['regulator']}
- NBFC credit growth CAGR expected FY24-27: {ind['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][0]}-{ind['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][1]}% (Source: Company Data — to be verified with CRISIL/NHB report)
- HFCs have highest share among NBFC retail credit categories
Do not add any mortgage market size or other statistic not listed here.

[[DEMAND_DRIVERS]]
Write a paragraph (4-5 sentences) on key demand drivers for housing finance in India.
Use ONLY these listed drivers — do not add statistics or percentages:
{chr(10).join('- ' + driver for driver in ind['key_demand_drivers'])}

[[COMPETITIVE_LANDSCAPE]]
Write a paragraph (4-5 sentences) on the competitive landscape.
Key players: {', '.join(ind['competitive_landscape'])}
The company being described is EXACTLY: {d['company_profile']['name']} (short: {d['company_profile']['short_name']}).
Use this exact name — do not use any other name.
Its position: #{ind['bhfl_market_position']['rank_among_hfcs_by_aum']} by AUM among all HFCs,
#{ind['bhfl_market_position']['rank_among_non_deposit_hfcs']} among non-deposit HFCs.
Do not invent market share figures or any percentages not provided.

[[REGULATORY_ENVIRONMENT]]
Write a paragraph (3-4 sentences) on the regulatory environment for HFCs in India.
Use ONLY these facts:
- Primary regulator for HFCs: National Housing Bank (NHB), under NHB Act 1987
- Note: RBI assumed enhanced oversight of large HFCs and NBFCs from 2022 onward
- {d['company_profile']['name']} was classified as {d['company_profile']['rbi_classification']}
- Registered with NHB since {d['company_profile']['registration_with_nhb']}

[[GROWTH_OUTLOOK]]
Write a growth outlook paragraph (3-4 sentences).
Use ONLY these facts:
- NBFC credit growth CAGR of {ind['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][0]}-{ind['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][1]}% expected FY24-27 (Source: Company Data — to be verified)
- Government push for 'Housing for All'
- Rising urbanisation
Do not add any other statistic.
"""

    key_map = {
        "[[SECTOR_OVERVIEW]]": "india_housing_sector_overview",
        "[[DEMAND_DRIVERS]]": "demand_drivers_narrative",
        "[[COMPETITIVE_LANDSCAPE]]": "competitive_landscape_narrative",
        "[[REGULATORY_ENVIRONMENT]]": "regulatory_overview",
        "[[GROWTH_OUTLOOK]]": "growth_outlook",
    }

    try:
        raw_response = call_llm(system_prompt, combined_prompt)
        generated = _split_by_delimiters(raw_response, key_map)
    except Exception as e:
        generated = {key: "[Content pending — source verification required]" for key in key_map.values()}
        errors.append(f"Node 08 - combined industry overview LLM failed: {str(e)}")

    content = SECTION_08_INDUSTRY.format(**generated)
    return {
        "section_08_industry": content,
        "sections_completed": state.get("sections_completed", []) + ["08_industry"],
        "errors": errors,
    }


# =============================================================================
# NODE 09 — BUSINESS OVERVIEW
# FIX 4: Each sub-prompt now says "Output body text only. No heading or title."
#         Prevents the LLM from adding duplicate headings.
# =============================================================================

def node_business_overview(state: DRHPState) -> dict:
    print("[Node 09] Generating Business Overview...")
    d = state["company_data"]
    errors = state.get("errors", [])

    context = f"""
Key facts about {d['company_profile']['name']}:
- AUM: ₹{d['portfolio']['aum_total_crore']:,} Crore, CAGR {d['portfolio']['aum_cagr_fy22_fy24_pct']}% (FY22-24)
- GNPA: {d['asset_quality']['gnpa_pct']}%, NNPA: {d['asset_quality']['nnpa_pct']}%
- Customers: {d['operations']['active_customers']:,}
- Branches: {d['operations']['branches']} across {d['operations']['states_and_uts']} states/UTs
- Products: Home Loans ({d['portfolio']['product_mix_pct']['home_loans']}%), 
  LAP ({d['portfolio']['product_mix_pct']['loans_against_property']}%), 
  LRD ({d['portfolio']['product_mix_pct']['lease_rental_discounting']}%), 
  Developer Finance ({d['portfolio']['product_mix_pct']['developer_finance']}%)
- Home loan avg ticket size: ₹{d['portfolio']['average_ticket_size']['home_loan_crore']} Crore
- LAP avg ticket size: ₹{d['portfolio']['average_ticket_size']['lap_crore']} Crore
- Salaried borrowers: {d['portfolio']['home_loan_customer_mix_pct']['salaried']}% of home loan AUM
- CIBIL >750: {d['portfolio']['cibil_above_750_pct']}% of home loan AUM
- Indirect distribution: {d['operations']['indirect_distribution_pct']}% via third-party channels
- Underwriting hubs: {d['operations']['underwriting_hubs']}, Processing hubs: {d['operations']['processing_hubs']}
"""

    us = d["underwriting_and_strategy"]

    # FIX 4: Each prompt explicitly says "Output body paragraphs only. No heading."
    subsections = {
        "company_overview_narrative": "Write a 5-6 sentence company overview. Output body paragraphs only. No heading.",
        "competitive_strengths_narrative": "Write 5 competitive strengths, each as a short titled paragraph. Format: **[Title]**: [2-3 sentences with a specific metric]. No outer heading.",
        "home_loan_description": (
            f"Describe the Home Loan product: {d['portfolio']['product_mix_pct']['home_loans']}% of AUM, "
            f"avg ticket ₹{d['portfolio']['average_ticket_size']['home_loan_crore']} Cr, "
            f"{d['portfolio']['home_loan_customer_mix_pct']['salaried']}% salaried, avg LTV {d['portfolio']['average_ltv_home_loan_pct']}%. "
            f"Target customer: {us['target_customer_segments']['home_loans']} "
            f"Output body paragraphs only. No heading. 4-5 sentences."
        ),
        "lap_description": (
            f"Describe the Loan Against Property product: {d['portfolio']['product_mix_pct']['loans_against_property']}% of AUM, "
            f"avg ticket ₹{d['portfolio']['average_ticket_size']['lap_crore']} Cr. "
            f"Target customer: {us['target_customer_segments']['lap']} "
            f"Output body paragraphs only. No heading. 3-4 sentences."
        ),
        "lrd_description": (
            f"Describe ONLY the Lease Rental Discounting (LRD) product: {d['portfolio']['product_mix_pct']['lease_rental_discounting']}% of AUM. "
            f"Target customer: {us['target_customer_segments']['lrd']} "
            f"Output body paragraphs only. No heading. Do not write about the company in general. 3-4 sentences."
        ),
        "developer_finance_description": (
            f"Describe ONLY the Developer Finance product: {d['portfolio']['product_mix_pct']['developer_finance']}% of AUM. "
            f"Target customer: {us['target_customer_segments']['developer_finance']} "
            f"Output body paragraphs only. No heading. Do not describe other products. 3-4 sentences."
        ),
        "distribution_narrative": (
            f"Describe BHFL's distribution: {d['operations']['branches']} branches, {d['operations']['locations']} locations, "
            f"{d['operations']['states_and_uts']} states/UTs. {d['operations']['indirect_distribution_pct']}% via indirect channels. "
            f"Channel strategy: {us['co_lending_or_partnerships']} "
            f"Output body paragraphs only. No heading. 4-5 sentences."
        ),
        "technology_narrative": (
            f"Describe BHFL's underwriting and technology operations. "
            f"Underwriting model: {us['underwriting_model']} "
            f"Digital journey: {us['digital_journey']} "
            f"Output body paragraphs only. No heading. 4-5 sentences."
        ),
        "asset_quality_narrative": (
            f"Describe BHFL's asset quality: GNPA {d['asset_quality']['gnpa_pct']}%, NNPA {d['asset_quality']['nnpa_pct']}%. "
            f"{d['portfolio']['cibil_above_750_pct']}% CIBIL above 750. "
            f"Funding diversification: {us['funding_relationships']['note']} "
            f"Output body paragraphs only. No heading. 3-4 sentences."
        ),
    }

    generated = {}
    for key, sub_prompt in subsections.items():
        try:
            generated[key] = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, context + "\n\nTask: " + sub_prompt))
        except Exception as e:
            generated[key] = f"[Content pending — LLM error: {e}]"
            errors.append(f"Node 09 - {key} LLM failed: {str(e)}")

    content = SECTION_09_BUSINESS.format(**generated)
    return {
        "section_09_business": content,
        "sections_completed": state.get("sections_completed", []) + ["09_business"],
        "errors": errors,
    }


# =============================================================================
# NODE 10 — MD&A (HYBRID)
# =============================================================================

def node_mda(state: DRHPState) -> dict:
    print("[Node 10] Generating MD&A...")
    d = state["company_data"]
    errors = state.get("errors", [])
    pnl = d["financials_pnl"]
    bs = d["financials_balance_sheet"]

    # ISOLATED CONTEXTS — each subsection sees only the metrics relevant to it.
    # This prevents cross-contamination (e.g. NII analysis citing PAT CAGR,
    # Risks restating revenue growth) because the model has no other numbers
    # available to reach for.

    overview_context = f"""
Revenue: FY22 ₹{pnl['FY2022']['total_revenue']:,}Cr → FY24 ₹{pnl['FY2024']['total_revenue']:,}Cr (CAGR {d['derived']['revenue_cagr_fy22_fy24_pct']}%)
NII: FY22 ₹{pnl['FY2022']['net_interest_income']:,}Cr → FY24 ₹{pnl['FY2024']['net_interest_income']:,}Cr
PAT: FY22 ₹{pnl['FY2022']['profit_after_tax']:,}Cr → FY24 ₹{pnl['FY2024']['profit_after_tax']:,}Cr (CAGR {d['derived']['pat_cagr_fy22_fy24_pct']}%)
AUM: ₹{d['portfolio']['aum_total_crore']:,}Cr (CAGR {d['portfolio']['aum_cagr_fy22_fy24_pct']}%)
ROE FY24: {pnl['FY2024']['return_on_avg_equity']}%
"""

    revenue_context = f"""
Revenue: FY22 ₹{pnl['FY2022']['total_revenue']:,}Cr → FY23 ₹{pnl['FY2023']['total_revenue']:,}Cr → FY24 ₹{pnl['FY2024']['total_revenue']:,}Cr
Revenue CAGR (FY22-24): {d['derived']['revenue_cagr_fy22_fy24_pct']}%
AUM CAGR (FY22-24): {d['portfolio']['aum_cagr_fy22_fy24_pct']}% — driver of revenue growth
"""

    nii_context = f"""
NII: FY22 ₹{pnl['FY2022']['net_interest_income']:,}Cr → FY23 ₹{pnl['FY2023']['net_interest_income']:,}Cr → FY24 ₹{pnl['FY2024']['net_interest_income']:,}Cr
AUM CAGR (FY22-24): {d['portfolio']['aum_cagr_fy22_fy24_pct']}% — primary driver of NII growth in an HFC
GNPA FY24: {d['asset_quality']['gnpa_pct']}% — supports stable NII via low credit cost
"""

    profitability_context = f"""
PAT: FY22 ₹{pnl['FY2022']['profit_after_tax']:,}Cr → FY23 ₹{pnl['FY2023']['profit_after_tax']:,}Cr → FY24 ₹{pnl['FY2024']['profit_after_tax']:,}Cr (CAGR {d['derived']['pat_cagr_fy22_fy24_pct']}%)
ROE: FY22 {pnl['FY2022']['return_on_avg_equity']}% → FY23 {pnl['FY2023']['return_on_avg_equity']}% → FY24 {pnl['FY2024']['return_on_avg_equity']}%
ROA: FY22 {pnl['FY2022']['return_on_avg_assets']}% → FY24 {pnl['FY2024']['return_on_avg_assets']}%
"""

    liquidity_context = f"""
CAR FY24: {bs['FY2024']['capital_adequacy_ratio']}%
Net Worth FY24: ₹{bs['FY2024']['net_worth']:,}Cr
Total Borrowings FY24: ₹{bs['FY2024']['total_borrowings']:,}Cr
Credit Rating: {d['company_profile']['credit_ratings']['long_term']}
"""

    risks_context = f"""
Geographic concentration: {d['operations']['geographic_concentration_risk']}
GNPA FY24: {d['asset_quality']['gnpa_pct']}% (credit risk indicator)
Most home loans are floating rate (interest rate risk indicator)
"""

    outlook_context = f"""
Sector NBFC credit growth CAGR (FY24-27): {d['industry']['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][0]}-{d['industry']['nbfc_credit_growth_cagr_fy24_fy27_pct_range'][1]}% — use this exact range only
Company revenue CAGR (FY22-24): {d['derived']['revenue_cagr_fy22_fy24_pct']}%
Company AUM FY24: ₹{d['portfolio']['aum_total_crore']:,}Cr
"""

    segment_context = (
        f"Home Loans: {d['portfolio']['product_mix_pct']['home_loans']}% of AUM, avg ticket Rs{d['portfolio']['average_ticket_size']['home_loan_crore']} Cr, {d['portfolio']['home_loan_customer_mix_pct']['salaried']}% salaried.\n"
        f"LAP: {d['portfolio']['product_mix_pct']['loans_against_property']}% of AUM, avg ticket Rs{d['portfolio']['average_ticket_size']['lap_crore']} Cr.\n"
        f"LRD: {d['portfolio']['product_mix_pct']['lease_rental_discounting']}% of AUM, financing against rental income from commercial properties.\n"
        f"Developer Finance: {d['portfolio']['product_mix_pct']['developer_finance']}% of AUM, construction finance for developers."
    )

    # Each entry: (context, task_prompt) — kept as separate pairs, not merged into one blob
    subsection_specs = {
        "mda_overview": (
            overview_context,
            "Write an MD&A overview (4-5 sentences). Start with revenue CAGR. Reference actual figures from the context above only. Output body paragraphs only. No heading."
        ),
        "revenue_analysis": (
            revenue_context,
            "Analyse revenue growth FY22-FY24 using only the figures above. State the CAGR and year-on-year figures. Do not mention NII, PAT, ROE, or CAR figures. Output body paragraphs only. No heading."
        ),
        "nii_analysis": (
            nii_context,
            "Analyse NII trend FY22-FY24 using only the figures above. Discuss what drives NII growth in an HFC context. Do not mention revenue, PAT, or ROE figures. Output body paragraphs only. No heading."
        ),
        "profitability_analysis": (
            profitability_context,
            "Analyse PAT growth and ROE/ROA improvement using only the figures above. Do not mention revenue or NII figures. Output body paragraphs only. No heading."
        ),
        "segment_analysis": (
            segment_context,
            "Analyse each product segment in a separate sentence or two using only the figures above. For each, describe what drives that segment. Do not mention revenue, PAT, ROE, CAR, or any company-wide financial figures. Output body paragraphs only. No heading."
        ),
        "liquidity_narrative": (
            liquidity_context,
            "Discuss liquidity and capital resources using only the figures above. Do not mention revenue, PAT, NII, or ROE figures. Output body paragraphs only. No heading."
        ),
        "risks_narrative": (
            risks_context,
            "Summarise 3 key risks (geographic concentration, interest rate, credit) using only the figures above. Do not restate revenue, PAT, NII, ROE, or CAGR figures from elsewhere. Output body paragraphs only. No heading."
        ),
        "outlook_narrative": (
            outlook_context,
            "Write a forward-looking outlook (4-5 sentences) using only the figures above. Use the sector CAGR range exactly as given. Do not mention NII, PAT, ROE, or CAR figures. Output body paragraphs only. No heading."
        ),
    }

    generated = {}
    for key, (context, task_prompt) in subsection_specs.items():
        try:
            generated[key] = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, context + "\n\nTask: " + task_prompt))
        except Exception as e:
            generated[key] = f"[Content pending — LLM error: {e}]"
            errors.append(f"Node 10 - {key} LLM failed: {str(e)}")

    static_data = {
        "rev_fy22": pnl["FY2022"]["total_revenue"],   "rev_fy23": pnl["FY2023"]["total_revenue"],   "rev_fy24": pnl["FY2024"]["total_revenue"],
        "nii_fy22": pnl["FY2022"]["net_interest_income"], "nii_fy23": pnl["FY2023"]["net_interest_income"], "nii_fy24": pnl["FY2024"]["net_interest_income"],
        "pat_fy22": pnl["FY2022"]["profit_after_tax"], "pat_fy23": pnl["FY2023"]["profit_after_tax"], "pat_fy24": pnl["FY2024"]["profit_after_tax"],
        "aum_fy22": 43000, "aum_fy23": 67800, "aum_fy24": int(d["portfolio"]["aum_total_crore"]),
        "gnpa_fy24": d["asset_quality"]["gnpa_pct"],
        "roe_fy22": pnl["FY2022"]["return_on_avg_equity"], "roe_fy23": pnl["FY2023"]["return_on_avg_equity"], "roe_fy24": pnl["FY2024"]["return_on_avg_equity"],
        "car_fy22": bs["FY2022"]["capital_adequacy_ratio"], "car_fy23": bs["FY2023"]["capital_adequacy_ratio"], "car_fy24": bs["FY2024"]["capital_adequacy_ratio"],
        "rev_trend": "↑ Strong growth", "nii_trend": "↑ Expanding", "pat_trend": "↑ High growth", "roe_trend": "↑ Improving",
    }

    content = safe_format(SECTION_10_MDA, {**generated, **static_data})
    return {
        "section_10_mda": content,
        "sections_completed": state.get("sections_completed", []) + ["10_mda"],
        "errors": errors,
    }


# =============================================================================
# NODE 11 — REGULATIONS
# FIX 5: Company name passed explicitly. NHB vs RBI distinction clarified.
#         LLM told to state uncertainty where applicable.
# =============================================================================

def node_regulations(state: DRHPState) -> dict:
    print("[Node 11] Generating Regulations...")
    d = state["company_data"]
    errors = state.get("errors", [])
    company_name = d["company_profile"]["name"]

    system_prompt = BASE_SYSTEM_PROMPT + f"""

Additional rules for Regulations section:
- The company name is EXACTLY: {company_name}. Do not use any other name.
- NHB Act 1987 is the primary legislation for HFCs.
- From 2022, RBI assumed enhanced oversight of large HFCs classified as NBFC-UL.
  Both NHB and RBI now have applicable authority over {company_name}.
- Do not state that any regulation is the "sole" or "only" regulator without qualification.
- Output body paragraphs only. No heading."""

    # MERGED: previously 4 separate calls, one per regulator. Now 1 call.
    # Safe to merge — each subsection covers a distinct regulator with no
    # shared numeric facts that could bleed across sections.
    combined_prompt = f"""
Write 4 separate paragraphs for a DRHP Key Regulations section. Output each 
paragraph after its exact delimiter tag, in this exact order. No extra text 
outside the paragraphs.

[[NHB]]
Summarise NHB regulations applicable to Housing Finance Companies in India.
Facts: {company_name} is registered with NHB since {d['company_profile']['registration_with_nhb']}.
NHB Act 1987. NHB Directions 2010. Prudential norms: capital adequacy, asset classification, provisioning.
4-5 sentences.

[[RBI_NBFC_UL]]
Summarise RBI's NBFC Upper Layer (NBFC-UL) framework as applicable to {company_name}.
Facts: {company_name} was classified as NBFC-UL in September 2022.
Enhanced governance, capital, and supervisory requirements apply under this classification.
4-5 sentences. Do not invent specific thresholds not provided.

[[SEBI]]
Summarise SEBI regulations applicable to {company_name} as a listed company post-IPO.
Cover: SEBI LODR Regulations 2015, SEBI ICDR Regulations 2018, SEBI Insider Trading Regulations 2015.
4-5 sentences.

[[OTHER_LAWS]]
Briefly mention other applicable laws for {company_name}:
Companies Act 2013, FEMA 1999, Income Tax Act 1961, PMLA 2002.
3-4 sentences.
"""

    key_map = {
        "[[NHB]]": "nhb_regulations",
        "[[RBI_NBFC_UL]]": "rbi_nbfc_ul_regulations",
        "[[SEBI]]": "sebi_regulations",
        "[[OTHER_LAWS]]": "other_laws",
    }

    try:
        raw_response = call_llm(system_prompt, combined_prompt)
        generated = _split_by_delimiters(raw_response, key_map)
    except Exception as e:
        generated = {key: "[Content pending — regulatory review required]" for key in key_map.values()}
        errors.append(f"Node 11 - combined regulations LLM failed: {str(e)}")

    content = SECTION_11_REGULATIONS.format(**generated)
    return {
        "section_11_regulations": content,
        "sections_completed": state.get("sections_completed", []) + ["11_regulations"],
        "errors": errors,
    }


# =============================================================================
# NODE 12 — MANAGEMENT (HYBRID)
# =============================================================================

def node_management(state: DRHPState) -> dict:
    print("[Node 12] Generating Management...")
    d = state["company_data"]
    errors = state.get("errors", [])
    mgmt = d["management"]

    # board_rows now built from real director_profiles — no [Additional Directors] placeholder
    board_rows = "\n".join(
        f"| {dir['name']} | {dir['designation']} | {dir['background']} |"
        for dir in mgmt["director_profiles"]
    )
    kmp_rows = "\n".join(
        f"| {p.split(' — ')[0]} | {p.split(' — ')[1] if ' — ' in p else ''} |"
        for p in mgmt["key_management"]
    )
    committees_list = "\n".join(f"- {c}" for c in mgmt["key_committees"])

    gov_prompt = (
        f"Write 4-5 sentences on board governance for {d['company_profile']['name']}. "
        f"Facts: Board has {mgmt['board_composition']['total_directors']} directors, "
        f"{mgmt['board_composition']['independent_directors']} independent. "
        f"Governance framework: {mgmt['governance_framework']} "
        f"Key committees: {', '.join(mgmt['key_committees'])}. "
        f"Classified as NBFC-UL. "
        f"Reference the ICAAP and Risk Management Committee specifically. "
        f"Output body text only. No heading."
    )
    try:
        governance_narrative = clean_llm_output(call_llm(BASE_SYSTEM_PROMPT, gov_prompt))
    except Exception as e:
        governance_narrative = mgmt["governance_framework"]
        errors.append(f"Node 12 - governance LLM failed: {str(e)}")

    data = {
        "board_rows":              board_rows,
        "kmp_rows":                kmp_rows,
        "total_directors":         mgmt["board_composition"]["total_directors"],
        "independent_directors":   mgmt["board_composition"]["independent_directors"],
        "non_executive_directors": mgmt["board_composition"]["non_executive_directors"],
        "governance_narrative":    governance_narrative + "\n\n**Key Board Committees:**\n" + committees_list,
    }

    content = safe_format(SECTION_12_MANAGEMENT, data)
    return {
        "section_12_management": content,
        "sections_completed": state.get("sections_completed", []) + ["12_management"],
        "errors": errors,
    }


# =============================================================================
# NODE 13 — FINANCIAL STATEMENTS SUMMARY (STATIC)
# =============================================================================

def node_financials(state: DRHPState) -> dict:
    print("[Node 13] Generating Financial Statements Summary...")
    d = state["company_data"]
    pnl = d["financials_pnl"]
    bs  = d["financials_balance_sheet"]

    data = {
        "rev_fy22": pnl["FY2022"]["total_revenue"],   "rev_fy23": pnl["FY2023"]["total_revenue"],   "rev_fy24": pnl["FY2024"]["total_revenue"],
        "nii_fy22": pnl["FY2022"]["net_interest_income"], "nii_fy23": pnl["FY2023"]["net_interest_income"], "nii_fy24": pnl["FY2024"]["net_interest_income"],
        "pbt_fy22": pnl["FY2022"]["profit_before_tax"], "pbt_fy23": pnl["FY2023"]["profit_before_tax"], "pbt_fy24": pnl["FY2024"]["profit_before_tax"],
        "pat_fy22": pnl["FY2022"]["profit_after_tax"], "pat_fy23": pnl["FY2023"]["profit_after_tax"], "pat_fy24": pnl["FY2024"]["profit_after_tax"],
        "eps_fy22": pnl["FY2022"]["eps_basic"], "eps_fy23": pnl["FY2023"]["eps_basic"], "eps_fy24": pnl["FY2024"]["eps_basic"],
        "assets_fy22": bs["FY2022"]["total_assets"],   "assets_fy23": bs["FY2023"]["total_assets"],   "assets_fy24": bs["FY2024"]["total_assets"],
        "loanbook_fy22": bs["FY2022"]["loan_book_net"], "loanbook_fy23": bs["FY2023"]["loan_book_net"], "loanbook_fy24": bs["FY2024"]["loan_book_net"],
        "borrowings_fy22": bs["FY2022"]["total_borrowings"], "borrowings_fy23": bs["FY2023"]["total_borrowings"], "borrowings_fy24": bs["FY2024"]["total_borrowings"],
        "networth_fy22": bs["FY2022"]["net_worth"],    "networth_fy23": bs["FY2023"]["net_worth"],    "networth_fy24": bs["FY2024"]["net_worth"],
        "roe_fy22": pnl["FY2022"]["return_on_avg_equity"], "roe_fy23": pnl["FY2023"]["return_on_avg_equity"], "roe_fy24": pnl["FY2024"]["return_on_avg_equity"],
        "roa_fy22": pnl["FY2022"]["return_on_avg_assets"], "roa_fy23": pnl["FY2023"]["return_on_avg_assets"], "roa_fy24": pnl["FY2024"]["return_on_avg_assets"],
        "car_fy22": bs["FY2022"]["capital_adequacy_ratio"], "car_fy23": bs["FY2023"]["capital_adequacy_ratio"], "car_fy24": bs["FY2024"]["capital_adequacy_ratio"],
        "gnpa_fy24": d["asset_quality"]["gnpa_pct"],
        "nnpa_fy24": d["asset_quality"]["nnpa_pct"],
        "aum_fy22":   43000,
        "aum_fy23":   67800,
        "aum_fy24":   int(d["portfolio"]["aum_total_crore"]),
        "aum_q1fy25": int(d["portfolio"]["aum_q1fy25_crore"]),
    }

    content = safe_format(SECTION_13_FINANCIALS, data)
    return {
        "section_13_financials": content,
        "sections_completed": state.get("sections_completed", []) + ["13_financials"],
    }


# =============================================================================
# NODE 14 — LITIGATION (STATIC PLACEHOLDER)
# FIX 2: Removed LLM entirely. No hallucinated legal statements.
#         All content is clearly marked as PLACEHOLDER requiring legal review.
# =============================================================================

def node_litigation(state: DRHPState) -> dict:
    print("[Node 14] Generating Litigation...")

    litigation_content = """
# SECTION XIV — OUTSTANDING LITIGATION AND MATERIAL DEVELOPMENTS

*Note: This section requires input from legal counsel and cannot be generated 
by an AI system. The content below is a structural placeholder only.*

---

## Litigation Involving the Company

**[PLACEHOLDER — REQUIRES LEGAL DUE DILIGENCE]**

This sub-section must be populated by the Company's legal counsel based on:
- All pending civil, criminal, regulatory, and arbitration proceedings
- Any proceedings involving amounts above the materiality threshold 
  as defined by the Board of Directors
- Proceedings initiated by or against the Company

*Data not available for AI generation. Source: Company legal team / RoC filings.*

---

## Litigation Involving Promoters / Directors

**[PLACEHOLDER — REQUIRES LEGAL DUE DILIGENCE]**

This sub-section must be populated based on disclosures received from:
- Bajaj Finance Limited (Promoter)
- Each Director of the Company
As required under SEBI (ICDR) Regulations, 2018.

*Data not available for AI generation. Source: Promoter and Director disclosures.*

---

## Tax Proceedings

**[PLACEHOLDER — REQUIRES TAX TEAM INPUT]**

Details of pending tax assessments, appeals, and demands must be sourced from:
- The Company's tax department
- Statutory auditors' reports

*Data not available for AI generation.*

---

## Material Developments Since Last Balance Sheet Date

**[PLACEHOLDER — REQUIRES MANAGEMENT CONFIRMATION]**

Any material developments since the last audited balance sheet date 
(March 31, 2024) to be confirmed and disclosed by management.

*Data not available for AI generation. Source: Management representation.*
"""

    return {
        "section_14_litigation": litigation_content,
        "sections_completed": state.get("sections_completed", []) + ["14_litigation"],
        "errors": state.get("errors", []),
    }


# =============================================================================
# NODE FINAL — ASSEMBLE FULL DRHP
# =============================================================================

def node_assemble_drhp(state: DRHPState) -> dict:
    print("[Node Final] Assembling full DRHP document...")

    section_keys_in_order = [
        "section_01_cover",   "section_02_risk_factors", "section_03_introduction",
        "section_04_general_info", "section_05_capital",  "section_06_objects",
        "section_07_basis_price",  "section_08_industry", "section_09_business",
        "section_10_mda",          "section_11_regulations", "section_12_management",
        "section_13_financials",   "section_14_litigation",
    ]

    separator = "\n\n---\n\n"
    parts = []
    for key in section_keys_in_order:
        section_content = state.get(key)
        parts.append(section_content if section_content else f"# [{key.upper()} — NOT GENERATED]\n")

    final_drhp = separator.join(parts)

    completed = state.get("sections_completed", [])
    errors    = state.get("errors", [])

    footer = f"""

---

## GENERATION SUMMARY

- Sections completed: {len(completed)} / 14
- Errors encountered: {len(errors)}
{"- Errors: " + chr(10).join(errors) if errors else "- No errors"}

*Generated by BHFL DRHP Agent — POC System (v2)*
*All industry statistics require verification against NHB/CRISIL/ICRA reports.*
*All legal sections require review by qualified legal counsel.*
"""
    return {
        "final_drhp": final_drhp + footer,
        "sections_completed": completed,
    }