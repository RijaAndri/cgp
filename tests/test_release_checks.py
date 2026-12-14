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
        for fg, bg in (("--sand", "--forest-deep"), ("--ink", "--paper"), ("--ink-soft", "--paper"),
                       ("--forest-deep", "--sand"), ("--brass", "--forest-deep"), ("--brass", "--forest")):
            self.assertGreaterEqual(contrast(t[fg], t[bg]), 4.5, f"{fg} on {bg}")
        self.assertGreaterEqual(contrast(t["--loss"], t["--forest-deep"]), 3.0, "--loss on --forest-deep")

    @unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
    def test_no_horizontal_overflow_mobile(self):
        with serve() as base, sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 375, "height": 812})
            for name in PAGES:
                page.goto(f"{base}/{name}", wait_until="networkidle")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 375, name)
            browser.close()


    @unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
    def test_brass_text_only_on_dark(self):
        script = """() => {
          const parse = (c) => (c.match(/[\\d.]+/g) || []).map(Number);
          const bad = [];
          for (const el of document.querySelectorAll('body *')) {
            const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
            if (!own || !el.getClientRects().length) continue;
            if (getComputedStyle(el).color !== 'rgb(201, 161, 94)') continue;
            let node = el, bg = null;
            while (node) {
              const c = parse(getComputedStyle(node).backgroundColor);
              if (c.length >= 3 && (c.length === 3 || c[3] >= 0.5)) { bg = c.slice(0, 3).join(','); break; }
              node = node.parentElement;
            }
            if (bg !== '15,42,35' && bg !== '31,65,54') bad.push(el.className + ' on ' + bg);
          }
          return bad;
        }"""
        with serve() as base, sync_playwright() as p:
            browser = p.chromium.launch()
            for width in (1440, 375):
                page = browser.new_page(viewport={"width": width, "height": 900})
                for name in PAGES:
                    page.goto(f"{base}/{name}", wait_until="networkidle")
                    self.assertEqual(page.evaluate(script), [], f"{name} @{width}")
                page.close()
            browser.close()

    @unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
    def test_hero_not_clipped_landscape(self):
        with serve() as base, sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 740, "height": 360})
            page.goto(f"{base}/index.html", wait_until="networkidle")
            hero = page.evaluate("(() => { const h = document.querySelector('.hero');"
                                 " return [h.scrollHeight, h.clientHeight]; })()")
            self.assertLessEqual(hero[0], hero[1] + 1)
            link = page.locator(".hero a[href='#reperes']")
            self.assertTrue(link.count() == 1 and link.is_visible())
            browser.close()


if __name__ == "__main__":
    unittest.main()
