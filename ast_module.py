from __future__ import annotations

"""
AST (Abstract Syntax Tree) models for AutoHealCC.

The AST is a structured representation of the program, used by:
- semantic analysis (meaning-level checks)
- display/pretty-printing for demos

Because this is an educational project, the AST is intentionally small:
only declaration and assignment nodes are represented.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class Expr:
    """A tiny expression wrapper (stored as a human-readable string)."""

    text: str


@dataclass(frozen=True)
class DeclNode:
    """Represents: `TYPE name;` or `TYPE name = expr;`."""

    vtype: str
    name: str
    value: Optional[Expr]
    line: int


@dataclass(frozen=True)
class AssignNode:
    """Represents: `name = expr;`."""

    name: str
    expr: Expr
    line: int


AstNode = DeclNode | AssignNode


def format_ast(nodes: List[AstNode]) -> str:
    """
    Human-readable simplified AST output.

    This is not a real compiler IR—it's a friendly view for learning/viva.
    """

    out: List[str] = []
    for n in nodes:
        if isinstance(n, DeclNode):
            if n.value is None:
                out.append(f"DECL  (line {n.line}) → {n.vtype} {n.name}")
            else:
                out.append(f"DECL  (line {n.line}) → {n.vtype} {n.name} = {n.value.text}")
        else:
            out.append(f"ASSIGN(line {n.line}) → {n.name} = {n.expr.text}")
    return "\n".join(out)

