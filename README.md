# AutoHealCC (Auto-Healing Compiler) — College Project

AutoHealCC is a simplified “C-like” compiler pipeline with an **auto-healing** pre-pass:

**Heal → Lexer → Parser → AST → Semantic**

It is intentionally small, modular, and beginner-friendly (easy to explain in a viva).

## Folder structure

```
AutoHealCC/
  app.py
  main.py
  lexer_module.py
  healer_module.py
  parser_module.py
  ast_module.py
  semantic_module.py
  ai_suggester.py
  models.py
  controller.py
  example_input.c
  requirements.txt
```

## Setup

```bash
cd "AutoHealCC"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run (CLI)

```bash
python main.py --input example_input.c
```

Outputs:
- corrected code printed and saved as `corrected_output.c`
- tokens
- AST (readable)
- semantic warnings
- healer logs
- AI suggestions (basic heuristics)

## Run (Streamlit GUI)

```bash
streamlit run app.py
```

## Example input

See `example_input.c`.

## Supported (simplified)

- Types: `int`, `float`
- Statements:
  - Declaration: `TYPE IDENTIFIER (= EXPR)? ;`
  - Assignment: `IDENTIFIER = EXPR ;`
- Operators in expressions: `+`, `-`, `*`

This is **not** a full C compiler; it’s a clean educational pipeline.
