"""Behaviour of the animated examples in a real browser (Playwright, .venv)."""
import unittest

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - plain python3 without the venv
    sync_playwright = None

from tests.browser import serve

STATE = "id => document.querySelector(`[data-sequence='${id}']`).dataset.state"


@unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
class SequenceBrowserTests(unittest.TestCase):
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

    def open(self, **context):
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, **context)
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.goto(f"{self.base}/index.html", wait_until="networkidle")
        return page

    def state(self, page, seq):
        return page.evaluate(STATE, seq)

    def test_idle_before_entering_view(self):
        page = self.open()
        self.assertEqual(self.state(page, "a"), "idle")

    def test_plays_once_on_enter(self):
        page = self.open()
        page.locator("[data-sequence='a'] .seq-chart").scroll_into_view_if_needed()
        page.wait_for_function(STATE.replace("id =>", "() =>").replace("${id}", "a") + " === 'playing'", timeout=3000)
        page.wait_for_function("() => document.querySelector(\"[data-sequence='a']\").dataset.state === 'done'",
                               timeout=13000)
        page.mouse.wheel(0, -2000)
        page.wait_for_timeout(300)
        page.locator("[data-sequence='a'] .seq-chart").scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        self.assertEqual(self.state(page, "a"), "done")

    def test_single_active_sequence(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        page.evaluate("Sequences.play('b')")
        self.assertEqual(self.state(page, "a"), "done")
        self.assertEqual(self.state(page, "b"), "playing")
        for _ in range(30):
            playing = page.evaluate(
                "document.querySelectorAll(\"[data-sequence][data-state='playing']\").length")
            self.assertLessEqual(playing, 1)
            page.wait_for_timeout(100)

    def test_pause_replay_keyboard(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        pause = page.locator("[data-sequence='a'] [data-seq-pause]")
        pause.focus()
        page.keyboard.press("Enter")
        self.assertEqual(self.state(page, "a"), "paused")
        self.assertEqual(pause.locator("[data-seq-label]").inner_text(), "Reprendre")
        page.keyboard.press("Enter")
        self.assertEqual(self.state(page, "a"), "playing")
        page.locator("[data-sequence='a'] [data-seq-replay]").focus()
        page.keyboard.press("Enter")
        self.assertEqual(self.state(page, "a"), "playing")

    def test_interrupted_sequence_shows_final_state(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        page.wait_for_timeout(3000)
        page.evaluate("Sequences.play('b')")
        self.assertEqual(self.state(page, "a"), "done")
        self.assertEqual(page.evaluate(
            "document.querySelector(\"[data-sequence='a']\").getAnimations({subtree: true}).length"), 0)
        opacity = page.locator("[data-sequence='a'] .seq-bar[data-rate='-2'] + .seq-figures").evaluate(
            "e => getComputedStyle(e).opacity")
        self.assertEqual(opacity, "1")

    def test_focus_kept_when_sequence_ends(self):
        page = self.open()
        page.evaluate("Sequences.play('a')")
        pause = page.locator("[data-sequence='a'] [data-seq-pause]")
        pause.focus()
        page.evaluate("document.querySelector(\"[data-sequence='a']\").getAnimations({subtree: true})"
                      ".forEach(a => a.finish())")
        page.wait_for_function("() => document.querySelector(\"[data-sequence='a']\").dataset.state === 'done'")
        self.assertTrue(pause.evaluate("e => e === document.activeElement"))
        self.assertEqual(pause.get_attribute("aria-disabled"), "true")
        page.keyboard.press("Enter")
        self.assertEqual(self.state(page, "a"), "done")

    def test_table_fits_on_phone(self):
        ctx = self.browser.new_context(viewport={"width": 375, "height": 812})
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        page.goto(f"{self.base}/index.html", wait_until="networkidle")
        overflow = page.evaluate(
            "[...document.querySelectorAll('.seq-table th, .seq-table td')]"
            ".filter(c => c.getBoundingClientRect().right > 375 || c.getBoundingClientRect().left < 0).length")
        self.assertEqual(overflow, 0)

    def test_reduced_motion_shows_final(self):
        page = self.open(reduced_motion="reduce")
        page.locator("#exemples").scroll_into_view_if_needed()
        page.wait_for_timeout(800)
        for seq in ("a", "b", "c"):
            self.assertEqual(self.state(page, seq), "done")
        self.assertEqual(page.evaluate(
            "[...document.querySelectorAll('#exemples *')].flatMap(e => e.getAnimations()).length"), 0)

    def test_no_js_final_state(self):
        page = self.open(java_script_enabled=False)
        values = ["5 437,33", "6 000,00", "6 629,84", "7 334,80",
                  "2 354,14", "2 400,00", "2 446,14", "2 492,56"]
        visible = page.locator("#exemples").inner_text()
        for v in values:
            self.assertIn(v, visible)
        final = page.locator("[data-sequence='a'] .seq-step--final")
        self.assertEqual(final.evaluate("e => getComputedStyle(e).opacity"), "1")


if __name__ == "__main__":
    unittest.main()
