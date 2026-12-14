import re
import unittest
from urllib.parse import urlsplit

from tests.site import PAGES, ROOT, read, tags, text

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

DOC_PAGES = ["sources.html", "informations-professionnelles.html", "confidentialite.html", "404.html"]

SOURCE_URLS = [
    "https://www.insee.fr/fr/statistiques/8330913",
    "https://www.banque-france.fr/index.php/system/files/2025-07/ER-2024_Rapport.pdf",
    "https://www.franceassureurs.fr/nos-chiffres-cles/assurance-vie/lassurance-vie-en-2024/",
    "https://www.franceassureurs.fr/wp-content/uploads/lassurance-vie-en-2024.pdf",
]


def ids(page):
    return set(re.findall(r'\sid="([^"]+)"', read(page)))


class DocumentaryPageTests(unittest.TestCase):
    def test_doc_nav_matches_home_order(self):
        for page in DOC_PAGES:
            nav = re.search(r"<nav[^>]*data-nav.*?</nav>", read(page), re.S).group(0)
            self.assertEqual(re.findall(r'href="/?index\.html#(\w+)"', nav),
                             ["approche", "reperes", "exemples", "methode", "parcours"], page)

    @unittest.skipIf(sync_playwright is None, "Playwright not installed (use .venv/bin/python)")
    def test_documentary_header_is_dark(self):
        from tests.browser import serve
        with serve() as base, sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            for name in DOC_PAGES:
                page.goto(f"{base}/{name}", wait_until="networkidle")
                header = page.evaluate("getComputedStyle(document.querySelector('.site-header')).backgroundColor")
                content = page.evaluate("getComputedStyle(document.querySelector('.legal')).backgroundColor")
                self.assertEqual(header, "rgb(15, 42, 35)", name)
                self.assertEqual(content, "rgb(244, 239, 228)", name)
            browser.close()

    def test_sources_anchors(self):
        self.assertLessEqual({"s1", "s2", "s3", "methode"}, ids("sources.html"))

    def test_sources_urls(self):
        html = read("sources.html")
        for url in SOURCE_URLS:
            self.assertIn(f'href="{url}"', html)
        self.assertIn("(1 + r)^(1/12) - 1", text("sources.html"))

    def test_info_pro(self):
        t = text("informations-professionnelles.html")
        for s in ("entrepreneur individuel", "845 244 326", "27 chemin de l’Orme Aigu", "Netlify"):
            self.assertIn(s, t)
        self.assertRegex(t, r"\[[^\]]*ORIAS[^\]]*\]")
        self.assertRegex(t, r"\[[^\]]*[Mm]édiateur[^\]]*\]")
        for img in tags("informations-professionnelles.html", "img"):
            self.assertNotRegex(img.get("src", ""), r"(?i)orias|amf|acpr")

    def test_mentions_legales_removed(self):
        self.assertFalse((ROOT / "mentions-legales.html").exists())

    def test_privacy_no_form(self):
        t = text("confidentialite.html")
        self.assertNotIn("formulaire", t.lower())
        for s in ("cookie", "CNIL", "[Durée de conservation des emails — à confirmer]"):
            self.assertIn(s, t)

    def test_netlify_redirects(self):
        toml = read("netlify.toml")
        for src, dst in (("/mentions-legales.html", "/informations-professionnelles.html"),
                         ("/merci.html", "/")):
            block = re.search(r'\[\[redirects\]\][^\[]*from\s*=\s*"' + re.escape(src) + r'"[^\[]*', toml)
            self.assertIsNotNone(block, src)
            self.assertRegex(block.group(0), r'to\s*=\s*"' + re.escape(dst) + '"')
            self.assertRegex(block.group(0), r"status\s*=\s*301")

    def test_404_links_are_absolute(self):
        for attrs in tags("404.html", "a"):
            href = attrs.get("href", "")
            if href and not re.match(r"^(https?:|mailto:|tel:|#)", href):
                self.assertTrue(href.startswith("/"), href)

    def test_internal_links_resolve(self):
        for page in PAGES:
            for attrs in tags(page, "a"):
                href = attrs.get("href", "")
                if not href or re.match(r"^(https?:|mailto:|tel:)", href):
                    continue
                parts = urlsplit(href)
                target = parts.path.lstrip("/") or page
                self.assertTrue((ROOT / target).exists(), f"{page}: {href}")
                if parts.fragment:
                    self.assertIn(parts.fragment, ids(target), f"{page}: {href}")


if __name__ == "__main__":
    unittest.main()
