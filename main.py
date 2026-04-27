from __future__ import annotations

"""
CLI entrypoint for AutoHealCC.

This file is intentionally simple: it reads input code, calls `compile_code()`,
and prints all artifacts (healed code, tokens, AST, warnings) in a readable way.
"""

import argparse
from pathlib import Path

from controller import compile_code


def _format_tokens(tokens) -> str:
    """Format a token list into human-friendly lines for terminal output."""

    lines = []
    for t in tokens:
        lines.append(f"[{t.line}:{t.col}] {t.type:<10} {t.value}")
    return "\n".join(lines)


def _format_messages(msgs) -> str:
    """Format parser/semantic messages consistently (kind + optional line)."""

    if not msgs:
        return "(none)"
    out = []
    for m in msgs:
        where = f" (line {m.line})" if m.line is not None else ""
        out.append(f"{m.kind.upper()}{where}: {m.message}")
    return "\n".join(out)


def main() -> int:
    """
    Parse CLI arguments, read code, run pipeline, print results.

    Supports:
    - file input: `python main.py --input example_input.c`
    - stdin input: run without --input and paste code, then Ctrl+D
    """

    ap = argparse.ArgumentParser(description="AutoHealCC - Auto-Healing Compiler (simplified)")
    ap.add_argument("--input", "-i", type=str, help="Input code file (.c-like)")
    ap.add_argument("--output", "-o", type=str, default="corrected_output.c", help="Save healed code here")
    args = ap.parse_args()

    if args.input:
        # Read code from a file path.
        code = Path(args.input).read_text(encoding="utf-8")
    else:
        # Read code from stdin so the evaluator can type a small example live.
        print("Paste code (Ctrl+D to finish):")
        code = ""
        try:
            while True:
                code += input() + "\n"
        except EOFError:
            pass

    out = compile_code(code)

    print("\n=== AUTO-HEALED (FIXED) CODE ===")
    print(out.fixed_code)

    Path(args.output).write_text(out.fixed_code, encoding="utf-8")
    print(f"Saved corrected code to: {args.output}")

    print("\n=== HEALER LOGS ===")
    print("\n".join(out.healer_logs) if out.healer_logs else "(none)")

    print("\n=== TOKENS ===")
    print(_format_tokens(out.tokens) if out.tokens else "(none)")

    print("\n=== PARSER MESSAGES ===")
    print(_format_messages(out.parser_messages))

    print("\n=== AST ===")
    print(out.ast_pretty if out.ast_pretty else "(empty)")

    print("\n=== SEMANTIC WARNINGS ===")
    print(_format_messages(out.semantic_result.messages))

    print("\n=== AI SUGGESTIONS (HEURISTIC) ===")
    for s in out.ai_suggestions:
        print(f"- {s.title}: {s.detail}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
