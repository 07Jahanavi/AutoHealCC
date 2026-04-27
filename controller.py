from __future__ import annotations

"""
AutoHealCC controller (pipeline orchestrator).

Both entrypoints:
- CLI: `main.py`
- GUI: `app.py` (Streamlit)

call `compile_code()`. This keeps the “compiler logic” in one place, while the
UI/CLI are just different ways to feed input and display the same outputs.
"""

from dataclasses import dataclass
from typing import List

from ai_suggester import AISuggester, Suggestion
from ast_module import AstNode, format_ast
from healer_module import Healer, HealResult
from lexer_module import Lexer
from models import CompilerMessage, Token
from parser_module import Parser, ParseResult
from semantic_module import SemanticAnalyzer, SemanticResult


@dataclass
class CompileOutputs:
    """All artifacts produced by one end-to-end compile run."""

    fixed_code: str
    healer_logs: List[str]
    tokens: List[Token]
    ast_nodes: List[AstNode]
    ast_pretty: str
    parser_messages: List[CompilerMessage]
    semantic_result: SemanticResult
    ai_suggestions: List[Suggestion]


def compile_code(code: str) -> CompileOutputs:
    """
    Run the full AutoHealCC pipeline for a given input program.

    Pipeline order:
    **Heal → Lexer → Parser → AST → Semantic**, and also **heuristic suggestions**.

    This function is intentionally "demo friendly": later stages try to keep
    going and return warnings/messages instead of crashing.
    """

    healer = Healer()
    lexer = Lexer()
    parser = Parser()
    semantic = SemanticAnalyzer()
    suggester = AISuggester()

    # 1) Heal first so later stages receive cleaner input.
    heal_result: HealResult = healer.heal(code)

    # 2) Lexical analysis: characters → tokens.
    tokens = lexer.tokenize(heal_result.fixed_code)

    # 3) Parsing: tokens → AST nodes + parser messages.
    parse_result: ParseResult = parser.parse(tokens)

    # 4) Semantic analysis: meaning-level checks based on AST.
    semantic_result = semantic.analyze(parse_result.nodes)

    # 5) Pretty-print AST for humans (useful in viva).
    ast_pretty = format_ast(parse_result.nodes)

    # Suggestions intentionally inspect the original code (before healing),
    # so they can point out what the user likely forgot to write.
    suggestions = suggester.suggest(code)

    return CompileOutputs(
        fixed_code=heal_result.fixed_code,
        healer_logs=heal_result.logs,
        tokens=tokens,
        ast_nodes=parse_result.nodes,
        ast_pretty=ast_pretty,
        parser_messages=parse_result.messages,
        semantic_result=semantic_result,
        ai_suggestions=suggestions,
    )
