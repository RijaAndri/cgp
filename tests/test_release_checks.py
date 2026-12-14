import re
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

from tests.browser import serve
from tests.site import PAGES, read, text


def luminance(hex_color):
    def channel(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    r, g, b = (channel(h[i:i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def tokens():
    css = read("assets/css/styles.css")
    return dict(re.findall(r"(--[a-z-]+)\s*:\s*(#[0-9A-Fa-f]{6})\s*;", css))


def placeholders(page):
    return re.findall(r"\[[^\]\n]{3,}\]", text(page))


class ReleaseChecks(unittest.TestCase):
    def test_placeholders_inventory(self):
        for page in PAGES:
            found = placeholders(page)
            if found:
                print(f"\n  {page}: {len(found)} placeholder(s): " + " | ".join(sorted(set(found))))
            head = read(page).split("</head>")[0]
            self.assertNotRegex(head, r"\[[^\]]+\]", f"{page}: placeholder in <head>")

    def test_contrast_tokens(self):
        t = tokens()
        pairs_aa = [("--ink", "--paper"), ("--ink", "--sand"), ("--muted", "--paper"),
                    ("--muted", "--sand"), ("--paper", "--forest"), ("--sand-on-forest", "--forest"),
                    ("--brass-ink", "--paper")]
        for fg, bg in pairs_aa:
            self.assertGreaterEqual(contrast(t[fg], t[bg]), 4.5, f"{fg} on {bg}")
        # Large text (>= 24px) and graphics only: figures, step numbers, rules, chart marks.
        for fg, bg in (("--brass", "--paper"), ("--brass", "--forest"), ("--brass-ink", "--sand")):
            self.assertGreaterEqual(contrast(t[fg], t[bg]), 3.0, f"{fg} on {bg}")

    def test_brass_never_body_text(self):
        css = read("assets/css/styles.css")
        for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
            if re.search(r"(?<![-\w])color\s*:\s*var\(--brass\)", body):
                self.assertRegex(selector, r"eyebrow|footer-heading|placeholder",
                                 f"--brass used as text colour in: {selector.strip()}")

    def test_small_text_on_sand_is_not_brass_ink(self):
        css = read("assets/css/styles.css")
        allowed = r"figure-value|step-number|eyebrow"
        for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
            if re.search(r"(?<![-\w])color\s*:\s*var\(--brass-ink\)", body):
                self.assertRegex(selector, allowed, f"--brass-ink text colour in: {selector.strip()}")

    @unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
    def test_no_horizontal_overflow_mobile(self):
        with serve() as base, sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 375, "height": 812})
            for name in PAGES:
                page.goto(f"{base}/{name}", wait_until="networkidle")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 375, name)
            browser.close()


if __name__ == "__main__":
    unittest.main()
