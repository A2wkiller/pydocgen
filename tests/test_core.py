import os, sys, tempfile, textwrap
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pydocgen import parse_module, to_markdown, coverage
from pydocgen.cli import main

SRC = textwrap.dedent('''
    """Module doc."""
    import sys
    def add(a: int, b: int = 2, *, c=3) -> int:
        """Add numbers."""
        return a + b
    def _hidden(): pass
    class Box(object):
        """A box."""
        def open(self): pass
    if sys.platform == "win32":
        def win_only(): "windows"
    async def go(x, /, y): pass
''')

def mk():
    d = tempfile.mkdtemp(); p = os.path.join(d, "m.py"); open(p, "w").write(SRC); return p

def test_signature_and_private_skipped():
    m = parse_module(mk())
    names = [c.name for c in m.children]
    assert "add" in names and "_hidden" not in names
    assert [c.signature for c in m.children if c.name == "add"][0] == "(a: int, b: int = 2, *, c=3) -> int"

def test_conditional_defs_found_and_async_posonly():
    m = parse_module(mk())
    by = {c.name: c for c in m.children}
    assert "win_only" in by and by["go"].signature.startswith("async (x, /, y)")

def test_coverage_counts():
    d, t = coverage(parse_module(mk()))
    assert (d, t) == (4, 6)  # module, add, Box, win_only documented; open, go not

def test_markdown_marks_undocumented():
    assert "_Undocumented._" in to_markdown(parse_module(mk()))

def test_check_flag_exit_code(capsys):
    assert main([mk(), "--check", "99"]) == 1 and main([mk(), "--check", "10"]) == 0
