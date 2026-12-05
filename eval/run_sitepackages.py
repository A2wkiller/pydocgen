"""Robustness on large real third-party codebases (whatever is installed in site-packages). Reads files in place."""
import os, sys, sysconfig, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pydocgen import parse_module, to_markdown, coverage
SP = [p for p in sys.path if p.endswith("site-packages") or p.endswith("dist-packages")]
files = [os.path.join(r, f) for s in SP for r, _, fs in os.walk(s) for f in fs if f.endswith(".py")]
ok = syn = crash = items = doc = 0; t = time.time(); crashes = []
for p in files:
    try:
        m = parse_module(p); md = to_markdown(m); d, n = coverage(m); doc += d; items += n; ok += 1
    except SyntaxError: syn += 1
    except Exception as e: crash += 1; crashes.append((p, type(e).__name__))
print(f"site-packages roots: {len(SP)}; .py files: {len(files)}; parsed+rendered: {ok}; syntax errors skipped: {syn}; unexpected crashes: {crash}; items documented {doc}/{items} ({doc/max(1,items):.1%}); {time.time()-t:.1f}s")
print(crashes[:5])
