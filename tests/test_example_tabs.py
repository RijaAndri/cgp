"""Example tabs: one example at a time with JavaScript, all three stacked without."""
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - plain python3 without the venv
    sync_playwright = None

from tests.browser import serve

STATE = "id => document.querySelector(`[data-sequence='${id}']`).dataset.state"
PLAYING = "document.querySelectorAll('[data-state=\"playing\"]').length"
RUNNING = ("[...document.querySelectorAll('#exemples [data-anim]')]"
           ".flatMap(e => e.getAnimations()).filter(a => !(a instanceof CSSTransition)).length")


@unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
class ExampleTabsTests(unittest.TestCase):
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

    def open(self, width=1280, block=None, **context):
        ctx = self.browser.new_context(viewport={"width": width, "height": 900}, **context)
        self.addCleanup(ctx.close)
        if block:
            ctx.route(f"**/{block}", lambda route: route.abort())
        page = ctx.new_page()
        page.goto(f"{self.base}/index.html", wait_until="networkidle")
        return page

    def fig(self, page, seq):
        return page.locator(f"[data-sequence='{seq}']")

    def tab(self, page, seq):
        return page.locator(f"#tab-{seq}")

    def test_no_js_all_examples_no_tabs(self):
        page = self.open(java_script_enabled=False)
        for seq in "abc":
            self.assertTrue(self.fig(page, seq).is_visible(), seq)
        self.assertFalse(page.locator(".seq-tabs").is_visible())

    def test_tabs_show_one_panel(self):
        page = self.open()
        self.assertTrue(page.locator(".seq-tabs").is_visible())
        self.assertEqual(self.tab(page, "a").get_attribute("aria-selected"), "true")
        self.assertEqual(self.fig(page, "a").get_attribute("role"), "tabpanel")
        self.assertEqual(self.fig(page, "a").get_attribute("aria-labelledby"), "tab-a")
        self.assertEqual(self.tab(page, "a").get_attribute("aria-controls"), "seq-panel-a")
        self.assertTrue(self.fig(page, "a").is_visible())
        self.assertFalse(self.fig(page, "b").is_visible())
        self.assertFalse(self.fig(page, "c").is_visible())

    def test_tabs_keyboard(self):
        page = self.open()
        self.tab(page, "a").focus()
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.tab(page, "b").get_attribute("aria-selected"), "true")
        self.assertTrue(self.tab(page, "b").evaluate("e => e === document.activeElement"))
        self.assertTrue(self.fig(page, "b").is_visible())
        self.assertFalse(self.fig(page, "a").is_visible())
        page.keyboard.press("End")
        self.assertEqual(self.tab(page, "c").get_attribute("aria-selected"), "true")
        page.keyboard.press("Home")
        self.assertEqual(self.tab(page, "a").get_attribute("aria-selected"), "true")
        page.keyboard.press("ArrowLeft")
        self.assertEqual(self.tab(page, "c").get_attribute("aria-selected"), "true")
        tabindex = [self.tab(page, s).get_attribute("tabindex") for s in "abc"]
        self.assertEqual(tabindex, ["-1", "-1", "0"])

    def test_tab_switch_single_active(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        page.evaluate("Sequences.pause('a')")
        self.tab(page, "b").click()
        self.assertEqual(page.evaluate(STATE, "a"), "done")
        self.assertEqual(page.evaluate(STATE, "b"), "playing")
        self.assertEqual(page.evaluate(PLAYING), 1)

    def test_tabs_without_sequences_js(self):
        page = self.open(block="sequences.js")
        self.tab(page, "c").click()
        self.assertTrue(self.fig(page, "c").is_visible())
        self.assertTrue(self.fig(page, "c").locator(".seq-step--final").is_visible())

    def test_tabs_reduced_motion(self):
        page = self.open(reduced_motion="reduce")
        self.tab(page, "b").click()
        self.assertTrue(self.fig(page, "b").is_visible())
        self.assertEqual(page.evaluate(STATE, "b"), "done")
        self.assertEqual(page.evaluate(RUNNING), 0)

    def test_tab_after_reduced_motion_mid_visit(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        page.emulate_media(reduced_motion="reduce")
        self.tab(page, "b").click()
        self.assertEqual(page.evaluate(STATE, "b"), "done")
        self.assertEqual(page.evaluate(RUNNING), 0)

    def test_focus_ring_visible_on_dark(self):
        page = self.open()
        for selector in ("#tab-a", ".hero .button-pill"):
            page.focus("body")
            page.locator(selector).focus()
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")
            outline = page.locator(selector).evaluate(
                "e => [getComputedStyle(e).outlineStyle, getComputedStyle(e).outlineColor]")
            self.assertEqual(outline[0], "solid", selector)
            self.assertEqual(outline[1], "rgb(237, 230, 214)", selector)

    def test_tabs_narrow_no_overflow(self):
        page = self.open(width=320)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)


if __name__ == "__main__":
    unittest.main()
