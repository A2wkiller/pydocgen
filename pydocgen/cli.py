import argparse, os, sys
from .core import parse_module, to_markdown, coverage

def main(argv=None):
    ap = argparse.ArgumentParser(prog="pydocgen", description="Markdown API docs and docstring coverage from Python files.")
    ap.add_argument("path", help="a .py file or a directory")
    ap.add_argument("--out", help="write Markdown here (a file for one module, a folder for a directory)")
    ap.add_argument("--check", type=float, metavar="PCT", help="exit 1 if docstring coverage is below PCT")
    ap.add_argument("--private", action="store_true")
    a = ap.parse_args(argv)
    files = [a.path] if os.path.isfile(a.path) else [os.path.join(r, f) for r, _, fs in os.walk(a.path) for f in sorted(fs) if f.endswith(".py")]
    doc = tot = 0
    for f in sorted(files):
        try:
            m = parse_module(f, a.private)
        except SyntaxError as e:
            print(f"skip {f}: syntax error line {e.lineno}", file=sys.stderr); continue
        d, t = coverage(m); doc += d; tot += t
        if a.out:
            dest = a.out if os.path.isfile(a.path) else os.path.join(a.out, os.path.relpath(f, a.path).replace(os.sep, "_") + ".md")
            os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
            open(dest, "w").write(to_markdown(m))
    pct = 100.0 * doc / tot if tot else 100.0
    print(f"docstring coverage: {doc}/{tot} = {pct:.1f}%")
    if a.check is not None and pct < a.check:
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
