"""Sphinx configuration for the pyasynckit documentation.

The configuration is intentionally minimal: the project ships a single
runtime package and a small set of usage pages. We rely on autodoc to
extract the API reference directly from the source.
"""

from __future__ import annotations

import os
import sys

# Make the in-tree ``src`` layout importable so ``automodule`` directives
# can resolve ``pyasynckit`` without installing the package first.
HERE = os.path.abspath(os.path.dirname(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)


project = "pyasynckit"
author = "pyasynckit contributors"
copyright = "2026, pyasynckit contributors"
release = "0.1.1"


extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
]


autodoc_default_options = {
    "members": True,
    "member-order": "bysource",
    "undoc-members": False,
    "show-inheritance": False,
}


intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}


nitpicky = True
nitpick_ignore = [
    ("py:class", "typing.Any"),
    ("py:class", "typing.Awaitable"),
    ("py:class", "typing.Callable"),
    ("py:class", "typing.Optional"),
    ("py:class", "typing.Tuple"),
    ("py:class", "typing.Type"),
    ("py:class", "typing.TypeVar"),
    ("py:class", "typing.Union"),
]


html_theme = "furo"
html_static_path = ["_static"]