import re
import unittest
from html.parser import HTMLParser

from tests.site import ROOT, public_files, read, text


class _Section(HTMLParser):
    """Inner HTML of the <section> with a given id (nested sections included)."""

    def __init__(self, sid):
        super().__init__(convert_charrefs=False)
        self.sid, self.depth, self.buf = sid, 0, []

    def handle_starttag(self, tag, attrs):
        if self.depth:
            if tag == "section":
                self.depth += 1
            self.buf.append(self.get_starttag_text())
        elif tag == "section" and dict(attrs).get("id") == self.sid:
            self.depth = 1

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if self.depth:
            if tag == "section":
                self.depth -= 1
                if not self.depth:
                    return
            self.buf.append(f"</{tag}>")

    def handle_data(self, data):
        if self.depth:
            self.buf.append(data)

    def handle_entityref(self, name):
        if self.depth:
            self.buf.append(f"&{name};")

    def handle_charref(self, name):
        if self.depth:
            self.buf.append(f"&#{name};")


def section(sid):
    p = _Section(sid)
    p.feed(read("index.html"))
    html = "".join(p.buf)
    assert html, f"section #{sid} missing"
    return html


def hrefs(html):
    return re.findall(r'href="([^"]+)"', html)


def links(html):
    return re.findall(r"<a\b[^>]*>(.*?)</a>", html, re.S)


class IndexContentTests(unittest.TestCase):
    def test_hero(self):
        hero = section("accueil")
        self.assertEqual(text(re.search(r"<h1[^>]*>.*?</h1>", hero, re.S).group(0), raw=True),
                         "Comprendre avant de décider.")
        anchors = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', hero, re.S)
        self.assertEqual(len(anchors), 2)
        self.assertEqual(anchors[0][0], "#approche")
        self.assertIn("Découvrir mon approche", text(anchors[0][1], raw=True))
        self.assertEqual(anchors[1][0], "#reperes")
        self.assertIn("Voir le détail", text(anchors[1][1], raw=True))
        lead = re.search(r'<p class="lead">(.*?)</p>', hero, re.S).group(1)
        self.assertEqual(text(lead, raw=True), "Rendre les sujets patrimoniaux compréhensibles, "
                         "expliquer chaque choix et le replacer dans vos projets de vie.")
        t = text(hero, raw=True)
        for value in ("432,0", "1 985,8", "+2,0 %", "Données 2024"):
            self.assertIn(value, t)
        img = re.search(r'<img[^>]*src="[^"]*rija-andria\.jpg"[^>]*>', hero)
        self.assertIsNotNone(img)
        self.assertRegex(img.group(0), r'alt="[^"]+"')

    def test_section_order(self):
        ids = re.findall(r'<section id="([^"]+)"', read("index.html"))
        self.assertEqual(ids, ["accueil", "approche", "reperes", "exemples", "notions", "methode", "parcours"])

    def test_nav_order(self):
        nav = re.search(r"<nav[^>]*data-nav.*?</nav>", read("index.html"), re.S).group(0)
        self.assertEqual(re.findall(r'href="#(\w+)"', nav),
                         ["approche", "reperes", "exemples", "methode", "parcours"])

    def test_no_scroll_reveal(self):
        self.assertNotIn("data-reveal", read("index.html"))
        self.assertNotIn("reveal-ready", read("assets/js/main.js"))
        self.assertNotIn("reveal-ready", read("assets/css/styles.css"))

    def test_reperes_values(self):
        html = section("reperes")
        t = text(html, raw=True)
        for value in ("432,0", "1 985,8", "+2,0 %", "Banque de France", "France Assureurs", "Insee"):
            self.assertIn(value, t)
        self.assertEqual(t.count("Données 2024"), 3)
        for anchor in ("sources.html#s1", "sources.html#s2", "sources.html#s3"):
            self.assertIn(anchor, hrefs(html))

    def test_reperes_no_counter(self):
        self.assertNotRegex(read("index.html"), r"data-count(er)?\b")

    def test_notions(self):
        t = text(section("notions"), raw=True)
        for word in ("Encours", "Versements", "Rendement réel",
                     "Le Livret A était rémunéré à 3 % en 2024."):
            self.assertIn(word, t)

    def test_methode(self):
        t = text(section("methode"), raw=True)
        for n in ("01", "02", "03", "04"):
            self.assertIn(n, t)
        for subject in ("épargne", "retraite", "immobilier", "transmission"):
            self.assertIn(subject, t.lower())
        self.assertNotIn("fiscal", t.lower())

    def test_parcours(self):
        html = section("parcours")
        self.assertIn("tel:+33640355035", hrefs(html))
        self.assertIn("mailto:rijaandria.pro@gmail.com", hrefs(html))
        self.assertIn("informations-professionnelles.html", hrefs(html))
        t = text(html, raw=True)
        for label in ("Formations", "Habilitations", "Inscriptions"):
            self.assertIn(label, t)

    def test_merci_removed(self):
        self.assertFalse((ROOT / "merci.html").exists())
        for path in public_files():
            if path.suffix in {".html", ".js", ".css"}:
                self.assertNotIn("merci.html", path.read_text(encoding="utf-8"), path.name)


if __name__ == "__main__":
    unittest.main()
