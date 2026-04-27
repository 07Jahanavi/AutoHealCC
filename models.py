from __future__ import annotations

"""
Shared data models for AutoHealCC.

Keeping these small dataclasses in one place avoids circular imports and makes
the pipeline easier to explain during evaluation.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Token:
    """
    Token produced by the lexer.

    Fields:
    - `type`: token category (IDENTIFIER, NUMBER, PLUS, ...)
    - `value`: original text for the token
    - `line`/`col`: 1-based location in the source (for error reporting)
    """

    type: str
    value: str
    line: int
    col: int


@dataclass(frozen=True)
class CompilerMessage:
    """
    Message emitted by parser/semantic stages.

    We treat these as non-fatal so the pipeline can keep running and you can
    still show outputs (tokens/AST) in a demo.
    """

    kind: str  # "warning" | "error" | "info"
    message: str
    line: Optional[int] = None
