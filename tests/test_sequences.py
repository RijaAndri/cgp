import re
import unittest

from tests.site import read, text

RATES = (-2, 0, 2, 4)
EXPECTED = {
    "a": (50, 120, ("5 437,33", "6 000,00", "6 629,84", "7 334,80")),
    "b": (100, 24, ("2 354,14", "2 400,00", "2 446,14", "2 492,56")),
}
DISCLAIMER = "Avant frais et fiscalité, hypothèse fictive non garantie."


def capital(m, n, r):
    """Plan §5: monthly payments at month end, effective annual rate r."""
    if r == 0:
        return m * n
    i = (1 + r) ** (1 / 12) - 1
    return m * ((1 + i) ** n - 1) / i


def fr(amount):
    whole, cents = f"{amount:.2f}".split(".")
    return f"{int(whole):,}".replace(",", " ") + "," + cents


def figure(seq_id):
    html = read("index.html")
    m = re.search(r'<figure[^>]*data-sequence="' + seq_id + r'"[^>]*>.*?</figure>', html, re.S)
    assert m, f"sequence {seq_id} missing"
    return m.group(0)


def exemples():
    html = read("index.html")
    return re.search(r'<section id="exemples".*?</section>', html, re.S).group(0)


class SequenceContentTests(unittest.TestCase):
    def test_expected_values_follow_formula(self):
        for seq, (m, n, values) in EXPECTED.items():
            for rate, value in zip(RATES, values):
                self.assertEqual(fr(capital(m, n, rate / 100)), value, f"{seq} {rate}")

    def test_table_values_match_formula(self):
        for seq, (m, n, values) in EXPECTED.items():
            table = re.search(r'<table class="seq-table".*?</table>', figure(seq), re.S)
            self.assertIsNotNone(table, seq)
            cells = text(table.group(0), raw=True)
            for value in values:
                self.assertIn(value + " €", cells, f"{seq}: {value}")

    def test_inflation_value(self):
        t = text(figure("c"), raw=True)
        for s in ("10 000 €", "8 203,48 €", "Exemple fictif, inflation future inconnue"):
            self.assertIn(s, t)
        self.assertEqual(fr(10000 / 1.02 ** 10), "8 203,48")

    def test_sequences_final_state_in_html(self):
        for seq, (_, _, values) in EXPECTED.items():
            fig = figure(seq)
            self.assertRegex(fig, r'data-state="done"')
            markers = re.findall(r'<g class="seq-marker" data-rate="(-?\d)".*?</g>', fig, re.S)
            self.assertEqual(sorted(int(r) for r in markers), sorted(RATES), seq)
            svg = re.search(r"<svg.*?</svg>", fig, re.S).group(0)
            svg_text = text(svg, raw=True)
            for value in values:
                self.assertIn(value, svg_text, f"{seq}: {value} not in svg")
        self.assertRegex(figure("c"), r'data-state="done"')

    def test_disclaimer(self):
        for seq in ("a", "b"):
            self.assertIn(DISCLAIMER, text(figure(seq), raw=True))

    def test_controls(self):
        for seq in ("a", "b", "c"):
            fig = figure(seq)
            for attr in ("data-seq-pause", "data-seq-replay"):
                buttons = re.findall(r"<button[^>]*" + attr + r"[^>]*>", fig)
                self.assertEqual(len(buttons), 1, f"{seq} {attr}")
                self.assertIn('type="button"', buttons[0])
        self.assertNotRegex(exemples(), r"<(input|select)\b|type=\"range\"")

    def test_c_not_next_to_livret(self):
        self.assertIn('data-sequence="c"', exemples())
        reperes = re.search(r'<section id="reperes".*?</section>', read("index.html"), re.S).group(0)
        self.assertNotIn("data-sequence", reperes)

    def test_hypotheses_link(self):
        self.assertIn('href="sources.html#methode"', exemples())


if __name__ == "__main__":
    unittest.main()
