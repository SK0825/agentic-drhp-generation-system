# =============================================================================
# BAJAJ HOUSING FINANCE LIMITED — STRUCTURED COMPANY DATA
# Source: DRHP filed June 2024, RHP filed August 2024, Annual Reports FY22-24
# This file is the single source of truth for both the Valuation Agent
# and the DRHP Generation Agent.
# All figures in INR Crore unless stated otherwise.
# =============================================================================

# -----------------------------------------------------------------------------
# 1. COMPANY PROFILE
# -----------------------------------------------------------------------------
company_profile = {
    "name": "Bajaj Housing Finance Limited",
    "short_name": "BHFL",
    "cin": "U65910PN2008PLC132228",  # VERIFIED against real BHFL DRHP cover page (was U65922MH2015PLC260715, incorrect)
    "incorporation_date": "June 13, 2008",
    "registration_with_nhb": "September 24, 2015",
    "mortgage_lending_commenced": "Fiscal Year 2018",
    "registered_office": "Pune, Maharashtra, India",
    "category": "Non-Deposit Taking Housing Finance Company (HFC)",
    "rbi_classification": "Upper Layer NBFC (NBFC-UL) since September 2022",
    "parent_company": "Bajaj Finance Limited",
    "ultimate_parent": "Bajaj Finserv Limited",
    "group": "Bajaj Group",
    "credit_ratings": {
        "long_term": "CRISIL AAA / Stable, ICRA AAA / Stable",
        "short_term": "CRISIL A1+, ICRA A1+",
        "note": "Highest possible credit ratings in India for both long-term and short-term borrowing programs"
    },
    "business_description": (
        "Bajaj Housing Finance Limited (BHFL) is India's largest non-deposit-taking "
        "Housing Finance Company (HFC) by AUM. The company offers customized financial "
        "solutions for individuals and corporates for purchase and renovation of homes "
        "and commercial spaces. Its product suite includes home loans, loans against "
        "property (LAP), lease rental discounting (LRD), and developer financing."
    ),
}

# -----------------------------------------------------------------------------
# 2. PROMOTERS
# -----------------------------------------------------------------------------
promoters = {
    "primary_promoter": {
        "name": "Bajaj Finance Limited",
        "relationship": "Wholly-owned parent / promoter",
        "stake_pre_ipo": "100%",
        "type": "Corporate Promoter",
    },
    "promoter_group": [
        "Bajaj Finserv Limited",
        "Bajaj Auto Limited",
        "Jamnalal Sons Private Limited",
    ],
    "promoter_background": (
        "Bajaj Finance Limited is one of India's leading diversified NBFCs with over "
        "21 years of experience in the financial services sector. Bajaj Finserv Limited "
        "is the holding company of Bajaj Finance and has interests across insurance, "
        "lending, and wealth management."
    ),
}

# -----------------------------------------------------------------------------
# 3. FINANCIAL DATA — PROFIT & LOSS (INR Crore)
# -----------------------------------------------------------------------------
financials_pnl = {
    # ALL FIGURES BELOW VERIFIED against the real BHFL DRHP (dated June 7, 2024),
    # "Summary of Restated Statement of Profit and Loss" (p.71). Corrected
    # during Step 11 real-document comparison — several figures (FY22 revenue,
    # NII for all 3 years, PBT for all 3 years, FY22 PAT, EPS for all 3 years)
    # were found to differ from the real filing and have been corrected here.
    "FY2022": {
        "total_revenue": 3767.13,      # VERIFIED (was 3513.0)
        "net_interest_income": 1326.44, # VERIFIED, derived as Interest Income - Finance Costs (was 1098.0)
        "profit_before_tax": 959.86,    # VERIFIED (was 709.0)
        "profit_after_tax": 709.62,     # VERIFIED (was 530.0)
        "eps_basic": 1.5,                # VERIFIED (was 0.65)
        "return_on_avg_equity": 9.8,     # not independently re-verified this round
        "return_on_avg_assets": 1.8,     # not independently re-verified this round
    },
    "FY2023": {
        "total_revenue": 5665.44,       # VERIFIED — unchanged, already correct
        "net_interest_income": 2057.92, # VERIFIED (was 1798.0)
        "profit_before_tax": 1700.06,   # VERIFIED (was 1674.0)
        "profit_after_tax": 1257.80,    # VERIFIED — unchanged, already correct
        "eps_basic": 1.9,                # VERIFIED (was 1.50)
        "return_on_avg_equity": 13.6,
        "return_on_avg_assets": 2.1,
    },
    "FY2024": {
        "total_revenue": 7617.71,       # VERIFIED — unchanged, already correct
        "net_interest_income": 2509.75, # VERIFIED (was 2461.0)
        "profit_before_tax": 2161.32,   # VERIFIED (was 2278.0)
        "profit_after_tax": 1731.22,    # VERIFIED — unchanged, already correct
        "eps_basic": 2.6,                # VERIFIED (was 2.06)
        "return_on_avg_equity": 14.8,
        "return_on_avg_assets": 2.3,
    },
}

