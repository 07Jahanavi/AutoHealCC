from __future__ import annotations

"""
Semantic analysis for AutoHealCC.

“Semantic” checks are about meaning, not grammar. Example:
- syntax is fine: `b = a + 5;`
- but semantically: `b` or `a` might be undeclared, or types may mismatch

This module is warning-oriented (best-effort) so the pipeline continues in demos.
"""

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

from ast_module import AssignNode, DeclNode, Expr, AstNode
from models import CompilerMessage


@dataclass
class SemanticResult:
    """Return type for `SemanticAnalyzer.analyze()`."""

    symbol_table: Dict[str, str]  # name -> type
    messages: List[CompilerMessage]


class SemanticAnalyzer:
    """
    Very small semantic checker (warnings, not crashes):
    - Duplicate declarations
    - Undeclared variable usage in assignments/expressions
    - Type mismatch (int vs float)
    """

    def analyze(self, nodes: List[AstNode]) -> SemanticResult:
        """
        Walk the AST nodes and emit semantic warnings + a final symbol table.

        The symbol table maps variable name → type (int/float).
        """

        table: Dict[str, str] = {}
        msgs: List[CompilerMessage] = []

        for n in nodes:
            if isinstance(n, DeclNode):
                if n.name in table:
                    msgs.append(
                        CompilerMessage(
                            "warning",
                            f"Duplicate declaration of '{n.name}'. Keeping the first as {table[n.name]}.",
                            line=n.line,
                        )
                    )
                    continue

                table[n.name] = n.vtype

                if n.value is not None:
                    expr_type, expr_msgs = self._infer_expr_type(n.value, table, n.line)
                    msgs.extend(expr_msgs)
                    if expr_type is not None and not self._compatible(n.vtype, expr_type):
                        msgs.append(
                            CompilerMessage(
                                "warning",
                                f"Type mismatch: '{n.name}' declared as {n.vtype} but assigned {expr_type}.",
                                line=n.line,
                            )
                        )

            elif isinstance(n, AssignNode):
                if n.name not in table:
                    msgs.append(
                        CompilerMessage(
                            "warning",
                            f"Assignment to undeclared variable '{n.name}'.",
                            line=n.line,
                        )
                    )
                    # Still continue, infer from expression and store to reduce cascaded warnings
                    expr_type, expr_msgs = self._infer_expr_type(n.expr, table, n.line)
                    msgs.extend(expr_msgs)
                    # If we don't store something here, every later line will repeat
                    # "undeclared" warnings for the same variable.
                    table[n.name] = expr_type or "int"
                else:
                    target_type = table[n.name]
                    expr_type, expr_msgs = self._infer_expr_type(n.expr, table, n.line)
                    msgs.extend(expr_msgs)
                    if expr_type is not None and not self._compatible(target_type, expr_type):
                        msgs.append(
                            CompilerMessage(
                                "warning",
                                f"Type mismatch: '{n.name}' is {target_type} but assigned {expr_type}.",
                                line=n.line,
                            )
                        )

        return SemanticResult(symbol_table=table, messages=msgs)

    def _infer_expr_type(
        self, expr: Expr, table: Dict[str, str], line: int
    ) -> Tuple[str | None, List[CompilerMessage]]:
        """
        Infer whether an expression is int-like or float-like.

        Simplified rules:
        - If any float literal appears → float
        - Else if any referenced identifier is known-float → float
        - Else default → int
        """

        msgs: List[CompilerMessage] = []
        text = expr.text

        # float literal forces float
        if re.search(r"\b\d+\.\d+\b", text):
            return "float", msgs

        # identifiers
        idents = re.findall(r"\b[A-Za-z_]\w*\b", text)
        for name in idents:
            if name in {"int", "float"}:
                continue
            if name not in table:
                msgs.append(
                    CompilerMessage(
                        "warning",
                        f"Use of undeclared variable '{name}' in expression.",
                        line=line,
                    )
                )
            elif table[name] == "float":
                return "float", msgs

        # otherwise int (best-effort)
        return "int", msgs

    def _compatible(self, target: str, source: str) -> bool:
        if target == source:
            return True
        # allow int -> float widening
        if target == "float" and source == "int":
            return True
        return False
