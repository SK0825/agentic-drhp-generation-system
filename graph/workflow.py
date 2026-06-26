# =============================================================================
# LANGGRAPH WORKFLOW — DRHP GENERATION AGENT
# File: graph/workflow.py
#
# WHAT THIS FILE DOES:
#   Wires all node functions from drhp_agent.py into a LangGraph StateGraph.
#   Each node is one DRHP section. They run sequentially, each reading from
#   and writing back to the shared DRHPState dict.
#
# LANGGRAPH CONCEPTS USED:
#   StateGraph   — the graph object that holds nodes + edges
#   add_node     — registers a node function with a name
#   add_edge     — connects node A → node B (sequential flow)
#   START        — LangGraph's built-in entry point constant
#   END          — LangGraph's built-in exit point constant
#   compile()    — finalises the graph into a runnable object
#   .invoke()    — runs the graph with an initial state dict
#
# FLOW:
#   START
#     → node_cover_page
#     → node_risk_factors
#     → node_introduction
#     → node_general_info
#     → node_capital_structure
#     → node_objects_of_issue
#     → node_basis_for_price
#     → node_industry_overview
#     → node_business_overview
#     → node_mda
#     → node_regulations
#     → node_management
#     → node_financials
#     → node_litigation
#     → node_assemble_drhp
#   END
# =============================================================================

from langgraph.graph import StateGraph, START, END

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from agents.drhp_agent import (
    DRHPState,
    node_cover_page,
    node_risk_factors,
    node_introduction,
    node_general_info,
    node_capital_structure,
    node_objects_of_issue,
    node_basis_for_price,
    node_industry_overview,
    node_business_overview,
    node_mda,
    node_regulations,
    node_management,
    node_financials,
    node_litigation,
    node_assemble_drhp,
)

from agents.valuation_agent import (
    ValuationState,
    node_run_dcf,
    node_run_comparables,
    node_build_summary,
    node_narrate_dcf,
    node_narrate_comparables,
    node_narrate_price_band,
    node_narrate_qualitative,
    node_assemble_valuation_report,
)


def build_drhp_graph():
    """
    Builds and compiles the DRHP generation LangGraph.

    Returns:
        app — a compiled LangGraph runnable.
             Call app.invoke(initial_state) to run the full pipeline.
    """

    # ------------------------------------------------------------------
    # 1. Create the graph, bound to DRHPState as its state schema
    # ------------------------------------------------------------------
    graph = StateGraph(DRHPState)

    # ------------------------------------------------------------------
    # 2. Register all nodes
    #    add_node(name, function)
    #    name  = what you'll refer to in add_edge calls
    #    function = the node function from drhp_agent.py
    # ------------------------------------------------------------------
    graph.add_node("cover_page",          node_cover_page)
    graph.add_node("risk_factors",        node_risk_factors)
    graph.add_node("introduction",        node_introduction)
    graph.add_node("general_info",        node_general_info)
    graph.add_node("capital_structure",   node_capital_structure)
    graph.add_node("objects_of_issue",    node_objects_of_issue)
    graph.add_node("basis_for_price",     node_basis_for_price)
    graph.add_node("industry_overview",   node_industry_overview)
    graph.add_node("business_overview",   node_business_overview)
    graph.add_node("mda",                 node_mda)
    graph.add_node("regulations",         node_regulations)
    graph.add_node("management",          node_management)
    graph.add_node("financials",          node_financials)
    graph.add_node("litigation",          node_litigation)
    graph.add_node("assemble_drhp",       node_assemble_drhp)

    # ------------------------------------------------------------------
    # 3. Define edges (execution order)
    #    add_edge(from, to) — after `from` finishes, run `to`
    #    START and END are LangGraph constants (not strings)
    # ------------------------------------------------------------------
    graph.add_edge(START,              "cover_page")
    graph.add_edge("cover_page",       "risk_factors")
    graph.add_edge("risk_factors",     "introduction")
    graph.add_edge("introduction",     "general_info")
    graph.add_edge("general_info",     "capital_structure")
    graph.add_edge("capital_structure","objects_of_issue")
    graph.add_edge("objects_of_issue", "basis_for_price")
    graph.add_edge("basis_for_price",  "industry_overview")
    graph.add_edge("industry_overview","business_overview")
    graph.add_edge("business_overview","mda")
    graph.add_edge("mda",              "regulations")
    graph.add_edge("regulations",      "management")
    graph.add_edge("management",       "financials")
    graph.add_edge("financials",       "litigation")
    graph.add_edge("litigation",       "assemble_drhp")
    graph.add_edge("assemble_drhp",    END)

    # ------------------------------------------------------------------
    # 4. Compile — validates the graph and returns a runnable
    # ------------------------------------------------------------------
    app = graph.compile()
    return app


