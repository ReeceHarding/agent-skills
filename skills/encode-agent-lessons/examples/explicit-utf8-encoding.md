# Example: Explicit UTF-8 Encoding on File I/O

## The mistake

Python code called `Path.read_text()` and `Path.write_text()` without `encoding="utf-8"`, causing `UnicodeDecodeError` / `UnicodeEncodeError` on Windows when files contained non-ASCII characters.

## What was repeated

Asking the agent to "remember to pass `encoding='utf-8'` whenever reading or writing text files."

## The check that replaced the reminder

An AST-based pytest guard scans every `.py` file under `src/` and fails whenever a `.read_text(...)` or `.write_text(...)` call omits the keyword argument `encoding`:

```python
import ast
from pathlib import Path

def test_all_text_io_specifies_explicit_utf8_encoding():
    missing = []
    for py_file in sorted(Path("src").rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("read_text", "write_text")
            ):
                enc = next((kw for kw in node.keywords if kw.arg == "encoding"), None)
                if enc is None:
                    missing.append(f"{py_file}:{node.lineno}")
    assert not missing, f"Missing explicit encoding: {missing}"
```

## Why it works

Even on Linux/macOS CI where UTF-8 is the default locale, the guard fails immediately when a new file I/O call omits `encoding="utf-8"` instead of waiting for a Windows user to hit a runtime crash.
