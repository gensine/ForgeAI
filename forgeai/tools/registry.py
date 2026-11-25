"""Tool registry and deterministic guard rules for ForgeAI."""

from typing import Dict, Any, List, Optional
from . import csv_lookup, calculator, http_api, current_date

TOOL_DEFINITIONS = {
    "csv_lookup": {
        "name": "csv_lookup",
        "description": "Query, search, and filter records from a tabular CSV catalogue.",
        "use_when": "The documents include a CSV or tabular catalogue and the brief requires structured row lookup/filtering.",
        "do_not_use_when": "The documents are pure prose policy documents or no CSV exists.",
        "args_schema": {
            "type": "object",
            "properties": {
                "column": {"type": "string", "description": "Column name to filter"},
                "query": {"type": "string", "description": "Search term"},
                "max_results": {"type": "integer", "default": 5}
            }
        },
        "module": csv_lookup
    },
    "calculator": {
        "name": "calculator",
        "description": "Perform exact arithmetic calculations (sums, discounts, totals, unit pricing).",
        "use_when": "The brief involves computing totals, prices, quantities, currency conversions, or budget calculations.",
        "do_not_use_when": "The brief only involves reading text and answering factual policy questions without calculations.",
        "args_schema": {
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "Mathematical expression (e.g. '150 * 3 + 25')"}
            },
            "required": ["expression"]
        },
        "module": calculator
    },
    "http_api": {
        "name": "http_api",
        "description": "Fetch live external weather and temperature forecast via Open-Meteo.",
        "use_when": "The brief explicitly requires live weather, marine meteorological data, or real-time temperature conditions.",
        "do_not_use_when": "The assistant is for HR, company policies, internal spare parts, or any domain where external live weather is irrelevant.",
        "args_schema": {
            "type": "object",
            "properties": {
                "latitude": {"type": "number"},
                "longitude": {"type": "number"}
            }
        },
        "module": http_api
    },
    "current_date": {
        "name": "current_date",
        "description": "Get current UTC date and timestamp for time-relative queries (deadlines, validity, 'today').",
        "use_when": "The brief or queries involve dynamic deadlines, expiry, lead-time calculations from today, or current year/month.",
        "do_not_use_when": "Queries only refer to fixed policy rules without reference to current calendar date.",
        "args_schema": {
            "type": "object",
            "properties": {}
        },
        "module": current_date
    }
}


def list_tools() -> List[Dict[str, Any]]:
    """Return list of all registered tools with their schema and selection criteria."""
    result = []
    for k, v in TOOL_DEFINITIONS.items():
        result.append({
            "name": v["name"],
            "description": v["description"],
            "use_when": v["use_when"],
            "do_not_use_when": v["do_not_use_when"],
            "args_schema": v["args_schema"]
        })
    return result


def get_tool_runner(name: str):
    """Retrieve executable runner for a tool by name."""
    if name not in TOOL_DEFINITIONS:
        raise KeyError(f"Tool {name} not found in registry.")
    return TOOL_DEFINITIONS[name]["module"].run


def apply_tool_guard_rules(
    proposed_tools: List[str],
    brief_text: str,
    requirements_text: str,
    has_csv: bool
) -> List[Dict[str, Any]]:
    """Deterministic guard rules to prevent attaching irrelevant tools.
    Returns: List of allowed tools with justifications and override audit notes.
    """
    text_corpus = (brief_text + " " + requirements_text).lower()
    approved_tools = []

    for tool_name in proposed_tools:
        if tool_name not in TOOL_DEFINITIONS:
            continue

        if tool_name == "csv_lookup":
            if not has_csv:
                # Guard override
                continue
            approved_tools.append({
                "name": tool_name,
                "reason": "Approved: CSV table exists and structured catalog lookups are needed."
            })

        elif tool_name == "http_api":
            weather_keywords = ["weather", "meteorological", "forecast", "port condition", "temperature", "climate"]
            if not any(k in text_corpus for k in weather_keywords):
                # Guard override: Reject weather tool for HR or non-weather agents!
                continue
            approved_tools.append({
                "name": tool_name,
                "reason": "Approved: Brief explicitly demands live meteorological/weather conditions."
            })

        elif tool_name == "calculator":
            calc_keywords = ["total", "cost", "sum", "price", "calculate", "budget", "order", "quantity", "multiply", "pricing"]
            if not any(k in text_corpus for k in calc_keywords):
                continue
            approved_tools.append({
                "name": tool_name,
                "reason": "Approved: Cost, total, or quantity arithmetic required."
            })

        elif tool_name == "current_date":
            date_keywords = ["date", "today", "deadline", "expiry", "validity", "current year", "lead time"]
            if not any(k in text_corpus for k in date_keywords):
                continue
            approved_tools.append({
                "name": tool_name,
                "reason": "Approved: Dynamic date or calendar deadline evaluation required."
            })

    return approved_tools
