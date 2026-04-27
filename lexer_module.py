from __future__ import annotations

"""
Lexer (tokenizer) for AutoHealCC.

This stage converts source code text into a sequence of tokens. The parser does
not work with raw characters; it works with token types like IDENTIFIER/NUMBER.

Design choice (demo friendly):
- If we see an unknown character, we emit an UNKNOWN token instead of crashing.
  The parser can then warn and continue.
"""

from typing import List

from models import Token


KEYWORDS = {"int", "float"}


class Lexer:
    """
    Converts healed source code into a flat list of tokens.

    Supported tokens:
    - KEYWORD (int, float)
    - IDENTIFIER
    - NUMBER (integer)
    - FLOAT (decimal)
    - ASSIGN (=)
    - PLUS (+)
    - MINUS (-)
    - MUL (*)
    - SEMICOLON (;)
    """

    SINGLE_CHAR = {
        "=": "ASSIGN",
        "+": "PLUS",
        "-": "MINUS",
        "*": "MUL",
        ";": "SEMICOLON",
    }

    def tokenize(self, code: str) -> List[Token]:
        """
        Convert a code string into a flat list of `Token`.

        Each token includes `line` and `col` so error messages can point to the
        exact location during demos/viva.
        """

        tokens: List[Token] = []

        for line_no, line in enumerate(code.splitlines(), start=1):
            i = 0
            while i < len(line):
                ch = line[i]

                if ch.isspace():
                    i += 1
                    continue

                if ch in self.SINGLE_CHAR:
                    tokens.append(Token(self.SINGLE_CHAR[ch], ch, line_no, i + 1))
                    i += 1
                    continue

                if ch.isalpha() or ch == "_":
                    start = i
                    i += 1
                    while i < len(line) and (line[i].isalnum() or line[i] == "_"):
                        i += 1
                    word = line[start:i]
                    ttype = "KEYWORD" if word in KEYWORDS else "IDENTIFIER"
                    tokens.append(Token(ttype, word, line_no, start + 1))
                    continue

                if ch.isdigit():
                    start = i
                    i += 1
                    while i < len(line) and line[i].isdigit():
                        i += 1

                    # float support: digits '.' digits
                    if i < len(line) and line[i] == ".":
                        j = i + 1
                        if j < len(line) and line[j].isdigit():
                            i = j + 1
                            while i < len(line) and line[i].isdigit():
                                i += 1
                            num = line[start:i]
                            tokens.append(Token("FLOAT", num, line_no, start + 1))
                            continue

                    num = line[start:i]
                    tokens.append(Token("NUMBER", num, line_no, start + 1))
                    continue

                # Unknown character: skip safely (do not crash)
                # This keeps the pipeline robust: we would rather warn than stop.
                tokens.append(Token("UNKNOWN", ch, line_no, i + 1))
                i += 1

        return tokens
