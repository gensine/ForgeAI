"""Safe arithmetic calculator tool using Python AST parsing.
Strictly rejects eval, __import__, function calls, or dangerous operations.
"""

import ast
import operator
from typing import Dict, Any

_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_node(node):
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Disallowed constant type: {type(node.value)}")
    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Disallowed operator: {op_type}")
        left = _safe_eval_node(node.left)
        right = _safe_eval_node(node.right)
        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise ZeroDivisionError("Division by zero")
        return _ALLOWED_OPERATORS[op_type](left, right)
    elif isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Disallowed unary operator: {op_type}")
        operand = _safe_eval_node(node.operand)
        return _ALLOWED_OPERATORS[op_type](operand)
    else:
        raise ValueError(f"Unsupported AST node expression: {type(node).__name__}")


def run(expression: str) -> Dict[str, Any]:
    """Safely evaluate arithmetic expression string (e.g. '120 * 1.15 + 45')."""
    try:
        expr = expression.strip()
        parsed = ast.parse(expr, mode="eval")
        result = _safe_eval_node(parsed.body)
        return {
            "result": round(result, 4) if isinstance(result, float) else result,
            "expression": expr,
            "error": None
        }
    except Exception as e:
        return {
            "result": None,
            "expression": expression,
            "error": f"Calculator error: {str(e)}"
        }
