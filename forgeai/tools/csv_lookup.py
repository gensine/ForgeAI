"""CSV Lookup Tool for structured row queries and filtering."""

from typing import Dict, Any, List


def run(rows: List[Dict[str, Any]], column: str = "", query: str = "", max_results: int = 5) -> Dict[str, Any]:
    """Search or filter tabular records in a loaded CSV dataset."""
    if not rows:
        return {"result": [], "error": "No CSV table data provided."}

    query_lower = str(query).lower().strip()
    matches = []

    for r in rows:
        if column and column in r:
            val = str(r[column]).lower()
            if query_lower in val:
                matches.append(r)
        else:
            # Search all columns
            row_text = " ".join(str(v).lower() for v in r.values())
            if query_lower in row_text:
                matches.append(r)

    return {
        "result": matches[:max_results],
        "total_matched": len(matches),
        "error": None
    }