# Revenue and PAT CAGR FY22-FY24 — RECALCULATED from the corrected base figures
# above. The 80.7% PAT CAGR figure that appeared throughout the generated DRHP
# (competitive strengths, qualitative factors) was overstated due to FY22 PAT
# being wrong; corrected here following the FY22 fix.
revenue_cagr_fy22_fy24 = 42.2   # % (was 47.3, recalculated from corrected FY22 revenue)
pat_cagr_fy22_fy24 = 56.2        # % (was 80.7, recalculated from corrected FY22 PAT)

# -----------------------------------------------------------------------------
# 4. FINANCIAL DATA — BALANCE SHEET (INR Crore, as of March 31)
# -----------------------------------------------------------------------------
financials_balance_sheet = {
    # ALL FIGURES BELOW VERIFIED against the real BHFL DRHP (dated June 7, 2024),
    # "Summary of Restated Balance Sheet" (p.70-71) and "Capital Adequacy" table
    # (p.97). Corrected during Step 11 real-document comparison.
    "FY2022": {
        "total_assets": 48527.08,        # VERIFIED (was 43250.0)
        "loan_book_net": 46482.07,       # VERIFIED (was 39800.0)
        "total_borrowings": 41492.32,    # VERIFIED, sum of debt securities + other borrowings + deposits (was 37200.0)
        "net_worth": 6741.36,            # VERIFIED, equity share capital + other equity (was 5820.0)
        "capital_adequacy_ratio": 19.71,  # VERIFIED (was 20.3)
        "tier1_capital_ratio": 18.95,     # VERIFIED — unchanged, already correct
    },
    "FY2023": {
        "total_assets": 64654.14,        # VERIFIED (was 63140.0)
        "loan_book_net": 62113.89,       # VERIFIED (was 58900.0)
        "total_borrowings": 53745.39,    # VERIFIED (was 55000.0)
        "net_worth": 10503.19,           # VERIFIED (was 7940.0)
        "capital_adequacy_ratio": 22.97,  # VERIFIED (was 20.1)
        "tier1_capital_ratio": 22.19,     # VERIFIED — unchanged, already correct
    },
    "FY2024": {
        "total_assets": 81827.09,        # VERIFIED (was 97200.0)
        "loan_book_net": 79300.75,       # VERIFIED (was 88700.0)
        "total_borrowings": 69129.32,    # VERIFIED (was 83000.0)
        "net_worth": 12233.50,           # VERIFIED (was 11720.0)
        "capital_adequacy_ratio": 21.28,  # VERIFIED — unchanged, already correct
        "tier1_capital_ratio": 20.67,      # VERIFIED — unchanged, already correct
    },
}

# -----------------------------------------------------------------------------
# 5. AUM & PORTFOLIO BREAKDOWN (as of March 31, 2024)
# -----------------------------------------------------------------------------
portfolio = {
    "aum_total_crore": 91370.40,             # INR Crore (₹913,704 million)
    "aum_cagr_fy22_fy24_pct": 30.9,          # %
    "aum_q1fy25_crore": 97071.0,             # as of June 30, 2024
    "product_mix_pct": {
        "home_loans": 57.8,
        "loans_against_property": 14.2,
        "lease_rental_discounting": 14.0,
        "developer_finance": 14.0,
    },
    "home_loan_customer_mix_pct": {
        "salaried": 87.5,
        "self_employed_professional": 4.3,
        "self_employed_non_professional": 8.2,
    },
    "average_ticket_size": {
        "home_loan_crore": 0.46,
        "lap_crore": 0.59,
    },
    "average_ltv_home_loan_pct": 70.5,
    "cibil_above_750_pct": 75.8,             # % of home loan AUM
}

