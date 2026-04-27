from __future__ import annotations

"""
Heuristic “AI suggestions” for AutoHealCC.

This module is intentionally simple: it uses pattern-based checks to generate
student-friendly suggestions. In a future upgrade, `suggest()` could call a real
LLM, but the rest of the project would not need to change.
"""

import re
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Suggestion:
    """One suggestion item shown to the user."""

    title: str
    detail: str


class AISuggester:
    """
    College-friendly “AI suggestions” module (heuristics).

    Designed so you can later plug in a real LLM:
    - Keep `suggest()` as the main public API.
    - Add a future `LLMClient` dependency without changing UI/controller code.
    """

    def suggest(self, code: str) -> List[Suggestion]:
        """
        Produce a list of quick suggestions from raw source code.

        Notes:
        - This runs on the *original* input, not the healed output.
        - Suggestions are “soft guidance”, not compiler errors.
        """

        suggestions: List[Suggestion] = []
        lines = code.splitlines()

        for i, line in enumerate(lines, start=1):
            s = line.strip()
            if not s or s in {"{", "}"}:
                continue

            if self._looks_like_statement(s) and not s.endswith(";"):
                suggestions.append(
                    Suggestion(
                        "Missing semicolon",
                        f"Line {i} might need a ';' at the end.",
                    )
                )

            if re.search(r"\b[a-zA-Z]\b", s):
                suggestions.append(
                    Suggestion(
                        "Poor variable naming",
                        f"Line {i} uses a 1-letter variable name. Consider more descriptive names.",
                    )
                )

            if "=" in s and re.search(r"\b\d+\.\d+\b", s) and re.search(r"\bint\b", s):
                suggestions.append(
                    Suggestion(
                        "Type mismatch hint",
                        f"Line {i} assigns a float value but mentions 'int'. Consider using float.",
                    )
                )

        if not suggestions:
            suggestions.append(Suggestion("Looks good", "No obvious issues found by heuristic checks."))

        return suggestions

    def _looks_like_statement(self, s: str) -> bool:
        return s.startswith(("int ", "float ")) or "=" in s

