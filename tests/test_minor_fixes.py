"""Checks for the minor review findings deferred from the first review."""
import re
import subprocess
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

from tests.browser import serve
from tests.site import ROOT, read, text


def figures():
    return re.findall(r'<figure[^>]*data-sequence="[abc]".*?</figure>', read("index.html"), re.S)


class StaticMinorTests(unittest.TestCase):
    def test_sequence_aria_is_clean(self):
        for fig in figures():
            opening = re.match(r"<figure[^>]*>", fig).group(0)
            self.assertNotIn("aria-describedby", opening)
            self.assertNotIn("aria-controls", fig)
            svg = re.search(r"<svg[^>]*>", fig).group(0)
            self.assertNotIn('role="img"', svg)
            self.assertIn('aria-hidden="true"', svg)

    def test_buttons_named_per_example(self):
        names = []
        for fig in figures():
            for button in re.findall(r"<button\b.*?</button>", fig, re.S):
                names.append(text(button, raw=True))
        self.assertEqual(len(names), 6)
        self.assertEqual(len(set(names)), 6, names)

    def test_merci_without_extension_redirects(self):
        toml = read("netlify.toml")
        block = re.search(r'\[\[redirects\]\][^\[]*from\s*=\s*"/merci"[^\[]*', toml)
        self.assertIsNotNone(block)
        self.assertRegex(block.group(0), r'to\s*=\s*"/"')
        self.assertRegex(block.group(0), r"status\s*=\s*301")

    def test_404_page(self):
        self.assertTrue((ROOT / "404.html").exists())
        toml = read("netlify.toml")
        for prefix in ("/docs/*", "/tests/*"):
            block = re.search(r'from\s*=\s*"' + re.escape(prefix) + r'"[^\[]*', toml).group(0)
            self.assertRegex(block, r'to\s*=\s*"/404\.html"')
        self.assertIn("index.html", read("404.html"))

    def test_tooling_files_ignored(self):
        for path in (".agents/x", ".claude/skills/x", "skills-lock.json"):
            result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT)
            self.assertEqual(result.returncode, 0, f"{path} is not git-ignored")


@unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
class BrowserMinorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._serve = serve()
        cls.base = cls._serve.__enter__()
        cls._pw = sync_playwright().start()
        cls.browser = cls._pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()
        cls._serve.__exit__(None, None, None)

    def page(self, width=1280, block=None, **context):
        ctx = self.browser.new_context(viewport={"width": width, "height": 900}, **context)
        self.addCleanup(ctx.close)
        if block:
            ctx.route(f"**/{block}", lambda route: route.abort())
        page = ctx.new_page()
        page.goto(f"{self.base}/index.html", wait_until="load")
        page.wait_for_timeout(300)
        return page

    def test_figures_visible_without_main_js(self):
        page = self.page(block="main.js")
        page.locator("#reperes").scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        opacity = page.locator(".repere").first.evaluate("e => getComputedStyle(e).opacity")
        self.assertEqual(opacity, "1")

    def test_controls_hidden_without_sequences_js(self):
        page = self.page(block="sequences.js")
        self.assertFalse(page.locator("[data-sequence='a'] .seq-controls").is_visible())

    def test_chart_text_readable(self):
        for width in (375, 700):
            page = self.page(width=width)
            size = page.locator("[data-sequence='a'] .seq-value").first.evaluate(
                "e => e.getScreenCTM().a * parseFloat(getComputedStyle(e).fontSize)")
            self.assertGreaterEqual(size, 12.5, f"{width}px: {size:.1f}px")

    def test_reduced_motion_switch_mid_visit(self):
        page = self.page()
        page.evaluate("Sequences.play('a')")
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_timeout(200)
        state = page.evaluate("document.querySelector(\"[data-sequence='a']\").dataset.state")
        self.assertEqual(state, "done")
        self.assertEqual(page.evaluate(
            "[...document.querySelectorAll('#exemples *')].flatMap(e => e.getAnimations()).length"), 0)


if __name__ == "__main__":
    unittest.main()
