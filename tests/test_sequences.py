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


HALF, MAX_GAP, CENTER = 180, 1334.80, 270
GAPS = {"a": {-2: -562.67, 0: 0.0, 2: 629.84, 4: 1334.80},
        "b": {-2: -45.86, 0: 0.0, 2: 46.14, 4: 92.56}}


def bar(seq_id, rate):
    m = re.search(r'<rect\b[^>]*data-rate="' + str(rate) + r'"[^>]*>', figure(seq_id))
    assert m, f"bar {seq_id} {rate} missing"
    return dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(0)))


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
            markers = re.findall(r'<rect class="seq-bar[^"]*" data-rate="(-?\d)"', fig)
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
        ids = re.findall(r'<section id="([^"]+)"', read("index.html"))
        self.assertNotEqual(ids[ids.index("exemples") + 1], "reperes")
        reperes = re.search(r'<section id="reperes".*?</section>', read("index.html"), re.S).group(0)
        self.assertNotIn("data-sequence", reperes)

    def test_bars_share_one_scale(self):
        for seq, gaps in GAPS.items():
            for rate, gap in gaps.items():
                rect = bar(seq, rate)
                if gap == 0:
                    self.assertIn("seq-bar--zero", rect["class"])
                    continue
                width = abs(gap) / MAX_GAP * HALF
                self.assertAlmostEqual(float(rect["width"]), width, delta=0.15, msg=f"{seq} {rate}")
                if gap > 0:
                    self.assertIn("seq-bar--up", rect["class"])
                    self.assertAlmostEqual(float(rect["x"]), CENTER, delta=0.05)
                else:
                    self.assertIn("seq-bar--down", rect["class"])
                    self.assertAlmostEqual(float(rect["x"]) + width, CENTER, delta=0.15)

    def test_paid_line_at_center(self):
        for seq in GAPS:
            line = re.search(r'<g class="seq-paid"[^>]*>\s*<line ([^>]*)/>', figure(seq)).group(1)
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            self.assertEqual(float(attrs["x1"]), CENTER)
            self.assertEqual(float(attrs["x2"]), CENTER)

    def test_hypotheses_link(self):
        self.assertIn('href="sources.html#methode"', exemples())


if __name__ == "__main__":
    unittest.main()
