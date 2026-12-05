import ast, os
from dataclasses import dataclass, field

@dataclass
class Item:
    kind: str            # module | class | function | method
    name: str
    signature: str = ""
    doc: str = ""
    line: int = 0
    children: list = field(default_factory=list)

    @property
    def documented(self):
        return bool(self.doc.strip())

def _sig(fn):
    a = fn.args
    parts = []
    pos = a.posonlyargs + a.args
    defaults = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
    for i, (arg, d) in enumerate(zip(pos, defaults)):
        s = arg.arg + (f": {ast.unparse(arg.annotation)}" if arg.annotation else "")
        if d is not None:
            s += (" = " if arg.annotation else "=") + ast.unparse(d)
        parts.append(s)
        if a.posonlyargs and i == len(a.posonlyargs) - 1:
            parts.append("/")
    if a.vararg:
        parts.append("*" + a.vararg.arg)
    elif a.kwonlyargs:
        parts.append("*")
    for arg, d in zip(a.kwonlyargs, a.kw_defaults):
        s = arg.arg + (f": {ast.unparse(arg.annotation)}" if arg.annotation else "")
        if d is not None:
            s += (" = " if arg.annotation else "=") + ast.unparse(d)
        parts.append(s)
    if a.kwarg:
        parts.append("**" + a.kwarg.arg)
    ret = f" -> {ast.unparse(fn.returns)}" if fn.returns else ""
    return f"({', '.join(parts)}){ret}"

def _walk(body, in_class=False, include_private=False):
    out = []
    flat = []
    def expand(nodes):
        for n in nodes:
            if isinstance(n, ast.If):
                expand(n.body); expand(n.orelse)
            elif isinstance(n, ast.Try):
                expand(n.body); expand(n.orelse); expand(n.finalbody)
                for h in n.handlers: expand(h.body)
            elif isinstance(n, (ast.With, ast.AsyncWith)):
                expand(n.body)
            else:
                flat.append(n)
    expand(body)
    seen = {}
    for n in flat:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if n.name.startswith("_") and not include_private and not (n.name.startswith("__") and n.name.endswith("__") and n.name == "__init__"):
                continue
            kind = "method" if in_class else "function"
            pre = "async " if isinstance(n, ast.AsyncFunctionDef) else ""
            out.append(Item(kind, n.name, pre + _sig(n), ast.get_docstring(n) or "", n.lineno))
        elif isinstance(n, ast.ClassDef):
            if n.name.startswith("_") and not include_private:
                continue
            bases = ", ".join(ast.unparse(b) for b in n.bases)
            it = Item("class", n.name, f"({bases})" if bases else "", ast.get_docstring(n) or "", n.lineno)
            it.children = _walk(n.body, True, include_private)
            out.append(it)
    return out

def parse_module(path, include_private=False):
    src = open(path, encoding="utf-8", errors="replace").read()
    tree = ast.parse(src, filename=path)
    m = Item("module", os.path.basename(path), "", ast.get_docstring(tree) or "", 1)
    m.children = _walk(tree.body, False, include_private)
    return m

def flatten(item):
    yield item
    for c in item.children:
        yield from flatten(c)

def coverage(item):
    items = [i for i in flatten(item)]
    return sum(i.documented for i in items), len(items)

def to_markdown(item):
    out = [f"# {item.name}", ""]
    if item.doc:
        out += [item.doc.strip(), ""]
    def emit(it, lvl):
        if it.kind == "class":
            out.append(f"{'#' * lvl} class `{it.name}{it.signature}`")
        else:
            out.append(f"{'#' * lvl} `{it.name}{it.signature}`")
        out.append("")
        out.append(it.doc.strip() if it.doc.strip() else "_Undocumented._")
        out.append("")
        for c in it.children:
            emit(c, lvl + 1)
    for c in item.children:
        emit(c, 2)
    return "\n".join(out)