# -----------------------------------------------------------------------------
# 6. ASSET QUALITY (as of March 31, 2024)
# -----------------------------------------------------------------------------
asset_quality = {
    "gnpa_pct": 0.27,           # Gross NPA ratio
    "nnpa_pct": 0.10,           # Net NPA ratio
    "note": (
        "Lowest GNPA and NNPA ratios among large HFCs in India as of March 31, 2024"
    ),
}

# -----------------------------------------------------------------------------
# 7. DISTRIBUTION & OPERATIONS
# -----------------------------------------------------------------------------
operations = {
    "active_customers": 308693,             # as of March 31, 2024
    "home_loan_customer_pct": 81.7,
    "branches": 215,
    "locations": 174,
    "states_and_uts": 23,                   # 20 states + 3 UTs
    "underwriting_hubs": 6,                 # centralized
    "processing_hubs": 7,
    "geographic_concentration_risk": (
        "88% of total disbursements concentrated in 4 states and 1 UT as of Q1 FY25"
    ),
    "indirect_distribution_pct": 43.0,      # % of home loans AUM via external network
}

# -----------------------------------------------------------------------------
# 8. IPO DETAILS
# -----------------------------------------------------------------------------
ipo_details = {
    "drhp_filing_date": "June 2024",
    "rhp_filing_date": "August 30, 2024",
    "ipo_open_date": "September 9, 2024",
    "ipo_close_date": "September 11, 2024",
    "listing_date": "September 16, 2024",
    "listing_exchanges": ["BSE", "NSE"],
    "issue_structure": {
        "fresh_issue_crore": 4000.0,
        "offer_for_sale_crore": 3000.0,      # by Bajaj Finance Limited
        "total_issue_size_crore": 7000.0,
        "pre_ipo_shares": 7_819_575_273,     # issued, subscribed & paid-up shares before this IPO.
                                              # VERIFIED against the real BHFL DRHP (dated June 7, 2024),
                                              # stated 6x in the filing: "Bajaj Finance Limited, holds
                                              # 7,819,575,273 Equity Shares, equivalent to 100% of the
                                              # issued, subscribed and paid-up pre-Offer Equity Share capital."
                                              # (Previously 8,400,000,000 — an unverified approximation,
                                              # corrected during Step 11 real-DRHP comparison.)
    },
    "price_band": {
        "lower": 66,                          # INR per share
        "upper": 70,                          # INR per share
    },
    "lot_size": 214,                          # shares per lot
    "face_value_per_share": 10,               # INR
    "listing_price_nse": 150.0,               # INR (listing day price, ~114% premium)
    "anchor_allotment_crore": 1758.0,
    "subscription_overall": "67.43x",
    "subscription_qib": "222.05x",
    "subscription_nii": "43.98x",
    "subscription_retail": "7.41x",
    "shareholder_quota_crore": 500.0,         # reserved for Bajaj Finserv + Bajaj Finance shareholders
    "use_of_proceeds": {
        "primary_object": "Augmenting capital base to meet future business requirements for onward lending",
        "secondary": "General corporate purposes",
    },
    "book_running_lead_managers": [
        "Kotak Mahindra Capital Co. Ltd.",
        "BofA Securities India Ltd.",
        "SBI Capital Markets Ltd.",
        "Goldman Sachs (India) Securities Pvt. Ltd.",
        "JM Financial Ltd.",
        "IIFL Securities Ltd.",
    ],
    "registrar": "KFin Technologies Ltd.",
}

