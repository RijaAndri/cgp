import re
import unittest
from html.parser import HTMLParser

from tests.site import PAGES, ROOT, read

FONTS = ["fraunces-latin-var.woff2", "fraunces-latin-italic-var.woff2", "manrope-latin-var.woff2"]
PALETTE = {
    "--paper": "#FFFDF9", "--sand": "#F5F0E6", "--ink": "#14261F", "--forest": "#1F4136",
    "--brass": "#A98348", "--brass-ink": "#8A6A35", "--muted": "#5E6A65",
}


def existing_pages():
    return [p for p in PAGES if (ROOT / p).exists()]


class _Scope(HTMLParser):
    """Record classes and hrefs found inside the first element matching tag+class."""

    def __init__(self, tag, cls):
        super().__init__()
        self.tag, self.cls, self.depth = tag, cls, 0
        self.classes, self.hrefs = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.depth:
            if tag == self.tag:
                self.depth += 1
            self.classes += (a.get("class") or "").split()
            if a.get("href"):
                self.hrefs.append(a["href"])
        elif tag == self.tag and self.cls in (a.get("class") or "").split():
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth and tag == self.tag:
            self.depth -= 1


def scope(page, tag, cls):
    p = _Scope(tag, cls)
    p.feed(read(page))
    return p


class FoundationTests(unittest.TestCase):
    css = property(lambda self: read("assets/css/styles.css"))

    def test_fonts_present(self):
        for name in FONTS:
            path = ROOT / "assets" / "fonts" / name
            self.assertTrue(path.exists(), name)
            self.assertEqual(path.read_bytes()[:4], b"wOF2", name)

    def test_font_face_declared(self):
        faces = re.findall(r"@font-face\s*{[^}]*}", self.css)
        for family in ("Fraunces", "Manrope"):
            self.assertTrue(
                any(f'"{family}"' in f and "../fonts/" in f for f in faces), family)

    def test_palette_tokens(self):
        for token, value in PALETTE.items():
            self.assertRegex(self.css, re.escape(token) + r"\s*:\s*" + re.escape(value) + r"\s*;", token)

    def test_no_shadow_gradient(self):
        css = self.css
        for banned in ("box-shadow", "linear-gradient", "radial-gradient"):
            self.assertNotIn(banned, css)
        for value in re.findall(r"border-radius\s*:\s*([^;]+);", css):
            for px in re.findall(r"(\d+(?:\.\d+)?)px", value):
                self.assertLessEqual(float(px), 4, value)
            self.assertNotRegex(value, r"%|rem|em", value)

    def test_header_has_no_cta(self):
        for page in existing_pages():
            header = scope(page, "header", "site-header")
            self.assertTrue(header.classes or header.hrefs, f"{page}: no site-header")
            self.assertNotIn("btn", header.classes, page)

    def test_footer_legal_links(self):
        expected = {"sources.html", "informations-professionnelles.html", "confidentialite.html"}
        for page in existing_pages():
            self.assertEqual({h.lstrip("/") for h in scope(page, "ul", "footer-legal").hrefs}, expected, page)

    def test_fonts_preloaded(self):
        for page in existing_pages():
            html = read(page)
            for name in ("fraunces-latin-var.woff2", "manrope-latin-var.woff2"):
                self.assertRegex(html, r'<link[^>]+rel="preload"[^>]+' + re.escape(name), f"{page}: {name}")


if __name__ == "__main__":
    unittest.main()
