"""Compare pydocgen against importing the module (inspect) on the Python standard library, and against a naive regex baseline."""
import ast, importlib, json, os, re, subprocess, sys, sysconfig
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pydocgen import parse_module
from pydocgen.core import flatten

LIB = sysconfig.get_paths()["stdlib"]
SKIP = {"antigravity", "this", "idlelib", "turtledemo", "tkinter", "turtle", "test", "lib2to3", "ensurepip", "venv", "distutils", "__phello__", "site-packages", "pydoc_data", "__hello__", "xxlimited"}
files = [f for f in sorted(os.listdir(LIB)) if f.endswith(".py") and f[:-3] not in SKIP and not f.startswith("_")]

ORACLE = r'''
import importlib, inspect, json, sys
m = importlib.import_module(sys.argv[1])
out = {}
for n, o in vars(m).items():
    if n.startswith("_"): continue
    if (inspect.isfunction(o) or inspect.isclass(o)) and getattr(o, "__module__", None) == m.__name__:
        out[n] = bool((o.__doc__ or "").strip()) if not (inspect.isclass(o) and o.__doc__ is None) else False
print(json.dumps(out))
'''
def oracle(name):
    try:
        r = subprocess.run([sys.executable, "-c", ORACLE, name], capture_output=True, text=True, timeout=10, cwd="/tmp")
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None

def ours(path):
    m = parse_module(path)
    return {c.name: c.documented for c in m.children if c.kind in ("class", "function")}

def naive(path):
    src = open(path, encoding="utf-8", errors="replace").read()
    return {n: None for n in re.findall(r"^(?:def|class)\s+([A-Za-z][A-Za-z0-9_]*)", src, re.M)}

tot = dict(files=0, parse_ok=0, oracle_ok=0, tp=0, fp=0, fn=0, ntp=0, nfp=0, nfn=0, doc_agree=0, doc_total=0)
for f in files:
    p = os.path.join(LIB, f); tot["files"] += 1
    try:
        o = ours(p); tot["parse_ok"] += 1
    except Exception:
        continue
    orc = oracle(f[:-3])
    if orc is None: continue
    tot["oracle_ok"] += 1
    a, b = set(o), set(orc)
    tot["tp"] += len(a & b); tot["fp"] += len(a - b); tot["fn"] += len(b - a)
    nv = set(naive(p))
    tot["ntp"] += len(nv & b); tot["nfp"] += len(nv - b); tot["nfn"] += len(b - nv)
    for n in a & b:
        tot["doc_total"] += 1; tot["doc_agree"] += o[n] == orc[n]
def pr(tp, fp, fn): return tp / max(1, tp + fp), tp / max(1, tp + fn)
p, r = pr(tot["tp"], tot["fp"], tot["fn"]); np_, nr = pr(tot["ntp"], tot["nfp"], tot["nfn"])
print(f"stdlib top-level modules scanned: {tot['files']}; parsed: {tot['parse_ok']}; importable oracle available: {tot['oracle_ok']}")
print(f"public classes+functions defined in module (oracle = import + inspect):")
print(f"  pydocgen   precision {p:.3f} recall {r:.3f}  (tp {tot['tp']}, fp {tot['fp']}, fn {tot['fn']})")
print(f"  naive regex precision {np_:.3f} recall {nr:.3f}  (tp {tot['ntp']}, fp {tot['nfp']}, fn {tot['nfn']})")
print(f"docstring-presence agreement with oracle on matched names: {tot['doc_agree']}/{tot['doc_total']} = {tot['doc_agree']/max(1,tot['doc_total']):.3f}")

# robustness: every .py file under the stdlib tree (includes tests and deliberately broken fixtures)
allf = [os.path.join(r, f) for r, d, fs in os.walk(LIB) if "site-packages" not in r for f in fs if f.endswith(".py")]
ok = bad = 0; cli_fail = 0
for p in allf:
    try:
        parse_module(p); ok += 1
    except SyntaxError:
        bad += 1  # file is not valid for this Python (e.g. lib2to3 test fixtures); pydocgen skips with a message
    except Exception as e:
        cli_fail += 1
print(f"robustness: {len(allf)} stdlib files; parsed {ok}; syntax errors skipped {bad}; unexpected crashes {cli_fail}")