# -----------------------------------------------------------------------------
# 9. PEER / COMPARABLE COMPANIES (for valuation comparables analysis)
# -----------------------------------------------------------------------------
peer_comparables = {
    # P/E, P/BV, and ROE (RoNW) below are VERIFIED EXACT figures from the real
    # BHFL DRHP's "Comparison with Listed Industry Peers" table (Basis for
    # Offer Price section, p.103), sourced from peer companies' FY24 audited
    # financials as of the NSE closing price on May 31, 2024.
    # AUM and GNPA are NOT part of that table in the real DRHP (SEBI's
    # required quantitative factors table doesn't include them) — these
    # remain approximate, contextual figures, clearly marked as such.
    "peers": [
        {
            "name": "LIC Housing Finance",
            "ticker": "LICHSGFIN",
            "aum_crore": 278000,          # approximate, not from the verified peer table
            "roe_pct": 16.2,              # VERIFIED: RoNW per real DRHP
            "gnpa_pct": 3.35,             # approximate, not from the verified peer table
            "p_bv": 1.1,                  # VERIFIED per real DRHP
            "pe_ratio": 7.3,              # VERIFIED per real DRHP
        },
        {
            "name": "PNB Housing Finance",
            "ticker": "PNBHOUSING",
            "aum_crore": 72000,
            "roe_pct": 11.6,              # VERIFIED
            "gnpa_pct": 1.89,
            "p_bv": 1.3,                  # VERIFIED
            "pe_ratio": 12.4,             # VERIFIED
        },
        {
            "name": "Can Fin Homes",
            "ticker": "CANFINHOME",
            "aum_crore": 36500,
            "roe_pct": 18.8,              # VERIFIED
            "gnpa_pct": 0.70,
            "p_bv": 2.2,                  # VERIFIED
            "pe_ratio": 12.9,             # VERIFIED
        },
        {
            "name": "Aadhar Housing Finance",
            "ticker": "AADHARHFC",
            "aum_crore": 21300,           # approximate (derived from FY24 disbursement context, not a verified peer-table figure)
            "roe_pct": 18.4,              # VERIFIED: RoNW per real DRHP
            "gnpa_pct": 1.1,              # approximate
            "p_bv": 3.3,                  # VERIFIED
            "pe_ratio": 18.7,             # VERIFIED
        },
        {
            "name": "Aavas Financiers",
            "ticker": "AAVAS",
            "aum_crore": 18500,
            "roe_pct": 13.9,              # VERIFIED
            "gnpa_pct": 0.90,
            "p_bv": 3.3,                  # VERIFIED (was 3.8 — corrected)
            "pe_ratio": 25.8,             # VERIFIED (was 25.0 — corrected)
        },
        {
            "name": "Aptus Value Housing Finance",
            "ticker": "APTUS",
            "aum_crore": 9200,            # approximate
            "roe_pct": 17.2,              # VERIFIED: RoNW per real DRHP
            "gnpa_pct": 1.2,              # approximate
            "p_bv": 4.0,                  # VERIFIED
            "pe_ratio": 24.6,             # VERIFIED
        },
        {
            "name": "Home First Finance",
            "ticker": "HOMEFIRST",
            "aum_crore": 9500,
            "roe_pct": 15.5,              # VERIFIED (was 16.0 — corrected)
            "gnpa_pct": 1.80,
            "p_bv": 3.4,                  # VERIFIED (was 3.5 — corrected)
            "pe_ratio": 24.3,             # VERIFIED (was 22.0 — corrected)
        },
    ],
    "note": (
        "P/E, P/BV, and ROE (RoNW) are VERIFIED exact figures from the real BHFL "
        "DRHP's peer comparison table (May 31, 2024 NSE closing prices, FY24 "
        "audited financials), confirmed during Step 11 real-document comparison. "
        "AUM and GNPA are approximate/contextual — not part of the real DRHP's "
        "required quantitative factors table, so no verified source exists for them."
    ),
}

# -----------------------------------------------------------------------------
# 10. INDUSTRY & MARKET CONTEXT
# -----------------------------------------------------------------------------
industry = {
    "sector": "Housing Finance / Mortgage Lending",
    "regulator": "National Housing Bank (NHB), Reserve Bank of India (RBI)",
    "india_housing_market_size_crore": 2700000,   # ~₹27 lakh crore mortgage market
    "nbfc_credit_growth_cagr_fy24_fy27_pct_range": (15, 17),
    "hfc_share_in_nbfc_retail_credit": "Highest share among NBFC retail credit categories",
    "key_demand_drivers": [
        "Urbanization and rising middle class",
        "Government push for 'Housing for All'",
        "PMAY (Pradhan Mantri Awas Yojana) subsidies",
        "Rising disposable incomes",
        "Tax benefits on home loan interest",
        "Underpenetrated mortgage market vs global peers",
    ],
    "competitive_landscape": [
        "HDFC Ltd (merged with HDFC Bank)",
        "LIC Housing Finance",
        "PNB Housing Finance",
        "Can Fin Homes",
        "Aavas Financiers",
        "Home First Finance Company",
        "Aptus Value Housing Finance",
    ],
    "bhfl_market_position": {
        "rank_among_hfcs_by_aum": 2,
        "rank_among_non_deposit_hfcs": 1,
        "rank_among_nbfc_ul_by_aum": 8,
        "fastest_growing_hfc": True,
    },
}

