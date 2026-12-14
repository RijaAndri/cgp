"""Shared helpers for the static-site checks."""
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "sources.html", "informations-professionnelles.html", "confidentialite.html", "404.html"]
_EXCLUDED_DIRS = {"docs", "tests", ".git", ".venv", ".claude", ".agents", ".superpowers", "__pycache__"}


def read(page):
    return (ROOT / page).read_text(encoding="utf-8")


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def text(page_or_html, raw=False):
    """Visible text with normalised whitespace (nbsp and thin spaces become plain spaces)."""
    html = page_or_html if raw else read(page_or_html)
    p = _TextParser()
    p.feed(html)
    s = unescape(" ".join(p.parts))
    s = re.sub(r"[   ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


class _TagParser(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name, self.found = name, []

    def handle_starttag(self, tag, attrs):
        if tag == self.name:
            self.found.append(dict(attrs))

    handle_startendtag = handle_starttag


def tags(page, name):
    p = _TagParser(name)
    p.feed(read(page))
    return p.found


def public_files():
    out = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if not path.is_file():
            continue
        if rel.parts[0] in _EXCLUDED_DIRS or any(part.startswith(".") for part in rel.parts):
            continue
        out.append(path)
    return out
