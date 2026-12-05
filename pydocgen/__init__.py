"""pydocgen: generate Markdown API docs and docstring coverage from Python source (AST only, never imports code)."""
from .core import parse_module, to_markdown, coverage, Item