# =============================================================================
# CONVENIENCE FUNCTION — build initial state
# =============================================================================

def build_initial_state(company_data: dict, valuation_report: dict = None) -> dict:
    """
    Returns the initial DRHPState dict to pass into app.invoke().

    Args:
        company_data    — BHFL_DATA from data/company_data.py
        valuation_report — output from Valuation Agent (optional, added in Step 10)

    Returns:
        A dict matching the DRHPState TypedDict shape, with all section
        keys set to None (they get filled as each node runs).
    """
    return {
        # Inputs
        "company_data":     company_data,
        "valuation_report": valuation_report,   # None until Valuation Agent is built

        # Sections — all None at start, filled by nodes
        "section_01_cover":           None,
        "section_02_risk_factors":    None,
        "section_03_introduction":    None,
        "section_04_general_info":    None,
        "section_05_capital":         None,
        "section_06_objects":         None,
        "section_07_basis_price":     None,
        "section_08_industry":        None,
        "section_09_business":        None,
        "section_10_mda":             None,
        "section_11_regulations":     None,
        "section_12_management":      None,
        "section_13_financials":      None,
        "section_14_litigation":      None,

        # Final output
        "final_drhp":         None,

        # Metadata
        "errors":             [],
        "sections_completed": [],
    }


# =============================================================================
# VALUATION AGENT GRAPH
# Second agent in the multi-agent system. Runs deterministic calculations
# first (DCF, Comparables, Summary — no LLM), then narrates around them.
#
# FLOW:
#   START
#     → run_dcf            (deterministic)
#     → run_comparables    (deterministic)
#     → build_summary      (deterministic)
#     → narrate_dcf         (LLM)
#     → narrate_comparables (LLM)
#     → narrate_price_band  (LLM)
#     → narrate_qualitative (LLM)
#     → assemble_valuation_report
#   END
# =============================================================================

def build_valuation_graph():
    """
    Builds and compiles the Valuation Agent LangGraph.

    Returns:
        app — a compiled LangGraph runnable.
             Call app.invoke(initial_state) to run the full valuation pipeline.
    """
    graph = StateGraph(ValuationState)

    graph.add_node("run_dcf",              node_run_dcf)
    graph.add_node("run_comparables",      node_run_comparables)
    graph.add_node("build_summary",        node_build_summary)
    graph.add_node("narrate_dcf",          node_narrate_dcf)
    graph.add_node("narrate_comparables",  node_narrate_comparables)
    graph.add_node("narrate_price_band",   node_narrate_price_band)
    graph.add_node("narrate_qualitative",  node_narrate_qualitative)
    graph.add_node("assemble_report",      node_assemble_valuation_report)

    graph.add_edge(START,                 "run_dcf")
    graph.add_edge("run_dcf",              "run_comparables")
    graph.add_edge("run_comparables",      "build_summary")
    graph.add_edge("build_summary",        "narrate_dcf")
    graph.add_edge("narrate_dcf",          "narrate_comparables")
    graph.add_edge("narrate_comparables",  "narrate_qualitative")
    graph.add_edge("narrate_qualitative",  "narrate_price_band")
    graph.add_edge("narrate_price_band",   "assemble_report")
    graph.add_edge("assemble_report",      END)

    app = graph.compile()
    return app


def build_valuation_initial_state(company_data: dict) -> dict:
    """
    Returns the initial ValuationState dict to pass into the valuation
    graph's app.invoke().
    """
    return {
        "company_data": company_data,
        "dcf_result": None,
        "comparables_result": None,
        "valuation_summary": None,
        "dcf_narrative": None,
        "comparables_narrative": None,
        "qualitative_factors_narrative": None,
        "price_band_justification_narrative": None,
        "valuation_report": None,
        "errors": [],
    }