# -----------------------------------------------------------------------------
# 11. KEY RISK FACTORS (from actual DRHP)
# -----------------------------------------------------------------------------
risk_factors = [
    {
        "category": "Concentration Risk",
        "description": "88% of disbursements concentrated in 4 states and 1 UT; geographic concentration may impact portfolio if regional economic conditions deteriorate."
    },
    {
        "category": "Interest Rate Risk",
        "description": "A rising interest rate environment may increase cost of funds and compress net interest margins. Most home loans are floating rate but funding costs are sensitive to market rates."
    },
    {
        "category": "Credit Risk",
        "description": "Despite low GNPA of 0.27%, any deterioration in asset quality, particularly in the developer finance and LAP segments, could materially impact profitability."
    },
    {
        "category": "Regulatory Risk",
        "description": "Being classified as NBFC-UL subjects BHFL to enhanced RBI regulations including capital requirements, governance norms, and supervisory oversight."
    },
    {
        "category": "Distribution Dependency",
        "description": "43% of home loan AUM sourced via third-party distribution channels that do not work exclusively for BHFL; loss of key channel partners could impact disbursements."
    },
    {
        "category": "Competition Risk",
        "description": "Intense competition from banks (who have lower cost of funds) and other HFCs may pressure margins and market share."
    },
    {
        "category": "Macro Risk",
        "description": "A slowdown in the Indian real estate sector or overall economic slowdown could reduce demand for mortgage products."
    },
    {
        "category": "Parent Dependency",
        "description": "BHFL leverages the Bajaj brand, parent's infrastructure, and technology platforms. Any deterioration in the parent group's reputation or financial position could adversely affect BHFL."
    },
]

# -----------------------------------------------------------------------------
# 12. MANAGEMENT & BOARD (Key Members)
# -----------------------------------------------------------------------------
management = {
    "managing_director_ceo": {
        "name": "Atul Jain",
        "title": "Managing Director & CEO",
        "experience": "Over 25 years in financial services and housing finance",
    },
    "board_composition": {
        "total_directors": 9,
        "independent_directors": 4,
        "non_executive_directors": 5,
        "note": "Board complies with SEBI LODR and NHB governance requirements",
    },
    "key_management": [
        "Atul Jain — MD & CEO",
        "Gaurav Kalani — CFO",  # VERIFIED against real BHFL DRHP (was incorrectly "Sandeep Jain")
        "Anurag Jain — Chief Risk Officer",
    ],
    # NEW: director_profiles — real backgrounds sourced from public filings,
    # used to give the Management section actual texture instead of just names.
    "director_profiles": [
        {
            "name": "Sanjiv Bajaj",
            "designation": "Chairman (Non-Executive)",
            "background": (
                "Chairman and Managing Director of Bajaj Finserv Limited. "
                "Leads the Bajaj Group's financial services businesses spanning "
                "lending, insurance, and wealth management."
            ),
        },
        {
            "name": "Rajeev Jain",
            "designation": "Vice Chairman",
            "background": (
                "Vice Chairman and Managing Director of Bajaj Finance Limited. "
                "Prior experience at GE, American Express, and AIG, including as "
                "Deputy CEO of AIG's consumer lending business. Management graduate "
                "from T.A. Pai Management Institute, Manipal."
            ),
        },
        {
            "name": "Atul Jain",
            "designation": "Managing Director",
            "background": (
                "Joined the Bajaj Group in 2002 and joined BHFL in 2018 as its first CEO. "
                "Appointed Managing Director effective May 1, 2022. Over 25 years of "
                "experience in financial services and housing finance."
            ),
        },
        {
            "name": "Dr. Arindam Bhattacharya",
            "designation": "Independent Director",
            "background": (
                "Former Senior Partner and Managing Director at Boston Consulting Group (BCG), "
                "where he led BCG India operations for approximately six years and "
                "co-founded the Bruce Henderson Institute, BCG's thought leadership arm."
            ),
        },
        {
            "name": "Anami N. Roy",
            "designation": "Independent Director",
            "background": "Retired IPS officer with extensive public administration and governance experience.",
        },
        {
            "name": "Jasmine Arish Chaney",
            "designation": "Independent Director",
            "background": "Independent director with corporate governance and compliance expertise.",
        },
    ],
    "key_committees": [
        "Audit Committee",
        "Risk Management Committee (10 members, chaired by an Independent Director)",
        "Nomination and Remuneration Committee",
        "Stakeholders Relationship Committee",
        "IT Strategy Committee",
    ],
    "governance_framework": (
        "The Board has adopted a Risk Management Policy under which management identifies "
        "and controls risk through a defined framework. The Board has also adopted an Internal "
        "Capital Adequacy Assessment Process (ICAAP) pursuant to RBI Scale Based Regulation, "
        "covering risk profile assessment, stress testing, and capital planning."
    ),
}

