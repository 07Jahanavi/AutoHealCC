from __future__ import annotations

"""
Auto-healing pre-pass for AutoHealCC.

In a typical compiler, small syntax mistakes (missing semicolons, undeclared vars)
cause parsing/semantic stages to fail early. For a college demo, that’s not ideal.

This module applies a few safe, easy-to-explain heuristic fixes so that:
- the later compiler stages can still run
- the student can still show tokens/AST/semantic warnings in a viva
"""

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class HealResult:
    """Return type for `Healer.heal()`."""

    fixed_code: str
    logs: List[str]
    inferred_declarations: Dict[str, str]  # var -> type ("int"|"float")


class Healer:
    """
    Auto-heals common issues in simplified C-like code:
    - Adds missing semicolons for statement-like lines
    - Auto-declares variables used in assignments but never declared
    - Infers type (int vs float) from RHS values / expressions

    It is intentionally heuristic (college-level), and never crashes.
    """

    _decl_re = re.compile(r"^\s*(int|float)\s+([A-Za-z_]\w*)\s*(=.*)?;\s*$")
    _assign_re = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*(.+?)\s*;?\s*$")

    def heal(self, code: str) -> HealResult:
        """
        Apply healing passes and return healed code + an explanation log.

        Passes:
        - add missing semicolons to statement-like lines
        - infer declarations for assigned-but-undeclared variables
        - insert inferred declarations near the top of the file
        """

        lines = code.splitlines()
        logs: List[str] = []

        # Pass 1: add semicolons where appropriate.
        healed_lines, semicolon_logs = self._fix_missing_semicolons(lines)
        logs.extend(semicolon_logs)

        # Pass 2: detect declarations + assignments, infer undeclared vars.
        declared = self._collect_declared_vars(healed_lines)
        inferred, infer_logs = self._infer_undeclared_declarations(healed_lines, declared)
        logs.extend(infer_logs)

        # Insert inferred declarations near the top (after any existing declarations block).
        final_lines, insert_logs = self._insert_inferred_decls(healed_lines, inferred)
        logs.extend(insert_logs)

        return HealResult(
            fixed_code="\n".join(final_lines).rstrip() + ("\n" if final_lines else ""),
            logs=logs,
            inferred_declarations=inferred,
        )

    def _fix_missing_semicolons(self, lines: List[str]) -> Tuple[List[str], List[str]]:
        """Return new lines with semicolons added where a statement is likely."""

        logs: List[str] = []
        out: List[str] = []

        for idx, raw in enumerate(lines, start=1):
            line = raw.rstrip()
            stripped = line.strip()

            # keep empty lines / braces unchanged
            if not stripped or stripped in {"{", "}"}:
                out.append(raw.rstrip("\n"))
                continue

            # already has semicolon or ends with brace
            if stripped.endswith(";") or stripped.endswith("{") or stripped.endswith("}"):
                out.append(line)
                continue

            # If it looks like a declaration or assignment/expression statement, add semicolon.
            if self._looks_like_statement(stripped):
                out.append(line + ";")
                logs.append(f"Line {idx}: Added missing semicolon.")
            else:
                out.append(line)

        return out, logs

    def _looks_like_statement(self, stripped: str) -> bool:
        """Heuristic: decide whether a line probably should end with `;`."""

        if stripped.startswith(("int ", "float ")):
            return True
        if "=" in stripped:
            return True
        # simple expression like: a + 5 (rare in this mini language, but keep)
        if re.search(r"[A-Za-z_]\w*\s*[\+\-\*]\s*[\w\.]+", stripped):
            return True
        return False

    def _collect_declared_vars(self, lines: List[str]) -> Dict[str, str]:
        """Collect explicit declarations like `int x;` or `float y = ...;`."""

        declared: Dict[str, str] = {}
        for raw in lines:
            m = self._decl_re.match(raw.strip())
            if m:
                vtype, name = m.group(1), m.group(2)
                declared[name] = vtype
        return declared

    def _infer_undeclared_declarations(
        self, lines: List[str], declared: Dict[str, str]
    ) -> Tuple[Dict[str, str], List[str]]:
        """
        Infer declarations for variables that appear on the LHS of assignments but
        were never explicitly declared.

        The goal is to reduce cascaded warnings later (semantic stage) while still
        logging what the healer changed.
        """

        inferred: Dict[str, str] = {}
        logs: List[str] = []

        # Start with currently declared types for type inference of expressions.
        known_types: Dict[str, str] = dict(declared)

        for idx, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if not stripped or stripped in {"{", "}"}:
                continue

            # Skip explicit declarations
            if stripped.startswith(("int ", "float ")):
                continue

            m = self._assign_re.match(stripped)
            if not m:
                continue

            name, rhs = m.group(1), m.group(2)
            if name in known_types:
                # still useful: update known type if rhs forces float (avoid mismatches later)
                known_types[name] = self._infer_type(rhs, known_types)
                continue

            inferred_type = self._infer_type(rhs, known_types)
            inferred[name] = inferred_type
            known_types[name] = inferred_type
            logs.append(
                f"Line {idx}: Auto-declared undeclared variable '{name}' as {inferred_type}."
            )

        return inferred, logs

    def _infer_type(self, rhs: str, known_types: Dict[str, str]) -> str:
        """
        Best-effort type inference used by the healer.

        Rules (simple and explainable):
        - if RHS contains a float literal (e.g. 2.5) → float
        - else if RHS uses any known float variable → float
        - else → int
        """

        # If rhs contains a float literal -> float
        if re.search(r"\b\d+\.\d+\b", rhs):
            return "float"

        # If rhs references a known float variable -> float
        for var, vtype in known_types.items():
            if vtype == "float" and re.search(rf"\b{re.escape(var)}\b", rhs):
                return "float"

        # Otherwise assume int
        return "int"

    def _insert_inferred_decls(
        self, lines: List[str], inferred: Dict[str, str]
    ) -> Tuple[List[str], List[str]]:
        """
        Insert inferred declarations near the top so the code looks like
        "normal C-like code" when the evaluator reads the healed output.
        """

        if not inferred:
            return lines, []

        logs: List[str] = []
        decl_lines = [f"{vtype} {name};" for name, vtype in inferred.items()]

        # Find insertion point: after initial consecutive declaration lines.
        insert_at = 0
        for i, raw in enumerate(lines):
            s = raw.strip()
            if not s:
                insert_at = i + 1
                continue
            if s.startswith(("int ", "float ")):
                insert_at = i + 1
                continue
            break

        # Add a blank line after inserted decls when there is more code below.
        new_lines = (
            lines[:insert_at]
            + decl_lines
            + ([""] if insert_at < len(lines) else [])
            + lines[insert_at:]
        )
        logs.append(f"Inserted {len(decl_lines)} inferred declaration(s) near top.")
        return new_lines, logs
