# pydocgen

Generate Markdown API docs and a docstring coverage number from Python source. It reads files with `ast` and never imports or runs the code, so it is safe on untrusted or broken-environment projects.

```
python -m pydocgen.cli src/ --out docs/            # one .md per module
python -m pydocgen.cli src/ --check 80             # exit 1 if docstring coverage < 80% (for CI)
python -m pydocgen.cli mod.py --out mod.md --private
```

Handles signatures with annotations, defaults, keyword-only and positional-only markers, `async def`, classes with bases, methods, and definitions inside `if` / `try` / `with` blocks. Undocumented items are marked `_Undocumented._` in the output. Files with syntax errors are skipped with a message.

## Evaluation (measured on the Python 3.10 standard library, `python eval/run_eval.py`)

Oracle: import each module and use `inspect` to list public classes and functions defined in that module. Dataset: 151 top-level stdlib modules, 1,637 oracle items. Nothing was tuned on this set, but one change (looking inside `if`/`try`/`with`) was made after seeing the first run's misses on it, so treat the post-change numbers as development numbers.

| | Precision | Recall |
|---|---|---|
| pydocgen (AST) | 0.923 | 0.872 |
| naive regex (`^def` / `^class`) | 0.931 | 0.844 |
| pydocgen before the `if`/`try` change | 0.934 | 0.844 |

Docstring presence agrees with the oracle on 1,395 of 1,427 matched names (97.8%). Robustness: all 651 `.py` files in the stdlib tree parsed with no crashes.

What this shows honestly: for plain name extraction the AST approach is only about 3 points better in recall than a regex and slightly lower in precision. The value is in the parts a regex cannot do: full signatures, nesting, docstrings, coverage, Markdown output, and not executing code.

Where the remaining misses come from: names built dynamically (assignments, class factories, C accelerator modules that re-export, such as `from _bisect import *`) cannot be seen without running code. Precision loses points for the same reason: the oracle sees the C version, whose `__module__` differs from the Python source.

## Larger check on real code

`python eval/run_sitepackages.py` ran pydocgen over 13,665 `.py` files from the installed third-party packages (3 site-packages roots) and rendered Markdown for each: 13,664 parsed and rendered, 1 skipped for a syntax error, 0 crashes, in 24 seconds. Docstring coverage over those files: 78,232 of 205,323 items documented (38.1%). This tests robustness only; there is no oracle for correctness at this scale.

## Tests

`pip install pytest && pytest -q` (5 tests).

## License

MIT. Inspired by docs-from-code CLI projects in public galleries; no code copied.