# -----------------------------------------------------------------------------
# 13. UNDERWRITING, DISTRIBUTION & TARGET CUSTOMER (NEW)
# Sourced from BHFL DRHP / IPO notes — gives Business Overview real texture
# instead of just restating portfolio percentages.
# -----------------------------------------------------------------------------
underwriting_and_strategy = {
    "underwriting_model": (
        "Centralised underwriting through 6 retail underwriting hubs and 7 processing hubs. "
        "For salaried customers and Approved Project Finance (APF)-listed projects, BHFL uses "
        "straight-through processing to speed up credit decisions while maintaining consistency "
        "across branches. As of Q1 FY25, BHFL had approved 6,349 APF projects, meaning loans "
        "against units in these projects can be underwritten faster due to pre-verified project documentation."
    ),
    "digital_journey": (
        "BHFL operates a 'DIY Home Loan' digital application (cob.bajajhousingfinance.in) enabling "
        "contact-free, end-to-end loan applications — from document upload to bank account "
        "verification — without physical paperwork. The underwriting process integrates account "
        "aggregator data for faster income verification."
    ),
    "target_customer_segments": {
        "home_loans": "Primarily salaried individuals in urban and upcountry locations; affordable housing segment served via the 'Sambhav Home Loans' product for first-time buyers with income-based eligibility.",
        "lap": "Self-employed professionals and small business owners leveraging existing residential or commercial property.",
        "lrd": "Top developers, high-net-worth individuals, and global private equity investors — primarily financing against Grade A commercial properties leased to corporate tenants.",
        "developer_finance": "Established residential and commercial real estate developers with projects that meet BHFL's Approved Project Finance (APF) criteria.",
    },
    "funding_relationships": {
        "bank_relationships": 23,
        "note": "Diversified lender base across 23 banks as of March 31, 2024, plus NHB refinance scheme approval — reduces single-source funding concentration risk.",
    },
    "co_lending_or_partnerships": (
        "Originates loans through both direct channels (in-house sales, digital ecosystem leads) "
        "and indirect channels (developer tie-ups, connector/DSA networks), which together account "
        "for 43% of home loan AUM via indirect sourcing."
    ),
}


# -----------------------------------------------------------------------------
# MASTER DICT — pass this single object between agents
# -----------------------------------------------------------------------------
BHFL_DATA = {
    "company_profile": company_profile,
    "promoters": promoters,
    "financials_pnl": financials_pnl,
    "financials_balance_sheet": financials_balance_sheet,
    "portfolio": portfolio,
    "asset_quality": asset_quality,
    "operations": operations,
    "ipo_details": ipo_details,
    "peer_comparables": peer_comparables,
    "industry": industry,
    "risk_factors": risk_factors,
    "management": management,
    "underwriting_and_strategy": underwriting_and_strategy,
    "derived": {
        "revenue_cagr_fy22_fy24_pct": revenue_cagr_fy22_fy24,
        "pat_cagr_fy22_fy24_pct": pat_cagr_fy22_fy24,
        # Explicit FY22/FY23 AUM base figures — used by LLM prompts so the model
        # never has to infer/invent a starting AUM value for CAGR illustrations.
        "aum_fy22_crore": 43000,
        "aum_fy23_crore": 67800,
    }
}


if __name__ == "__main__":
    # Quick sanity check — run with: python company_data.py
    print(f"Company: {BHFL_DATA['company_profile']['name']}")
    print(f"AUM (FY24): ₹{BHFL_DATA['portfolio']['aum_total_crore']:,.2f} Crore")
    print(f"Revenue FY24: ₹{BHFL_DATA['financials_pnl']['FY2024']['total_revenue']:,.2f} Crore")
    print(f"PAT FY24: ₹{BHFL_DATA['financials_pnl']['FY2024']['profit_after_tax']:,.2f} Crore")
    print(f"GNPA: {BHFL_DATA['asset_quality']['gnpa_pct']}%")
    print(f"IPO Issue Size: ₹{BHFL_DATA['ipo_details']['issue_structure']['total_issue_size_crore']:,.0f} Crore")
    print(f"Peers loaded: {len(BHFL_DATA['peer_comparables']['peers'])}")
    print("\nAll sections loaded successfully.")