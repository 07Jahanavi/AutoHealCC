from __future__ import annotations

"""
Streamlit UI for AutoHealCC.

This UI is a thin wrapper around `controller.compile_code()`:
- It collects code from the user (text area)
- Runs the same backend pipeline used by the CLI
- Displays each compiler stage output in separate sections
"""

import streamlit as st

from controller import compile_code


DEFAULT_CODE = """int a = 10
b = a + 5
float c = 2.5
d = c * 2
"""


def _token_table(tokens):
    """Convert tokens to rows for Streamlit's dataframe widget."""

    return [
        {"line": t.line, "col": t.col, "type": t.type, "value": t.value}
        for t in tokens
    ]


st.set_page_config(page_title="AutoHealCC", layout="wide")

st.title("AutoHealCC (Auto-Healing Compiler)")
st.write("Simplified compiler pipeline: **Heal → Lexer → Parser → AST → Semantic**")

code = st.text_area("Enter C-like code", value=DEFAULT_CODE, height=220)

col1, col2 = st.columns([1, 2])
with col1:
    run = st.button("Run Compiler", type="primary", use_container_width=True)
with col2:
    st.caption("Tip: try removing semicolons or using undeclared variables (like `b = a + 5`).")

if run:
    out = compile_code(code)

    st.subheader("Fixed Code (Auto-Healed)")
    st.code(out.fixed_code, language="c")

    st.subheader("Healer Logs (Fixes Applied)")
    if out.healer_logs:
        st.write("\n".join(f"- {x}" for x in out.healer_logs))
    else:
        st.write("(none)")

    st.subheader("Tokens")
    if out.tokens:
        st.dataframe(_token_table(out.tokens), use_container_width=True, hide_index=True)
    else:
        st.write("(none)")

    st.subheader("Parser Messages")
    if out.parser_messages:
        st.write("\n".join(f"- {m.kind.upper()} (line {m.line}): {m.message}" for m in out.parser_messages))
    else:
        st.write("(none)")

    st.subheader("AST Output")
    st.code(out.ast_pretty if out.ast_pretty else "(empty)", language="text")

    st.subheader("Semantic Warnings")
    if out.semantic_result.messages:
        st.write("\n".join(f"- {m.kind.upper()} (line {m.line}): {m.message}" for m in out.semantic_result.messages))
    else:
        st.write("(none)")

    st.subheader("AI Suggestions (Heuristic)")
    st.write("\n".join(f"- **{s.title}**: {s.detail}" for s in out.ai_suggestions))
