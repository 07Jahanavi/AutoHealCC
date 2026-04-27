from __future__ import annotations

"""
Parser for AutoHealCC.

Input:  a flat list of tokens from `lexer_module.py`
Output: a list of AST nodes (declarations + assignments) and parser messages

Key idea for demos:
- We try to recover from errors (sync to next semicolon) so the evaluator can
  still see later statements being parsed and shown in the AST.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

from ast_module import AssignNode, DeclNode, Expr, AstNode
from models import CompilerMessage, Token


@dataclass
class ParseResult:
    """Return type for `Parser.parse()`."""

    nodes: List[AstNode]
    messages: List[CompilerMessage]


class Parser:
    """
    Tiny parser for a simplified grammar:

    - DECL   → TYPE IDENTIFIER (ASSIGN EXPR)? SEMICOLON
    - ASSIGN → IDENTIFIER ASSIGN EXPR SEMICOLON
    - EXPR   → TERM ((PLUS|MINUS) TERM)*
    - TERM   → FACTOR (MUL FACTOR)*
    - FACTOR → IDENTIFIER | NUMBER | FLOAT
    """

    def parse(self, tokens: List[Token]) -> ParseResult:
        """
        Parse tokens into AST nodes.

        This is a small, statement-based parser:
        - It reads one statement at a time until tokens are exhausted.
        - It emits warnings/errors into `messages` instead of throwing exceptions.
        """

        self.tokens = tokens
        self.i = 0
        nodes: List[AstNode] = []
        msgs: List[CompilerMessage] = []

        while not self._at_end():
            # Skip UNKNOWN tokens safely (lexer produced these for unsupported chars).
            if self._peek().type == "UNKNOWN":
                t = self._advance()
                msgs.append(
                    CompilerMessage(
                        "warning",
                        f"Skipping unknown character '{t.value}'.",
                        line=t.line,
                    )
                )
                continue

            node, node_msgs = self._statement()
            msgs.extend(node_msgs)
            if node is not None:
                nodes.append(node)
            else:
                # Recovery: skip until next semicolon to continue parsing.
                self._sync_to_semicolon()

        return ParseResult(nodes=nodes, messages=msgs)

    def _statement(self) -> Tuple[Optional[AstNode], List[CompilerMessage]]:
        """Parse a single top-level statement: declaration or assignment."""

        msgs: List[CompilerMessage] = []

        if self._check("KEYWORD"):
            return self._decl()

        if self._check("IDENTIFIER"):
            return self._assign()

        t = self._peek()
        msgs.append(
            CompilerMessage(
                "error",
                f"Unexpected token '{t.value}' ({t.type}). Expected a declaration or assignment.",
                line=t.line,
            )
        )
        return None, msgs

    def _decl(self) -> Tuple[Optional[DeclNode], List[CompilerMessage]]:
        """Parse: TYPE IDENTIFIER ( '=' EXPR )? ';'."""

        msgs: List[CompilerMessage] = []
        type_tok = self._advance()  # KEYWORD

        name_tok = self._consume("IDENTIFIER", "Expected variable name after type.", msgs)
        if name_tok is None:
            return None, msgs

        value_expr: Optional[Expr] = None
        if self._match("ASSIGN"):
            expr, expr_msgs = self._expr()
            msgs.extend(expr_msgs)
            if expr is not None:
                value_expr = expr

        self._consume("SEMICOLON", "Missing ';' after declaration.", msgs)
        return DeclNode(type_tok.value, name_tok.value, value_expr, line=type_tok.line), msgs

    def _assign(self) -> Tuple[Optional[AssignNode], List[CompilerMessage]]:
        """Parse: IDENTIFIER '=' EXPR ';'."""

        msgs: List[CompilerMessage] = []
        name_tok = self._advance()  # IDENTIFIER
        if not self._match("ASSIGN"):
            msgs.append(
                CompilerMessage(
                    "error",
                    "Expected '=' in assignment.",
                    line=name_tok.line,
                )
            )
            return None, msgs

        expr, expr_msgs = self._expr()
        msgs.extend(expr_msgs)
        self._consume("SEMICOLON", "Missing ';' after assignment.", msgs)

        if expr is None:
            return None, msgs
        return AssignNode(name_tok.value, expr, line=name_tok.line), msgs

    def _expr(self) -> Tuple[Optional[Expr], List[CompilerMessage]]:
        """Parse an expression with + / - (left-associative)."""

        msgs: List[CompilerMessage] = []
        term, tmsgs = self._term()
        msgs.extend(tmsgs)
        if term is None:
            return None, msgs

        parts = [term.text]
        while self._match("PLUS", "MINUS"):
            op = self.tokens[self.i - 1].value
            nxt, nmsgs = self._term()
            msgs.extend(nmsgs)
            if nxt is None:
                msgs.append(CompilerMessage("error", "Incomplete expression after operator.", line=self._prev_line()))
                break
            parts.append(op)
            parts.append(nxt.text)

        return Expr(" ".join(parts)), msgs

    def _term(self) -> Tuple[Optional[Expr], List[CompilerMessage]]:
        """Parse a term with * (higher precedence than + / -)."""

        msgs: List[CompilerMessage] = []
        fac, fmsgs = self._factor()
        msgs.extend(fmsgs)
        if fac is None:
            return None, msgs

        parts = [fac.text]
        while self._match("MUL"):
            op = self.tokens[self.i - 1].value
            nxt, nmsgs = self._factor()
            msgs.extend(nmsgs)
            if nxt is None:
                msgs.append(CompilerMessage("error", "Incomplete term after '*'.", line=self._prev_line()))
                break
            parts.append(op)
            parts.append(nxt.text)

        return Expr(" ".join(parts)), msgs

    def _factor(self) -> Tuple[Optional[Expr], List[CompilerMessage]]:
        """Parse a single factor: IDENTIFIER | NUMBER | FLOAT."""

        msgs: List[CompilerMessage] = []
        if self._match("IDENTIFIER"):
            return Expr(self.tokens[self.i - 1].value), msgs
        if self._match("NUMBER"):
            return Expr(self.tokens[self.i - 1].value), msgs
        if self._match("FLOAT"):
            return Expr(self.tokens[self.i - 1].value), msgs

        t = self._peek()
        msgs.append(
            CompilerMessage(
                "error",
                f"Expected IDENTIFIER/NUMBER/FLOAT in expression, got '{t.value}' ({t.type}).",
                line=t.line,
            )
        )
        return None, msgs

    # -------------------------
    # Helpers (match/consume)
    # -------------------------

    def _match(self, *types: str) -> bool:
        """If current token matches any type, consume it and return True."""

        if self._at_end():
            return False
        if self._peek().type in types:
            self._advance()
            return True
        return False

    def _consume(self, ttype: str, message: str, msgs: List[CompilerMessage]) -> Optional[Token]:
        """
        Consume a required token type.
        If missing, record a parser error and return None.
        """

        if self._check(ttype):
            return self._advance()
        t = self._peek()
        msgs.append(CompilerMessage("error", message + f" Found '{t.value}'.", line=t.line))
        return None

    def _check(self, ttype: str) -> bool:
        return (not self._at_end()) and self._peek().type == ttype

    def _peek(self) -> Token:
        return self.tokens[self.i]

    def _advance(self) -> Token:
        t = self.tokens[self.i]
        self.i += 1
        return t

    def _at_end(self) -> bool:
        return self.i >= len(self.tokens)

    def _prev_line(self) -> int:
        if self.i == 0:
            return 1
        return self.tokens[self.i - 1].line

    def _sync_to_semicolon(self) -> None:
        """
        Error recovery: skip tokens until ';' or end-of-input.

        This keeps the parser from getting stuck after a single broken statement.
        """

        while not self._at_end() and self._peek().type != "SEMICOLON":
            self._advance()
        if not self._at_end() and self._peek().type == "SEMICOLON":
            self._advance()

