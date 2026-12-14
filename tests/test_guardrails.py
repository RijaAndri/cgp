import re
import unittest
from html.parser import HTMLParser

from tests.site import PAGES, ROOT, public_files, read, tags, text

FORBIDDEN_WORDING = [
    "family office", "conseil fiscal", "conseiller en fiscalité", "optimis",
    "impôt juste", "indépendant", "sans engagement",
]
TEXT_SUFFIXES = {".html", ".css", ".js", ".svg", ".toml", ".txt", ".md", ".json", ".xml"}


class _ActionText(HTMLParser):
    """Collect the text of every <a> and <button>."""

    def __init__(self):
        super().__init__()
        self.stack, self.items = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "button"):
            self.stack.append([])

    def handle_endtag(self, tag):
        if tag in ("a", "button") and self.stack:
            self.items.append(" ".join(self.stack.pop()))

    def handle_data(self, data):
        for buf in self.stack:
            buf.append(data)


class GuardrailTests(unittest.TestCase):
    def test_no_form(self):
        for page in PAGES:
            self.assertEqual(tags(page, "form"), [], page)

    def test_no_appointment_link(self):
        pattern = re.compile(r"prendre rendez-vous|réserver|calendly", re.I)
        for page in PAGES:
            p = _ActionText()
            p.feed(read(page))
            offenders = [t for t in p.items if pattern.search(t)]
            self.assertEqual(offenders, [], page)

    def test_no_google_fonts(self):
        for path in public_files():
            if path.suffix in TEXT_SUFFIXES:
                content = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("fonts.googleapis", content, path.name)
                self.assertNotIn("fonts.gstatic", content, path.name)

    def test_forbidden_wording(self):
        for page in PAGES:
            visible = text(page).lower()
            for word in FORBIDDEN_WORDING:
                self.assertNotIn(word, visible, f"{page}: {word}")

    def test_no_internal_reference(self):
        terms_file = ROOT / "docs" / "forbidden-terms.txt"
        if not terms_file.exists():
            self.skipTest("docs/forbidden-terms.txt absent (local-only file)")
        terms = [t.strip() for t in terms_file.read_text(encoding="utf-8").splitlines() if t.strip()]
        for path in public_files():
            rel = str(path.relative_to(ROOT))
            content = path.read_text(encoding="utf-8", errors="ignore") if path.suffix in TEXT_SUFFIXES else ""
            for term in terms:
                rx = re.compile(r"\b" + re.escape(term) + r"\b", re.I)
                self.assertIsNone(rx.search(rel), f"file name {rel}: {term}")
                self.assertIsNone(rx.search(content), f"{rel}: {term}")

    def test_no_third_party_script(self):
        for page in PAGES:
            for attrs in tags(page, "script"):
                src = attrs.get("src")
                if src:
                    self.assertNotRegex(src, r"^(https?:)?//", f"{page}: {src}")

    def test_docs_and_tests_not_served(self):
        toml = read("netlify.toml")
        for prefix in ("/docs/*", "/tests/*"):
            block = re.search(
                r'\[\[redirects\]\][^\[]*from\s*=\s*"' + re.escape(prefix) + r'"[^\[]*', toml)
            self.assertIsNotNone(block, prefix)
            self.assertRegex(block.group(0), r"status\s*=\s*404")
            self.assertRegex(block.group(0), r"force\s*=\s*true")


if __name__ == "__main__":
    unittest.main()
